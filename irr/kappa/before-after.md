# IRR before and after: rubric v1 and rubric v2

Rubric v2 closed the c4 gap between rater J and Judge A, and the task data rows did it. Judge B got worse on the v2 prompt with the data block. Its c1, c4 and c5 changes are larger than its own run-to-run noise.

## What changed between the runs

- Rubric v2 ([../rules/joseph-rule-set-v2.md](../rules/joseph-rule-set-v2.md)) adds Joseph's 3 Dec rulings to C2.1, plus rules C1.6, C4.6 and C4.7.
- The v2 packets ([../sample/packets-v2.json](../sample/packets-v2.json)) give both judges every table and workspace file of the task. Rater J had that data in v1 already.
- The `v2-rules-only` set runs the judges on the v2 rules with the v1 packets. It separates what the wording did from what the data did.
- Rater J's v2 grades come from a blind pass and a recorded diff ([../grades/rater-j-v2-diff.md](../grades/rater-j-v2-diff.md)). Five c2 calls changed under the v2 room-by-room source. Joseph ruled on 3 Dec that his room-breakdown ruling reaches all 5. That supersedes his 2 Dec agreement with c2 = 0 on 3 of them (N03, N22, N25).
- The judges are the same in every set: Judge A is `claude-sonnet-5-5` and Judge B is `gemini-2.5-flash`.

## Run-to-run noise

Each judge graded the v1 input twice ([retest.log](retest.log)). A change smaller than this can't be told apart from noise.

| Criterion | Judge A, run 1 vs run 2 | Judge B, run 1 vs run 2 |
|---|---|---|
| c1 | 40/40 | 40/40 |
| c2 | 39/40 | 36/40 |
| c3 | 40/40 | 34/40 |
| c4 | 39/40 | 37/40 |
| c5 | 39/40 | 40/40 |

Judge A changes at most 1 call per criterion. Judge B changes up to 6 on c3, at temperature 0.

## Kappa by set

[compare-v1-v2.md](compare-v1-v2.md) holds the full table, written by `irr/compare.py`. Each cell gives kappa, then the notes agreed out of 40.

| Criterion | Pair | v1 | v2 rules only | v2 |
|---|---|---|---|---|
| c1 | J vs A | 1.000 (40) | 1.000 (40) | 1.000 (40) |
| c1 | J vs B | 0.481 (38) | 0.375 (37) | 0.254 (35) |
| c2 | J vs A | 0.844 (38) | 0.643 (38) | 0.538 (37) |
| c2 | J vs B | 0.754 (37) | 0.157 (33) | 0.362 (37) |
| c3 | J vs A | 1.000 (40) | 1.000 (40) | 1.000 (40) |
| c3 | J vs B | -0.039 (36) | -0.034 (37) | 0.481 (38) |
| c4 | J vs A | 0.630 (37) | 0.459 (36) | 1.000 (40) |
| c4 | J vs B | -0.057 (27) | 0.020 (30) | 0.028 (26) |
| c5 | J vs A | 1.000 (40) | 0.844 (39) | 0.844 (39) |
| c5 | J vs B | 0.844 (39) | 0.844 (39) | 0.479 (35) |

Disagreements went from 24 in v1 to 25 with the v2 rules only, and to 31 in v2. In v2, Judge B stands alone on 27. Rater J and Judge A split on 4 cells, down from 5.

## What the numbers show

Firstly, the data rows closed the c4 gap. Judge A went from 37 to 40 of 40 on c4. That gain is larger than Judge A's own noise of 1 call. The v2 rules alone moved c4 to 36 of 40, so the wording didn't close it. With the rows, Judge A now fails N25, N34 and N35 as rater J does. Judge B still passes all 3.

Secondly, the c2 kappa fell partly because of prevalence. Rater J's 5 c2 flips left almost every note at 1, so a single split weighs more in kappa. Agreement also fell, from 38 to 37 of 40. The 3 J-A splits (N03, N25, N38) all turn on the room-by-room source. Joseph ruled that the source reaches these notes, so Judge A applies C2.1 more narrowly than the rule set. N21 closed, since both judges accepted the bare `closeout_reqs` id.

Finally, Judge B degraded on the v2 prompt with the data block. The longest v2 prompt runs 46,177 characters, against 13,137 in v1. The mean runs 23,529, against 10,871. Judge B changed its own call on more notes from v1 to v2 than between its two v1 runs:

| Criterion | B calls changed, v1 to retest | B calls changed, v1 to v2 |
|---|---|---|
| c1 | 0 | 5 |
| c2 | 4 | 5 |
| c3 | 6 | 6 |
| c4 | 3 | 11 |
| c5 | 0 | 4 |

The c1, c4 and c5 changes exceed its noise. The c4 agreement with rater J moved only from 27 to 26, because 5 splits closed and 6 opened. On the 4 new c5 splits (N03, N07, N24, N30), Judge B's reasons cite the party name found in the data block. Judge B may be reading the data block as part of the note. These runs don't separate that from prompt length.

## Limits

- Each set is one run per judge. The retest covers only the v1 input.
- Judge B's v2 run re-asked 4 notes (N03, N07, N11, N15) whose replies weren't valid JSON, and its retest run re-asked N23. Each re-ask kept the first reply that parsed.
- Rater J's 5 changed c2 calls rest on Joseph's 3 Dec ruling, not on a call-by-call spot check.
- Gemini 3.x Flash was overloaded on 3 Dec, so Judge B ran on 2.5 Flash. A stronger Gemini model may handle the long prompt better.
