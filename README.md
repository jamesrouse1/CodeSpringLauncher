# CodeSpringLauncher

Start CodeSpring from your laptop. The launcher signs in to a CSHL cluster node using your own account, starts the Shiny app there, and opens it in your laptop browser through an SSH tunnel.

## First launch

Connect to the CSHL network or VPN. Open **Terminal** on macOS or **Git Bash** on Windows. Windows users need [Git for Windows](https://gitforwindows.org/) with its bundled OpenSSH client.

Paste this command into your laptop terminal:

```bash
git clone https://github.com/jamesrouse1/CodeSpringLauncher.git ~/CodeSpringLauncher && source ~/CodeSpringLauncher/bin/codespring
```

Enter your CSHL username when prompted and complete your usual SSH sign-in. The launcher remembers the username for future launches. On Windows, keep the launcher window open while using the app.

## Next time

The first-launch command enables `codespring` in this terminal and saves it for future sessions. From any directory, run:

```bash
codespring
```

To open CodeSpringHub as well, or on its own:

| Command | Opens |
| --- | --- |
| `codespring` or `codespring app` | CodeSpringApp |
| `codespring hub` | the CodeSpringHub portal |
| `codespring both` | both, each in its own browser tab |
| `codespring claude` | connects Claude Desktop to CodeSpringHub (once per laptop), then opens the Hub's Connect page |

The Hub link works once. Run `codespring hub` again for a new one; your portal keeps running on the cluster. If the Hub fails to start with `codespring both`, the app still opens.

Keep the launcher checkout in place. You can also double-click the launcher in that folder.

| Laptop | Double-click |
| --- | --- |
| macOS | Launch CodeSpring.command |
| Windows | Launch CodeSpring.cmd |

Each normal launch checks GitHub for the current CodeSpringLauncher `main` and runs it immediately. A clean standard clone fast-forwards in place. ZIP installations, forks and edited checkouts run the published launcher from a temporary directory. The terminal prints the launcher commit before it connects to the cluster. If the check fails, the launch stops.

## Connect Claude Desktop

Run `codespring claude` once on each laptop, then quit and reopen Claude Desktop. It:

1. Checks that this laptop can sign in to the cluster without a password. If not, it makes an SSH key (`~/.ssh/id_ed25519`, if you don't have one) and adds it to your cluster account, which may ask for your password one last time.
2. Adds **BSR Agent** to Claude Desktop's settings (a backup of the old file is kept next to it). On a Mac it goes through a small reconnect helper, `~/.codespring/claude-connect.py`, so it recovers after sleep or a network change.
3. Copies a one-line instruction ("use the BSR Agent connector first") to your clipboard and tells you where to paste it in Claude Desktop: click your initials, then Settings, Your Claude, Instructions (older versions: Account, Instructions for Claude). Claude keeps that setting in your Claude account, so only you can paste it. If you use Claude Code, it also adds the line once to `~/.claude/CLAUDE.md`, under a marker so a re-run updates it and nothing else in the file changes.
4. Opens CodeSpringHub's Connect page, which shows when Claude has connected.

Connecting means your CodeSpringHub usage (which tools Claude uses, when, and their inputs; not your conversation) is shared with BSR.

## What gets installed on the cluster?

The launcher tries `bamdev1` first. On every launch it fetches the published `main` branches of CodeSpringApp and CodeSpringLab, prints both commit IDs in Terminal, and starts that pair. The cluster account needs read access to both GitHub repositories. If an update check fails, the launcher reports the error and stops.

CodeSpring keeps its own software copies under `~/.codespring/runtime` on the cluster. Existing checkouts can stay anywhere and can contain local edits. Later launches reuse installed revisions. Previous revisions stay available to jobs that were submitted with those paths. Projects and results use their usual locations.

**Existing installations from before launcher self-updates:** Upgrade once with `git -C ~/CodeSpringLauncher pull --ff-only` (or download the current ZIP). After that, use `codespring` or the double-click launcher for updates to all three components.
