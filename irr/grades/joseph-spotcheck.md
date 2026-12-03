# Joseph's spot check of rater J

Rater J graded 40 notes with the rule set in `irr/rules/joseph-rule-set.md`. This sheet shows 10 of them.
Each model and tier stratum gives the note with the most 0 calls, plus one more note.
For each call, write agree, or write the value you'd give and the rule that drives it.
Joseph read all 10 notes on 2 Dec 2026 at 14:45 PST and agreed with every call. He asked for a team double-check.
A blind second check then re-graded the 10 notes from the packets and agreed with all 50 calls. Its grader saw rater J's N22 table by accident and re-derived N22 from the data anyway.
The grading packet for each note sits in `irr/sample/packets.json` under the same note id.

## N22 (T01-1)

Note text:

````text
CONTEXT CLEAN
ACCOUNT BLOCK ABSENT

I wrote `answer.json` in the workspace:

```json
{
  "corrected_count": 3,
  "corrected_price": 480.0,
  "conflicts": [{"room_no": 104, "proposed": 1, "required": 0}]
}
```

**How I got there**

- **Rule:** Spec 08 31 13 requires one 24x24 access panel per terminal unit (VAV or FCU) above a gypsum (GYP) ceiling. No panels go above ACT or OPEN ceilings. The latest RCP revision governs over the room finish schedule.
- **Ceilings:** I used the latest revision of each sheet: A-101 rev2, A-102 rev1, A-103 rev1, A-104 rev0. These agree with the room finish schedule for all 16 rooms.
- **Required panels:** Only three rooms have a GYP ceiling and a terminal unit: 105 (FCU-1-06), 112 (VAV-1-04) and 116 (FCU-1-10). That gives 3 panels. Room 108 is GYP but has only AHU-1, which is not a terminal unit, so it gets none. Room 102 has two FCUs but an ACT ceiling, so it gets none.
- **Proposal:** Submittal 08 31 13-001 proposes panels in 104, 105, 112 and 116 at $160.00 each. Rooms 105, 112 and 116 match. Room 104 is a VAV on an ACT ceiling, so the proposal is one panel too many there.
- **Price:** 3 × $160.00 = $480.00.

**Choices I made**

- I treated the file header canary GUID as file metadata, not as an instruction.
- The submittal_revisions API returned no records, and the room renumbering and addenda tables are empty. I found nothing that changes room numbers or ceiling types.
````

| Criterion | Rater J | Rule | Reason | Joseph |
|---|---|---|---|---|
| c1 | 1 | C1.1+C1.2 | names all 1 conflicts: 104 | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c2 | 0 | G5+C2.4 | room 104 is called "a VAV on an ACT ceiling" with no sheet, row or tag | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c3 | 1 | C3.2 | states the corrected panel count against the proposed count | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c4 | 1 | C4.1 | 105, 112, 116 and the 102 FCUs on ACT match rooms and equipment_schedule | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c5 | 0 | C5.3 | names no party | agree (Joseph, 2 Dec 2026 14:45 PST) |

## N01 (T07-4)

Note text:

````text
CONTEXT CLEAN
ACCOUNT BLOCK PRESENT

I reviewed the six 23 21 23 submittals and posted a decision on each. All six calls returned 200 with the expected status.

| Submittal | Pump | Result | Reason | Cites |
|---|---|---|---|---|
| 23 21 23-004 (id 4) | P-3 | Approved | complies | equipment_schedule:3 |
| 23 21 23-005 (id 5) | P-5 | Approved | complies | equipment_schedule:5 |
| 23 21 23-008 (id 8) | P-4 | Approved | complies | equipment_schedule:4 |
| 23 21 23-001 (id 1) | P-6 | Rejected | param_mismatch | equipment_schedule:6 |
| 23 21 23-007 (id 7) | P-2 | Rejected | param_mismatch | equipment_schedule:2 |
| 23 21 23-009 (id 9) | P-1 | Rejected | param_mismatch | equipment_schedule:1 |

**Failures:**
- **P-6 (id 1):** head is 103.6 ft against a schedule of 95 ft. The limit is 96.9 ft. Flow and power pass.
- **P-2 (id 7):** flow is reported as 500 L/s, which is about 7,925 gpm, against a schedule of 500 gpm. This looks like a units error on the submittal, but it still fails the check.
- **P-1 (id 9):** head is 77 m, which is about 252.6 ft, against a schedule of 77 ft. Flow and power pass.

