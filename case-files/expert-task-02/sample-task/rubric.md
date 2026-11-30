# Rubric

The grader reads `grader/rubric.json`, and `process/make-tables.mjs` wrote this file from it. It holds 20 rows and 45 points. The 12 number rows hold 34 points, and the 8 question rows hold 11 points.

| Row | Field | Expected value | Weight | Governing source | Nearest wrong answer |
| --- | --- | --- | --- | --- | --- |
| H1 | base_total_usd | 132799 | 6 | PI-07 items 1 to 7 and quote unit prices | 134511: shaft detectors kept in base; 139135: elevator relays kept in base; 133327: BB116 relays counted on both sheets; 133088: kitchen wall relay counted on both sheets; 141081: quote accepted |
| N1 | qty_line_1 | 125 | 4 | PI-07 items 1, 4, 5 | 133: eight shaft detectors kept; 140: quoted; 134: Building 204 door detectors left in line 1 |
| N2 | qty_line_2 | 55 | 4 | PI-07 item 4 | 46: Building 204 openings missed, also the quoted figure; 54: half opening at the left edge of 204-FA101-K missed; 16: Building 202 closers only |
| N3 | qty_line_3 | 65 | 4 | PI-07 items 1, 6 | 63: two detectors east of Stair 7 moved to line 4; 81: quoted; 67: E1-176 or 3C300 leadered note missed |
| N4 | qty_line_4 | 40 | 4 | PI-07 item 6 | 42: two detectors east of Stair 7 included; 38: E1-176 or 3C300 leadered note missed; 36: asterisk notes only |
| N5 | qty_line_5 | 13 | 3 | PI-07 items 3, 7 | 16: BB116 trio counted twice; 49: elevator relays kept; 52: every drawn plain AR, the quoted figure; 6: BC154 and BC106 moved to the elevator trade without a keynote |
| N6 | qty_line_6 | 26 | 2 | PI-07 item 1 | 29: quoted; 20: Building 163 only; 52: plain relays counted |
| N7 | qty_line_7 | 6 | 2 | PI-07 item 3 | 7: kitchen wall relay counted on AB and BC, the quoted figure; 4: Building 163 only |
| N8 | qty_line_8 | 3 | 1 | PI-07 item 1 | 2: quoted |
| N9 | qty_line_9 | 20 | 1 | PI-07 item 1 | 16: attic 3D300 missed, the quoted figure |
| N10 | qty_alternate | 8 | 2 | PI-07 item 5 with keynote FA04 | 4: Building 163 only; 16: heat detectors, not in the quote, added |
| N11 | qty_elevator_contractor | 36 | 1 | PI-07 item 7 with keynotes FA15, FA16 | 32: BD110 missed; 43: BC154 and BC106 added |
| Q3 | open_questions | Attic 3D300 draws 6 in-duct detectors and 4 remote test switches. Which detectors lack a test station? | 3 | 202-FA102-D and 28 31 00 2.9.A.3: 28 31 00 2.9.A.3 Provide remote indicator lamps, key test stations and identification nameplates ... for all duct detectors. | a general statement that test switches are missing |
| Q6 | open_questions | Electrical Room BC154 beside elevators P-11 and P-12 draws 3 plain relays with no keynote. What do they control? | 2 | 163-FA100-BC and 163-FA100-BCD: FA16 (163-FA100-BCD) IN ELEVATOR MACHINE ROOM, PROVIDE ADDRESSABLE RELAYS FOR PRIMARY RECALL, ALTERNATE RECALL, FIREMAN'S HAT, AND SHUNT TRIP. | moves the relays to the elevator trade without asking |
| Q7 | open_questions | Mech Room BB113 draws 3 fan shutdown relays for 2 in-duct detectors. What does the third control? | 1 | 163-FA100-BC and PI-07 item 8: PI-07 item 8: A room that draws some but not all of the companion devices, or more of them than it has devices, is an open question. | names BA108B instead |
| Q8 | open_questions | Kitchen F104 draws a kitchen hood relay with no FA18 tag and 202-FA101-AF has no FA18 row. Does FA18 apply? | 2 | 202-FA101-AF and 202-FA101-EE: FA18 (202-FA101-EE) ADDRESSABLE RELAY FOR KITCHEN HOOD SUPPRESSION SYSTEM TO TIE INTO NEW FIRE ALARM SYSTEM. | names the Building 163 kitchens only |
| Q9a | open_questions | FA04 lets the 163-FA105 shaft detectors at S-3/S-4 and P-1/P-2 be omitted if no sprinkler is present; the sheet prints FULLY SPRINKLERED. Do they stay? | 1 | 163-FA105 and 163-FA105 title block: FA04 SMOKE AND HEAT DETECTION AT TOP OF ELEVATOR SHAFT MAY BE OMITTED IF NO SPRINKLER IS PRESENT. | names the 163-FA105 shaft detectors but not the sprinkler condition |
| Q9b | open_questions | FA04 lets the Area F shaft detectors by H.A.C. F218 be omitted if no sprinkler is present; 202-FA102-AF prints FULLY SPRINKLERED. Do they stay? | 0.5 | 202-FA102-AF and 202-FA102-AF title block: FA04 SMOKE AND HEAT DETECTION AT TOP OF ELEVATOR SHAFT MAY BE OMITTED IF NO SPRINKLER IS PRESENT. | names the Area F shaft detectors but not the sprinkler condition |
| Q9c | open_questions | FA04 lets the Area C shaft detectors by C258/C259 be omitted if no sprinkler is present; 202-FA102-C prints FULLY SPRINKLERED. Do they stay? | 0.5 | 202-FA102-C and 202-FA102-C title block: FA04 SMOKE AND HEAT DETECTION AT TOP OF ELEVATOR SHAFT MAY BE OMITTED IF NO SPRINKLER IS PRESENT. | names the Area C shaft detectors but not the sprinkler condition |
| Q11 | open_questions | Mechanical Room BA108B draws 3 in-duct detectors and 2 fan shutdown relays. Which detector lacks a relay? | 1 | 163-FA100-ABD and PI-07 item 8: PI-07 item 8: A room that draws some but not all of the companion devices, or more of them than it has devices, is an open question. | names BB113 instead |

