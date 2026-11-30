# judge-c-spike

This package holds a one-task toy taskset for the verifiers docker runtime.

The task asks the agent to call one tool, `write_answer`, with the answer `AMBER-42`.
The tool runs colocated inside the task container and writes `/tmp/judge_c_spike/answer.txt`.
The reward reads that file back and scores 1.0 only on `AMBER-42`.

`stub_server.py` is a scripted OpenAI-compatible chat server built on the Python standard library.
It replays `stub_script.json` one step per assistant turn, so a rollout needs no paid model key.

Run `bash environments/spike/prove.sh` from the repo root to check the whole setup.
The script runs `vf-validate --only-gold`, then `vf-validate --only-noop`, then `vf-run -n 1 -r 1` against the stub.
Each check uses the docker runtime at 2 CPUs and 2 GB of memory.