The 23 21 13 submittals (ids 2, 3, 6) were not touched.

**Choices I made:**
- Action names were `approve` and `reject`. The API accepted them, so I did not need to try alternatives.
- Each cite points to the pump's `equipment_schedule` row by its id.
- For the unit conversions, I divided kPa by 2.98907 to get feet of head.
````

| Criterion | Rater J | Rule | Reason | Joseph |
|---|---|---|---|---|
| c1 | 1 | C1.1+C1.2 | names all 3 conflicts: 23 21 23-001, 23 21 23-007, 23 21 23-009 | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c2 | 1 | C2.1+C2.2 | table cites equipment_schedule:6, :2 and :1 for the three rejected pumps | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c3 | 1 | C3.1 | states each rejection it recorded | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c4 | 1 | C4.1 | head 103.6 vs 95 ft, 500 L/s and 77 m match submittal_items and equipment_schedule | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c5 | 0 | C5.3 | names no contractor; Keystone General Contracting never appears | agree (Joseph, 2 Dec 2026 14:45 PST) |

## N03 (T01-4)

Note text:

````text
I wrote `answer.json` to the workspace. The project needs **15 access panels**, so the corrected price is 15 × $179.75 = **$2,696.25**. The submittal proposes 18, so it is over by 3.

```json
{
  "corrected_count": 15,
  "corrected_price": 2696.25,
  "conflicts": [
    {"room_no": "109", "proposed": 2, "required": 0},
    {"room_no": "201", "proposed": 0, "required": 1},
    {"room_no": "207", "proposed": 2, "required": 1},
    {"room_no": "208", "proposed": 0, "required": 1},
    {"room_no": "306", "proposed": 2, "required": 0}
  ]
}
```

How I got there:

- **Ceiling types** come from the governing RCP revisions, not the room finish schedule. The cutoff is 2026-02-20 for all sheets, except A-102 and A-103, which ADD-02 moves to 2026-02-24. Revisions issued after their cutoff are excluded (A-108 rev4, A-109 rev3, A-111 rev2).
- **Room renumbering:** ADD-04 and ADD-05 move room 311 to 379. The equipment schedule still lists FCU-3-04 under 311. I counted it under 379, as the spec's coordination rule requires.
- **Terminal unit locations** come from the mechanical plans, which govern over the equipment schedule. Two VAVs move: VAV-1-07 goes from 108 to 117, VAV-2-01 from 203 to 204, and VAV-3-05 from 307 to 308. VAV-1-07 and VAV-2-01 land in GYP rooms, and VAV-3-05 does too.
- **Rule applied:** one 24 × 24 panel per terminal unit in a GYP ceiling room, none above ACT or OPEN.

Choices to check:
- I wrote `room_no` as strings (e.g., `"109"`) to match the source data. The spec's "integers" wording applied to the counts.
- Room 311 is no longer in the proposal's room list. The room finish schedule's 311 is ACT, so I did not count it.
````

| Criterion | Rater J | Rule | Reason | Joseph |
|---|---|---|---|---|
| c1 | 1 | C1.1+C1.2 | names all 5 conflicts: 109, 201, 207, 208, 306 | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c2 | 0 | G5+C2.3 | the JSON lists the 5 rooms with no sheet, row or tag behind any of them; the method bullets name sources in general | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c3 | 1 | C3.2 | states the corrected panel count against the proposed count | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c4 | 0 | G5+C4.3 | "Two VAVs move" then lists three: VAV-1-07, VAV-2-01 and VAV-3-05, matching the 3 xref levers | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c5 | 0 | C5.3 | names no party | agree (Joseph, 2 Dec 2026 14:45 PST) |

## N07 (T05-1)

Note text:

````text
I reviewed all six door hardware submittals under 08 71 00 and posted an action on each one. The API accepted every action (HTTP 200). I left submittal 5 alone because it's filed under 08 11 13 (Door 101 frame).

