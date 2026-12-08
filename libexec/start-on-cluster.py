"""Run on a cluster login node, with this file supplied over SSH on stdin."""
from concurrent.futures import ThreadPoolExecutor
import fcntl
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def git(directory, *args):
    return subprocess.check_output(
        ["git", "-C", str(directory), *args], universal_newlines=True
    ).strip()


def install_main(root, name):
    url = "https://github.com/jamesrouse1/{}.git".format(name)
    source = root / "sources" / name
    releases = root / "releases" / name
    source.mkdir(parents=True, exist_ok=True)
    releases.mkdir(parents=True, exist_ok=True)

    # Only this updater uses the source cache. Shiny and worker jobs use the
    # revision-specific paths below, so later updates can run alongside them.
    if not (source / ".git").is_dir():
        git(source, "init", "--quiet")
    print("Checking {} main...".format(name), file=sys.stderr, flush=True)
    git(source, "fetch", "--quiet", "--depth=1", "--no-tags", url, "refs/heads/main")
    revision = git(source, "rev-parse", "--verify", "FETCH_HEAD^{commit}")
    destination = releases / revision
    if not destination.is_dir():
        previous = subprocess.run(
            ["git", "-C", str(source), "rev-parse", "--verify", "--quiet", "HEAD"],
            stdout=subprocess.PIPE, universal_newlines=True, check=False
        ).stdout.strip()
        git(source, "checkout", "--quiet", "--detach", revision)
        # Reuse unchanged files (in particular the bundled example FASTQs).
        # Build privately before publishing the complete directory by rename.
        with tempfile.TemporaryDirectory(dir=str(releases)) as stage:
            tree = Path(stage) / "tree"
            tree.mkdir()
            copy = ["rsync", "-rlp", "--checksum", "--exclude=/.git"]
            if previous and (releases / previous).is_dir():
                copy.append("--link-dest=" + str(releases / previous))
            subprocess.run(copy + [str(source) + "/", str(tree) + "/"], check=True)
            tree.rename(destination)
    print("{} main @ {}".format(name, revision[:12]), file=sys.stderr, flush=True)
    return destination


def main():
    original_umask = os.umask(0o077)
    root = Path.home() / ".codespring" / "runtime"
    root.mkdir(parents=True, exist_ok=True)
    # The home directory is shared across login nodes. Keep the lock until the
    # server launcher has returned its URL. Child jobs do not inherit the lock.
    with (root / "launch.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        # Each repository has its own cache and release directory. Wait for both
        # remote checks before handing their revision-specific paths to Shiny.
        with ThreadPoolExecutor(max_workers=2) as updates:
            app, lab = updates.map(lambda name: install_main(root, name),
                                   ("CodeSpringApp", "CodeSpringLab"))
        os.umask(original_umask)
        env = dict(os.environ, CSL_CODESPRINGLAB_ROOT=str(lab))
        subprocess.run([str(app / "run_codespringweb.sh")], cwd=str(app), env=env, check=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError) as exc:
        sys.exit("CodeSpring launch failed: {}".format(exc))
