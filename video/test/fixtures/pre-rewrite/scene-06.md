# Scene 06: The sandbox and the tools

<!-- V1 scene 06. One row per spoken sentence. SAY is read word for word. Webcam PiP sits bottom-right on every row unless SHOW says webcam full frame. The VHS tape replays a published trace with jq; it runs no model. -->

| SAY | SHOW | SOURCE |
|---|---|---|
| The agent works inside a FastAPI and SQLite document-control app in a Docker container. | diagram card: a container box holding "FastAPI + SQLite app", five tool arrows entering from the left | REPORT.md "## Environment" |
| It gets exactly five tools: read_file, write_file, sql_query, api_get and api_post. | diagram card labels the five arrows with the tool names, one at a time | README.md intro paragraph; evals/preflight/report.md |
| The sql_query tool runs on a read-only connection, and the API pages every list. | diagram card: a lock icon on the sql_query arrow, a "page 1, 2, 3" stack on the api_get arrow | REPORT.md "## Environment" |
| So a long task needs many calls, and this trace shows one real rollout making them. | terminal (VHS): `jq -c . evals/runs/full/claude-opus-5-5/T01-3/1/tools.jsonl`, the header line with `"calls":27` stays pinned, tool lines scroll | evals/runs/full/claude-opus-5-5/T01-3/1/tools.jsonl header `calls` |
| A seeded fault schedule injects rate limits, server errors and stale reads. | same terminal, a `status` field highlighted on the scrolling lines | REPORT.md "## Environment" |
| The container's network policy denies all outbound traffic, so the agent can't look anything up. | diagram card: a crossed-out globe outside the container wall | REPORT.md "## Environment" |