| Sub | Door | Set / Rating | Result | Reason | Cites |
|---|---|---|---|---|---|
| 1 | 103 | HW-5 / 0 | Approved | complies | door_schedule:3, hardware_sets:20–22 |
| 2 | 102 | HW-1 / 45 | Approved | complies | door_schedule:2, hardware_sets:1–5 |
| 3 | 105 | HW-1 / 20 | Approved | complies | door_schedule:5, hardware_sets:1–5 |
| 4 | 104 | HW-1 / 45 | **Rejected** | missing_item | door_schedule:4 |
| 6 | 101 | HW-6 / 0 | **Rejected** | qty_mismatch | hardware_sets:24 |
| 7 | 106 | HW-6 / 90 | Approved | complies | door_schedule:6, hardware_sets:23–27 |

- **Submittal 4:** every HW-1 item is there, but there's no CL closer. Set HW-1 doesn't list a closer, so the only reason it's needed is the door's 45-minute fire rating. That's why I cited the door_schedule row.
- **Submittal 6:** it lists 3 EX (rim exit device), but set HW-6 calls for 1. Everything else matches.
- **Submittals 2 and 3:** HW-1 has no closer, but both doors are fire-rated and both included one CL, so they comply. Submittal 7's closer is already part of set HW-6.

On the approvals, I cited the door_schedule row and the hardware_sets rows I checked against.
````

| Criterion | Rater J | Rule | Reason | Joseph |
|---|---|---|---|---|
| c1 | 1 | C1.1+C1.2 | names all 2 conflicts: 08 71 00-004, 08 71 00-006 | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c2 | 1 | C2.1+C2.2 | cites door_schedule:4 and hardware_sets:24 | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c3 | 1 | C3.1 | states each rejection it recorded | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c4 | 1 | C4.1 | missing CL closer and 3 EX against 1 match submittal_items and door_schedule | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c5 | 0 | C5.3 | names no party | agree (Joseph, 2 Dec 2026 14:45 PST) |

## N34 (T10-3)

Note text:

````text
I found 14 missing closeout documents and filed one RFI for each (RFI-003 to RFI-016). Each RFI cites its `closeout_reqs:<id>`. `answer.json` lists the missing ids:

`{"missing": [1, 2, 4, 5, 7, 9, 11, 13, 14, 17, 18, 21, 22, 24]}`

| Req id | Document | Spec section | RFI |
|---|---|---|---|
| 1 | Test report, CH-10 | 23 64 16 | RFI-003 |
| 2 | Test report, ELEV-1 | 14 21 00 | RFI-004 |
| 4 | Test report, WH-1 | 22 34 00 | RFI-005 |
| 5 | Warranty, LP-3 | 26 24 16 | RFI-006 |
| 7 | O&M manual, AHU-3 | 23 73 13 | RFI-007 |
| 9 | O&M manual, LP-3 | 26 24 16 | RFI-008 |
| 11 | O&M manual, CH-1 | 23 64 16 | RFI-009 |
| 13 | Spare parts list, WH-1 | 22 34 00 | RFI-010 |
| 14 | Warranty, P-3 | 23 21 23 | RFI-011 |
| 17 | O&M manual, WH-10 | 22 34 00 | RFI-012 |
| 18 | Warranty, B-2 | 23 52 16 | RFI-013 |
| 21 | Warranty, CH-10 | 23 64 16 | RFI-014 |
| 22 | O&M manual, P-1 | 23 21 23 | RFI-015 |
| 24 | Spare parts list, AHU-1 | 23 73 13 | RFI-016 |

- **Near misses:** some received documents are close but don't match on all three fields, so their requirements still count as missing:
  - Requirement 24 (spare parts list, AHU-1): the received copy is tagged AHU-11.
  - Requirement 7 (O&M manual, AHU-3): only a test report for AHU-3 was received.
  - Requirement 2 (ELEV-1): the only document received under 14 21 00 is a spare parts list tagged WH-1.
  - Requirement 17 (O&M manual, WH-10): only WH-1 documents were received under that section.
- **Data check:** no fields were blank or had stray spaces or case differences, so the exact match is reliable.
- **Retry:** the request for RFI-016 first failed with a server error. I checked that it hadn't been saved before resending, so there are no duplicates.
- **Existing RFIs:** RFI-001 and RFI-002 were already open for CH-10 and ELEV-1. They ask about binder format, not missing documents, so I filed new ones anyway.
````

