import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from urllib.parse import urlparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = os.environ.get("ADAPTER_LISTEN_HOST", "127.0.0.1")
PORT = int(os.environ.get("ADAPTER_LISTEN_PORT", "8318"))
UPSTREAM_URL = os.environ.get("ADAPTER_UPSTREAM_URL", "http://127.0.0.1:8317/v1/chat/completions")
UPSTREAM_MODELS_URL = os.environ.get("ADAPTER_UPSTREAM_MODELS_URL", "http://127.0.0.1:8317/v1/models")
INBOUND_TOKEN = os.environ["ADAPTER_INBOUND_TOKEN"]
DEFAULT_MODEL = os.environ.get("ADAPTER_DEFAULT_MODEL", "claude-sonnet-4-6")
CONFIG_PATH = os.environ.get("CLI_PROXY_CONFIG", "/etc/local-openai-gateway/config.yaml")


def upstream_token():
    in_keys = False
    with open(CONFIG_PATH, encoding="utf-8") as config:
        for line in config:
            if line.startswith("api-keys:"):
                in_keys = True
                continue
            if in_keys and line and not line[0].isspace() and not line.startswith("-"):
                break
            if in_keys:
                match = re.match(r"\s*-\s*(.+?)\s*$", line)
                if match:
                    return match.group(1).strip("'\"")
    raise RuntimeError("CLIProxyAPI api key is not configured")


UPSTREAM_TOKEN = upstream_token()


def strip_billing_header(text):
    return re.sub(r"^x-anthropic-billing-header:.*?(?:\r?\n){1,2}", "", text, count=1)


def clean_schema(schema, root=True):
    if not isinstance(schema, dict):
        return schema
    schema = dict(schema)
    if root and "type" not in schema:
        schema["type"] = "object"
        schema.setdefault("properties", {})
    if schema.get("format") == "uri":
        schema.pop("format")
    if isinstance(schema.get("properties"), dict):
        schema["properties"] = {key: clean_schema(value, False) for key, value in schema["properties"].items()}
    if "items" in schema:
        schema["items"] = clean_schema(schema["items"], False)
    return schema


def model_alias(model):
    aliases = {
        "claude-opus-4-8": DEFAULT_MODEL,
        "claude-opus-4-7": DEFAULT_MODEL,
        "claude-opus-4-6": DEFAULT_MODEL,
        "claude-sonnet-5": DEFAULT_MODEL,
        "claude-haiku-4-5": DEFAULT_MODEL,
        "claude-3-5-sonnet-20241022": DEFAULT_MODEL,
        "claude-3-7-sonnet-latest": DEFAULT_MODEL,
    }
    return aliases.get(model, model if model == DEFAULT_MODEL else DEFAULT_MODEL)


def openai_messages(role, content):
    if isinstance(content, str) or content is None:
        return [{"role": role, "content": content}]
    if not isinstance(content, list):
        return [{"role": role, "content": content}]
    parts, calls, results = [], [], []
    for block in content:
        if not isinstance(block, dict):
            continue
        kind = block.get("type")
        if kind == "text" and block.get("text"):
            parts.append({"type": "text", "text": block["text"]})
        elif kind == "image":
            source = block.get("source", {})
            if source.get("type") == "base64" and source.get("data"):
                media = source.get("media_type", "image/png")
                parts.append({"type": "image_url", "image_url": {"url": f"data:{media};base64,{source['data']}"}})
            elif source.get("type") == "url" and source.get("url"):
                parts.append({"type": "image_url", "image_url": {"url": source["url"]}})
        elif kind == "tool_use":
            calls.append({"id": block.get("id", ""), "type": "function", "function": {"name": block.get("name", ""), "arguments": json.dumps(block.get("input", {}), separators=(",", ":"))}})
        elif kind == "tool_result":
            value = block.get("content", "")
            if isinstance(value, list):
                value = "\n".join(item.get("text", json.dumps(item, separators=(",", ":"))) if isinstance(item, dict) else str(item) for item in value)
            elif not isinstance(value, str):
                value = json.dumps(value, separators=(",", ":"))
            results.append({"role": "tool", "tool_call_id": block.get("tool_use_id", ""), "content": value})
    output = []
    if parts or calls:
        content_value = None if not parts else (parts[0]["text"] if len(parts) == 1 and parts[0].get("type") == "text" else parts)
        message = {"role": role, "content": content_value}
        if calls:
            message["tool_calls"] = calls
        output.append(message)
    return output + results


