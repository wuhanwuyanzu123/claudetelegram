# Anthropic Messages-to-OpenAI adapter

This is an **unofficial, local-only compatibility bridge** for Claude Code environments that need to call an OpenAI-compatible Chat Completions gateway.

It does not authenticate with Anthropic. Instead, Claude Code sends Anthropic Messages API requests to this process, which validates a private local token and calls a configured OpenAI-compatible upstream.

## Supported surface

- `HEAD /`
- `GET /healthz`
- `GET /v1/models`
- `POST /v1/messages`
- `POST /v1/messages/count_tokens`

The adapter translates system prompts, text/images, function tools, tool calls/results, supported stop and sampling parameters, normal responses, and streaming SSE events. It maps Claude-facing model names to an available upstream model.

## Install

```bash
install -d -m 0750 /srv/claude-openai-adapter
install -m 0750 anthropic_messages_adapter.py \
  /srv/claude-openai-adapter/anthropic_messages_adapter.py
python3 -m py_compile /srv/claude-openai-adapter/anthropic_messages_adapter.py
```

Create `/etc/claudetelegram-adapter.env` from [`../templates/env/adapter.env.example`](../templates/env/adapter.env.example), set a random `ADAPTER_INBOUND_TOKEN`, and install the systemd unit template.

## Authentication model

`ADAPTER_INBOUND_TOKEN` is the local credential accepted from Claude Code. The adapter reads the upstream gateway credential from the path configured as `CLI_PROXY_CONFIG`; it does not log or copy that value into its own environment file.

This reference expects a YAML-style `api-keys` list in that upstream configuration. Adapt `upstream_token()` if the local gateway uses another config format.

## Limits

This is intentionally a narrow bridge, not a complete Anthropic API implementation. Test it against the specific Claude Code and OpenAI-compatible gateway versions that you deploy. Keep it on loopback, and never route arbitrary public traffic to it.
