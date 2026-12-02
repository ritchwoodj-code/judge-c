# Scene 07: Proof, the T08 finding

<!-- V2 the finding beat 3, proof. SAY is read word for word, one sentence per row. Webcam PiP sits bottom-right unless SHOW says webcam full frame. Sources cite the public repo. Say part of the gap, never all of it. -->

| SAY | SHOW | SOURCE |
|---|---|---|
| On T08, Opus passed 20 of 20, Sonnet 11, and Haiku 10. | card:t08-gap "T08: Opus 20 of 20, Sonnet 11, Haiku 10" (point: left) | `evals/full/summary.json#templates.T08` |
| In 18 of 19 failed runs, the model posted a note with a field the app silently dropped. | card:t08-dropped-field "18 of 19 failures posted a dropped field" | evals/full/undeclared-body-fields.csv; docs/grader.md#t08-field-name-artifact-in-v1 |
| All 9 Sonnet failures named the recipient field 'to' when the app wanted 'to_party'. | doc:docs/grader.md#t08-field-name-artifact-in-v1, highlight `to` and `to_party` | docs/grader.md#t08-field-name-artifact-in-v1 |
| And 8 of the 10 Haiku failures named the citation field 'cites_json' when the app wanted 'cites'. | doc:docs/grader.md#t08-field-name-artifact-in-v1, highlight `cites_json` and `cites` | docs/grader.md#t08-field-name-artifact-in-v1 |
| The app took those notes, and the grader counted none as a hit. | doc:docs/grader.md#t08-field-name-artifact-in-v1, the sentence on accepted notes highlighted | docs/grader.md#t08-field-name-artifact-in-v1 |
| So part of that gap was an app artifact, not difficulty. | webcam PiP, content area empty | docs/grader.md#t08-field-name-artifact-in-v1 |
| Not all of it, though. | webcam PiP, content area empty | docs/grader.md#t08-field-name-artifact-in-v1 ("1 sent only declared fields") |
