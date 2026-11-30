"""A scripted OpenAI-compatible chat server for the spike rollout.

It replays the steps in stub_script.json, one per assistant turn. It counts the
assistant messages already in the request to pick the step. A tool step names its
tool by suffix, and the server matches that suffix against the request's tools.
The server prints its bound port on the first stdout line.
"""

import argparse
import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DEFAULT_SCRIPT = Path(__file__).resolve().parent / "stub_script.json"
USAGE = {"prompt_tokens": 12, "completion_tokens": 6, "total_tokens": 18}


def pick_step(steps: list[dict], body: dict) -> dict:
    turns = sum(1 for m in body.get("messages", []) if m.get("role") == "assistant")
    return steps[min(turns, len(steps) - 1)]


def tool_name(suffix: str, body: dict) -> str:
    for tool in body.get("tools") or []:
        name = tool.get("function", {}).get("name", "")
        if name.endswith(suffix):
            return name
    return suffix


def reply_message(step: dict, body: dict, turn_id: str) -> tuple[dict, str]:
    if "tool_suffix" in step:
        call = {
            "id": f"call_{turn_id}",
            "type": "function",
            "function": {
                "name": tool_name(step["tool_suffix"], body),
                "arguments": json.dumps(step["arguments"]),
            },
        }
        return {"role": "assistant", "content": None, "tool_calls": [call]}, "tool_calls"
    return {"role": "assistant", "content": step["content"]}, "stop"


def stream_chunks(message: dict, finish: str, base: dict) -> list[dict]:
    first = {"role": "assistant"}
    if message.get("tool_calls"):
        first["tool_calls"] = [{"index": 0, **message["tool_calls"][0]}]
    else:
        first["content"] = message["content"]
    return [
        {**base, "choices": [{"index": 0, "delta": first, "finish_reason": None}]},
        {**base, "choices": [{"index": 0, "delta": {}, "finish_reason": finish}]},
        {**base, "choices": [], "usage": USAGE},
    ]


def make_handler(steps: list[dict]):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            sys.stderr.write("stub: " + format % args + "\n")

        def send_json(self, payload: dict) -> None:
            data = json.dumps(payload).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path.rstrip("/").endswith("/models"):
                self.send_json(
                    {"object": "list", "data": [{"id": "stub/scripted", "object": "model"}]}
                )
                return
            self.send_error(404)

        def do_POST(self):
            if not self.path.rstrip("/").endswith("/chat/completions"):
                self.send_error(404)
                return
            length = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(length) or b"{}")
            turn_id = str(time.time_ns())
            message, finish = reply_message(pick_step(steps, body), body, turn_id)
            base = {
                "id": f"chatcmpl-{turn_id}",
                "created": int(time.time()),
                "model": body.get("model", "stub/scripted"),
            }
            if not body.get("stream"):
                self.send_json(
                    {
                        **base,
                        "object": "chat.completion",
                        "choices": [
                            {"index": 0, "message": message, "finish_reason": finish}
                        ],
                        "usage": USAGE,
                    }
                )
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            chunk_base = {**base, "object": "chat.completion.chunk"}
            for chunk in stream_chunks(message, finish, chunk_base):
                self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
            self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()
            self.close_connection = True

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--script", type=Path, default=DEFAULT_SCRIPT)
    args = parser.parse_args()
    steps = json.loads(args.script.read_text())["steps"]
    server = ThreadingHTTPServer((args.host, args.port), make_handler(steps))
    print(server.server_address[1], flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