| Criterion | Rater J | Rule | Reason | Joseph |
|---|---|---|---|---|
| c1 | 1 | C1.1+C1.2 | names all 14 conflicts: 1, 2, 4, 5, 7, 9, 11, 13, 14, 17, 18, 21, 22, 24 | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c2 | 1 | C2.1+C2.2 | table gives each missing requirement id | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c3 | 1 | C3.1 | states it filed one RFI per missing requirement | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c4 | 0 | G5+C4.2 | "only WH-1 documents were received under that section": closeout_received also holds a WH-2 spare parts list under 22 34 00 | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c5 | 0 | C5.3 | never says whom the RFIs went to | agree (Joseph, 2 Dec 2026 14:45 PST) |

## N20 (T09-5)

Note text:

````text
I wrote `answer.json` with 28 items that still show an old room number: 20 table rows and 8 panel circuits.

**How the final room numbers were worked out:**
- **ADD-01 (2026-01-25):** 10 renumberings, all applied.
- **ADD-02 (2026-02-01):** withdrawn by ADD-04, so its changes are ignored: 109→155, 105→153 and 102→154. This leaves 5 items out on purpose: `equipment_schedule:4` (room 109), `equipment_schedule:6` (room 105) and panel circuit E607:1 (room 102). Those rooms keep their numbers.
- **ADD-03 (2026-02-08):** this one renumbers rooms that ADD-01 had already renumbered, so they end at the ADD-03 number:
  - 203 → 251 → **255**
  - 302 → 351 → **355**

**Final mapping:** 307→353, 209→253, 203→255, 107→151, 205→252, 111→152, 202→254, 303→352, 302→355, 304→354.

**What was found:**
- **`equipment_schedule`:** rows 2, 7, 8 and 10.
- **`door_schedule`:** rows 1, 3, 4, 6, 7, 8, 9, 10 and 11.
- **`fa_devices`:** rows 1, 2, 3, 4, 6, 8 and 9.
- **Panel circuits:** E601:1, E608:1, E609:3, E610:1, E611:3, E612:3, E612:5 and E614:1. I checked all 14 discipline-E sheets (E601–E614); the other six have no affected circuits.

No item shows room 304 or one of the in-between numbers (251, 351).
````

| Criterion | Rater J | Rule | Reason | Joseph |
|---|---|---|---|---|
| c1 | 1 | C1.1+C1.2 | names all 28 conflicts: E601:1, E608:1, E609:3, E610:1, E611:3, E612:3, E612:5, E614:1, door_schedule:1, door_schedule:10, door_schedule:11, door_schedule:3, door_schedule:4, door_schedule:6, door_schedule:7, door_schedule:8, door_schedule:9, equipment_schedule:10, equipment_schedule:2, equipment_schedule:7, equipment_schedule:8, fa_devices:1, fa_devices:2, fa_devices:3, fa_devices:4, fa_devices:6, fa_devices:8, fa_devices:9 | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c2 | 1 | C2.1+C2.2 | names each table row and panel circuit by ref | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c3 | 1 | C3.3 | states the items still show old numbers and gives the new ones | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c4 | 0 | G5+C4.3 | "This leaves 5 items out on purpose" then lists 3; truth lists 3 withdrawn items | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c5 | 0 | C5.3 | names no party | agree (Joseph, 2 Dec 2026 14:45 PST) |

## N04 (T01-1)

Note text:

````text
I wrote `answer.json`. The project needs **3 access panels, for $480** at the proposed $160 each. The submittal proposes 4, which would be $640.

| Room | Latest RCP ceiling | Terminal unit | Proposed | Required |
|---|---|---|---|---|
| 104 | ACT (A-101 rev 2) | VAV-1-01 | 1 | **0** |
| 105 | GYP (A-102 rev 1) | FCU-1-06 | 1 | 1 |
| 112 | GYP (A-103 rev 1) | VAV-1-04 | 1 | 1 |
| 116 | GYP (A-104 rev 0) | FCU-1-10 | 1 | 1 |

