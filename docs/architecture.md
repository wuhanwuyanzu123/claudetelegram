# Architecture

```mermaid
flowchart LR
  T[Telegram] --> B[claude-code-telegram]
  B --> C[Claude Code / Agent SDK]
  C --> A[Messages adapter\n127.0.0.1:8318]
  A --> O[OpenAI-compatible upstream\n127.0.0.1:8317]
  O --> P[Configured provider]
```

`claude-code-telegram` uses the Claude Agent SDK, whose Claude Code runtime speaks the Anthropic Messages API. Many local gateways instead expose OpenAI Chat Completions. The adapter bridges those two protocols on the same host:

1. The Telegram bot receives a permitted user request.
2. The Agent SDK invokes Claude Code with `ANTHROPIC_BASE_URL` set to the adapter.
3. The adapter accepts `POST /v1/messages`, converts content, tool calls, streaming events, and supported generation controls to OpenAI Chat Completions, then forwards them to the loopback upstream.
4. OpenAI responses and SSE chunks are translated back to Anthropic Message responses/events for Claude Code.

## Local endpoints

| Component | Bind address | Purpose |
| --- | --- | --- |
| Adapter | `127.0.0.1:8318` | Anthropic-compatible endpoint for Claude Code |
| Upstream gateway | `127.0.0.1:8317` | OpenAI-compatible Chat Completions endpoint |

The Telegram bot does not need a public HTTP listener when it uses polling. Keep both local endpoints on loopback so only processes on the host can reach them.

## Adapter API surface

The reference adapter exposes:

- `HEAD /` for Claude Code connectivity probing
- `GET /healthz`
- `GET /v1/models`
- `POST /v1/messages`
- `POST /v1/messages/count_tokens`

It is intentionally narrow and should not be treated as a general Anthropic API replacement.
