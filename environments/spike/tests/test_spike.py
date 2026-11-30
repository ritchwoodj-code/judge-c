"""Tests for the one-task spike taskset, using a recording runtime double."""

import asyncio
from dataclasses import dataclass, field

import verifiers.v1 as vf
from verifiers.v1.runtimes import ProgramResult

import judge_c_spike
from judge_c_spike import ANSWER_PATH, SpikeTask, SpikeTaskset, SpikeTools


@dataclass
class RecordingRuntime:
    """Keeps files in a dict and records every call the task makes."""

    files: dict[str, bytes] = field(default_factory=dict)
    calls: list[tuple] = field(default_factory=list)

    async def write(self, path: str, data: bytes) -> None:
        self.calls.append(("write", path))
        self.files[path] = data

    async def run(self, argv: list[str], env: dict[str, str]) -> ProgramResult:
        self.calls.append(("run", tuple(argv)))
        path = argv[-1]
        if argv[0] == "cat" and path in self.files:
            return ProgramResult(0, self.files[path].decode(), "")
        return ProgramResult(1, "", f"cat: {path}: No such file or directory")


def one_task() -> SpikeTask:
    tasks = list(SpikeTaskset(vf.TasksetConfig()))
    assert len(tasks) == 1
    return tasks[0]


def test_taskset_loads_exactly_one_task():
    assert len(list(SpikeTaskset(vf.TasksetConfig()))) == 1


def test_all_exports_exactly_one_taskset():
    assert judge_c_spike.__all__ == ["SpikeTaskset"]
    assert issubclass(getattr(judge_c_spike, judge_c_spike.__all__[0]), vf.Taskset)


def test_reward_is_one_on_the_right_answer():
    runtime = RecordingRuntime({ANSWER_PATH: b"AMBER-42\n"})
    assert asyncio.run(one_task().answer_matches(runtime)) == 1.0


def test_reward_is_zero_on_a_missing_file():
    assert asyncio.run(one_task().answer_matches(RecordingRuntime())) == 0.0


def test_reward_is_zero_on_a_wrong_answer():
    runtime = RecordingRuntime({ANSWER_PATH: b"AMBER-41"})
    assert asyncio.run(one_task().answer_matches(runtime)) == 0.0


def test_validate_writes_the_file_and_returns_true():
    runtime = RecordingRuntime()
    assert asyncio.run(one_task().validate(runtime)) is True
    assert runtime.files[ANSWER_PATH].decode().strip() == "AMBER-42"
    assert ("write", ANSWER_PATH) in runtime.calls


def test_task_uses_one_colocated_toolset_named_spike_tools():
    toolsets = SpikeTask.toolsets(vf.TaskConfig())
    assert len(toolsets) == 1
    assert isinstance(toolsets[0], SpikeTools)
    assert toolsets[0].config.colocated is True
    assert toolsets[0].server_name == "spike_tools"


def test_write_answer_tool_writes_the_answer_file(tmp_path, monkeypatch):
    target = tmp_path / "answer.txt"
    monkeypatch.setattr("judge_c_spike.ANSWER_PATH", str(target))
    tools = SpikeTools(vf.ToolsetConfig(colocated=True))
    reply = tools.write_answer("AMBER-42")
    assert target.read_text() == "AMBER-42"
    assert "AMBER-42" in reply
