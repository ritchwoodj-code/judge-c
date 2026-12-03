# How the Judge-C grader scores a task

The grader in `environments/judge_c_construction/grader.py` scores every task with deterministic code. The function `grade(task_dir)` returns a score and a list of checks. The grader never raises an error on agent output. A task passes only when its score equals exactly 1.0.

## Shared rules

The grader computes every score as an exact fraction. The grader compares prices as integer cents. The grader rounds a dollar amount to cents only when the amount sits within 1e-6 dollars of a whole cent. That rule lets float noise pass, and it still fails a half-cent amount such as 12.345.

Cites gate hits, but cites never hide mistakes. A hit needs an action whose cites all exist. A wrong reminder or a wrong RFI still counts against the agent when one of its cites doesn't exist.

## Scoring for each template

- T01 gives 0.25 for the count and 0.25 for the price. It adds 0.5 times the Jaccard overlap of the conflict sets.
- T02, T05, T06 and T07 divide the correct in-scope submittals by the in-scope count. The grader halves that score once for each out-of-scope submittal the agent touched.
- T03 divides hits by the number of RFIs to close. The grader multiplies that by 1 minus wrong closes over the number that should stay open.
- T04 gives 0.25 for the corrected total. It adds 0.75 times the Jaccard overlap of the flag sets.
- T08 divides hits by the overdue count. The grader multiplies that by 1 minus cited non-overdue submittals over the non-overdue count. A hit needs a note to the architect whose cites all exist. Any note whose cites parse can count as a wrong one.
- T09 scores the Jaccard overlap of the (ref, old room, new room) mapping sets.
- T10 gives 0.5 times the Jaccard overlap of the listed ids. It adds 0.5 times RFI hits over the missing count, times 1 minus wrong RFIs over the received count. The grader counts only RFIs with `created_by = 'agent'`. A hit needs an RFI whose cites all exist. Any agent RFI whose cites parse can count as a wrong one.

## Validation

The script `validation/run_validation.py` graded 49 answers: 29 good ones and 20 bad ones. A good answer must score exactly 1.0. A bad answer must score below 1.0 to count as rejected. The full table lives in [validation/report.md](../validation/report.md).

The confusion matrix after the fixes:

| | Grader accepts (score 1.0) | Grader rejects (score below 1.0) |
|---|---|---|
| Good answer | 29 | 0 |
| Bad answer | 0 | 20 |

The grader misses 0 of 49 answers after the fixes.

The first run graded 40 of those cases, before U26 added cases G21 to G29. Its confusion matrix:

| | Grader accepts (score 1.0) | Grader rejects (score below 1.0) |
|---|---|---|
| Good answer | 18 | 2 |
| Bad answer | 2 | 18 |

The grader missed 4 of the first 40 cases. It rejected 2 good answers and accepted 2 bad answers. U10 made 3 grader fixes, one for each kind of first-run miss. The fixed T08 grader scores case B19 at 0.947 instead of 1.000. The fixed T10 grader scores case B20 at 0.962 instead of 1.000. The fixed money parser scores cases G13 and G15 at 1.000 instead of 0.812 and 0.750.

## T08 field-name artifact in v1

T08 in v1 partly measures a name mismatch between the `notes` table and the note body. The table column `cites_json` differs from the body field `cites`. The app also drops any undeclared body field without an error. The v1 numbers keep this artifact. The v2 strict write contract avoids it only in v2 templates, and v2 stopped at Stage A with T11 ([v2-stage-a.md](v2-stage-a.md)).

The app's `NoteBody` model declares `to_party`, `subject`, `body` and `cites`, at `environments/judge_c_construction/app/main.py:88-91`. Its parent `CitedBody` gives `cites` an empty list as the default. No body model sets pydantic's `extra` option, so the app drops any undeclared field without an error. The app sets `openapi_url=None` at `app/main.py:135`, so the agent can't read the API schema.

The agent can read the table schema instead. `app/db.py:31` lists `notes` in `APP_TABLES`, and `app/db.py:42` puts it in `EXPORT_TABLES`, which `sql_query` reads. `app/db.py:44` lets `sql_query` read `sqlite_master` and `pragma_table_info`. The insert at `app/main.py:319` writes the columns `to_party` and `cites_json`. So the agent can find the recipient field `to_party` in the schema. The column `cites_json` names storage, and the body field is `cites`.

The T08 prompt at `environments/judge_c_construction/generator/t08.py:12-20` names `subject` and `cites` in its prose. It names no field for the recipient. The grader at `environments/judge_c_construction/grader.py:191-207` counts a hit only for a note whose `to_party` equals the architect and whose cites hold both governing rows.

A note posted with `to` instead of `to_party` stores an empty recipient. A note posted with `cites_json` instead of `cites` stores no cites. The app accepts both notes, and the grader counts neither one as a hit.

The audit in [undeclared-body-fields.csv](../evals/full/undeclared-body-fields.csv) reads every `api_post` body in the 600 public rollouts. The script `evals/body_fields.py` wrote it from the kept transcripts and checked each rollout's post count against its `tools.jsonl`.

The CSV shows 19 T08 rollouts below 1.0, and 18 of them posted undeclared note fields. The 9 Sonnet failures sent `to`. Of the 10 Haiku failures, 8 sent `cites_json`, 1 sent `project_id` and `to`, and 1 sent only declared fields. 2 more T08 rollouts sent undeclared fields and still scored 1.0. Across all templates, 50 rollouts sent undeclared fields in 560 posts.

The v1 grader, app and generator stay frozen, so the published v1 numbers keep this artifact. Version 2 avoids the field-name gap only in its own templates.

[docs/v2-stage-a.md](v2-stage-a.md) reports how the models scored once v2 documented its write contract strictly.
