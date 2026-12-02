# Scene 10: Show, install and run

<!-- V3 run it beat 2, show. SAY is read word for word, one sentence per row. Webcam PiP sits bottom-right unless SHOW says webcam full frame. Sources cite the public repo. Tapes type the vf-run line without running it, so no model runs during recording. -->

| SAY | SHOW | SOURCE |
|---|---|---|
| With the Prime CLI, one command installs it from the Hub. | term:install.tape, `prime env install judge-c/judge-c-construction` (point: left) | https://app.primeintellect.ai/dashboard/environments/judge-c/judge-c-construction |
| From a clone, build it inside WSL Ubuntu with Python 3.12 and a user-level uv. | term:build.tape, `cd environments/judge_c_construction`, then `uv sync` and `uv run pytest tests` | README.md#install |
| To run it locally, use vf-run and pick the model, tasks and rollouts. | term:run.tape, typed only: `vf-run judge-c-construction -m <model> -n <tasks> -r <rollouts> --env.agent.runtime.type docker` | README.md#run |
| Keep the Docker flag. | term:run.tape, `--env.agent.runtime.type docker` highlighted amber | README.md#run |
| Without it, vf-run picks the prime runtime by default. | term:run.tape, `--env.agent.runtime.type docker` still highlighted | README.md#run |
| The frozen v1.0.0 release rebuilds from a clean clone with the reproduce script. | doc:README.md#longevity, both sentences | README.md#longevity |
