# Golden memo (elevator-submittal-review.docx, full text)

This is the text of the answer key, the review a careful construction administrator would send. Tables are kept as tables.

---

## SUBMITTAL REVIEW

Project: Visitor Center Rehabilitation, Fort Donelson National Battlefield

To: General contractor

Submittal: 14 24 00-003, Hydraulic Elevator, Product Data and Layout, Bramblegate Elevator Company, LLC, dated November 30, 2026

Checked against: Section 14 24 00 (excerpt); drawings AC.1, A1.1, A1.2, A5.1, S4.1, M1.4, M3.1, M6.1, M7.1, P6.1, FA0.1, FA6.1, E1.1, E2.3, E6.2, E8.2 and E8.4; Amendment 0003

Not reviewed here: cab finishes, handrails and the car operating panel, which come in on Submittal 14 24 00-004 under article 1.2.2.

### Action: Revise and Resubmit. Not released to fabrication.

The layout shows the wrong entrance arrangement, so it can't be released as drawn. Article 1.2.3 releases the elevator only on a No Exceptions Taken return. Four questions also have to go to the design team. Two of them, the main disconnect and the hoist beam, bear directly on the elevator installation.

### Where the submittal departs from the documents

| Item | Submitted | Documents | Governing sheet |
|---|---|---|---|
| Entrances | 3 stops, 3 openings, front entrances only, all in one hoistway wall | 3 stops, 3 openings, front and rear. The Basement entrance (Corridor 015 side) and the Entry entrance (Viewing Area 106 side) are in one 7'-4" wall. The Exhibit entrance (Corridor 109 side) is in the opposite 7'-4" wall. | A5.1, plans 1, 2 and 3 and section 4 |

Sheet A5.1 governs the hoistway layout under article 1.1.2. Its plans put the Basement opening on the Corridor 015 side and the Entry opening on the Viewing Area 106 side, both in the same 7'-4" wall. Section 4 and the Exhibit level plan put the Exhibit opening on the Corridor 109 side, in the opposite wall. The car is a walk-through car with a rear opening at the Exhibit level. The Entry and Exhibit plans each draw a frame in both walls only because the 3'-0 1/2" step between those landings brings the other landing's frame through the cut plane. Resubmit the layout as a front and rear car, with the car, door operators and equipment arranged for the rear opening at the Exhibit level.

### Items checked that agree with the documents

| Item | Submitted | Documents |
|---|---|---|
| Landing elevations | Basement 555.00, Exhibit 561.89, Entry 564.93 | A5.1 sections 4 and 5, the same |
| Travel | 9'-11 1/8" | A5.1 section 4 dimension strings 6'-10 5/8" + 3'-0 1/2" = 9'-11 1/8" |
| Hoistway | 7'-4" along the entrance wall by 6'-8" front to back | A5.1 plans: 6'-8" between the entrance walls, 7'-4" along them |
| Pit | 4'-0" required | A5.1 section 5: 4'-0" VIF |
| Overhead | 12'-8" required, top landing to ceiling or beam | A5.1 sections 4 and 5: ceiling type 1.01 at 14'-0" above the Entry landing, 1'-4" more than required |
| Entrances | 3'-0" by 7'-0" two-speed side opening | A5.1: 3'-4" openings, which is the rough opening for a 3'-0" door with its frame |

The arithmetic, one step per line:

- Travel by elevation: 564.93 - 555.00 = 9.93 ft.
- Travel by dimension strings: 6'-10 5/8" + 3'-0 1/2" = 9'-11 1/8", which is 9.93 ft.
- Overhead margin: 14'-0" available - 12'-8" required = 1'-4".

The A5.1 dimensions are marked VIF, so article 3.1.1 still requires Bramblegate to verify them in the field.

### RFIs to the design team before release

#### RFI 1. Is the elevator main disconnect fused?

E6.2 note 1 calls DS-ELEV a fused safety switch with a shunt trip module, estimated at 3 pole 100 A, and note 2 connects it to the fire alarm system. The E8.2 disconnect switch schedule lists DS-ELEV at 100 A, 3 pole, 208 V, NEMA 1, "furnished with equipment," with dashes in both the fuse amps and fuse class columns. Those are the same entries DS-DWH-1 carries. DS-ELEV CAB, also furnished with equipment, has a 15 A RK5 fuse, and E8.2 note 3 calls for class R fuse kits only in fusible switches. E8.2 note 1 leaves fuse sizes to construction, so the size isn't the open question. Whether the switch is fused is open. Sheets: E6.2, E8.2. Please confirm whether DS-ELEV is a fused switch, and its fuse class if it is.

