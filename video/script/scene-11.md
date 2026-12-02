# Scene 11: Proof, reading the results

<!-- V3 run it beat 3, proof. SAY is read word for word, one sentence per row. Webcam PiP sits bottom-right unless SHOW says webcam full frame. Sources cite the public repo. -->

| SAY | SHOW | SOURCE |
|---|---|---|
| A separate runner made my published runs, and a script built each table from them. | doc:README.md#results, first paragraph | README.md#results |
| This table counts passes for each model, out of 200 public rollouts. | doc:REPORT.md#results, models table (point: left) | `evals/full/summary.json#models.*.n` |
| A pass means a score of exactly 1.0. | card:pass-rule "pass = score of exactly 1.0" | `evals/full/summary.json#pass_rule` |
| Anything less is a fail. | card:pass-rule, second line "anything less = fail" | `evals/full/summary.json#pass_rule` |
| That's 199 passes for Opus, 191 Sonnet and 179 Haiku. | card:model-passes "Opus 199, Sonnet 191, Haiku 179 of 200" | `evals/full/summary.json#models.*.passes` |
| The template table shows where models split, and T08 is the widest gap. | doc:REPORT.md#results, template table, T08 row highlighted | `evals/full/summary.json#templates.T08` |
| The holdout results stay aggregate per model, and the holdout seeds stay private. | doc:README.md#results, holdout paragraph | README.md#results; README.md#holdout |
