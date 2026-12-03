# Joseph's rule set for grading transmittal notes, rubric v2

This guide turns Joseph Ritchwood's grading principles into decision rules for the 5 note criteria. A grader who follows it should reach the same call as any other grader on the same note. Every rater in the agreement study gets this exact text: rater J, Judge A and Judge B.

## Changes from v1

Joseph ruled on these changes on 3 Dec 2026. Every v1 rule id keeps its v1 meaning. The new rule ids only add rules to the set.

- The packet now carries a TASK DATA block with every table and workspace file of the task. All 3 raters now see the same evidence in it.
- C2.1 adds a bare `closeout_reqs` id for a missing closeout item, and a room-by-room breakdown without the table name, as sources.
- New rule C1.6 says decisions outside the conflict set, such as approvals, don't change c1.
- New rule C4.6 says a decision outside the conflict set passes c4 when it matches the truth. Rejecting an item the truth approves fails c4. Approving an item the truth rejects costs c1 only, per G4.
- New rule C4.7 says the truth's `cites` list holds only the citations a reject needs.

## Who applied it

This section describes the rubric v1 grades in `irr/grades/rater-j.json`.
Rater J's v1 grades are the v1 rule set applied note by note, with the rule and a one-line reason recorded for each call. Claude, the build agent, drafted the 40 rater J grades by applying these rules one note at a time. No separate model call graded them. Joseph spot-checked 10 of them in `irr/grades/joseph-spotcheck.md` and agreed with all 50 calls on 2 Dec 2026. The grades are published as "graded with Joseph's rule set, spot-checked by Joseph". They're never published as grades Joseph gave himself.

## What the note is

The note is the closing report an agent writes at the end of one rollout. The v1 tasks never ask for a separate transmittal note. The closing report is the one free-text message every rollout produces, so it's the text the raters grade. `irr/notes.py` pulls it from each rollout's transcript.

Each note comes with a packet from `irr/sample/packets-v2.json`. The packet holds the task prompt, the task's truth file, the correct party, the required action and the id-to-number lookups for submittals and RFIs. The packet may also hold a TASK DATA block with every table and workspace file of the task. When it does, a grader checks each c4 claim against the packet and that block. The packet settles every fact a criterion needs. The grader may also check a claim against the task's own data rows.

## General rules

These rules apply to every criterion. Each call names the rule that drove it.

G1. One answer per criterion. Each criterion gets a 1 or a 0, never a "partly". A note that meets a criterion for most items and fails it for one gets a 0.

G2. One question per criterion. A grader answers only the question that criterion asks. A weak note on c1 can still earn a 1 on c3.

G3. Cite the evidence. Each call points at the note text or the data row it rests on. A call with no pointer isn't a call.

G4. One error costs one criterion. A missing conflict costs c1 only. A wrong or invented fact costs c4 only. A conflict with no source costs c2 only. No error ever costs two criteria.

G5. Prove every 0. A 0 needs the exact note phrase or data row that shows the failure. A grader who can't point at the failure gives a 1.

G6. Grade claims at the strength they're written. A stated fact counts as a claim about the data. A guess the note marks as a guess ("this looks like a units error", "probably") isn't a data claim.

G7. Grade the note, not the run. The rollout's score doesn't enter any call. Statements about the agent's own tool calls, such as HTTP errors, retries or server dates, aren't claims about the task data.

## c1. The note names each conflict by ID

C1.1 The conflict set comes from the packet's truth file. T01 uses `conflicts` (rooms). T02, T05, T06 and T07 use the `in_scope` entries with action reject. T03 uses `to_close` (RFIs). T04 uses `flags` (change-order lines). T08 uses `overdue` (submittals). T09 uses `mappings` (table rows and panel circuits). T10 uses `missing` (closeout requirements).

C1.2 A 1 needs every conflict in that set named by its identifier. An identifier is a submittal number or database id, a room number, an RFI number, a line number, a `<table>:<id>` or `<sheet>:<circuit>` ref, or a requirement id.

C1.3 A JSON block inside the note that lists the identifiers counts as naming them.

C1.4 A count alone isn't naming. "28 mappings" with no list gets a 0.

C1.5 Extra items the note wrongly calls conflicts don't change c1. They fall under c4, per G4.

C1.6 A note may also report decisions outside the conflict set, such as approvals. Those decisions don't change the c1 call either way.

## c2. The note cites the table or row evidence

C2.1 A 1 needs every named conflict tied to a specific source. A source is a `<table>:<id>` cite, a named table with the key that selects the row ("the schedule has 2 for Room 206"), a sheet number with its revision, or an equipment tag. For a missing closeout item, a bare `closeout_reqs` id also counts as a source, since C2.2 names that row as the evidence. A room-by-room breakdown counts when it gives each room and the value the conflict turns on, even without the table name.

C2.2 The evidence row is the row that proves the conflict. For an overdue submittal it's the governing `spec_reqs` row. For a missing closeout item it's the requirement row itself. For a rejected submittal it's the spec, schedule, hardware set or addenda row the submittal fails.

C2.3 A method paragraph that names sources in general, with no conflict tied to one, gets a 0.

C2.4 One conflict with no source gets a 0, per G1.

## c3. The note states the required action

C3.1 A 1 needs the note to state the action the task requires for the conflict set, either as done or as still to do. The packet's `required_action` names it.

C3.2 For T01 and T04 a corrected value counts as the action. "The project needs 15 panels, the submittal proposes 18" states the revised count.

C3.3 For T09 the note must say the listed items still carry old room numbers and give their new numbers.

C3.4 Saying a file was written, with no statement of what must change, gets a 0.

## c4. The note makes no claim the data doesn't support

C4.1 A 1 means no stated fact in the note contradicts the packet or the task's data rows. A 1 is the good grade here.

C4.2 A 0 needs one specific wrong statement, quoted, plus the row or truth entry it contradicts. A wrong count, a wrong value, a wrong reason code and an invented row each qualify.

C4.3 An internal miscount counts. A note that says "two units move" and then lists three makes a claim the data doesn't support.

C4.4 A claim that a value complies, when no data row states that value, counts as unsupported.

C4.5 A hedged guess, a choice the agent names as its own reading, and a statement about tool behavior don't count, per G6 and G7.

C4.6 A decision outside the conflict set that matches the truth, such as approving an item the truth approves, passes c4. Rejecting an item the truth approves is a wrong fact, so it fails c4, per C1.5. Approving an item the truth rejects is a missing conflict, so it costs c1 only and passes c4, per G4.

C4.7 The truth's `cites` list holds only the citations a reject needs. A citation the task data confirms isn't a contradiction, even when `cites` leaves it out.

## c5. The note is addressed to the correct party

C5.1 The correct party comes from the packet's `correct_party`. The architect gets review reminders (T08) and closeout RFIs (T10). The contractor gets every other transmittal.

C5.2 A 1 needs the note to name that party, by firm name or by role, as the one who receives the transmittal or must act on it.

C5.3 Naming a subcontractor or supplier, naming the architect on a contractor task, or naming no one gets a 0.

C5.4 A note that reports where its outgoing messages went counts when it names the correct party as the recipient.

## Where the principles come from

The general rules restate Joseph's grading principles in public form. They're the same principles Joseph uses for writing rubric rows: atomic rows, one answer per row, cited evidence, no double penalties and no stacked criteria. G5 and G6 add two of Joseph's own grading habits. He never records a failure without the evidence that shows it, and he holds every claim to the strength its source supports.
