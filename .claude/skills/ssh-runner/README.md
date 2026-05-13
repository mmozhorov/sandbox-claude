# ssh-runner

Claude Code skill that gives the assistant first-class SSH access to a specific VPS so it can run commands, transfer files, edit configs, and manage services there without per-call confirmations.

## What it does

- Resolves the host through a fixed alias `vps` configured in `~/.ssh/config`.
- Uses key-based auth (`~/.ssh/vps_204_168_141_228`) — no password prompts.
- Multiplexes connections via `ControlMaster` so consecutive calls are fast.
- Has full root on the target host. Guardrails for destructive operations are described in `SKILL.md`.

## Layout

- `SKILL.md` — what the agent reads to know when/how to act.
- `setup.md` — one-time installation steps (key generation, authorizing the key on the server, optional hardening, environment caveats).

## Settings

`.claude/settings.json` in the repo root auto-approves Bash calls to `ssh vps`, `scp ... vps:...`, etc., so no per-command confirmation is needed.

## First-time setup

See `setup.md`.
