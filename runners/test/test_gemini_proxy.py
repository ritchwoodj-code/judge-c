"""Tests for runners/gemini_proxy.py with a fake upstream server and an injected clock.

The fake upstream is a real local HTTP server that plays a script of answers, so the proxy's sockets, headers
and chunked streaming all run for real. The clock moves only when the proxy sleeps, so retry waits and pacing
take no wall time. Run: python3 -I -m unittest discover -s runners/test -p "test_gemini_proxy.py"
"""

import datetime as dt
import http.client
import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gemini_proxy as gp  # noqa: E402

SENT_KEY = "Bearer SENTINEL-KEY-4c1f"
SENT_BODY = "SENTINEL-BODY-9a7e"
SENT_REPLY = "SENTINEL-REPLY-3b2d"
OK_BODY = json.dumps({"id": "c1", "model": "gemini-3.8-flash", "choices": [{"message": {"content": SENT_REPLY}}],
                      "usage": {"prompt_tokens": 120, "completion_tokens": 30, "total_tokens": 150,
                                "prompt_tokens_details": {"cached_tokens": 20}}}).encode()


def quota_429(quota_id, delay=None):
    details = [{"@type": "type.googleapis.com/google.rpc.QuotaFailure",
                "violations": [{"quotaMetric": "generativelanguage.googleapis.com/generate_content_free_tier_requests",
                                "quotaId": quota_id}]}]
    if delay:
        details.append({"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": delay})
    return json.dumps([{"error": {"code": 429, "message": f"quota {SENT_REPLY}", "status": "RESOURCE_EXHAUSTED",
                                  "details": details}}]).encode()


PER_MIN = "GenerateRequestsPerMinutePerProjectPerModel-FreeTier"
PER_DAY = "GenerateRequestsPerDayPerProjectPerModel-FreeTier"


class FakeClock:
    def __init__(self, t=1_800_000_000.0):
        self.t = t
        self.sleeps = []

    def now(self):
        return self.t

    def sleep(self, s):
        self.sleeps.append(round(s, 6))
        self.t += s


