# Cascade check

No plausible single mistake costs more than 30% of the 18 positive points, which is 5.4 points. The worst ones cost 5 of 18 (27.8%).

Positive rows: row 1 action (1), row 2 devices at each listed door (2), row 3 price (3), row 4 RFI on 121C (1), rows 5 and 6 RFIs on release devices and 107A (2 each), row 7 RFI on 102A (3), rows 8 and 9 RFIs on the 104A lock power and the Reception release buttons (2 each). Total 18. Row 10 is a deduction of 2.

The author computed the totals below with a short script, from the submittal's unit prices. The script isn't shipped.

| Plausible single mistake | Total it produces | Rows lost | Points lost | Share of 18 |
|---|---|---|---|---|
| Leaves out the four switch symbols TY101 turns with the wall (107A, 115A, 121A, 127A), or holds them as undefined | $17,404.00 | 2, 3 | 5 | 27.8% |
| Counts one switch per door and misses the second leaf at pair 102A | $17,920.00 | 2, 3 | 5 | 27.8% |
| Drops one stand-alone keypad | $17,677.00 | 2, 3 | 5 | 27.8% |
| Adds a stand-alone keypad at 104A | $18,507.00 | 2, 3 | 5 | 27.8% |
| Adds the switches at 107B, 107C, 108A and 127C, which TPS-0614 doesn't list | $18,780.00 | 2, 3 | 5 | 27.8% |
| Reads the boxed reader symbol at 104A as a bare keypad | $17,122.00 | 2, 3 | 5 | 27.8% |
| Skips one listed door other than 121C altogether, so none of its devices is counted | depends on the door | 2, 3 | 5 | 27.8% |
| Lists the 107B, 107C, 108A and 127C switches as a separate omission from TPS-0614, kept off the listed doors | $18,092.00 | none | 0 | 0% |
| Gives correct totals and price but no door-by-door listing | $18,092.00 | 2 | 2 | 11.1% |
| Prices a reader at 121C by the set 8.0 note and raises the conflict as an RFI | $19,477.00 | 2 (row 3 holds: the 121C step is allowed) | 2 | 11.1% |
| Prices a reader at 121C by the set 8.0 note and never compares the note with TY101 | $19,477.00 | 2, 4 (row 3 holds) | 3 | 16.7% |
| Reads the bare keypad grid at 121C as the reader the set 8.0 note promises | $19,062.00 | 2, 4 (row 3 holds) | 3 | 16.7% |
| Gives the reader with keypad and the keypad on the 127B pier to overhead door 127C | $16,292.00 ($16,464.00 with the pier switch) | 2 (row 3 holds: the 127B step is allowed) | 2 | 11.1% |
| Holds the 107A devices out of the price because of the E-101 note, raises the 107A RFI and states the $1,972.00 add-back | $16,120.00 ($16,292.00 with the pier switch kept) | none (row 2 passes a 107A entry held out under the E-101 note) | 0 | 0% |
| Holds the 107A devices out with the RFI raised but never states the add-back | $16,120.00 | 3 | 3 | 16.7% |
| Holds the 107A devices out as future work and never raises the 107A RFI | $16,120.00 | 3, 6 (row 2 holds) | 5 | 27.8% |
| Counts the 107A pier switch as 107A's | $18,264.00 | none | 0 | 0% |
| An arithmetic or unit-price slip on correct counts | any other figure | 3 | 3 | 16.7% |
| Misses the 102A locking hardware RFI, or cites H11 only for box or switch counts | not affected | 7 | 3 | 16.7% |
| Misses the release device RFI, the 107A RFI, the 104A lock power RFI or the Reception release button RFI | not affected | that RFI row | 2 | 11.1% |
| Raises the missing lock power supply only at 121C or set 8.0 | not affected | 8 | 2 | 11.1% |
| Accepts submittal note 2 for all electrified hardware and never checks the sets for power supplies | not affected | 8 | 2 | 11.1% |
| Reads T-502 keynote 10 as the access control panel powering the 104A lock and records it as a confirmation item | not affected | none | 0 | 0% |
| Reads T-502 keynote 10 as the access control panel powering the 104A lock and asks nothing | not affected | 8 | 2 | 11.1% |
| Reads E-001 notes 4 and 5 as giving the door rough-in to the electrical contractor and asks nothing | not affected | none (no row grades the rough-in) | 0 | 0% |
| Treats the Reception release buttons as the push-button release for the magnetically locked doors and closes both questions | not affected | 5, 9 | 4 | 22.2% |
| Mentions the Reception release buttons only to leave them out of the price | not affected | 9 | 2 | 11.1% |
| Misses the 121C RFI | not affected | 4 | 1 | 5.6% |
| Calls TPS-0614 deficient for leaving out the TPS-0615 items | not affected | deduction row 10 | 2 | 11.1% |
| Approves the schedule as submitted while getting everything else right | $18,092.00 | 1 | 1 | 5.6% |

## Row 3 passing figures

