# Scene 11: Run it yourself

You can run Judge-C on your own machine with free public tools.
I install it inside WSL Ubuntu with Python and a user-level uv, and I never need sudo.

```
cd environments/judge_c_construction
uv sync
uv run pytest tests
```

I then run the preflight report from the repo root with this one command.

```
uv run --project tools/preflight python -m judgec_preflight report
```

You run a local evaluation with vf-run and the Docker runtime.
You fill in your own model, your task count and your rollout count.

```
vf-run judge-c-construction -m <model> -n <tasks> -r <rollouts> --env.agent.runtime.type docker
```

That runtime flag matters, because vf-run picks the prime runtime when you leave it out.
The local run uses the null harness, so the agent gets only the five Judge-C tools.
