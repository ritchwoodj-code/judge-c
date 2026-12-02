# Scene 01: Hook, the predictor

<!-- V1 the predictor, beat 1, hook. SAY is read word for word, one sentence per row. Webcam PiP sits bottom-right unless SHOW says webcam full frame. Predictor numbers cite evals/predictor/accuracy.json, which Joseph confirmed in writing on 2 Dec 2026. -->

| SAY | SHOW | SOURCE |
|---|---|---|
| I'm Joseph Ritchwood, a Marine infantry veteran and MBA working in AI evaluation. | webcam full frame | README.md#author |
| I built a tool that estimates what a multi-model review board's main model will score. | webcam PiP, content area empty |  |
| It scores a task before the board does. | webcam PiP, content area empty |  |
| A lower score means a harder task, and I want mine under 50. | card:target-bar "Lower score, harder task. My target: under 50" | `evals/predictor/accuracy.json#headline_bias_in_range.range` |
| When I score under 50, the board has scored above me more often than below. | card:in-range-lean "When I score under 50: the board above me more often than below" (point: left) | `evals/predictor/accuracy.json#headline_bias_in_range.mean_e`, `evals/predictor/accuracy.json#headline_bias_in_range.board_higher_count` |
