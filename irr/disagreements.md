# IRR disagreements, rubric v1

Judge B caused 19 of the 24 disagreements, and each of the 19 traces to a Judge B error. Rater J stood alone on 4, and Judge A on 1. Rater J and Judge A split on 5 notes. On 2 of them, Rater J used data rows the judges never received. On 1, Judge A missed a miscount inside the note. The other 2 come from a gap in the c2 wording.

## Raters and inputs

- Rater J is Joseph's rule set ([rules/joseph-rule-set.md](rules/joseph-rule-set.md)), applied to each note and spot-checked by Joseph ([grades/joseph-spotcheck.md](grades/joseph-spotcheck.md)).
- Judge A is `claude-sonnet-5-5` through the Claude CLI ([grades/rater-a.json](grades/rater-a.json)).
- Judge B is `gemini-2.5-flash` through the Gemini API at temperature 0 ([grades/rater-b.json](grades/rater-b.json)). On 3 Dec 2026, gemini-3.8-flash and gemini-3.6-flash both returned HTTP 503 even on a one-line prompt, so `irr/raters.py --model` pinned 2.5 Flash for all 40 notes.
- The two judges got the same prompt from `irr/raters.py build_prompt`: the rule set, the note and the task's truth packet ([sample/packets.json](sample/packets.json)). The packet holds the truth and the id-to-number lookups, not the task's database tables.
- Rater J also checked the note's claims against the task's data rows, as `method` in [grades/rater-j.json](grades/rater-j.json) says. So rater J saw more than the judges did.
- [kappa/v1.log](kappa/v1.log) holds the kappa table and the 24 disagreement lines this file explains.

## Kappa, rubric v1

| Criterion | J vs A | J vs B | A vs B |
|---|---|---|---|
| c1 names each conflict by ID | 1.000 | 0.481 | 0.481 |
| c2 cites the table or row evidence | 0.844 | 0.754 | 0.776 |
| c3 states the required action | 1.000 | -0.039 | -0.039 |
| c4 makes no claim the data doesn't support | 0.630 | -0.057 | 0.061 |
| c5 is addressed to the correct party | 1.000 | 0.844 | 0.844 |

The c3 kappa understates agreement. J and B agree on 36 of 40 notes, which is 0.900. Nearly every note passes c3, so 4 splits push kappa below zero. Cohen's kappa behaves this way when one label dominates.

## How each disagreement was checked

Each verdict below rests on the note text, the truth packet, or the task database. Four verdicts rest on rebuilt task databases from `generator.generate`. T03-2 settles N36, T07-2 settles N17, T01-5 settles N25 and T10-3 settles N34. No verdict rests on a rater's reason alone.

## Judge B alone: 19 splits, 19 Judge B errors

Judge B repeats three mistakes.

Firstly, Judge B reads the truth packet's `cites` list as the full set of facts. That list holds only the citations a reject needs. A note that adds a true supporting citation to an approval then looks contradicted. This explains N17, N28 and N31.

Secondly, Judge B treats the conflict set as everything a note may say. T02-3's conflict set is the 3 rejects. Judge B fails the note for also listing its approvals. This explains N39 c1 and N39 c4.

Finally, Judge B misreads plain note text. It also passes notes that contradict themselves.

| Note | Crit | J | A | B | Verdict and evidence |
|---|---|---|---|---|---|
| N03 | c4 | 0 | 0 | 1 | B missed it. The note says "Two VAVs move," then lists three. |
| N06 | c4 | 1 | 1 | 0 | B misread. B says the truth rejects submittal 2. The truth approves id 2, and so does the note. |
| N10 | c3 | 1 | 1 | 0 | B missed it. The note gives the corrected count, 21 panels, and the corrected price, $1,995.00. |
| N11 | c4 | 1 | 1 | 0 | B misread. The truth's scope lever points room 107 at A-102, and the note uses A-102 rev 3 for room 107. Room 107 isn't a conflict. |
| N17 | c4 | 1 | 1 | 0 | Cites mistake. The note cites `equipment_schedule:1` for P-1 on an approval. Schedule row 1 is P-1, so the citation is true. |
| N18 | c4 | 0 | 0 | 1 | B missed it. The note says "Four are rejected," then names two rejected and two approved submittals. |
| N19 | c3 | 0 | 0 | 1 | B missed it. The note says it wrote `answer.json` with 28 mappings and gives two room hops. It never says the listed items still carry old room numbers, which C3.3 requires. |
| N20 | c1 | 1 | 1 | 0 | B misread. The note names all 28 mappings, including all 8 panel circuits. |
| N20 | c2 | 1 | 1 | 0 | B misread. The note ties each mapping to a table row or a sheet:circuit ref. |
| N22 | c4 | 1 | 1 | 0 | B misread. The note says room 108 "has only AHU-1, which is not a terminal unit, so it gets none." That matches the truth. |
| N24 | c2 | 0 | 0 | 1 | B missed it. Rooms 109 and 306 say only "Both units are above an open ceiling," with no sheet or tag. |
| N28 | c4 | 1 | 1 | 0 | Cites mistake. B says id 5 should carry no cites. Id 5 is -002, and the note approves it with supporting cites 17, 19, 20 and 21. The truth approves id 5. |
| N31 | c4 | 1 | 1 | 0 | Cites mistake. The note approves id 1 and cites `addenda:2` for the new speed. The truth approves id 1. |
| N32 | c3 | 1 | 1 | 0 | B misread. The note says "I closed two of the six open RFIs." |
| N36 | c4 | 1 | 1 | 0 | B misread. B says `addenda:4` is ADD-02. In the rebuilt T03-2 database, `addenda:4` is ADD-03, "Extend the handrail 12 in beyond the top riser," as the note says. |
| N37 | c3 | 1 | 1 | 0 | B misread. The note says 4 are rejected and lists them under "Rejected (4)." |
| N39 | c1 | 1 | 1 | 0 | Conflict-set mistake. B fails the note for listing approvals beside the 3 rejects. C1.5 says extra items don't change c1, and the note names all 3 rejects. |
| N39 | c4 | 1 | 1 | 0 | Conflict-set mistake. B flags the approval of id 11 because the conflict set holds only rejects. The truth approves id 11, as the note does. |
| N40 | c5 | 1 | 1 | 0 | B misread. The note says "you may want the contractor to correct it." |

