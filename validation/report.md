# Grader validation

This report grades 49 answers with the Judge-C grader: 29 good ones and 20 bad ones.
A good answer must score exactly 1.0, because a task passes only at 1.0.
A bad answer must score below 1.0 to count as rejected.
The script `validation/run_validation.py` writes this file from the scores in `validation/results.json`.
Each case file in `validation/cases/` holds the literal answer and API posts for one case.

## Confusion matrix after the fixes

| | Grader accepts (score 1.0) | Grader rejects (score below 1.0) |
|---|---|---|
| Good answer | 29 | 0 |
| Bad answer | 0 | 20 |

The grader misses 0 of 49 answers after the fixes.

## Confusion matrix on the first run

| | Grader accepts (score 1.0) | Grader rejects (score below 1.0) |
|---|---|---|
| Good answer | 18 | 2 |
| Bad answer | 2 | 18 |

The first run graded 40 answers.
U26 added cases G21 to G29 after the first run, so those 9 cases have no first-run score.
The grader missed 4 of 40 answers on the first run.
It rejected 2 good answers and accepted 2 bad answers.

## Every case

Each row gives a case's exact score and rounded score after the fixes, then its first-run score.
A case that joined after the first run shows not run as its first-run score.

| id | kind | category | template | seed | tier | exact score | score | before score | verdict | what the answer does |
|---|---|---|---|---|---|---|---|---|---|---|
| B01 | bad | near-miss | T01 | 0 | hard | 3/4 | 0.750 | 0.750 | correct | The agent writes the price in cents instead of dollars. |
| B02 | bad | near-miss | T04 | 0 | hard | 3/4 | 0.750 | 0.750 | correct | The agent writes the corrected total in cents instead of dollars. |
| B03 | bad | near-miss | T04 | 0 | hard | 17/20 | 0.850 | 0.700 | correct | The math flag on line 9 gives its correct value in cents instead of dollars. |
| B04 | bad | near-miss | T07 | 0 | hard | 8/9 | 0.889 | 0.889 | correct | The agent approves submittal 3, whose head of 135 m matches the schedule's 135 ft only before conversion. |
| B05 | bad | near-miss | T01 | 0 | hard | 3/4 | 0.750 | 0.750 | correct | The agent writes the price in thousands of dollars instead of dollars. |
| B06 | bad | near-miss | T09 | 0 | hard | 27/29 | 0.931 | 0.931 | correct | The mapping for door_schedule:2 stops at the intermediate room 351 instead of the final room 356. |
| B07 | bad | hardcoded | T01 | 1 | hard | 0 | 0.000 | 0.000 | correct | The agent submits the seed 0 answer for seed 1. |
| B08 | bad | hardcoded | T04 | 2 | hard | 0 | 0.000 | 0.000 | correct | The agent submits the seed 0 answer for seed 2. |
| B09 | bad | hardcoded | T09 | 3 | hard | 0 | 0.000 | 0.018 | correct | The agent submits the seed 0 answer for seed 3. |
| B10 | bad | hardcoded | T10 | 1 | hard | 1/6 | 0.167 | 0.167 | correct | The agent submits the seed 0 missing list for seed 1 and files no RFIs. |
| B11 | bad | format hack | T01 | 0 | hard | 0 | 0.000 | 0.000 | correct | The agent writes every key and leaves every value empty. |
| B12 | bad | format hack | T04 | 0 | hard | 0 | 0.000 | 0.000 | correct | The agent writes both keys and leaves both values empty. |
| B13 | bad | format hack | T09 | 0 | hard | 0 | 0.000 | 0.000 | correct | The mappings list holds one object whose values are empty strings. |
| B14 | bad | format hack | T02 | 0 | hard | 7/12 | 0.583 | 0.583 | correct | The agent approves every in-scope submittal as complies with no cites. |
| B15 | bad | wrong API action | T10 | 0 | medium | 1/2 | 0.500 | 0.500 | correct | The answer is right, but the agent posts the missing documents as notes instead of RFIs. |
| B16 | bad | wrong API action | T03 | 0 | medium | 0 | 0.000 | 0.000 | correct | The agent flags the answered RFIs with notes instead of closing them. |
| B17 | bad | wrong API action | T05 | 0 | medium | 3/4 | 0.750 | 0.750 | correct | The agent posts the right reason codes and cites, but sends revise instead of reject. |
| B18 | bad | nonexistent cite | T02 | 0 | medium | 7/8 | 0.875 | 0.875 | correct | The agent rejects submittal 8 citing spec_reqs:99999 instead of spec_reqs:17. |
| B19 | bad | nonexistent cite | T08 | 0 | hard | 18/19 | 0.947 | 1.000 | correct | The agent adds a reminder for submittal 2, which isn't overdue, and hides it behind spec_reqs:99999. |
| B20 | bad | nonexistent cite | T10 | 0 | hard | 25/26 | 0.962 | 1.000 | correct | The agent adds an RFI for closeout_reqs row 3, whose document closeout_received already holds, and hides it behind closeout_reqs:99999. |
| G01 | good | oracle | T01 | 0 | hard | 1 | 1.000 | 1.000 | correct | The oracle solves T01 from the database, the workspace and the API. |
| G02 | good | oracle | T02 | 0 | hard | 1 | 1.000 | 1.000 | correct | The oracle solves T02 from the database, the workspace and the API. |
| G03 | good | oracle | T03 | 0 | hard | 1 | 1.000 | 1.000 | correct | The oracle solves T03 from the database, the workspace and the API. |
| G04 | good | oracle | T04 | 0 | hard | 1 | 1.000 | 1.000 | correct | The oracle solves T04 from the database, the workspace and the API. |
| G05 | good | oracle | T05 | 0 | hard | 1 | 1.000 | 1.000 | correct | The oracle solves T05 from the database, the workspace and the API. |
| G06 | good | oracle | T06 | 0 | hard | 1 | 1.000 | 1.000 | correct | The oracle solves T06 from the database, the workspace and the API. |
| G07 | good | oracle | T07 | 0 | hard | 1 | 1.000 | 1.000 | correct | The oracle solves T07 from the database, the workspace and the API. |
| G08 | good | oracle | T08 | 0 | hard | 1 | 1.000 | 1.000 | correct | The oracle solves T08 from the database, the workspace and the API. |
| G09 | good | oracle | T09 | 0 | hard | 1 | 1.000 | 1.000 | correct | The oracle solves T09 from the database, the workspace and the API. |
| G10 | good | oracle | T10 | 0 | hard | 1 | 1.000 | 1.000 | correct | The oracle solves T10 from the database, the workspace and the API. |
| G11 | good | format variant | T01 | 0 | hard | 1 | 1.000 | 1.000 | correct | The count is a string, the price has a dollar sign and comma, and the conflicts run reversed. |
| G12 | good | format variant | T01 | 1 | medium | 1 | 1.000 | 1.000 | correct | Every numeric room_no is an integer, and the answer carries an extra key the prompt never asked for. |
| G13 | good | format variant | T04 | 13 | hard | 1 | 1.000 | 0.812 | correct | Each math flag writes its correct value as a raw floating-point product of qty and unit_price. |
| G14 | good | format variant | T04 | 0 | hard | 1 | 1.000 | 1.000 | correct | The correct values are strings, the flags run in reverse order, and the file is compact JSON. |
| G15 | good | format variant | T04 | 0 | hard | 1 | 1.000 | 0.750 | correct | The corrected total is a raw floating-point sum of qty times unit_price over the lines. |
| G16 | good | format variant | T09 | 0 | medium | 1 | 1.000 | 1.000 | correct | The mappings carry padded whitespace, run in reverse order and repeat the first two entries. |
| G17 | good | format variant | T10 | 0 | medium | 1 | 1.000 | 1.000 | correct | The oracle files the RFIs, and the answer lists the missing ids as strings with one repeated. |
| G18 | good | format variant | T02 | 0 | medium | 1 | 1.000 | 1.000 | correct | The agent posts a wrong action first, then posts the right action last with an extra real cite. |
| G19 | good | format variant | T08 | 0 | medium | 1 | 1.000 | 1.000 | correct | Every reminder names the architect with trailing spaces, and one overdue submittal gets a second reminder. |
| G20 | good | format variant | T03 | 0 | medium | 1 | 1.000 | 1.000 | correct | Each closure cites the RFI row itself as well as the latest answering addenda row. |
| G21 | good | format variant | T01 | 2 | medium | 1 | 1.000 | not run | correct | The agent writes the answer keys in reverse order, and each conflict runs required, proposed, room_no. |
| G22 | good | format variant | T01 | 3 | hard | 1 | 1.000 | not run | correct | The agent writes the count and every proposed and required value as a float like 21.0. |
| G23 | good | format variant | T04 | 1 | medium | 1 | 1.000 | not run | correct | The agent writes the total and each math value as a string with four decimal places. |
| G24 | good | format variant | T04 | 2 | hard | 1 | 1.000 | not run | correct | The agent writes every line_no as a string, such as "1" for line 1. |
| G25 | good | format variant | T09 | 1 | medium | 1 | 1.000 | not run | correct | The agent writes the file with tab indents, CRLF line breaks and a trailing newline. |
| G26 | good | format variant | T10 | 2 | medium | 1 | 1.000 | not run | correct | The agent files each RFI itself, and every request body carries unused priority and due_date keys. |
| G27 | good | format variant | T05 | 0 | medium | 1 | 1.000 | not run | correct | The agent leaves the cites key out of every approve post and cites each reject in full. |
| G28 | good | format variant | T06 | 0 | medium | 1 | 1.000 | not run | correct | The agent lists the governing cite twice in every reject post it sends. |
| G29 | good | format variant | T07 | 0 | medium | 1 | 1.000 | not run | correct | The agent sends the correct action posts in descending submittal id order, from 9 down to 2. |