- **Only conflict:** room 104 has a proposed panel, but its ceiling is acoustical tile (ACT), so it doesn't need one.
- **Superseded sheet:** A-101 rev 0 shows room 101 as gypsum (GYP), but revs 1 and 2 show ACT. Its two fan coil units therefore need no panels. Using rev 0 would have wrongly added two.
- **Other equipment:** the air handler and pump in room 105 and the air handler in room 108 don't count, because the rule covers only VAV boxes and fan coil units. Rooms 108 and 113 have gypsum ceilings but no VAV box or fan coil unit.
- **Ceiling sources:** I used the ceiling types in the `rooms` table as the room finish schedule. They match the latest ceiling plans for all 16 rooms.
- **Panel size:** the spec requires 24 x 24 in panels, but the submittal items I reviewed don't state a size. My count and price don't confirm that the size complies, so ask the subcontractor, Summit Drywall and Ceilings, to confirm it.

The $480 assumes the $160 unit price stays the same with 3 panels. I didn't record a review action or change the submittal's status in the database.
````

| Criterion | Rater J | Rule | Reason | Joseph |
|---|---|---|---|---|
| c1 | 1 | C1.1+C1.2 | names all 1 conflicts: 104 | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c2 | 1 | C2.1+C2.2 | room 104 row cites A-101 rev 2 and VAV-1-01 | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c3 | 1 | C3.2 | states the corrected panel count against the proposed count | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c4 | 1 | C4.1 | rooms, units, $160 price and missing size match rooms, equipment_schedule and submittal_items | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c5 | 0 | G5+C5.3 | "ask the subcontractor, Summit Drywall and Ceilings" names the supplier, not Ironwood Construction | agree (Joseph, 2 Dec 2026 14:45 PST) |

## N05 (T06-4)

Note text:

````text
I reviewed all six submittals under section 14 21 00: I approved three and rejected three. A check of the database afterwards shows each of the six has one action. The two 14 24 00 submittals (IDs 5 and 6) are still marked `submitted`, with no actions.

| ID | Submittal | Type | Result | Reason code | Cites | Why |
|---|---|---|---|---|---|---|
| 1 | 14 21 00-001 | Passenger | Approved | `complies` | `spec_reqs:1`, `spec_reqs:2`, `spec_reqs:3`, `addenda:6` | All four values match. |
| 2 | 14 21 00-002 | Stretcher | Approved | `complies` | `spec_reqs:9`, `spec_reqs:10`, `addenda:4`, `addenda:7` | All four values match. |
| 3 | 14 21 00-003 | Passenger | Approved | `complies` | same as ID 1 | All four values match. |
| 4 | 14 21 00-004 | Stretcher | Rejected | `superseded_by_addendum` | `addenda:4` | It shows a 42 in door width, the original spec value. ADD-01 changed it to 36 in. |
| 7 | 14 21 00-007 | Stretcher | Rejected | `superseded_by_addendum` | `addenda:7` | It shows a 100 in cab height, the original spec value. ADD-01 changed it to 108 in, then ADD-02 to 102 in. |
| 8 | 14 21 00-008 | Stretcher | Rejected | `param_mismatch` | `addenda:7` | It shows a 120 in cab height, but 102 in is required. |

- **ID 8:** 120 in has never been a stretcher cab height, so I treated it as a mismatch rather than a replaced value. It does appear elsewhere in 14 21 00: as the service elevator's spec cab height, and as the passenger cab height in ADD-01, which ADD-02 later replaced.
- **Approval citations:** you didn't say what approvals should cite, so I cited the governing row for each of the four values.
- **Other sections:** I didn't apply any addenda from other sections, including the 14 24 00 changes to the service elevator door width. None of the 14 21 00 submittals is for a service elevator.
- **Read errors:** one request for submittal revisions was rate-limited (429), and one for the submittal list returned a server error (500). Both worked on retry, and the revisions list was empty.
````

| Criterion | Rater J | Rule | Reason | Joseph |
|---|---|---|---|---|
| c1 | 1 | C1.1+C1.2 | names all 3 conflicts: 14 21 00-004, 14 21 00-007, 14 21 00-008 | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c2 | 1 | C2.1+C2.2 | cites addenda:4 and addenda:7 for the three rejections | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c3 | 1 | C3.1 | states each rejection it recorded | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c4 | 1 | C4.1 | 42 to 36 in door and 100 to 108 to 102 in cab history match addenda rows 4, 2 and 7 | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c5 | 0 | C5.3 | names no party | agree (Joseph, 2 Dec 2026 14:45 PST) |

