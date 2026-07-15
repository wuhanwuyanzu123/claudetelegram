# Claude Code Telegram deployment reference

A sanitized, reproducible reference for running [claude-code-telegram](https://github.com/RichardAtCT/claude-code-telegram) with a local OpenAI-compatible upstream—without configuring an official Anthropic API key in the bot.

Verified component versions:

- `claude-code-telegram` 1.6.0
- Claude Code 2.1.210

## Architecture

```text
Telegram
  -> claude-code-telegram (systemd, unprivileged service account)
  -> Claude Code / Agent SDK
  -> Anthropic Messages-to-OpenAI adapter (127.0.0.1:8318)
  -> OpenAI-compatible upstream (127.0.0.1:8317)
```

The adapter is an unofficial compatibility bridge. It translates the Anthropic Messages API expected by Claude Code into OpenAI Chat Completions requests accepted by the local upstream.

## Contents

- [Architecture](docs/architecture.md)
- [Installation](docs/install.md)
- [Configuration](docs/configuration.md)
- [systemd services](docs/systemd.md)
- [Multiple workspaces](docs/multi-workspace.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Security](docs/security.md)
- [Adapter reference](adapter/README.md)

Templates are under [`templates/`](templates/).

## Important

This repository deliberately contains **no tokens, API keys, hostnames, server addresses, user IDs, or production logs**. Create every secret locally, restrict its file permissions, and rotate it if exposed.

The examples use loopback addresses. Do not expose the adapter or OpenAI-compatible upstream to the public internet unless they are protected by a separate, reviewed authentication and network-control layer.
