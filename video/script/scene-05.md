# Scene 05: Hook, 750 graded runs

<!-- V2 the finding beat 1, hook. SAY is read word for word, one sentence per row. Webcam PiP sits bottom-right unless SHOW says webcam full frame. Sources cite the public repo. -->

| SAY | SHOW | SOURCE |
|---|---|---|
| Joseph Ritchwood here, Marine infantry veteran, MBA, now evaluating AI. | webcam full frame | README.md#author |
| Judge-C, my public environment, graded 750 runs from three models. | card:graded-runs "750 graded runs, 3 models" (point: left) | `evals/full/summary.json#infra.rollouts` (600 public) plus `evals/full/holdout-summary.json#models.*.n` (3 x 50 holdout) |
| One template split those models wider than any other, partly because of the app. | doc:REPORT.md#results, template table, T08 row highlighted | `evals/full/summary.json#templates.T08` |
| I published that finding. | webcam PiP, content area empty | docs/grader.md#t08-field-name-artifact-in-v1 |
| Then I published the negative result that followed. | webcam PiP, content area empty | CHANGELOG.md#110---2026-11-30 |
