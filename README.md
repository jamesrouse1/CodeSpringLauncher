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

Double-click the launcher in your **CodeSpringLauncher** folder, or run `bash ~/CodeSpringLauncher/bin/codespring` again.

| Laptop | Double-click |
| --- | --- |
| macOS | Launch CodeSpring.command |
| Windows | Launch CodeSpring.cmd |

To update the laptop launcher, run `git -C ~/CodeSpringLauncher pull --ff-only`.

## What gets installed on the cluster?

The launcher tries `bamdev1` first. In your cluster home directory it uses `~/CodeSpringApp` and `~/CodeSpringLab`, cloning whichever is missing. Your account needs SSH access to a login node and Git read access to both repositories from the cluster. On later launches it attempts a fast-forward update for clean server checkouts on `main` or `master`.

The analysis software and project data stay on the cluster. Only this launcher repository is cloned onto your laptop.
