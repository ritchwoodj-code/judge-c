"""A byte-transparent pacing and retry proxy between vf-run and the Gemini OpenAI-compatible endpoint.

vf-run points --client.base-url at this proxy, and the proxy forwards each request to --upstream. It retries a
single request, never a whole rollout, so a long rollout pays no more for a provider fault than a short one:
- a per-minute 429 waits for the RetryInfo retryDelay (60 s when absent), at most 5 retries
- a 503 or 500 backs off 5, 10, 20, 40 and 80 s, then passes the last answer through
- a per-day 429 is never retried: the proxy sets daily_exhausted with reset_at at the next 00:00 in
  America/Los_Angeles, when the Gemini daily quota resets
- every other answer, a 400 included, streams through untouched, and a body that fails midway passes through
  as far as it got
Every upstream try starts at least 60/rpm seconds after the one before. With --tpm, a try also waits while the
last 60 s of answers already used that many tokens.

The proxy forwards request and answer bytes unchanged, and the Authorization header unchanged. It never reads
the key, and it logs no body and no header. It reads only token counts, the served model and the quota fields
from a decoded copy of each answer.

Control endpoints:
  POST /_judge_c/rollout {"label": ..., "log": "/abs/<rollout>/requests.jsonl"} starts a rollout's counters and
       sends one line per client request to that file: label, t_start, t_end, status, upstream_tries, retries_429,
       retries_5xx, wait_ms, pace_ms, token counts, served_model and the quota fields.
  GET  /_judge_c/state returns the rollout's counters, daily_exhausted, reset_at and the run totals.

Usage: python3 -I runners/gemini_proxy.py --upstream URL --rpm N [--tpm N] [--host 127.0.0.1] [--port 0]
The proxy prints its bound port on the first stdout line, like environments/spike/stub_server.py.
Standard library only.
"""

import argparse
import collections
import datetime as dt
import http.client
import json
import re
import sys
import threading
import time
import urllib.parse
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import PurePosixPath
from zoneinfo import ZoneInfo

QUOTA_TZ = ZoneInfo("America/Los_Angeles")
MAX_429_RETRIES = 5
DEFAULT_429_WAIT_S = 60.0
BACKOFF_5XX_S = (5, 10, 20, 40, 80)
RETRY_5XX = (500, 503)
TPM_WINDOW_S = 60.0
CONTROL = "/_judge_c/"
CHUNK = 8192
MEASURE_CAP = 8 << 20
UPSTREAM_TIMEOUT_S = 600
HOP = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailer", "trailers",
       "transfer-encoding", "upgrade", "host"}
LABEL_RX = re.compile(r"^[A-Za-z0-9_.-]{1,160}$")
UNREACHABLE = b'{"error":{"code":502,"message":"judge-c proxy: the upstream was unreachable"}}'


class Clock:
    def now(self) -> float:
        return time.time()

    def sleep(self, seconds: float) -> None:
        if seconds > 0:
            time.sleep(seconds)


def next_quota_reset(now_s: float) -> float:
    """Epoch seconds of the next 00:00 in America/Los_Angeles after now_s, correct across DST changes."""
    local = dt.datetime.fromtimestamp(now_s, QUOTA_TZ)
    day = local.date() + dt.timedelta(days=1)
    return dt.datetime.combine(day, dt.time(0), QUOTA_TZ).timestamp()


def iso(epoch_s: float) -> str:
    return dt.datetime.fromtimestamp(epoch_s, dt.timezone.utc).isoformat().replace("+00:00", "Z")


def _walk(node):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from _walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from _walk(v)


def _delay_s(text) -> float | None:
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)s\s*", str(text))
    return float(m.group(1)) if m else None


def parse_quota(body: bytes) -> dict:
    """The quota id, per-day flag and RetryInfo delay of a 429 body, from JSON or, failing that, its text."""
    text = body.decode("utf-8", "replace")
    ids, delay = [], None
    try:
        for node in _walk(json.loads(text)):
            if isinstance(node.get("quotaId"), str):
                ids.append(node["quotaId"])
            if "retryDelay" in node and delay is None:
                delay = _delay_s(node["retryDelay"])
    except ValueError:
        ids = re.findall(r'"quotaId"\s*:\s*"([^"]+)"', text)
        m = re.search(r'"retryDelay"\s*:\s*"([^"]+)"', text)
        delay = _delay_s(m.group(1)) if m else None
    return {"per_day": any("PerDay" in q for q in ids), "quota_id": ids[0] if ids else None, "retry_delay_s": delay}