def to_openai(body):
    messages = []
    system = body.get("system")
    if isinstance(system, str):
        system = strip_billing_header(system)
        if system:
            messages.append({"role": "system", "content": system})
    elif isinstance(system, list):
        text = "\n".join(strip_billing_header(item.get("text", "")) for item in system if isinstance(item, dict) and item.get("type") == "text")
        if text:
            messages.append({"role": "system", "content": text})
    for message in body.get("messages", []):
        messages.extend(openai_messages(message.get("role", "user"), message.get("content")))
    output = {"model": model_alias(body.get("model", DEFAULT_MODEL)), "messages": messages, "stream": bool(body.get("stream"))}
    for key in ("max_tokens", "temperature", "top_p"):
        if key in body:
            output[key] = body[key]
    if body.get("stop_sequences"):
        output["stop"] = body["stop_sequences"]
    tools = []
    for tool in body.get("tools", []):
        if isinstance(tool, dict) and tool.get("type") != "BatchTool":
            tools.append({"type": "function", "function": {"name": tool.get("name", ""), "description": tool.get("description", ""), "parameters": clean_schema(tool.get("input_schema", {}))}})
    if tools:
        output["tools"] = tools
    choice = body.get("tool_choice")
    if choice == "any":
        output["tool_choice"] = "required"
    elif choice == "none" or choice == "auto":
        output["tool_choice"] = choice
    elif isinstance(choice, dict) and choice.get("type") == "tool":
        output["tool_choice"] = {"type": "function", "function": {"name": choice.get("name", "")}}
    if output["stream"]:
        output["stream_options"] = {"include_usage": True}
    return output


def stop_reason(reason, tools=False):
    return {"stop": "end_turn", "length": "max_tokens", "tool_calls": "tool_use", "function_call": "tool_use"}.get(reason, "tool_use" if tools else "end_turn")


def usage(value):
    raw = value.get("usage") or {}
    return {"input_tokens": int(raw.get("prompt_tokens", 0) or 0), "output_tokens": int(raw.get("completion_tokens", 0) or 0)}


def to_anthropic(value, requested_model):
    choices = value.get("choices") or []
    if not choices:
        raise ValueError("upstream response did not contain choices")
    choice = choices[0]
    message = choice.get("message") or {}
    content = []
    if message.get("reasoning_content"):
        content.append({"type": "thinking", "thinking": message["reasoning_content"]})
    if isinstance(message.get("content"), str) and message["content"]:
        content.append({"type": "text", "text": message["content"]})
    for call in message.get("tool_calls") or []:
        function = call.get("function") or {}
        try:
            arguments = json.loads(function.get("arguments") or "{}")
        except json.JSONDecodeError:
            arguments = {}
        content.append({"type": "tool_use", "id": call.get("id", ""), "name": function.get("name", ""), "input": arguments})
    return {"id": value.get("id", "msg_local"), "type": "message", "role": "assistant", "model": requested_model, "content": content, "stop_reason": stop_reason(choice.get("finish_reason"), bool(message.get("tool_calls"))), "stop_sequence": None, "usage": usage(value)}


def sse(name, value):
    return f"event: {name}\ndata: {json.dumps(value, separators=(',', ':'))}\n\n".encode()


def upstream_failure(error):
    try:
        payload = json.loads(error.read().decode())
        detail = payload.get("error", {})
        message = detail.get("message") if isinstance(detail, dict) else detail
        return error.code, str(message or "upstream request failed")
    except Exception:
        return getattr(error, "code", 502), "upstream request failed"


