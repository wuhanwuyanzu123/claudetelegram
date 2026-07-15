# Configuration

Copy the example files; do not edit the tracked templates.

```bash
install -m 0640 -o root -g claude-bot \
  templates/env/claude-code-telegram.env.example /etc/claude-code-telegram.env
install -m 0600 -o root -g root \
  templates/env/adapter.env.example /etc/claudetelegram-adapter.env
```

## Telegram bot environment

Required values in `claude-code-telegram.env`:

| Variable | Meaning |
| --- | --- |
| `TELEGRAM_BOT_TOKEN` | Token obtained from BotFather |
| `TELEGRAM_BOT_USERNAME` | Public bot username without `@` |
| `ALLOWED_USERS` | Comma-separated numeric Telegram IDs allowed to control the bot |
| `APPROVED_DIRECTORY` | Parent directory containing allowed workspaces |
| `ANTHROPIC_BASE_URL` | Adapter URL, normally `http://127.0.0.1:8318` |
| `ANTHROPIC_API_KEY` | Private adapter token, not an Anthropic API key |
| `CLAUDE_CLI_PATH` | Verified global CLI path, normally `/usr/bin/claude` |

Set production-safe values:

```ini
USE_SDK=true
AGENTIC_MODE=true
ENVIRONMENT=production
DEVELOPMENT_MODE=false
DISABLE_SECURITY_PATTERNS=false
DISABLE_TOOL_VALIDATION=false
```

## Adapter environment

The adapter reads:

| Variable | Meaning |
| --- | --- |
| `ADAPTER_LISTEN_HOST` | Keep as `127.0.0.1` |
| `ADAPTER_LISTEN_PORT` | Local adapter port |
| `ADAPTER_UPSTREAM_URL` | Local upstream Chat Completions URL |
| `ADAPTER_UPSTREAM_MODELS_URL` | Local upstream Models URL |
| `ADAPTER_INBOUND_TOKEN` | Random secret accepted from Claude Code |
| `ADAPTER_DEFAULT_MODEL` | Upstream model ID used for Claude model aliases |
| `CLI_PROXY_CONFIG` | Root-readable upstream gateway config containing its client key |

Generate the adapter token locally and store it only in the adapter and bot environment files:

```bash
python3 -c 'import secrets; print(secrets.token_urlsafe(48))'
```

Use the same value for `ADAPTER_INBOUND_TOKEN` and `ANTHROPIC_API_KEY`. Never put the token in shell history, process arguments, Git, screenshots, or logs.
