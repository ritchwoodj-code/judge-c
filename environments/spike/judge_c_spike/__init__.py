"""A one-task toy taskset that proves the verifiers docker runtime works.

The agent gets one colocated tool, `write_answer`, which writes a file inside the
task container. The reward reads that file back and checks for `AMBER-42`.
"""

from pathlib import Path

import verifiers.v1 as vf
from verifiers.v1.runtimes import Runtime

ANSWER = "AMBER-42"
ANSWER_PATH = "/tmp/judge_c_spike/answer.txt"
PROMPT = (
    "Call the write_answer tool exactly once with the answer AMBER-42. "
    "Then reply with the single word Done."
)


class SpikeTools(vf.Toolset[vf.ToolsetConfig]):
    """Tools the agent calls inside the task container."""

    @vf.tool
    def write_answer(self, answer: str) -> str:
        """Write your final answer to the answer file."""
        path = Path(ANSWER_PATH)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(answer)
        return f"saved answer {answer!r}"


class SpikeTask(vf.Task[vf.TaskData, vf.State, vf.TaskConfig]):
    NEEDS_CONTAINER = True

    @classmethod
    def toolsets(cls, config: vf.TaskConfig) -> list[vf.Toolset]:
        return [SpikeTools(vf.ToolsetConfig(colocated=True))]

    @vf.reward
    async def answer_matches(self, runtime: Runtime) -> float:
        result = await runtime.run(["cat", ANSWER_PATH], {})
        if result.exit_code != 0:
            return 0.0
        return 1.0 if result.stdout.strip() == ANSWER else 0.0

    async def validate(self, runtime: Runtime) -> bool:
        await runtime.run(["mkdir", "-p", str(Path(ANSWER_PATH).parent)], {})
        await runtime.write(ANSWER_PATH, ANSWER.encode())
        return await self.answer_matches(runtime) == 1.0


class SpikeTaskset(vf.Taskset[SpikeTask, vf.TasksetConfig]):
    def load(self):
        yield SpikeTask(
            vf.TaskData(
                id="spike-amber-42",
                name="spike-amber-42",
                prompt=PROMPT,
                image="python:3.12-slim",
            ),
            self.config.task,
        )


__all__ = ["SpikeTaskset"]
