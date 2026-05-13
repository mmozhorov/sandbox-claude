---
name: ssh-runner
description: Execute commands, transfer files, and manage services on the user's VPS (root@204.168.141.228) over SSH. Use whenever the user asks to do something "on the server", "on VPS", "remote", check service status, deploy, edit remote configs, or run any command at 204.168.141.228. Has full root access via key-based auth.
---

# ssh-runner

Run remote operations on the VPS without asking the user to copy-paste commands. Connection details, host key handling, and a multiplexed control channel are pre-configured in `~/.ssh/config` under the alias `vps`.

## Connection

The host is reachable as:

```
ssh vps          # equivalent to: ssh -i ~/.ssh/vps_204_168_141_228 root@204.168.141.228
```

All SSH/SCP/SFTP calls reuse a single multiplexed connection (ControlMaster), so consecutive commands are fast and do not re-authenticate.

If `ssh vps true` fails with a permission/auth error, the public key has not been installed on the server yet. The setup steps are documented in `setup.md` next to this file — read it and follow the instructions, do not invent your own.

## Running commands

Prefer one-shot non-interactive calls. Examples:

```bash
ssh vps 'uptime && free -h'
ssh vps 'systemctl status nginx --no-pager'
ssh vps 'journalctl -u myservice -n 100 --no-pager'
ssh vps 'docker ps --format "table {{.Names}}\t{{.Status}}"'
```

For multi-line scripts use a heredoc so quoting stays sane:

```bash
ssh vps 'bash -s' <<'REMOTE'
set -euo pipefail
cd /opt/app
git pull
docker compose up -d --build
REMOTE
```

For commands that need a TTY (interactive `top`, `htop`, editors), add `-t`:

```bash
ssh -t vps 'htop'
```

Avoid interactive editors over SSH — edit locally and `scp` the file instead.

## Transferring files

```bash
scp ./local-file vps:/etc/nginx/conf.d/site.conf      # upload
scp vps:/var/log/syslog ./syslog.txt                  # download
scp -r ./dir vps:/opt/dir                             # recursive
rsync -az --delete ./dist/ vps:/var/www/html/         # sync a tree (if rsync installed)
```

## Editing remote files safely

Pattern: pull → edit locally with Read/Edit → push back. Do not stream sed/awk through ssh for non-trivial edits.

```bash
scp vps:/etc/nginx/nginx.conf /tmp/nginx.conf
# (use Edit on /tmp/nginx.conf)
ssh vps 'cp /etc/nginx/nginx.conf /etc/nginx/nginx.conf.bak.$(date +%s)'
scp /tmp/nginx.conf vps:/etc/nginx/nginx.conf
ssh vps 'nginx -t && systemctl reload nginx'
```

Always make a timestamped backup before overwriting anything under `/etc`, and always validate config (`nginx -t`, `sshd -t`, `visudo -c -f ...`) before reloading the service.

## Operational guardrails

This skill has full root. Be deliberate:

- Show the user a one-line summary of what you are about to do before running anything destructive (`rm`, `dd`, `mkfs`, `iptables -F`, `ufw reset`, `userdel`, `apt-get purge`, dropping databases, `chmod -R` on `/`, etc.). Ask before proceeding.
- Never edit `/etc/ssh/sshd_config` and restart `sshd` in the same step — if you lock yourself out you cannot recover. Validate with `sshd -t`, keep a backup, and leave the existing session open.
- Do not change the root password or remove `authorized_keys` entries without explicit instruction.
- When installing packages prefer `apt-get install -y --no-install-recommends`.
- Pipe long output through `| tail -n` or `--no-pager` so logs do not blow up the context window.

## Quick diagnostics one-liner

```bash
ssh vps 'echo "== uname ==" && uname -a && echo "== uptime ==" && uptime && echo "== disk ==" && df -h / && echo "== mem ==" && free -h && echo "== top svc ==" && systemctl list-units --type=service --state=running --no-pager | head -20'
```