def _decoded(body: bytes, encoding: str) -> bytes:
    enc = (encoding or "").lower()
    try:
        if enc == "gzip":
            return zlib.decompress(body, 16 + zlib.MAX_WBITS)
        if enc == "deflate":
            try:
                return zlib.decompress(body)
            except zlib.error:
                return zlib.decompress(body, -zlib.MAX_WBITS)
    except zlib.error:
        return b""
    return body


def measure(body: bytes, content_type: str, encoding: str) -> dict:
    """Token counts and the served model from a JSON or SSE chat answer. Unknown fields stay None."""
    out = {"prompt_tokens": None, "completion_tokens": None, "total_tokens": None, "cached_tokens": None,
           "served_model": None}
    text = _decoded(body, encoding).decode("utf-8", "replace")
    docs = []
    if "text/event-stream" in (content_type or ""):
        for line in text.splitlines():
            if line.startswith("data:") and line[5:].strip() not in ("", "[DONE]"):
                try:
                    docs.append(json.loads(line[5:]))
                except ValueError:
                    continue
    else:
        try:
            docs.append(json.loads(text))
        except ValueError:
            return out
    for doc in docs:
        doc = doc[0] if isinstance(doc, list) and doc else doc
        if not isinstance(doc, dict):
            continue
        if isinstance(doc.get("model"), str):
            out["served_model"] = doc["model"]
        usage = doc.get("usage")
        if isinstance(usage, dict):
            for k in ("prompt_tokens", "completion_tokens", "total_tokens"):
                if isinstance(usage.get(k), int):
                    out[k] = usage[k]
            cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens")
            if isinstance(cached, int):
                out["cached_tokens"] = cached
    return out


def _new_rollout(label: str, log: str | None) -> dict:
    return {"label": label, "log": log, "requests": 0, "upstream_tries": 0, "wait_ms": 0, "pace_ms": 0,
            "retries_429": 0, "retries_5xx": 0, "prompt_tokens": 0, "completion_tokens": 0, "cached_tokens": 0,
            "statuses": {}, "served_models": []}


