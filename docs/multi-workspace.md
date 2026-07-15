# Multiple workspaces

Use one directory per project beneath the approved workspace root:

```text
/srv/claude-bot/workspaces/
├── project-a/
├── project-b/
└── project-c/
```

Each project may be a separate Git repository. Keep ownership with the bot service account so Claude Code can read and modify files only inside the approved root.

## Telegram workflow

1. Use `/repo` to select the repository or project for the current conversation.
2. Send `/new` before switching to a different project when you do not want previous context carried over.
3. Use `/status` to inspect the current session state.
4. Send normal messages to work in the selected project.

`/new` resets the conversation session; it does **not** change the active repository. `/repo` chooses the workspace/repository. Treat each Telegram conversation as an independent session, and avoid mixing unrelated repositories in one session.

## SSH workflow

For manual troubleshooting, first load the bot environment as the service account, then change into the project directory before launching Claude Code:

```bash
sudo -u claude-bot -H env HOME=/srv/claude-bot bash -lc '
  set -a
  . /etc/claude-code-telegram.env
  set +a
  cd /srv/claude-bot/workspaces/project-a
  exec /usr/bin/claude
'
```

Do not run Claude Code as root merely to access a project. If another directory is needed, add it intentionally to the approved workspace hierarchy instead of weakening the path boundary.