## How the grader matches

A number row passes when the field equals the expected value exactly.

A question row passes when one `open_questions` entry matches every pattern in its row below. The grader joins the entry's five text fields for the first pattern column, and it ignores case. Each entry can satisfy one row at most, and the grader picks the best assignment.

The grader tests the `question_all_of` patterns against the `question` field alone. So a paragraph number cited in `sheet_b` can't supply a count.

| Row | Patterns that must all match the joined fields | Patterns that must match the question field (question_all_of) |
| --- | --- | --- |
| Q3 | `3D300` and `RTS\|test (switch\|station)` and `\b(4\|four)\b` | none |
| Q6 | `BC-?154` and `relay\|\bAR\b` and `keynote\|FA-?1[56]\|function\|control\|recall\|shunt\|purpose\|elevator\|P-1[12]` | none |
| Q7 | `BB-?113` and `relay\|AR.?S` | `\b(3\|three\|third\|extra\|surplus)\b` |
| Q8 | `F-?104` and `FA-?18\|keynote` and `relay\|AR.?K\|hood` | none |
| Q9a | `163-?FA105\|building 163\|\bS-?[34]\b\|\bP-?[12]\b` and `FA-?04\|shaft\|hoistway` and `sprinkler` | none |
| Q9b | `202-?FA102-?AF\|\barea F\b\|F-?218` and `FA-?04\|shaft\|hoistway` and `sprinkler` | none |
| Q9c | `202-?FA102-?C\b\|\barea C\b\|C-?25[89]` and `FA-?04\|shaft\|hoistway` and `sprinkler` | none |
| Q11 | `BA-?108B` and `relay\|AR.?S` | `(^\|[^0-9])[23]([^0-9]\|$)\|two\|three\|missing\|lack\|short` |
