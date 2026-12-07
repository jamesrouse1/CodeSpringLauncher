"""Run the actual laptop bootstrap twice against an advancing local Git remote."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
URL = "https://github.com/jamesrouse1/CodeSpringLauncher.git"


class LauncherUpdates(unittest.TestCase):
    def test_self_update(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp).resolve()
            source = work / "published"
            source.mkdir()
            scratch = work / "temporary copies"
            scratch.mkdir()
            env = dict(os.environ, TMPDIR=str(scratch), GIT_CONFIG_GLOBAL=str(work / "gitconfig"),
                       GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0", GIT_AUTHOR_NAME="Test",
                       GIT_AUTHOR_EMAIL="test@example.org", GIT_COMMITTER_NAME="Test",
                       GIT_COMMITTER_EMAIL="test@example.org")

            def git(cwd, *args):
                return subprocess.check_output(["git", *args], cwd=cwd, env=env, text=True).strip()

            git(source, "init", "-q", "-b", "main")
            git(source, "config", "--global", "url.{}.insteadOf".format(source.as_uri()), URL)
            (source / "bin").mkdir()
            (source / "libexec").mkdir()
            shutil.copy2(ROOT / "bin/codespring", source / "bin/codespring")
            runtime = source / "libexec/launch"

            def publish(version):
                runtime.write_text("printf '%s %s\\n' " + version + ' "$1"\n')
                git(source, "add", ".")
                git(source, "commit", "-qm", version)
                return git(source, "rev-parse", "HEAD")

            def launch(entry):
                return subprocess.run(["bash", str(entry)], cwd=work, env=env, capture_output=True, text=True)

            publish("first")
            clone = work / "any install folder"
            git(work, "clone", "-q", URL, str(clone))
            entry = clone / "bin/codespring"
            self.assertEqual(launch(entry).stdout.strip(), "first " + str(entry.parent))
            # The one-line install must leave the bare command available in the
            # calling shell, from a different directory, without a new terminal.
            shells = ["bash"] + (["zsh"] if shutil.which("zsh") else [])
            for shell in shells:
                with self.subTest(shell=shell):
                    shell_env = dict(env, PATH=os.pathsep.join(
                        d for d in os.get_exec_path(env) if not (Path(d) / "codespring").exists()))
                    result = subprocess.run(
                        [shell, "-c", 'command -v codespring && exit 1; '
                         'source "$1" && command -v codespring && codespring', "test", str(entry)],
                        cwd=work, env=shell_env, capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout.splitlines()[-2:], [str(entry), "first " + str(entry.parent)])
            expected = publish("second")
            self.assertEqual(launch(entry).stdout.strip(), "second " + str(entry.parent))
            self.assertEqual(git(clone, "rev-parse", "HEAD"), expected)

            (clone / "libexec/launch").write_text("echo personal copy\n")
            publish("third")
            self.assertEqual(launch(entry).stdout.strip(), "third " + str(entry.parent))
            self.assertEqual((clone / "libexec/launch").read_text(), "echo personal copy\n")
            archive = work / "extracted archive"
            shutil.copytree(clone, archive, ignore=shutil.ignore_patterns(".git"))
            self.assertEqual(launch(archive / "bin/codespring").stdout.strip(), "third " + str(archive / "bin"))
            self.assertEqual(list(scratch.glob("codespring-launch.*")), [])
            source.rename(work / "offline")
            failed = launch(entry)
            self.assertNotEqual(failed.returncode, 0)
            self.assertEqual(failed.stdout, "")
            self.assertEqual(list(scratch.glob("codespring-launch.*")), [])


if __name__ == "__main__":
    unittest.main()
