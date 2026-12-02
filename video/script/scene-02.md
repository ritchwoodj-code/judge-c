# Scene 02: Show, how the predictor works

<!-- V1 the predictor, beat 2, show. SAY is read word for word, one sentence per row. Webcam PiP sits bottom-right unless SHOW says webcam full frame. Predictor numbers cite evals/predictor/accuracy.json, which Joseph confirmed in writing on 2 Dec 2026. -->

| SAY | SHOW | SOURCE |
|---|---|---|
| Before a task goes to the board, I run it on my machine against stand-in models. | diagram:predictor-method, step 1 "Task" to "Local runs" (point: left) |  |
| I built those stand-ins from real pass and fail outcomes on past tasks. | diagram:predictor-method, step 2 "Stand-ins built from real pass and fail outcomes" |  |
| Those runs average into one score. | diagram:predictor-method, step 3 "My score" |  |
| Then I compare it with what the board actually scored. | diagram:predictor-method, step 4 "Board score" beside "My score" |  |
| That's the method, and the code stays private. | diagram:predictor-method, all four steps visible |  |
| I lock my score before the board's comes back, so the predictor never sees the answer. | diagram:predictor-method, arrow "my score first, board second" |  |