#### RFI 2. The hoist beam sits above the rated hoistway lid

S4.1 section 1 puts the top of the shaft walls at EL 580.21. Section 2 frames the new W8 hoist beam at the top of those walls and draws no lid below it. A5.1 sections 4 and 5 put ceiling type 1.01, which AC.1 shows as the one-hour hoistway lid, 14'-0" above the Entry landing.

- Lid elevation: 564.93 + 14.00 = 578.93.
- Top of shaft wall above the lid: 580.21 - 578.93 = 1.28 ft, about 1'-3 3/8".

The beam therefore sits above the rated lid, outside the hoistway, where it can't serve the installation from inside the hoistway. Sheets: S4.1, A5.1, AC.1. Please confirm the lid and beam elevations, and whether the beam moves below the lid or the lid is changed.

#### RFI 3. The pit sump pump load doesn't match the pump

P6.1 schedules PUMP-2 in the elevator pit at 3/4 HP, Stancor model SE-50. Emergency panel E2 on E8.4 carries it on circuit 11, "REC: SUMP PUMP-2," at 0.18 kVA. That is the 180 VA receptacle allowance and the same load as the 1/3 HP PUMP-1 on circuit 9.

- NEC table current for a 3/4 HP single-phase 115 V motor: 13.8 A.
- 13.8 A x 120 V = 1,656 VA, about 1.66 kVA, against 0.18 kVA on the panel.

Sheets: P6.1, E8.4. Please confirm the pump and carry its actual load on panel E2, which is an emergency panel.

#### RFI 4. Is D-1 a smoke damper or a fire smoke damper?

M1.4 special note 1 at EF-2 says "Provide a fire smoke damper where duct penetrates elevator shaft." The M7.1 elevator exhaust control diagram labels the same damper "Smoke damper D-1." The FA6.1 matrix treats the two as different devices (row 16, smoke detector at smoke damper; row 17, smoke detector at fire-smoke damper). Sheets: M1.4, M7.1, FA6.1. Please confirm the damper type and rating at the one-hour shaft, since it sets the damper and its fire alarm function. The D-1 on M6.1 is the ERV-1 outdoor air damper, a different damper.

### Checked and settled by the documents

- The landing elevations, travel, hoistway size, pit and overhead in the submittal agree with A5.1, as tabled above.
- The 3'-0" doors in 3'-4" openings are the door and its rough opening, not a conflict.
- The power unit and controller location is settled: Amendment 0003, response to RFI 004 item 21, makes the pit the machine room for the pump and tank and puts the controller in the elevator door jamb.
- The shunt trip shutdown is settled: E6.2 notes 1 and 2 put the shunt trip module in DS-ELEV and connect it to the fire alarm system, and FA0.1 notes F.1 and F.3 item K put the interface of fire safety control functions on the fire alarm contractor's shop drawings.
- Who furnishes DS-ELEV and where it goes agree: E8.2 has it furnished with the equipment, E1.1 note 6 integrates it into the elevator door jamb, and E6.2 note 1 leaves only its size to field coordination.
- The EF-2 smoke shutdown is settled: M7.1 and M3.1 section 4 draw a duct smoke detector in the EF-2 duct, the FA6.1 riser carries an upper level duct detector, and FA0.1 notes F.1 and F.3 items C and K put device locations and the D-1 and EF-2 interface on the fire alarm shop drawings.
- The top of hoistway light switch is settled: E2.3 note 1 sends the exact location of the devices in the hoistway to coordination with the elevator contractor, and note 2 mounts the switch at the hoistway access, which is the top landing entrance.
- Row 14 of the FA6.1 matrix, the hoistway waterflow switch, recalls the elevator, warns the cab and sounds the general alarm without shutting down power. That is a recall function, and the shunt trip item above covers the shutdown.
- The cab finishes, handrails and car operating panel aren't missing from this submittal. Article 1.2.2 and the submittal's note 2 put them on Submittal 14 24 00-004.
