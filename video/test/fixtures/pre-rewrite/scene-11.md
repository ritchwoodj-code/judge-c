# Scene 11: Run it yourself

<!-- V1 scene 11. One row per spoken sentence. SAY is read word for word. Webcam PiP sits bottom-right on every row unless SHOW says webcam full frame. VHS tapes type the vf-run command but do not execute it, so no model runs during recording. -->

| SAY | SHOW | SOURCE |
|---|---|---|
| You can run Judge-C yourself with free public tools, and you never need sudo. | webcam full frame | README.md "## Install" |
| With the Prime CLI, one command installs it from the Environments Hub. | terminal (VHS): `prime env install judge-c/judge-c-construction`, install output scrolls; inset: Hub listing page header "judge-c-construction" | Hub listing app.primeintellect.ai/dashboard/environments/judge-c/judge-c-construction (Install button; command not printed in README.md) |
| From a clone, you build it inside WSL Ubuntu with Python 3.12 and a user-level uv. | terminal (VHS): `cd environments/judge_c_construction`, then `uv sync`, then `uv run pytest tests`, output scrolls to the pass line | README.md "## Install" |
| Then vf-run runs it locally, and you pick the model, tasks and rollouts. | terminal (VHS) types without executing: `vf-run judge-c-construction -m <model> -n <tasks> -r <rollouts> --env.agent.runtime.type docker` | README.md "## Run" |
| Keep the Docker runtime flag, because vf-run picks the prime runtime by default. | same line, `--env.agent.runtime.type docker` highlighted amber | README.md "## Run" |
| The v1.0.0 release is frozen, and scripts/reproduce.sh rebuilds it from a clean clone. | README.md "## Longevity" on GitHub, both sentences highlighted | README.md "## Longevity" |