class Proxy:
    """The upstream exchange and the counters. One exchange runs at a time, so the pacing holds."""

    def __init__(self, upstream: str, rpm: float, tpm: int | None = None, clock=None, log=None):
        u = urllib.parse.urlsplit(upstream)
        if u.scheme not in ("http", "https") or not u.hostname:
            raise ValueError("--upstream must be an http:// or https:// URL")
        if not rpm or rpm <= 0:
            raise ValueError("--rpm must be a positive number")
        self.scheme, self.host, self.port = u.scheme, u.hostname, u.port
        self.host_header = u.netloc.rsplit("@", 1)[-1]
        self.base_path = u.path.rstrip("/")
        self.min_gap_s = 60.0 / rpm
        self.tpm = tpm
        self.clock = clock or Clock()
        self.log = log or (lambda line: sys.stderr.write(line + "\n"))
        self.exchange = threading.Lock()
        self.state_lock = threading.Lock()
        self.last_try = None
        self.window = collections.deque()
        self.daily_exhausted = False
        self.reset_at = None
        self.rollout = _new_rollout("none", None)
        self.totals = {"requests": 0, "upstream_tries": 0, "retries_429": 0, "retries_5xx": 0, "statuses": {}}

    def connect(self):
        cls = http.client.HTTPSConnection if self.scheme == "https" else http.client.HTTPConnection
        return cls(self.host, self.port, timeout=UPSTREAM_TIMEOUT_S)

    # ---------- control ----------

    def start_rollout(self, label: str, log: str) -> None:
        if not isinstance(label, str) or not LABEL_RX.match(label):
            raise ValueError("label must be letters, digits, _, . or -")
        p = PurePosixPath(str(log))
        if not p.is_absolute() or p.name != "requests.jsonl" or ".." in p.parts:
            raise ValueError("log must be an absolute path to a requests.jsonl file")
        with self.state_lock:
            self.rollout = _new_rollout(label, str(p))

    def state(self) -> dict:
        """The counters, read after any running exchange has recorded its request."""
        with self.exchange, self.state_lock:
            r = {k: v for k, v in self.rollout.items() if k != "log"}
            return {"rollout": r, "daily_exhausted": self.daily_exhausted,
                    "reset_at": iso(self.reset_at) if self.reset_at else None,
                    "reset_at_ms": int(self.reset_at * 1000) if self.reset_at else None,
                    "totals": json.loads(json.dumps(self.totals))}

    # ---------- pacing ----------

    def _pace(self) -> float:
        waited = 0.0
        now = self.clock.now()
        if self.last_try is not None and now - self.last_try < self.min_gap_s:
            gap = self.min_gap_s - (now - self.last_try)
            self.clock.sleep(gap)
            waited += gap
        if self.tpm:
            while True:
                now = self.clock.now()
                while self.window and now - self.window[0][0] >= TPM_WINDOW_S:
                    self.window.popleft()
                if not self.window or sum(n for _, n in self.window) < self.tpm:
                    break
                gap = TPM_WINDOW_S - (now - self.window[0][0])
                self.clock.sleep(gap)
                waited += gap
        self.last_try = self.clock.now()
        return waited

    # ---------- forwarding ----------

    def forward(self, handler: BaseHTTPRequestHandler) -> None:
        length = int(handler.headers.get("Content-Length") or 0)
        body = handler.rfile.read(length) if length else None
        headers = {k: v for k, v in handler.headers.items() if k.lower() not in HOP}
        headers["Host"] = self.host_header
        path = self.base_path + handler.path
        # The record belongs to the rollout that was open when the request arrived, even if the next one opens first.
        with self.state_lock:
            rollout = self.rollout
        rec = {"label": rollout["label"], "t_start": iso(self.clock.now()), "status": None, "upstream_tries": 0,
               "wait_ms": 0, "pace_ms": 0}
        quota = {"per_day": False, "quota_id": None, "retry_delay_s": None}
        n429 = n5xx = 0
        with self.exchange:
            while True:
                rec["pace_ms"] += round(self._pace() * 1000)
                rec["upstream_tries"] += 1
                conn = self.connect()
                try:
                    conn.request(handler.command, path, body=body, headers=headers)
                    resp = conn.getresponse()
                except (OSError, http.client.HTTPException):
                    conn.close()
                    if n5xx < len(BACKOFF_5XX_S):
                        rec["wait_ms"] += self._wait(BACKOFF_5XX_S[n5xx])
                        n5xx += 1
                        continue
                    self._send_buffered(handler, 502, "Bad Gateway", [("Content-Type", "application/json")], UNREACHABLE)
                    rec["status"] = 502
                    break
                if resp.status == 429 or resp.status in RETRY_5XX:
                    data = resp.read()
                    conn.close()
                    if resp.status == 429:
                        quota = parse_quota(data)
                        if quota["per_day"]:
                            with self.state_lock:
                                self.daily_exhausted = True
                                self.reset_at = next_quota_reset(self.clock.now())
                        elif n429 < MAX_429_RETRIES:
                            n429 += 1
                            rec["wait_ms"] += self._wait(quota["retry_delay_s"] or DEFAULT_429_WAIT_S)
                            continue
                    elif n5xx < len(BACKOFF_5XX_S):
                        rec["wait_ms"] += self._wait(BACKOFF_5XX_S[n5xx])
                        n5xx += 1
                        continue
                    self._send_buffered(handler, resp.status, resp.reason, resp.getheaders(), data)
                    rec["status"] = resp.status
                    break
                rec["status"], kept = self._stream(handler, resp, conn)
                rec.update(measure(kept, resp.getheader("Content-Type", ""), resp.getheader("Content-Encoding", "")))
                break
            # The record lands before the exchange lock opens, so a state read after an answer always counts it.
            rec.update({"t_end": iso(self.clock.now()), "quota_per_day": quota["per_day"],
                        "quota_id": quota["quota_id"], "retry_delay_s": quota["retry_delay_s"],
                        "retries_429": n429, "retries_5xx": n5xx})
            lines = self._record(rec, n429, n5xx, rollout)
        # Log lines go out after the exchange lock opens, so a slow or full stderr pipe never stalls a request.
        for line in lines:
            self.log(line)

    def _wait(self, seconds: float) -> int:
        self.clock.sleep(seconds)
        return round(seconds * 1000)

    @staticmethod
    def _send_head(handler, status, reason, headers, keep_length: bool) -> None:
        handler.send_response_only(status, reason)
        for k, v in headers:
            low = k.lower()
            if low in HOP or (low == "content-length" and not keep_length):
                continue
            handler.send_header(k, v)
        handler.end_headers()

    def _send_buffered(self, handler, status, reason, headers, data: bytes) -> None:
        headers = [(k, v) for k, v in headers if k.lower() != "content-length"] + [("Content-Length", str(len(data)))]
        self._send_head(handler, status, reason, headers, keep_length=True)
        handler.wfile.write(data)
        handler.wfile.flush()

    def _stream(self, handler, resp, conn) -> tuple:
        """Copy the answer to the client chunk by chunk. A failure midway ends the copy and closes the client."""
        chunked = (resp.getheader("Transfer-Encoding") or "").lower() == "chunked"
        self._send_head(handler, resp.status, resp.reason, resp.getheaders(), keep_length=not chunked)
        kept = bytearray()
        status = resp.status
        try:
            while True:
                chunk = resp.read1(CHUNK)
                if not chunk:
                    break
                handler.wfile.write(chunk)
                handler.wfile.flush()
                if len(kept) < MEASURE_CAP:
                    kept.extend(chunk)
            if resp.length:
                raise http.client.IncompleteRead(b"", resp.length)
        except (OSError, http.client.HTTPException):
            status = f"{resp.status}_midbody_error"
            handler.close_connection = True
        finally:
            conn.close()
        return status, bytes(kept)

    def _record(self, rec: dict, n429: int, n5xx: int, rollout: dict) -> list:
        """Count the request into its rollout and the totals, append its line, and return the log lines to emit."""
        tokens = sum(rec.get(k) or 0 for k in ("prompt_tokens", "completion_tokens"))
        with self.state_lock:
            if tokens:
                self.window.append((self.clock.now(), tokens))
            key = str(rec["status"])
            for bucket in (rollout, self.totals):
                bucket["requests"] += 1
                bucket["upstream_tries"] += rec["upstream_tries"]
                bucket["retries_429"] += n429
                bucket["retries_5xx"] += n5xx
                bucket["statuses"][key] = bucket["statuses"].get(key, 0) + 1
            r = rollout
            r["wait_ms"] += rec["wait_ms"]
            r["pace_ms"] += rec["pace_ms"]
            for k in ("prompt_tokens", "completion_tokens", "cached_tokens"):
                r[k] += rec.get(k) or 0
            model = rec.get("served_model")
            if model and model not in r["served_models"]:
                r["served_models"].append(model)
            log = r["log"]
        lines = []
        if log:
            try:
                with open(log, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(rec, sort_keys=True) + "\n")
            except OSError:
                lines.append("proxy: the requests log write failed")
        lines.append(f"proxy: {rec['status']} tries={rec['upstream_tries']} wait_ms={rec['wait_ms']} pace_ms={rec['pace_ms']}")
        return lines


