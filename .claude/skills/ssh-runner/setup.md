# ssh-runner setup

One-time steps to authorize this sandbox to SSH into the VPS as root.

## 1. Public key location

The keypair lives outside the repo (not committed):

- Private key: `~/.ssh/vps_204_168_141_228`
- Public key:  `~/.ssh/vps_204_168_141_228.pub`
- SSH config alias: `vps` (in `~/.ssh/config`)

If the private key file is missing (fresh sandbox), regenerate the pair with the same comment so subsequent setups stay consistent:

```bash
ssh-keygen -t ed25519 -N "" -C "claude-sandbox@204.168.141.228" -f ~/.ssh/vps_204_168_141_228
```

## 2. Install the public key on the server

The user needs to run this **once** from any machine that already has access (or via the VPS provider's web console):

```bash
# from a machine that can already SSH into the VPS
ssh root@204.168.141.228 'mkdir -p ~/.ssh && chmod 700 ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys' <<'PUBKEY'
<paste contents of ~/.ssh/vps_204_168_141_228.pub here>
PUBKEY
```

Or, if the sandbox already has `sshpass` and the user supplies the root password once:

```bash
ssh-copy-id -i ~/.ssh/vps_204_168_141_228.pub root@204.168.141.228
```

## 3. Verify

```bash
ssh vps 'echo OK && hostname && id'
```

Expected output ends with `uid=0(root) gid=0(root) groups=0(root)`.

## 4. (Optional) Lock down

After verifying key auth works, consider disabling password auth on the server:

```bash
ssh vps 'sed -i.bak "s/^#\?PasswordAuthentication.*/PasswordAuthentication no/" /etc/ssh/sshd_config && sshd -t && systemctl reload sshd'
```

Do **not** disable password auth until at least one key-based login has been tested successfully — locking out of the only admin path is unrecoverable without console access.

## Environment caveats

This skill performs **raw TCP on port 22**. It works from any environment where outbound SSH is allowed:

- A local laptop / workstation running Claude Code.
- The VPS itself (Claude Code installed there).
- A self-hosted dev box.

It does **not** work from hosted Claude Code sandboxes that proxy egress through HTTP/HTTPS only (Anthropic's hosted/web sandbox blocks port 22 outbound — `ssh vps ...` will time out immediately). If you need remote operations from such an environment, prefer one of:

- Run Claude Code locally and use this skill from there.
- Expose remote operations over HTTPS via an MCP server hosted on the VPS (e.g. a small HTTP wrapper that fronts `bash -c` behind a bearer token, called from Claude via an HTTP MCP client). The skill stays useful as documentation of the underlying intent.
