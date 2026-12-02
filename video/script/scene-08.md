# Scene 08: Close, the rebuild and the kill gate

<!-- V2 the finding beat 4, close. SAY is read word for word, one sentence per row. Webcam PiP sits bottom-right unless SHOW says webcam full frame. Sources cite the public repo. -->

| SAY | SHOW | SOURCE |
|---|---|---|
| Next, I rebuilt the write path with a strict, documented contract. | doc:docs/v2-stage-a.md#method, first paragraph | docs/v2-stage-a.md#method |
| The new template scored 1.0 on all 18 runs. | card:v2-spike "18 of 18 at 1.0" (point: left) | `evals/v2/spike-summary.json#rollouts`, `evals/v2/spike-summary.json#passes` |
| Before the run, I said v2 had to stop unless Opus scored 0.5 or less on the hard task. | card:kill-gate "Kill gate: Opus hard at most 0.5. Got 1.0." | `evals/v2/spike-summary.json#kill_gate.opus_hard_max`, `evals/v2/spike-summary.json#kill_gate.opus_hard_mean`; docs/v2-stage-a.md#method |
| So v2 stopped there. | card:kill-gate, stamp "Stopped" | `evals/v2/spike-summary.json#kill_gate.pass`; docs/v2-stage-a.md#disclosed-limits |
| That's a negative result, and I published it anyway. | doc:CHANGELOG.md#110---2026-11-30, heading | CHANGELOG.md#110---2026-11-30 |
| It fits the T08 finding without proving it. | doc:docs/v2-stage-a.md#what-it-means, first sentence | docs/v2-stage-a.md#what-it-means |
