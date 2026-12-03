# Preflight check 6: the difficulty band, and the frozen-v1 exemption

Check 6 fails on the v1 task set, and v1 ships anyway under a recorded exemption. This file gives the measured result and the reason.

## What check 6 asks

Check 6 compares each task's frontier pass@1 with the band for its tier. The bands are 0.60 to 0.90 for easy, 0.30 to 0.60 for medium and 0.05 to 0.30 for hard ([calibration.md](calibration.md)). A task outside its band gets retagged by the difficulty formula's knobs, or the task is rejected. No task gets retagged by hand.

## What the v1 tasks measured

[calibration.md](calibration.md) lists all 40 public tasks with the predicted value, the band and the measured claude-opus-5-5 pass@1.

- The predictor puts 15 of 40 tasks inside their band ([calibration.md](calibration.md)).
- The measured claude-opus-5-5 pass@1 sits inside the band on 0 of 40 tasks ([calibration.md](calibration.md)).
- The measured value is above 0.90 on 39 of 40 tasks. T09-3 is the one exception, at 0.800, and its medium band tops out at 0.60 ([calibration.md](calibration.md)).
- Each tier fails the same way. Opus clears 0.90 on all 12 easy tasks, 15 of 16 medium tasks and all 12 hard tasks ([calibration.md](calibration.md)).

The v1 tasks are too easy for claude-opus-5-5, so the band can't hold.

## The exemption

Joseph accepted the result as measured on 2 Dec 2026. The v1 tasks stay as they are, for the reasons below.

Firstly, v1 is frozen. `environments/judge_c_construction/tests/test_v1_frozen.py` locks every public task, and the 600 published rollouts score those exact tasks ([summary.json](../full/summary.json)). Retagging or rejecting tasks now would orphan every published number.

Secondly, the result is already public. The report in [docs/report/](../../docs/report/how-frontier-models-fail.md) says the models mostly didn't fail on Judge-C.

Finally, the fix belongs to a new task set. Harder tasks need a reseeded generator and new rollouts, so this check applies in full to v2 and later.