def make_handler(proxy: Proxy):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def _json(self, status: int, payload: dict) -> None:
            data = json.dumps(payload).encode()
            self.send_response_only(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _control(self) -> None:
            if self.command == "GET" and self.path == CONTROL + "state":
                self._json(200, proxy.state())
                return
            if self.command == "POST" and self.path == CONTROL + "rollout":
                length = int(self.headers.get("Content-Length") or 0)
                try:
                    doc = json.loads(self.rfile.read(length) or b"{}")
                    proxy.start_rollout(doc.get("label"), doc.get("log"))
                except (ValueError, AttributeError) as err:
                    self._json(400, {"ok": False, "error": str(err)})
                    return
                self._json(200, {"ok": True})
                return
            self._json(404, {"ok": False, "error": "unknown control path"})

        def _dispatch(self) -> None:
            if self.path.startswith(CONTROL):
                self._control()
            else:
                proxy.forward(self)

        do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = _dispatch

    return Handler


def serve(proxy: Proxy, host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), make_handler(proxy))
    server.daemon_threads = True
    return server


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Judge-C pacing and retry proxy for the Gemini endpoint.")
    ap.add_argument("--upstream", required=True)
    ap.add_argument("--rpm", type=float, required=True)
    ap.add_argument("--tpm", type=int, default=None)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=0)
    args = ap.parse_args(argv)
    try:
        proxy = Proxy(args.upstream, args.rpm, args.tpm)
    except ValueError as err:
        print(f"gemini_proxy: {err}", file=sys.stderr)
        return 2
    server = serve(proxy, args.host, args.port)
    print(server.server_address[1], flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
