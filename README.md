# CodeSpringLauncher

Start CodeSpring from your laptop. The launcher signs in to a CSHL cluster node using your own account, starts the Shiny app there, and opens it in your laptop browser through an SSH tunnel.

## First launch

Connect to the CSHL network or VPN. Open **Terminal** on macOS or **Git Bash** on Windows. Windows users need [Git for Windows](https://gitforwindows.org/) with its bundled OpenSSH client.

Paste this command into your laptop terminal:

```bash
git clone https://github.com/jamesrouse1/CodeSpringLauncher.git ~/CodeSpringLauncher && bash ~/CodeSpringLauncher/bin/codespring
```

Enter your CSHL username when prompted and complete your usual SSH sign-in. The launcher remembers the username for future launches. On Windows, keep the launcher window open while using the app.

## Next time

The first launch adds the checkout’s `bin` directory to your shell PATH. Open a new **Terminal** on macOS (zsh or Bash) or **Git Bash** on Windows and run:

```bash
codespring
```

Keep the launcher checkout in place. You can also double-click the launcher in that folder.

| Laptop | Double-click |
| --- | --- |
| macOS | Launch CodeSpring.command |
| Windows | Launch CodeSpring.cmd |

Each normal launch checks GitHub for the current CodeSpringLauncher `main` and runs it immediately. A clean standard clone fast-forwards in place. ZIP installations, forks and edited checkouts run the published launcher from a temporary directory. The terminal prints the launcher commit before it connects to the cluster. If the check fails, the launch stops.

## What gets installed on the cluster?

The launcher tries `bamdev1` first. On every launch it fetches the published `main` branches of CodeSpringApp and CodeSpringLab, prints both commit IDs in Terminal, and starts that pair. The cluster account needs read access to both GitHub repositories. If an update check fails, the launcher reports the error and stops.

CodeSpring keeps its own software copies under `~/.codespring/runtime` on the cluster. Existing checkouts can stay anywhere and can contain local edits. Later launches reuse installed revisions. Previous revisions stay available to jobs that were submitted with those paths. Projects and results use their usual locations.

**Existing installations from before launcher self-updates:** Upgrade once with `git -C ~/CodeSpringLauncher pull --ff-only` (or download the current ZIP). After that, use `codespring` or the double-click launcher for updates to all three components.