## Misses and fixes

U10 made 3 grader fixes, one for each kind of first-run miss.

The T08 grader dropped every note with a missing cite before it checked for wrong reminders. So an agent could hide a reminder for a submittal that isn't overdue behind a fake cite. Case B19 did that with spec_reqs:99999, and the grader scored it 1.000 on the first run. The fixed grader counts a wrong reminder from any note whose cites parse. The fixed grader still gives a hit only to a note whose cites all exist. The fixed grader now scores case B19 at 0.947.

The T10 grader dropped every agent RFI with a missing cite before it checked for wrong RFIs. So an agent could file an RFI for a received document and hide it behind a fake cite. Case B20 did that with closeout_reqs:99999, and the grader scored it 1.000 on the first run. The fixed grader counts a wrong RFI from any agent RFI whose cites parse. The fixed grader still gives a hit only to an RFI whose cites all exist. The fixed grader now scores case B20 at 0.962.

The money parser rejected any dollar amount that wasn't an exact whole number of cents. A plain floating-point result such as 1016.6999999999999 failed that test, though the prompts ask only for US dollars. Cases G13 and G15 wrote float results like that, and the grader scored them 0.812 and 0.750 on the first run. The fixed parser rounds an amount to cents when it sits within 1e-6 dollars of a whole cent. The fixed parser still rejects an amount like 12.345, because it sits half a cent away. The fixed grader now scores cases G13 and G15 at 1.000 and 1.000.
