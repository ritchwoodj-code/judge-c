# Failure taxonomy report

The rule-set judge labeled all 31 failed public rollouts, and Joseph agreed with all 7 drawn labels. `taxonomy/sample.py --run evals/runs/full` lists 31 failures from 600 scored rollouts, with 0 VOID and 0 missing. The 7 drawn labels in `taxonomy/labels.csv` carry the status "rule-set judge, spot-checked by Joseph". The other 24 carry "rule-set judge, outside Joseph's 7-label spot-check".

## Counts per category per model

| Category | Haiku | Sonnet | Opus | Total |
|---|---|---|---|---|
| 1. misread instruction | 0 | 0 | 0 | 0 |
| 2. wrong tool or bad tool call | 15 | 9 | 0 | 24 |
| 3. hallucinated data | 0 | 0 | 0 | 0 |
| 4. quit early or out of steps | 2 | 0 | 0 | 2 |
| 5. skipped cross-table reconciliation | 0 | 0 | 0 | 0 |
| 6. no error recovery | 2 | 0 | 0 | 2 |
| 7. wrong API action | 2 | 0 | 0 | 2 |
| Category total | 21 | 9 | 0 | 30 |

One Opus failure, T09-3 rollout 3, carries `no match`. RULES.md says `no match` isn't an eighth category, so the table leaves it out. Haiku's 21 labels plus Sonnet's 9 make 30. Adding the 1 `no match` makes 31.

## Where the category 2 labels come from

Category 2 holds 24 of the 31 failures, and all 24 posted a note or RFI field the app silently dropped. The 9 Sonnet failures and 1 Haiku failure on T08 sent `to` instead of `to_party`. The 8 other Haiku failures on T08 sent `cites_json` instead of `cites`. The 6 Haiku failures on T10 posted RFIs with no `cites` field, so each stored RFI cites nothing. In each case the app accepted the post, and the agent never resent it with the declared field. `evals/full/undeclared-body-fields.csv` lists the undeclared keys for every one of these rollouts, and each label cites its row there.

## How the judge assigned labels

The judge applied `taxonomy/RULES.md` mechanically, in its precedence order of 6, 2, 4, 3, 1, 5 and 7. Each failure got the first category whose rule held, and a rule held only when the lost score depended on the fault. The steps ran in this order.

1. The judge rebuilt each failed rollout through the public replay in `hacks/redteam.py`. That replay resends the recorded posts and answer file through the in-process app.
2. The judge regraded each replay with the frozen grader. All 31 replayed scores matched `score.json`.
3. The grader's per-unit checks named the missed submittals, notes, RFIs or mappings.
4. For each missed unit, the judge read the recorded calls for that unit: HTTP status, body keys, action and reason code.
5. The judge then tested the rules in order and stopped at the first one that held.

A few calls needed a tie-break. An unretried HTTP 429 or 500 counted as category 6 only when it hit a unit the grader missed. In the `cites_json` rollouts, a resent note would still have scored nothing, so category 6 didn't apply there. Haiku T08-4 rollout 1 also fits category 4, and category 2 comes first in the order. The T06 category 7 labels rest on the accepted post: its action and cite match truth, and only its reason code differs.

## Evidence and its limits

Each `evidence_ref` names a public file in this repo, as a `file:line` or a `file:key`. A `tools.jsonl` line number points at the decisive tool call for that rollout. That public file holds the tool name and argument keys only. The call bodies and HTTP statuses that decided each label come from the kept raw transcripts, which stay outside the repo. Those bodies feed `evals/full/undeclared-body-fields.csv`, so that file is the public record for the 24 category 2 labels. The judge read no agent prose, so category 7 rests on the post alone rather than on the agent's written finding.

## Spot-check

`taxonomy/sample.py` drew 7 of the 31 failures with its fixed seed 63, and `taxonomy/draw-log.txt` holds the draw. Joseph agreed with all 7 drawn labels in `taxonomy/spot-check.md` on 2 Dec 2026, so the sample agreement is 7 of 7. A second check, not blind, confirmed 5 of the 7 from public files and contradicted none. Rows 1 and 6 rest on private run transcripts, so public files can't confirm them.
