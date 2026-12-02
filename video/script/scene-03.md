# Scene 03: Proof, measured accuracy

<!-- V1 the predictor, beat 3, proof. SAY is read word for word, one sentence per row. Webcam PiP sits bottom-right unless SHOW says webcam full frame. Predictor numbers cite evals/predictor/accuracy.json, which Joseph confirmed in writing on 2 Dec 2026. -->

| SAY | SHOW | SOURCE |
|---|---|---|
| Across 14 checks, my score missed the board's main model by 11.9 points on average. | card:predictor-mae "Missed by 11.9 points on average, across 14 checks" (point: left) | `evals/predictor/accuracy.json#headline.n`, `evals/predictor/accuracy.json#headline.mae` |
| When I scored under 50, the board averaged about 7 above me. | card:in-range-count "When I scored under 50: the board about 7 above me" | `evals/predictor/accuracy.json#headline_bias_in_range.mean_e` |
| That isn't statistically significant. | card:in-range-count, second line "not statistically significant" | `evals/predictor/accuracy.json#headline_bias_in_range.sign_p` |
| On 9 of my 12 scores under 50, the board was below me or within 15 above. | card:local-line-coverage "Under 50: the board below me or within 15 above, on 9 of 12" | `evals/predictor/accuracy.json#headline_bias_in_range.n`, `evals/predictor/accuracy.json#headline_bias_in_range.margin_p75`, `evals/predictor/accuracy.json#headline_bias_in_range.margin_coverage` |
| My call on whether the board would land under 50 was right 11 of 14 times. | card:call-vs-baseline "Call on board under 50: right 11 of 14" | `evals/predictor/accuracy.json#headline.agreement`, `evals/predictor/accuracy.json#headline.n` |
| Always guessing under 50 was right 11 of 14 too, so no edge. | card:call-vs-baseline, second line "Always guess under 50: right 11 of 14, so no edge" | `evals/predictor/accuracy.json#headline.base_rate`, `evals/predictor/accuracy.json#headline.mcnemar.p_exact` |
| It doesn't predict the board's second model family, missing by 34.5 on average. | card:blind-spot "Second model family: not predicted, missed by 34.5 on average" (point: left) | `evals/predictor/accuracy.json#blind_spot.mae` |
