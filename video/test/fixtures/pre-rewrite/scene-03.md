# Scene 03: My method, M1 to M8

<!-- V1 scene 03. One row per spoken sentence. SAY is read word for word. Webcam PiP sits bottom-right on every row unless SHOW says webcam full frame. The method card lists M1 to M8; each row adds its line and highlights it in amber while Joseph says it. -->

| SAY | SHOW | SOURCE |
|---|---|---|
| I follow the same eight steps every time I build an evaluation task. | method card, title "M1 to M8", empty list (point: up-left toward the card) | REPORT.md "## Method" |
| M1 starts from public-domain or synthetic data that anyone can inspect. | method card adds "M1 Public or synthetic data"; inset: canary GUID column of evals/task-manifest.csv | REPORT.md "## Method"; evals/task-manifest.csv `canary` column |
| M2 screens every task against cheap shortcuts before I spend real effort on it. | method card adds "M2 Shortcut screen"; inset: evals/preflight/report.md check list | REPORT.md "## Method"; evals/preflight/report.md |
| M3 puts the hard part where the agent must join facts across tables. | method card adds "M3 Cross-table crux" | REPORT.md "## Method" |
| M4 writes the answer key before any model ever sees the task. | method card adds "M4 Answer key first" | REPORT.md "## Method" |
| M5 scores each fact with deterministic code, so no judgment call decides it. | method card adds "M5 Deterministic grader" | REPORT.md "## Method" |
| M6 tests each task through the exact tools the agent gets. | method card adds "M6 Same tools as the agent" | REPORT.md "## Method" |
| M7 changes difficulty through the task's knobs and keeps the grader's meaning fixed. | method card adds "M7 Knobs, not grader changes" | REPORT.md "## Method" |
| M8 backs every claim with a saved file, and I reread each file after writing it. | method card adds "M8 Evidence and read-back"; all eight lines visible | REPORT.md "## Method" |