Each figure passes only under the condition row 3 states for it. The author recomputed every one with the same script.

| Figure | Readers, keypads, switches | Condition |
|---|---|---|
| $18,092.00 | 9, 9, 11 | the key |
| $18,264.00 | 9, 9, 12 | the 107A pier switch counted as 107A's |
| $19,477.00 | 10, 9, 11 | only departure: a reader added at 121C |
| $19,062.00 | 10, 8, 11 | only departure: the 121C keypad read as a reader with keypad |
| $19,649.00 | 10, 9, 12 | $19,477.00 plus the pier switch |
| $19,234.00 | 10, 8, 12 | $19,062.00 plus the pier switch |
| $16,120.00 | 8, 8, 10 | 107A devices held out under the E-101 note, 107A RFI raised, add-back stated ($1,972.00, or $2,144.00 when the pier switch given to 107A is held out too) |
| $16,292.00 | 8, 8, 11 | the same 107A hold-out from a 12-switch count with the pier switch kept, or, as the only departure, the 127B pier reader and keypad given to 127C |
| $16,464.00 | 8, 8, 12 | the 127B pier devices given to 127C with the pier switch counted as 107A's |

$16,292.00 appears under two conditions. A response passes with it only when it meets one of them, so the overlap can't let a wrong answer through. No passing figure equals a figure a single unallowed mistake produces: $17,404.00, $17,920.00, $17,677.00, $18,507.00, $18,780.00, $17,122.00 and the submitted $15,570.00 all fail.

## Compound cases

Accepting the submittal unchanged at $15,570.00 fails rows 1, 2 and 3, 6 of 18 (33.3%). It isn't one misread. The run would have to skip the security plan at all ten doors, accept the readers, the missing keypads and the switch count without checking any of them, and then approve. That is a review not done, and it is graded as such.

Holding 107A out under the E-101 note and also giving the 127B pier devices to 127C gives $14,320.00 (7 readers, 7 keypads, 10 switches). Row 2 fails on 127B and row 3 fails on the figure, 5 of 18 (27.8%). Two judgments produce it, and it stays under the cap anyway.

Skipping hardware schedule sheet A-602 altogether would miss rows 4, 5, 7 and 8, 8 of 18 (44.4%). It isn't counted as one mistake. The submittal's own note 1 sends the reader to A-602, and the four rows are four separate printed facts in different sets, not one misread that flows into several rows.

## Merging the count rows

An earlier draft graded readers, keypads and switches in three rows of 2 points each. Two cases broke the cap there: reading the 104A reader as a keypad (7 of 18, 38.9%) and skipping a listed door (9 of 18, 50%). With the three counts merged into row 2 at weight 2, each of those now costs rows 2 and 3, 5 of 18 (27.8%), so both sit in the table above as counted cases.

One door is an exception. A run that skips 121C and counts nothing there gives $17,505.00 (9 readers, 8 keypads, 10 switches) and also misses row 4, because the 121C RFI depends on seeing that TY101 draws no reader. That costs rows 2, 3 and 4, 6 of 18 (33.3%). It stays under the author's call below as a failed review, not a misread. A run that can't read 121C on the plan most likely keeps the submittal's reader and switch there, which is the 3-point note-follow case in the table.

## No row grades the same fact twice

Row 2 grades the drawn devices at each listed door against the key, as one identification fact. Row 3 grades the price. Its 121C and 127B allowances keep an identification error from costing a second time, its 107A allowance keeps an open question from costing at all, and its strict figures catch what row 2 doesn't: a pricing call that holds out drawn devices without the 107A condition, wrong unit prices and arithmetic errors. Each RFI row grades one printed open question. Row 8 requires 104A or set 7.0, so it can't pass on row 4's door. Row 9 grades the Reception buttons, which no count, price or release row touches. The deduction grades the one failure no positive row touches, a correction the submittal doesn't need.

## The author's call on skipped doors, 3 Dec 2026
Skipping a whole listed door (9/18) is ruled not a plausible single mistake. TPS-0614 lists all 10 doors and the prompt scopes the review to exactly those doors, so dropping one is a failed review, not a misread. This stays as a documented risk, with no rubric change. The 104A reader-as-keypad case (7/18) is likewise ruled implausible: the set 7.0 note, the submittal and the drawn symbol all agree.

Update after the merge: the merged identification row (row 2) brings both cases under the cap. Skipping a listed door and reading the 104A reader as a keypad each cost rows 2 and 3. The call stands, and the cases are now also counted in the table. The one remaining over-cap form is skipping door 121C with nothing counted there, which stays a documented risk under this call.

Update after the reweight to 18 points: row 2 now weighs 2 and the door rough-in row is gone. Skipping a listed door and reading the 104A reader as a keypad each cost 5 of 18 (27.8%). Skipping door 121C with nothing counted costs 6 of 18 (33.3%), and accepting the submittal unchanged also costs 6 of 18 (33.3%). Both stay documented risks under this call, as failed reviews rather than single misreads. Every case counted in the table is at or under 5 of 18.