class Handler(BaseHTTPRequestHandler):
    server_version = "ClaudeOpenAIAdapter/1.0"

    def log_message(self, fmt, *args):
        sys.stderr.write(f"{self.command} {self.path}\n")

    def authorized(self):
        return self.headers.get("x-api-key") == INBOUND_TOKEN or self.headers.get("authorization") == f"Bearer {INBOUND_TOKEN}"

    def send_json(self, status, value):
        data = json.dumps(value, separators=(",", ":")).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def failure(self, status, error_type, message):
        self.send_json(status, {"type": "error", "error": {"type": error_type, "message": message}})

    def body(self):
        return json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))))

    def do_HEAD(self):
        self.send_response(200 if urlparse(self.path).path == "/" else 404)
        self.end_headers()

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/healthz":
            self.send_json(200, {"status": "ok"})
            return
        if path != "/v1/models" or not self.authorized():
            self.failure(401 if path == "/v1/models" else 404, "authentication_error" if path == "/v1/models" else "not_found_error", "invalid adapter token" if path == "/v1/models" else "not found")
            return
        request = urllib.request.Request(UPSTREAM_MODELS_URL, headers={"Authorization": f"Bearer {UPSTREAM_TOKEN}"})
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                self.send_json(200, json.loads(response.read()))
        except urllib.error.HTTPError as error:
            status, message = upstream_failure(error)
            self.failure(status, "api_error", message)

    def do_POST(self):
        path = urlparse(self.path).path
        if not self.authorized():
            self.failure(401, "authentication_error", "invalid adapter token")
            return
        if path == "/v1/messages/count_tokens":
            try:
                self.send_json(200, {"input_tokens": max(1, len(json.dumps(self.body(), ensure_ascii=False)) // 4)})
            except Exception:
                self.failure(400, "invalid_request_error", "invalid JSON body")
            return
        if path != "/v1/messages":
            self.failure(404, "not_found_error", "not found")
            return
        try:
            original = self.body()
            payload = to_openai(original)
        except Exception as error:
            self.failure(400, "invalid_request_error", str(error))
            return
        request = urllib.request.Request(UPSTREAM_URL, data=json.dumps(payload, separators=(",", ":")).encode(), method="POST", headers={"Authorization": f"Bearer {UPSTREAM_TOKEN}", "Content-Type": "application/json"})
        try:
            response = urllib.request.urlopen(request, timeout=600)
        except urllib.error.HTTPError as error:
            status, message = upstream_failure(error)
            self.failure(status, "api_error", message)
            return
        except Exception:
            self.failure(502, "api_error", "upstream connection failed")
            return
        if not original.get("stream"):
            try:
                with response:
                    self.send_json(response.status, to_anthropic(json.loads(response.read()), original.get("model", DEFAULT_MODEL)))
            except Exception:
                self.failure(502, "api_error", "invalid upstream response")
            return
        self.stream(response, original.get("model", DEFAULT_MODEL))

    def stream(self, response, model):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()
        message_id = f"msg_local_{int(time.time() * 1000)}"
        started = text_started = False
        tool_states = {}
        finish = None
        final_usage = {"input_tokens": 0, "output_tokens": 0}
        try:
            for raw in response:
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    chunk = json.loads(data)
                except json.JSONDecodeError:
                    continue
                if chunk.get("usage"):
                    final_usage = usage(chunk)
                choices = chunk.get("choices") or []
                if not choices:
                    continue
                choice = choices[0]
                delta = choice.get("delta") or {}
                if not started:
                    self.wfile.write(sse("message_start", {"type": "message_start", "message": {"id": chunk.get("id", message_id), "type": "message", "role": "assistant", "model": chunk.get("model", model), "usage": {"input_tokens": final_usage["input_tokens"], "output_tokens": 0}}}))
                    started = True
                if delta.get("content"):
                    if not text_started:
                        self.wfile.write(sse("content_block_start", {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}}))
                        text_started = True
                    self.wfile.write(sse("content_block_delta", {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": delta["content"]}}))
                for call in delta.get("tool_calls") or []:
                    index = int(call.get("index", 0)) + (1 if text_started else 0)
                    state = tool_states.setdefault(index, {"id": "", "name": "", "started": False})
                    if call.get("id"):
                        state["id"] = call["id"]
                    function = call.get("function") or {}
                    if function.get("name"):
                        state["name"] = function["name"]
                    if not state["started"] and state["id"] and state["name"]:
                        self.wfile.write(sse("content_block_start", {"type": "content_block_start", "index": index, "content_block": {"type": "tool_use", "id": state["id"], "name": state["name"], "input": {}}}))
                        state["started"] = True
                    if state["started"] and function.get("arguments"):
                        self.wfile.write(sse("content_block_delta", {"type": "content_block_delta", "index": index, "delta": {"type": "input_json_delta", "partial_json": function["arguments"]}}))
                if choice.get("finish_reason"):
                    finish = choice["finish_reason"]
            if not started:
                self.wfile.write(sse("message_start", {"type": "message_start", "message": {"id": message_id, "type": "message", "role": "assistant", "model": model, "usage": {"input_tokens": 0, "output_tokens": 0}}}))
            if text_started:
                self.wfile.write(sse("content_block_stop", {"type": "content_block_stop", "index": 0}))
            for index, state in tool_states.items():
                if state["started"]:
                    self.wfile.write(sse("content_block_stop", {"type": "content_block_stop", "index": index}))
            self.wfile.write(sse("message_delta", {"type": "message_delta", "delta": {"stop_reason": stop_reason(finish, bool(tool_states)), "stop_sequence": None}, "usage": final_usage}))
            self.wfile.write(sse("message_stop", {"type": "message_stop"}))
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            response.close()


if __name__ == "__main__":
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
