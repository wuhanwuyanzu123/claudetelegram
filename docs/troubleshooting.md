# Troubleshooting

## Claude Code prompts for login interactively

The interactive `claude` command only uses the adapter when its environment contains both:

```ini
ANTHROPIC_BASE_URL=http://127.0.0.1:8318
ANTHROPIC_API_KEY=<adapter token>
```

If those variables are absent, Claude Code shows its normal official login/API options. Exit with `Ctrl+C`; do not enter an unrelated official key. Use the service-account command in [Multiple workspaces](multi-workspace.md) to load the bot environment safely.

## Bot says Claude Code was not found

Verify the executable location:

```bash
command -v claude
sudo -u claude-bot /usr/bin/claude --version
```

Set the exact result in the bot environment file. For a global npm installation, the verified path is commonly:

```ini
CLAUDE_CLI_PATH=/usr/bin/claude
```

Then restart the bot service.

## Adapter is unavailable

```bash
systemctl status claudetelegram-adapter.service
curl --fail http://127.0.0.1:8318/healthz
journalctl -u claudetelegram-adapter.service -n 100 --no-pager
```

Check that the upstream gateway is local, active, and configured with a usable model. The adapter must be able to read the upstream configuration configured by `CLI_PROXY_CONFIG`.

## Model selection fails

Claude Code may request a Claude model ID that the OpenAI-compatible upstream does not list. Set `ADAPTER_DEFAULT_MODEL` to a valid upstream model ID and maintain aliases in the adapter's `model_alias()` function. The adapter should return the original requested Claude model identity to the client while forwarding the mapped upstream model.

## Requests hang after streaming output

A stream must send a complete Anthropic SSE lifecycle:

```text
message_start
content_block_start
content_block_delta
content_block_stop
message_delta
message_stop
```

Close the HTTP connection after `message_stop`. Leaving it alive can cause the Claude Code process to wait even after the upstream has emitted `[DONE]`.

## Telegram commands do not arrive

Check that the bot process is active and polling, the token is valid, and the sender's numeric Telegram ID is present in `ALLOWED_USERS`. Use service logs, but redact token-like text before sharing them.
