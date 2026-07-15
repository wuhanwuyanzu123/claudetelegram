# Security

This deployment handles Telegram credentials, adapter credentials, and an upstream gateway credential. Treat all of them as secrets.

## Network boundaries

- Bind the adapter to `127.0.0.1` only.
- Bind the OpenAI-compatible upstream to loopback or restrict it with a host firewall.
- Do not expose either port publicly merely to make debugging easier.
- The Telegram bot uses outbound polling and needs no inbound public listener.

## Process isolation

- Run the Telegram bot as a dedicated non-root system account.
- Keep its writable paths limited to its application data and approved workspace root.
- Use `NoNewPrivileges=true`, `PrivateTmp=true`, `ProtectHome=true`, and `ProtectSystem=strict` where compatible.
- If the adapter reads an upstream config that is root-owned, do not grant the Telegram bot access to that config or its upstream key.

## Secret handling

- Environment files: adapter `0600 root:root`; bot `0640 root:claude-bot`.
- Never add `.env` files, tokens, webhook secrets, key files, or real logs to Git.
- Do not pass secrets as command-line environment assignments: those can be captured by process monitors or audit logs.
- Use `EnvironmentFile=` in systemd or a root-owned temporary environment file for diagnostic commands.
- Rotate a token immediately after it appears in chat, screenshots, shell history, command arguments, or logs.

## Logging

HTTP client libraries can log full Telegram API URLs, which embed the bot token. Set `httpx` and `httpcore` logging to `WARNING` or higher before starting the bot. Before sending logs to another person, search for token-like values and redact them.

## Workspace policy

Keep `ALLOWED_USERS` restricted to trusted numeric IDs, retain the bot's input and tool validation, and use an approved workspace root. Do not give a Telegram-originated agent unrestricted root filesystem access.
