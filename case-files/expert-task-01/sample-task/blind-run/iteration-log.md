# Iteration log: tries 1 to 4

**Four tries on three public federal sets. Three were killed. The fourth is the sample task, and its valid runs average 57.8%, which is still over my 50 line.**

Scores are the share of positive rubric points a run earned. Only valid runs count: exit clean, not void, deliverable written. Every entry was written the day it happened and none was edited after a result cited it.

## Before try 1: HABS screens (all failed)

The first source family was HABS measured drawings on loc.gov. French House, Vowles Townhouses and Lazy Lawn (twice) all failed the cold screen, and four more house sets failed a second screen.

Rule it produced: house drawings draw shutter leaves at every window or at none, so a group doubt has no per-item variation behind it. Switch to big federal construction sets.

## Try 1: Cove Day School K-6, fire alarm submittal review

Source: Bureau of Indian Affairs bid set, 130 sheets, public SAM.gov attachment. Core: fire alarm notification appliances per room on FA102, decoded only by the FA101 legend.

| Version | What changed | Result |
|---|---|---|
| Key | Two independent reads agreed on 101 appliances (60 speaker strobe, 25 speaker, 14 wall speaker strobe, 1 ceiling strobe, 1 weatherproof). Two overprinted candela values couldn't be read for certain, so they became open items, not graded values. | Golden locked |
| Screen | Cold question, release sheets only | MISS: 99 of 101. Passed the screen. |
| v1 | Submittal with 15 planted wrong lines, 12-row rubric, 17 points | Probe void (escaped its folder). Not counted. Read anyway: it found all 15 planted corrections. |
| v1 fix | Fairness, not difficulty: added a unit price for every device type, renamed one ambiguous line | No probe |
| Revision 1 | Planted lines cut to two (Room 110 and Corridor 160). Core moved to rooms the probe missed: admin rooms with no appliances where a printed table requires intelligibility. 16 rows, 21 points. | Probe killed by a low-memory reaper. Not counted. |
| Mock review r1 | Blind reviewer: 4 MAJOR (a conflict that wasn't real, two judgment-call rows, a double-graded price), all accepted | |
| Revision 2 | 10 rows, 12 points, weight on the four admin absence rooms | **Valid probe: 12 of 12 = 100.** |

**Killed.** One valid run at 100 is far past the line. Rule it produced: on a clean CAD fire alarm plan, a vision model reads every symbol and raises every absence a printed table supports. Fewer planted corrections didn't make it harder; it left the model more attention for the open items.

## Try 2: Cath Lab II, Mountain Home VAMC, access panels per terminal unit

Source: VA bid set, 146 sheets, public SAM.gov attachment. Core: which of 44 new terminal units need a ceiling access panel, by overlaying the HVAC plans on the ceiling plans.

| Version | What changed | Result |
|---|---|---|
| Key | Truth B: 44 units, 3 under gypsum, each with an AP24 already drawn at the unit | Golden draft |
| Screen | Agent fed the 19 deciding sheets, no proposal | Matched the key exactly: 3 panels at the units. Also raised the tag mismatch and two room conflicts. |

**Killed at the screen.** The answer was drawn right at the element: an AP24 sits under every hard-ceiling unit. Rule it produced: the M3 warning holds, and I'd missed it at the source pick.

Later process fix: this screen fed an agent only the sheets that decide the answer, with no proposal and no distractors. That isn't the access the test gives. From here on, a try is judged only by calibrated 30-step probes on the full package.

## Try 3: CLC East Wing, Spokane VAMC, damper access

Source: VA bid set, 113 sheets, public SAM.gov attachment. Core: access panels at zone dampers.

| Version | What changed | Result |
|---|---|---|
| Screen | Cold question | Dampers are scheduled (13 active) but not located or tagged on the HVAC plans. No panel symbol on the ceiling plans. |
| Check | My own read of the text layer on the raw set | Confirmed: ducts carry zone labels only, no damper tag or symbol |

**Killed as unfair.** If the item's location isn't drawn, the ceiling at it can't be read, and a rubric would grade guesses. Rule it produced: confirm the population is drawn before building anything.

## Try 4: Cath Lab II again, GC access panel proposal review (the sample task)

Same set as try 2, new concept. Instead of asking for the panels cold, the task is to review a GC proposal that priced off the schedule. The difficulty moves to printed open items the proposal copies. Package: 32 raster sheets plus the proposal and the Addendum 02 summary.

| Version | What changed | Result |
|---|---|---|
| Key | Truth A written from fresh crops; reconciled with truth B (`../golden-check.md`) | 44 units, 3 gypsum panels agreed; TU-P_18 and TU-E_17 ruled out of the count |
| v1 | 18 rows, 19 points | Probes 52.6, 47.4, and one with no deliverable. Mean of the two completed runs 50.0. |
| Mock review t4 | Blind reviewer: 4 MAJOR (two out-of-scope rows, one row rejecting a valid reason, count and price graded twice), all accepted | |
| Revision 1 | 15 rows, 15 points. Out-of-scope rows dropped, any valid reason passes rows 5 and 6, count and price merged, row 14 (TU-C_18) at weight 2 as the only open item that can change the price | **Valid probes 53.3, 60.0, 60.0. Mean 57.8.** Two runs excluded: one wrote no deliverable, one void. |

**Status: over the line.** Every valid run passed the gasketed-grid lines, both extra lines, the price, the tag families and the TU-D_1 room; two of three also cleared TU-C_14. Every run missed the four schedule-room conflicts (TU-E_4, TU-E_5, TU-E_19, TU-C_17) and TU-C_18 at the C2-6 band.

Rule it produced: fairness fixes raise the floor. Each MAJOR from the mock review was right, and each one handed points back to the model. The v1 runs sat near 50 partly because the rubric was unfair, and that isn't difficulty I want to keep.

Next step, planned and not run: revision 2 adds more true printed open items on the TU-E side that the runs read past (candidates: TU-E_17 at the Reception soffit edge, the TU-E_20 rooms, the crossed TU-C_16 rooms). Each has to be crop-verified by two reads before it gets a row. Then three fresh valid runs.

## Score summary

| Try | Source | Outcome | Score |
|---|---|---|---|
| 1 | Cove Day School fire alarm | Killed at probe | 100 (one valid run) |
| 2 | Cath Lab II, panels cold | Killed at screen | No score: screen matched the key |
| 3 | CLC East Wing dampers | Killed as unfair | No score: core undecidable |
| 4 v1 | Cath Lab II proposal review | Revised after mock review | 52.6, 47.4 (19-point rubric) |
| 4 r1 | Cath Lab II proposal review | Final sample task | 53.3, 60.0, 60.0, mean 57.8 |
