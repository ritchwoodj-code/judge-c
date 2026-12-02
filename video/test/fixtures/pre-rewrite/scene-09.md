# Scene 09: Hacks and fixes, and the v2 rebuild

<!-- V1 scene 09. One row per spoken sentence. SAY is read word for word. Webcam PiP sits bottom-right on every row unless SHOW says webcam full frame. v2 sources cite the public repo at tag v1.1.0. -->

| SAY | SHOW | SOURCE |
|---|---|---|
| A finding like that needs a test, so I rebuilt the write path for v2. | webcam full frame | docs/v2-stage-a.md (v1.1.0) |
| My new template, T11, gives the agent a strict, documented write contract. | docs/v2-stage-a.md "## Method" on GitHub at v1.1.0, first paragraph highlighted | docs/v2-stage-a.md "## Method" |
| The app now rejects an unknown body field with an error that names the field. | same section, sentence "The app rejects an unknown body field with a validation error that names the field." highlighted | docs/v2-stage-a.md "## Method" |
| Before the spike ran, I set a kill gate: Opus had to score 0.5 or less on hard. | number card rendered from evals/v2/spike-summary.json `kill_gate.opus_hard_max`: "Kill gate: Opus hard at most 0.5" | evals/v2/spike-summary.json `kill_gate.opus_hard_max`; docs/v2-stage-a.md "## Method" |
| Haiku, Sonnet and Opus all scored 1.0 on all 18 rollouts. | docs/v2-stage-a.md spike table under `spike:table`, all six rows; card rendered from spike-summary.json `rollouts` and `passes`: "18 of 18" | evals/v2/spike-summary.json `rollouts`, `passes`, `models.*.mean_score` |
| Opus scored 1.0 on the hard task, so the kill gate stopped v2 at Stage A. | card rendered from spike-summary.json `kill_gate.opus_hard_mean` and `kill_gate.pass`: "Opus hard 1.0, gate FAILED" (point: up-left toward the card) | evals/v2/spike-summary.json `kill_gate.opus_hard_mean`, `kill_gate.pass`; docs/v2-stage-a.md "T12 to T15 are not built; v2 stops at Stage A." |
| That's a negative result, and I published it anyway as version 1.1.0. | CHANGELOG.md "[1.1.0] - 2026-11-30" heading and its first Known issues bullet | CHANGELOG.md "[1.1.0]"; portfolio case study ("It's a negative result, and I published it.") |
| It fits the T08 finding without proving it, because T11 is a different template. | docs/v2-stage-a.md "## What it means", first and last sentences highlighted | docs/v2-stage-a.md "## What it means" |
| Preflight caught a v1 shortcut too, so I replaced task T03-2 with seed 40 before release. | evals/preflight/report.md line "T03-2 seed 9 easy: check 3 cheat-proof failed, keyword_grep scored 1.000; replacement seed 40" highlighted, `keyword_grep scored 1.000` in amber; inset evals/task-manifest.csv row T03-2 with seed 40 | evals/preflight/report.md lines 71 and 73; evals/task-manifest.csv row T03-2 |