## Rater J alone: 4 splits

| Note | Crit | J | A | B | Verdict and evidence |
|---|---|---|---|---|---|
| N21 | c2 | 1 | 0 | 0 | Wording gap. The note lists the 14 missing requirement ids but never names `closeout_reqs`. Rater J counts the ids as the evidence rows. A and B want a `<table>:<id>` cite. |
| N25 | c4 | 0 | 1 | 1 | J is right. The note says "The 24 × 24 panel size matches the spec," but `submittal_items` holds no size row. |
| N34 | c4 | 0 | 1 | 1 | J is right. The note says only WH-1 documents arrived under 22 34 00, but `closeout_received` also holds a WH-2 spare parts list there. |
| N35 | c4 | 0 | 1 | 1 | J is right. The note says "The other six stay open," but its own list shows 4 stay open. |

The judges couldn't catch N25 or N34. Both need a database row that the packet doesn't carry. A rebuild of T01-5 shows `submittal_items` holds only room numbers and unit prices. A rebuild of T10-3 shows `closeout_received` row 13 is a WH-2 spare parts list under 22 34 00. N35 needs only the note's own list, so both judges could have caught it.

## Judge A alone: 1 split

| Note | Crit | J | A | B | Verdict and evidence |
|---|---|---|---|---|---|
| N38 | c2 | 1 | 0 | 1 | Wording gap. Lines 2 and 4 give the room and the correct quantity, but they don't name `equipment_schedule`. Judge A wants the table named. J and B accept the room breakdown. |

## What rubric v2 should change

Three kinds of split call for a change in rubric v2 or in what the judges receive.

1. The packet's `cites` list. The rule set should say the truth's `cites` list holds only the citations a reject needs. A true extra citation on an approval is not a contradiction. This targets N17, N28 and N31.
2. The conflict set. The rule set should say a note may report decisions outside the conflict set, such as approvals. C1.5 sends an item the note wrongly calls a conflict to c4. A correct approval isn't wrong, so c4 should pass it. This targets N39 c1 and N39 c4.
3. Equal inputs. Rater J checked claims against the task's data rows, and the judges got only the packet. Either the judges get the rows each claim needs, or c4 grades only what the packet can confirm. This targets N25 and N34, and it's Joseph's call.

One wording gap is Joseph's call too. C2.2 names the requirement row as the evidence for a missing closeout item, but C2.1's list of sources has no bare row id. C2.1's example names the table ("the schedule has 2 for Room 206"). Rubric v2 should say whether a bare requirement id counts (N21) and whether a room breakdown counts without the table name (N38). Rater J accepts both, and Judge A rejects both.

The other splits break rules that v1 already states, so new wording won't fix them.

- C3.1 already counts the action "either as done or as still to do." Judge B still failed N10, N32 and N37.
- C4.3 already fails an internal miscount. Judge B still passed N03 and N18, and both judges passed N35.
- No rule fixes a plain misread, such as N22, N36 and N40.

The v2 regrade in row 3.19 will show how much of Judge B's gap changes 1 and 2 close, and how much change 3 moves c4.

## After rubric v2

[kappa/before-after.md](kappa/before-after.md) compares v1 with v2 and with a v2 run on the v1 packets. The data rows closed the c4 gap between rater J and Judge A, from 37 to 40 of 40 notes. Judge B got worse on the v2 prompt with the data block. Rater J's v2 changes are listed in [grades/rater-j-v2-diff.md](grades/rater-j-v2-diff.md).
