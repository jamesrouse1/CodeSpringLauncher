"""Run on a cluster login node, with this file supplied over SSH on stdin."""
from concurrent.futures import ThreadPoolExecutor
import fcntl
import json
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


# CodeSpringHub: the v2 install. Its portal_launch module holds the calls the launcher makes:
# open_portal() starts the person's portal if needed (detached, so it outlives this launch) and
# returns a link that works once; claude_config() and claude_done() are `codespring claude`.
HUB_ROOT = Path("/grid/bsr/data/data/bsr_readable_data/CodeSpringHub-v2-dev")
HUB_CALL = """
import getpass, json, sys
from codespringhub import portal_launch
name, args = sys.argv[1], sys.argv[2:]
print(json.dumps(getattr(portal_launch, name)(*args, user=getpass.getuser())))
"""


def hub_call(name, *args):
    python = HUB_ROOT / ".venv" / "bin" / "python"
    if not python.is_file():
        raise OSError("CodeSpringHub is not installed at {}".format(HUB_ROOT))
    result = subprocess.run([str(python), "-c", HUB_CALL, name] + list(args), cwd=str(Path.home()),
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, universal_newlines=True, check=False)
    if result.returncode != 0:
        lines = result.stderr.strip().splitlines() or ["exit status {}".format(result.returncode)]
        raise OSError("CodeSpringHub: {}".format(lines[-1]))
    return json.loads(result.stdout.strip().splitlines()[-1])


def cluster_message(result):
    """One line on the Hub's cluster setup (Claude Code sessions that run on the cluster read the
    cluster's own settings). result is "changed", "already set up" or "failed: <reason>"."""
    if result == "changed":
        return ("Set up Claude on the cluster too: new Code sessions there can use BSR Agent "
                "(sessions already open need restarting).")
    if result == "already set up":
        return "Claude on the cluster was already set up."
    if isinstance(result, str) and result.startswith("failed:"):
        return ("Could not set up Claude on the cluster ({}). Use the Set up button under "
                "Claude on the cluster on the Connect page.".format(result[len("failed:"):].strip()))
    return "Claude on the cluster: use the Set up button on the Connect page."


def open_hub():
    print("Starting CodeSpringHub...", file=sys.stderr, flush=True)
    return hub_call("open_portal")["link"]


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "app"
    if mode not in ("app", "hub", "both", "claude", "claude-done"):
        sys.exit("Unknown CodeSpring mode: {}".format(mode))
    if mode == "claude":
        # Claude Desktop's settings for this laptop (mac or windows) and login node; changes nothing.
        laptop, host = sys.argv[2], sys.argv[3]
        print("CodeSpringClaude: {}".format(json.dumps(hub_call("claude_config", host, laptop))), flush=True)
        return
    if mode == "claude-done":
        # Claude Desktop is set up: the Hub remembers it, sets up Claude on the cluster too, and
        # opens its Connect page.
        laptop, host = sys.argv[2], sys.argv[3]
        done = hub_call("claude_done", host, laptop)
        print(cluster_message(done.get("cluster")), file=sys.stderr, flush=True)
        print("CodeSpringHub: {}".format(done["link"]), flush=True)
        print("CodeSpringAppPort: {}".format(20000 + os.getuid() % 20000), flush=True)
        return
    if mode == "hub":
        print("CodeSpringHub: {}".format(open_hub()), flush=True)
        # The port CodeSpringApp uses for this account (run_codespringweb.sh: 20000 + uid % 20000),
        # so the tunnel carries it too and the Hub's App buttons open with one click.
        print("CodeSpringAppPort: {}".format(20000 + os.getuid() % 20000), flush=True)
        return
    hub = ThreadPoolExecutor(max_workers=1).submit(open_hub) if mode == "both" else None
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
    if hub is not None:
        # Still open the app when only the Hub fails.
        try:
            print("CodeSpringHub: {}".format(hub.result()), flush=True)
        except (OSError, ValueError, KeyError) as exc:
            print("CodeSpring: {}".format(exc), file=sys.stderr, flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError) as exc:
        sys.exit("CodeSpring launch failed: {}".format(exc))
