# Installation

## Prerequisites

- Linux host with systemd
- Python 3.11 or newer
- Node.js/npm for Claude Code
- `uv` for installing the Telegram bot
- A local OpenAI-compatible gateway that supports Chat Completions and streaming
- A Telegram bot token and the numeric Telegram IDs allowed to use it

## Install versions

```bash
npm install -g @anthropic-ai/claude-code@2.1.210
claude --version

sudo -u claude-bot uv tool install claude-code-telegram==1.6.0
sudo -u claude-bot claude-telegram-bot --help
```

Create a dedicated, non-login service account and neutral directories:

```bash
useradd --system --create-home --home-dir /srv/claude-bot --shell /usr/sbin/nologin claude-bot
install -d -o claude-bot -g claude-bot /srv/claude-bot/workspaces
install -d -o claude-bot -g claude-bot /srv/claude-code-telegram
install -d -o root -g root -m 0750 /srv/claude-openai-adapter
```

Install the adapter source from [`adapter/`](../adapter/), create its environment file from the template, and install both service templates from [`templates/systemd/`](../templates/systemd/).

## Startup order

1. Start the OpenAI-compatible gateway.
2. Start `claudetelegram-adapter.service` and check `curl http://127.0.0.1:8318/healthz` locally.
3. Start `claude-code-telegram.service`.
4. Confirm both are enabled and active:

```bash
systemctl enable --now claudetelegram-adapter.service claude-code-telegram.service
systemctl status claudetelegram-adapter.service claude-code-telegram.service
```

## Smoke test

Run Claude Code with the bot environment, from the service account and a workspace. Do not put credentials directly on the shell command line.

```bash
sudo -u claude-bot -H env HOME=/srv/claude-bot bash -lc '
  set -a
  . /etc/claude-code-telegram.env
  set +a
  cd /srv/claude-bot/workspaces
  exec /usr/bin/claude -p "Reply with exactly: adapter-ok" \
    --model claude-sonnet-4-6 --output-format text --max-turns 1
'
```

Then send `/start` and a brief request to the Telegram bot. Check both service logs if either request fails.
