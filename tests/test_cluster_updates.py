"""Exercise the production updater with local Git remotes and a mock server."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


UPDATER = Path(__file__).resolve().parents[1] / "libexec" / "start-on-cluster.py"
# Simulate the cluster user's account in the child without changing shell profiles.
DRIVER = """
from pathlib import Path
from unittest.mock import patch
import runpy, sys
with patch.object(Path, 'home', return_value=Path(sys.argv[2])):
    runpy.run_path(sys.argv[1], run_name='__main__')
"""


class ClusterUpdates(unittest.TestCase):
    def test_launch(self):
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            account = work / "cluster account"
            remote = work / "remotes"
            remote.mkdir()
            config = work / "gitconfig"
            env = dict(os.environ, GIT_CONFIG_GLOBAL=str(config), GIT_CONFIG_NOSYSTEM="1",
                       GIT_TERMINAL_PROMPT="0", GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="test@example.org",
                       GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="test@example.org")
            def git(directory, *args):
                return subprocess.check_output(["git", "-C", str(directory), *args], env=env, text=True).strip()

            git(work, "config", "--global", "url.{}.insteadOf".format(remote.as_uri() + "/"),
                "https://github.com/jamesrouse1/")
            for name in ("CodeSpringApp", "CodeSpringLab"):
                path = remote / (name + ".git")
                path.mkdir()
                git(path, "init", "-q", "-b", "main")
                (path / "version").write_text("one\n")
                (path / "example").write_text("a large unchanged asset in production\n")
                if name == "CodeSpringApp":
                    entry = path / "run_codespringweb.sh"
                    entry.write_text('#!/bin/sh\ncat version "$CSL_CODESPRINGLAB_ROOT/version"\npwd\n')
                    entry.chmod(0o755)
                git(path, "add", ".")
                git(path, "commit", "-qm", "initial")
                # The old account copy could be dirty, detached, or even a plain directory.
                old = account / name
                old.mkdir(parents=True)
                (old / "local edits").write_text("keep")

            def launch():
                return subprocess.run([sys.executable, "-c", DRIVER, str(UPDATER), str(account)],
                                      env=env, capture_output=True, text=True)

            first = launch()
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual(first.stdout.splitlines()[:2], ["one", "one"])
            saved = Path(first.stdout.splitlines()[2])
            for name in ("CodeSpringApp", "CodeSpringLab"):
                path = remote / (name + ".git")
                self.assertIn(git(path, "rev-parse", "HEAD")[:12], first.stderr)
                (path / "version").write_text("two\n")
                git(path, "commit", "-qam", "update")
            second = launch()
            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertEqual(second.stdout.splitlines()[:2], ["two", "two"])
            current = Path(second.stdout.splitlines()[2])
            self.assertNotEqual(saved, current)
            self.assertEqual((saved / "version").read_text(), "one\n")
            self.assertTrue((saved / "example").samefile(current / "example"))
            self.assertEqual(launch().stdout, second.stdout)
            # Failure on the second fetch must not start an old or mixed pair.
            (remote / "CodeSpringLab.git").rename(remote / "offline.git")
            failed = launch()
            self.assertNotEqual(failed.returncode, 0)
            self.assertEqual(failed.stdout, "")
            for name in ("CodeSpringApp", "CodeSpringLab"):
                self.assertEqual((account / name / "local edits").read_text(), "keep")


if __name__ == "__main__":
    unittest.main()
