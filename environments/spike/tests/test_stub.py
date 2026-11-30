"""Tests for the scripted OpenAI-compatible stub that drives the spike rollout."""

import json
import subprocess
import sys
import urllib.request
from pathlib import Path

import pytest

STUB = Path(__file__).resolve().parent.parent / "stub_server.py"
TOOL = {
    "type": "function",
    "function": {
        "name": "spike_tools_write_answer",
        "description": "Write the answer.",
        "parameters": {
            "type": "object",
            "properties": {"answer": {"type": "string"}},
            "required": ["answer"],
        },
    },
}


@pytest.fixture
def stub_url():
    proc = subprocess.Popen(
        [sys.executable, str(STUB), "--port", "0"],
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        port = int(proc.stdout.readline().strip())
        yield f"http://127.0.0.1:{port}/v1"
    finally:
        proc.terminate()
        proc.wait(timeout=10)


def post(url: str, body: dict) -> str:
    request = urllib.request.Request(
        f"{url}/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        return response.read().decode()


def sse_events(text: str) -> list[str]:
    return [line[len("data: ") :] for line in text.splitlines() if line.startswith("data: ")]


def test_first_turn_streams_the_tool_call(stub_url):
    body = {
        "model": "stub/scripted",
        "stream": True,
        "stream_options": {"include_usage": True},
        "messages": [{"role": "user", "content": "Write the answer."}],
        "tools": [TOOL],
    }
    events = sse_events(post(stub_url, body))
    assert events[-1] == "[DONE]"
    chunks = [json.loads(event) for event in events[:-1]]
    calls = [
        call
        for chunk in chunks
        for choice in chunk["choices"]
        for call in choice["delta"].get("tool_calls", [])
    ]
    assert calls[0]["function"]["name"] == "spike_tools_write_answer"
    arguments = "".join(call["function"].get("arguments", "") for call in calls)
    assert json.loads(arguments) == {"answer": "AMBER-42"}
    finishes = [c["finish_reason"] for chunk in chunks for c in chunk["choices"]]
    assert "tool_calls" in finishes
    assert any(chunk.get("usage") for chunk in chunks)


def test_second_turn_streams_done_and_stops(stub_url):
    body = {
        "model": "stub/scripted",
        "stream": True,
        "stream_options": {"include_usage": True},
        "messages": [
            {"role": "user", "content": "Write the answer."},
            {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call_0",
                        "type": "function",
                        "function": {
                            "name": "spike_tools_write_answer",
                            "arguments": "{\"answer\": \"AMBER-42\"}",
                        },
                    }
                ],
            },
            {"role": "tool", "tool_call_id": "call_0", "content": "saved"},
        ],
        "tools": [TOOL],
    }
    events = sse_events(post(stub_url, body))
    assert events[-1] == "[DONE]"
    chunks = [json.loads(event) for event in events[:-1]]
    text = "".join(
        c["delta"].get("content") or "" for chunk in chunks for c in chunk["choices"]
    )
    assert text == "Done."
    finishes = [c["finish_reason"] for chunk in chunks for c in chunk["choices"]]
    assert "stop" in finishes


def test_non_streaming_request_returns_json(stub_url):
    body = {
        "model": "stub/scripted",
        "messages": [{"role": "user", "content": "Write the answer."}],
        "tools": [TOOL],
    }
    reply = json.loads(post(stub_url, body))
    choice = reply["choices"][0]
    assert choice["finish_reason"] == "tool_calls"
    call = choice["message"]["tool_calls"][0]
    assert call["function"]["name"] == "spike_tools_write_answer"
    assert json.loads(call["function"]["arguments"]) == {"answer": "AMBER-42"}
    assert reply["usage"]["total_tokens"] > 0