class Upstream:
    """Plays one scripted answer per request: (status, headers, body) or (status, headers, chunks, mode)."""

    def __init__(self, script):
        self.script = list(script)
        self.seen = []
        self.gate = threading.Event()
        self.reached = threading.Event()
        up = self

        class H(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *a):
                return

            def do_POST(self):
                n = int(self.headers.get("Content-Length") or 0)
                up.seen.append({"path": self.path, "headers": dict(self.headers.items()), "body": self.rfile.read(n)})
                step = up.script.pop(0)
                status, headers, payload = step[0], step[1], step[2]
                mode = step[3] if len(step) > 3 else "whole"
                if mode == "gated":
                    up.reached.set()
                    up.gate.wait(10)
                self.send_response(status)
                for k, v in headers:
                    self.send_header(k, v)
                if mode == "chunked":
                    self.send_header("Transfer-Encoding", "chunked")
                    self.end_headers()
                    for c in payload:
                        self.wfile.write(f"{len(c):x}\r\n".encode() + c + b"\r\n")
                        self.wfile.flush()
                    self.wfile.write(b"0\r\n\r\n")
                elif mode == "truncated":
                    self.send_header("Content-Length", str(len(payload) + 100))
                    self.end_headers()
                    self.wfile.write(payload)
                    self.wfile.flush()
                    self.close_connection = True
                else:
                    self.send_header("Content-Length", str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
                self.close_connection = True

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}/v1beta/openai/"

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class ProxyCase(unittest.TestCase):
    def start(self, script, rpm=600, tpm=None, clock=None, log=None):
        self.up = Upstream(script)
        self.clock = clock or FakeClock()
        self.logs = []
        self.proxy = gp.Proxy(self.up.url, rpm, tpm, clock=self.clock, log=log or self.logs.append)
        self.server = gp.serve(self.proxy)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.port = self.server.server_address[1]
        self.tmp = Path(tempfile.mkdtemp(prefix="judge-c-proxy-"))
        self.addCleanup(self.stop)

    def stop(self):
        self.server.shutdown()
        self.server.server_close()
        self.up.close()

    def call(self, method="POST", path="/chat/completions", body=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        body = body if body is not None else json.dumps({"model": "gemini-3.8-flash", "messages": [{"role": "user", "content": SENT_BODY}]}).encode()
        conn.request(method, path, body=body, headers={"Authorization": SENT_KEY, "Content-Type": "application/json", **(headers or {})})
        resp = conn.getresponse()
        try:
            data = resp.read()
        except http.client.IncompleteRead as err:
            data = err.partial
        conn.close()
        return resp.status, data

    def rollout(self, label="gemini-3.8-flash.T02-2.1", folder="r1"):
        log = self.tmp / folder / "requests.jsonl"
        log.parent.mkdir(parents=True)
        status, data = self.call(path="/_judge_c/rollout", body=json.dumps({"label": label, "log": log.as_posix()}).encode())
        self.assertEqual((status, json.loads(data)), (200, {"ok": True}))
        return log

    def state(self):
        status, data = self.call("GET", "/_judge_c/state", body=b"")
        self.assertEqual(status, 200)
        return json.loads(data)

    def lines(self, log):
        # A state read waits for the running exchange to record, as the driver's read after vf-run does.
        self.state()
        return [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines()]


class Passthrough(ProxyCase):
    def test_a_json_answer_and_the_request_pass_through_byte_for_byte(self):
        self.start([(200, [("Content-Type", "application/json")], OK_BODY)])
        log = self.rollout()
        body = b'{"model":"gemini-3.8-flash","messages":[{"role":"user","content":"' + SENT_BODY.encode() + b'"}]}'
        status, data = self.call(body=body)
        self.assertEqual((status, data), (200, OK_BODY))
        seen = self.up.seen[0]
        self.assertEqual(seen["path"], "/v1beta/openai/chat/completions")
        self.assertEqual(seen["body"], body)
        self.assertEqual(seen["headers"]["Authorization"], SENT_KEY)
        [line] = self.lines(log)
        self.assertEqual((line["status"], line["upstream_tries"], line["wait_ms"]), (200, 1, 0))
        self.assertEqual((line["prompt_tokens"], line["completion_tokens"], line["cached_tokens"]), (120, 30, 20))
        self.assertEqual(line["served_model"], "gemini-3.8-flash")

    def test_an_sse_stream_passes_through_byte_for_byte_and_records_usage(self):
        chunks = [b'data: {"model":"gemini-3.8-flash","choices":[{"delta":{"content":"' + SENT_REPLY.encode() + b'"}}]}\n\n',
                  b'data: {"model":"gemini-3.8-flash","choices":[],"usage":{"prompt_tokens":40,"completion_tokens":9,"total_tokens":49}}\n\n',
                  b"data: [DONE]\n\n"]
        self.start([(200, [("Content-Type", "text/event-stream")], chunks, "chunked")])
        log = self.rollout()
        status, data = self.call()
        self.assertEqual((status, data), (200, b"".join(chunks)))
        [line] = self.lines(log)
        self.assertEqual((line["prompt_tokens"], line["completion_tokens"], line["served_model"]), (40, 9, "gemini-3.8-flash"))
        st = self.state()["rollout"]
        self.assertEqual((st["requests"], st["prompt_tokens"], st["served_models"]), (1, 40, ["gemini-3.8-flash"]))

    def test_a_requests_log_that_cannot_be_written_never_breaks_the_answer(self):
        self.start([(200, [("Content-Type", "application/json")], OK_BODY)] * 2)
        log = self.rollout()
        log.parent.rmdir()
        self.assertEqual(self.call(), (200, OK_BODY))
        self.assertEqual(self.call(), (200, OK_BODY))
        self.assertEqual(self.state()["rollout"]["requests"], 2)
        self.assertIn("proxy: the requests log write failed", self.logs)

    def test_a_400_passes_through_with_no_retry(self):
        bad = b'{"error":{"code":400,"message":"thought signature"}}'
        self.start([(400, [("Content-Type", "application/json")], bad)])
        self.assertEqual(self.call(), (400, bad))
        self.assertEqual(len(self.up.seen), 1)
        self.assertEqual(self.clock.sleeps, [])

    def test_a_body_that_fails_midway_passes_through_as_far_as_it_got(self):
        self.start([(200, [("Content-Type", "application/json")], b'{"partial":', "truncated")])
        log = self.rollout()
        status, data = self.call()
        self.assertEqual((status, data), (200, b'{"partial":'))
        self.assertEqual(len(self.up.seen), 1)
        self.assertEqual(self.lines(log)[0]["status"], "200_midbody_error")


class Retries(ProxyCase):
    def test_a_per_minute_429_waits_for_retry_info_then_passes_the_200(self):
        self.start([(429, [], quota_429(PER_MIN, "7s")), (200, [], OK_BODY)])
        log = self.rollout()
        self.assertEqual(self.call(), (200, OK_BODY))
        self.assertEqual(self.clock.sleeps, [7.0])
        [line] = self.lines(log)
        self.assertEqual((line["upstream_tries"], line["wait_ms"], line["quota_per_day"]), (2, 7000, False))

    def test_a_per_minute_429_with_no_retry_info_waits_60_s(self):
        self.start([(429, [], quota_429(PER_MIN)), (200, [], OK_BODY)])
        self.assertEqual(self.call(), (200, OK_BODY))
        self.assertEqual(self.clock.sleeps, [60.0])

    def test_per_minute_429s_stop_after_5_retries_and_pass_the_last_one_through(self):
        last = quota_429(PER_MIN, "2s")
        self.start([(429, [], quota_429(PER_MIN, "2s"))] * 5 + [(429, [], last)])
        log = self.rollout()
        self.assertEqual(self.call(), (429, last))
        self.assertEqual(len(self.up.seen), 6)
        self.assertEqual(self.clock.sleeps, [2.0] * 5)
        self.assertEqual(self.lines(log)[0]["upstream_tries"], 6)
        self.assertEqual(self.state()["rollout"]["retries_429"], 5)

    def test_503_and_500_back_off_5_10_20_40_80_s_then_pass_the_last_answer_through(self):
        last = b'{"error":{"code":503,"message":"overloaded"}}'
        self.start([(503, [], b"{}"), (500, [], b"{}"), (503, [], b"{}"), (500, [], b"{}"), (503, [], b"{}"), (503, [], last)])
        log = self.rollout()
        self.assertEqual(self.call(), (503, last))
        self.assertEqual(self.clock.sleeps, [5, 10, 20, 40, 80])
        line = self.lines(log)[0]
        self.assertEqual((line["upstream_tries"], line["wait_ms"]), (6, 155000))

    def test_a_503_then_a_200_counts_one_retry(self):
        self.start([(503, [], b"{}"), (200, [], OK_BODY)])
        log = self.rollout()
        self.assertEqual(self.call(), (200, OK_BODY))
        [line] = self.lines(log)
        self.assertEqual((line["retries_5xx"], line["retries_429"]), (1, 0))
        st = self.state()["rollout"]
        self.assertEqual((st["retries_5xx"], st["upstream_tries"], st["wait_ms"]), (1, 2, 5000))

    def test_a_per_day_429_is_not_retried_and_sets_daily_exhausted(self):
        body = quota_429(PER_DAY, "30s")
        # 2026-12-02 03:00 UTC is 2026-12-01 19:00 PST, so the quota resets at 2026-12-02 08:00 UTC.
        self.start([(429, [], body)], clock=FakeClock(dt.datetime(2026, 12, 2, 3, 0, tzinfo=dt.timezone.utc).timestamp()))
        log = self.rollout()
        self.assertEqual(self.call(), (429, body))
        self.assertEqual(len(self.up.seen), 1)
        self.assertEqual(self.clock.sleeps, [])
        s = self.state()
        self.assertTrue(s["daily_exhausted"])
        self.assertEqual(s["reset_at"], "2026-12-02T08:00:00Z")
        self.assertEqual(self.lines(log)[0]["quota_per_day"], True)


class Isolation(ProxyCase):
    def test_a_log_line_that_blocks_never_holds_the_exchange_lock(self):
        release = threading.Event()
        blocked = threading.Event()

        def slow_log(line):
            blocked.set()
            release.wait(10)

        self.start([(200, [], OK_BODY)] * 2, log=slow_log)
        self.addCleanup(release.set)
        first = threading.Thread(target=self.call, daemon=True)
        first.start()
        self.assertTrue(blocked.wait(5), "the first request reached its log line")
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
        conn.request("GET", "/_judge_c/state")
        state = json.loads(conn.getresponse().read())
        conn.close()
        self.assertEqual(state["rollout"]["requests"], 1, "the state read did not wait on the blocked log line")
        release.set()
        first.join(5)

    def test_a_record_keeps_the_rollout_label_from_when_its_request_started(self):
        self.start([(200, [("Content-Type", "application/json")], OK_BODY, "gated")])
        log_a = self.rollout("gemini-3.8-flash.T01-1.1", "a")
        first = threading.Thread(target=self.call, daemon=True)
        first.start()
        self.assertTrue(self.up.reached.wait(5))
        log_b = self.rollout("gemini-3.8-flash.T01-3.1", "b")
        self.up.gate.set()
        first.join(5)
        self.state()
        [line] = [json.loads(x) for x in log_a.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(line["label"], "gemini-3.8-flash.T01-1.1")
        self.assertFalse(log_b.exists(), "the late answer never lands in the next rollout's log")
        st = self.state()["rollout"]
        self.assertEqual((st["label"], st["requests"]), ("gemini-3.8-flash.T01-3.1", 0))


class QuotaReset(unittest.TestCase):
    def check(self, now_utc, want_utc):
        got = gp.next_quota_reset(dt.datetime(*now_utc, tzinfo=dt.timezone.utc).timestamp())
        self.assertEqual(got, dt.datetime(*want_utc, tzinfo=dt.timezone.utc).timestamp())

    def test_the_reset_is_the_next_los_angeles_midnight_across_both_dst_changes(self):
        # PDT ends 2026-11-01 02:00 local. 23:30 PDT on Oct 31 resets at 00:00 PDT (07:00 UTC).
        self.check((2026, 11, 1, 6, 30), (2026, 11, 1, 7, 0))
        # Noon PST on Nov 1 resets at 00:00 PST on Nov 2 (08:00 UTC), a 25-hour local day later.
        self.check((2026, 11, 1, 20, 0), (2026, 11, 2, 8, 0))
        # PDT starts 2027-03-14 02:00 local. 22:00 PST on Mar 13 resets at 00:00 PST (08:00 UTC).
        self.check((2027, 3, 14, 6, 0), (2027, 3, 14, 8, 0))
        # Noon PDT on Mar 14 resets at 00:00 PDT on Mar 15 (07:00 UTC).
        self.check((2027, 3, 14, 19, 0), (2027, 3, 15, 7, 0))


class Pacing(ProxyCase):
    def test_every_upstream_try_starts_at_least_60_over_rpm_seconds_after_the_last(self):
        self.start([(200, [], OK_BODY)] * 3, rpm=30)
        for _ in range(3):
            self.assertEqual(self.call(), (200, OK_BODY))
        self.assertEqual(self.clock.sleeps, [2.0, 2.0])

    def test_pacing_counts_time_that_already_passed(self):
        self.start([(200, [], OK_BODY)] * 2, rpm=30)
        self.call()
        self.clock.t += 0.5
        self.call()
        self.assertEqual(self.clock.sleeps, [1.5])

    def test_retries_are_paced_too(self):
        self.start([(429, [], quota_429(PER_MIN, "1s")), (200, [], OK_BODY)], rpm=20)
        self.call()
        self.assertEqual(self.clock.sleeps, [1.0, 2.0])

    def test_tpm_waits_until_the_minute_window_drops_below_the_limit(self):
        self.start([(200, [], OK_BODY)] * 2, rpm=600, tpm=100)
        self.call()
        self.call()
        self.assertEqual(self.clock.sleeps, [0.1, 59.9])


class NoLeaks(ProxyCase):
    def test_no_key_body_or_reply_text_reaches_a_log_line_the_requests_file_or_the_state(self):
        self.start([(429, [], quota_429(PER_MIN, "1s")), (200, [("Content-Type", "application/json")], OK_BODY),
                    (400, [], b'{"error":"' + SENT_REPLY.encode() + b'"}')])
        log = self.rollout()
        self.call()
        self.call()
        text = "\n".join(self.logs) + log.read_text(encoding="utf-8") + json.dumps(self.state())
        self.assertEqual(len(self.logs), 2)
        for sentinel in (SENT_KEY, "SENTINEL-KEY", SENT_BODY, SENT_REPLY):
            self.assertNotIn(sentinel, text)

    def test_the_rollout_endpoint_refuses_a_bad_label_or_log_path(self):
        self.start([])
        for doc in ({"label": "a b", "log": "/tmp/x/requests.jsonl"}, {"label": "ok", "log": "relative/requests.jsonl"},
                    {"label": "ok", "log": "/tmp/x/other.txt"}, {"label": "ok", "log": "/tmp/../etc/requests.jsonl"}):
            status, data = self.call(path="/_judge_c/rollout", body=json.dumps(doc).encode())
            self.assertEqual(status, 400, doc)
        self.assertEqual(self.up.seen, [])


if __name__ == "__main__":
    unittest.main()