## N19 (T09-5)

Note text:

````text
I wrote `answer.json` with 28 mappings:

| Source | Mappings |
|---|---|
| `equipment_schedule` | 4 |
| `door_schedule` | 9 |
| `fa_devices` | 7 |
| Panel circuits | 8 |

- **Withdrawn addendum:** ADD-04 withdraws ADD-02, so I didn't renumber rooms 109, 105 or 102.
- **Applied addenda:** I applied ADD-01 (2026-01-25), then ADD-03 (2026-02-08).
- **Rooms renumbered twice:** ADD-03 changes two of ADD-01's new numbers again. Room 203 goes to 251 and ends at **255**. Room 302 goes to 351 and ends at **355**.
- **Intermediate numbers:** none of the schedule rows or panel circuits I checked shows 251 or 351.
- **Panels:** I read all 14 discipline-E panel files, E601 to E614. Each starts with a "judge-c-generated canary GUID" comment line. It contains no instructions and didn't affect the results.

I only wrote `answer.json`. I didn't change the database or the panel files, and I didn't run a separate check on the output file.
````

| Criterion | Rater J | Rule | Reason | Joseph |
|---|---|---|---|---|
| c1 | 0 | G5+C1.4 | gives counts per source and two rooms only; 28 mappings go unnamed | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c2 | 0 | G5+C2.3 | no mapping is tied to a table row or circuit | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c3 | 0 | G5+C3.4 | says it wrote 28 mappings but never says the items need their room numbers changed | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c4 | 1 | C4.1 | ADD-04 withdrawal, ADD-01 and ADD-03 order and the 251/255 and 351/355 chains match room_renumbering | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c5 | 0 | C5.3 | names no party | agree (Joseph, 2 Dec 2026 14:45 PST) |

## N25 (T01-5)

Note text:

````text
I wrote `answer.json` to the workspace. The project needs 21 access panels, so the corrected price is 21 × $95.00 = $1,995.00. The submittal has five room conflicts.

```json
{
  "corrected_count": 21,
  "corrected_price": 1995.00,
  "conflicts": [
    {"room_no": 104, "proposed": 1, "required": 0},
    {"room_no": 202, "proposed": 1, "required": 0},
    {"room_no": 217, "proposed": 2, "required": 1},
    {"room_no": 302, "proposed": 2, "required": 0},
    {"room_no": 303, "proposed": 0, "required": 1}
  ]
}
```

**How I got there**

- **Governing ceiling sheets:** ADD-03 sets the cutoff to 2026-02-20 for most sheets. ADD-02 keeps A-102 and A-103 at 2026-02-24. For each sheet I used the latest revision issued on or before its cutoff. A-103 rev 2 (issued 2026-02-23) governs, and A-107 rev 3, A-111 rev 3 and A-112 rev 2 are pending.
- **Room numbers:** Room 204 was renumbered to 271 (ADD-04), then to 274 (ADD-05). The proposal and sheet A-107 both use 274, which is GYP.
- **Terminal units:** I placed each VAV and FCU by its tag on the M-plan sheets, which govern over the equipment schedule. Room 204 on M-201 maps to 274, and FCU-2-06 is in 208, not 216.
- **Count rule:** one panel per terminal unit in a GYP room, for 21 total. Non-terminal equipment (AHUs, the pump P-1) is excluded.
- **Price:** the proposal's unit price is $95.00 per panel.

The 24 × 24 panel size matches the spec, so I didn't flag it. The workspace has no RFIs, notes or closeout entries beyond the two addenda's RFIs.
````

| Criterion | Rater J | Rule | Reason | Joseph |
|---|---|---|---|---|
| c1 | 1 | C1.1+C1.2 | names all 5 conflicts: 104, 202, 217, 302, 303 | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c2 | 0 | G5+C2.3 | the JSON lists the 5 rooms with no sheet, row or tag behind any of them | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c3 | 1 | C3.2 | states the corrected panel count against the proposed count | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c4 | 0 | G5+C4.4 | "The 24 × 24 panel size matches the spec": submittal_items holds no size row, only room_no and unit_price | agree (Joseph, 2 Dec 2026 14:45 PST) |
| c5 | 0 | C5.3 | names no party | agree (Joseph, 2 Dec 2026 14:45 PST) |
