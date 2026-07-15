# systemd services

Install the service templates from `templates/systemd/` after adjusting only the neutral paths for your host. Store the referenced environment files under `/etc` with restrictive permissions.

```bash
install -m 0644 templates/systemd/claudetelegram-adapter.service /etc/systemd/system/
install -m 0644 templates/systemd/claude-code-telegram.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now claudetelegram-adapter.service claude-code-telegram.service
```

## Operational commands

```bash
systemctl status claudetelegram-adapter.service
systemctl status claude-code-telegram.service
journalctl -u claudetelegram-adapter.service -f
journalctl -u claude-code-telegram.service -f
systemctl restart claudetelegram-adapter.service
systemctl restart claude-code-telegram.service
```

The bot must depend on the adapter being started first. The adapter can run as root only when it must read a root-owned upstream gateway configuration. The Telegram bot should remain an unprivileged account, with write access limited to its own installation, home, and approved workspace root.

Avoid enabling verbose HTTP client request logs: URLs can contain Telegram bot tokens. Keep normal logs structured and redact secrets before sharing them.
