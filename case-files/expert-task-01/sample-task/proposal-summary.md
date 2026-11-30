# What the GC proposal claims

The proposal is one sheet, Access panels, in `GC-access-panel-proposal.xlsx`. I wrote it to behave like a real general contractor who priced off the schedule instead of the drawings. Every planted error is one a GC actually makes that way.

## Header

- Priced from the bid documents issued with Addendum 01 (06/29/2026), terminal units as listed on the air terminal unit schedule.
- Hard ceiling rooms (gypsum board): L212, L220, L222, L222A, L224, L227, L230. All other rooms are 2x2 lay-in acoustical tile, no access panel required.
- Access panel: 24 x 24 flush access panel in gypsum board ceiling, furnished and installed, $465.00 each.

## Lines

46 lines. Lines 1 to 44 are one per new terminal unit, tagged the way the M601 schedule tags them (TU-C_1 to TU-C_18, TU-D_1 to TU-D_6, TU-E_1 to TU-E_20), with the schedule's room served. Lines 45 and 46 are extra panels.

The GC's rule: put a panel at every unit whose schedule room is on the hard-ceiling list, plus one at each AP symbol it saw on the ceiling plans.

| Line | Unit | Room (schedule) | Ceiling claimed | Panel | Price |
|---|---|---|---|---|---|
| 1 | TU-C_1 | L230 | Gypsum board (hard) | Yes | $465.00 |
| 14 | TU-C_14 | L227, L227G | Gypsum board (hard) | Yes | $465.00 |
| 19 | TU-D_1 | L222A | Gypsum board (hard) | Yes | $465.00 |
| 20 | TU-D_2 | L222 | Gypsum board (hard) | Yes | $465.00 |
| 21 | TU-D_3 | L224 | Gypsum board (hard) | Yes | $465.00 |
| 23 | TU-D_5 | L220 | Gypsum board (hard) | Yes | $465.00 |
| 24 | TU-D_6 | L212 | Gypsum board (hard) | Yes | $465.00 |
| 45 | Extra (AP on RCP) | C2-1 | Access panel shown on RCP | Yes | $465.00 |
| 46 | Extra (AP on RCP) | C2-5 | Access panel shown on RCP | Yes | $465.00 |
| | **Proposal total** | | | **9** | **$4,185.00** |

The other 37 lines claim 2x2 lay-in ACT and no panel, at $0.

## What's actually wrong with it

| Planted error | Lines | What the drawings show |
|---|---|---|
| Ceiling taken from the room list, not the ceiling at the unit | 19, 21, 24 | TU-D_1, TU-D_3 and TU-D_6 sit over gasketed 2x2 lay-in tile. No panel. |
| Room called hard because part of it is | 14 | TU-C_14 (plan tag TU-P_14) sits on the tile field inside the Nurse Station soffit ring, clear of the gypsum. No panel. |
| Wireless access points counted as access panels | 45, 46 | The circled AP is a ceiling-mount wireless access point on the GI001 legend. No unit is there. |
| Schedule tags used throughout | 1 to 18 | The plans tag these units TU-P_1 to TU-P_18. No plan shows a TU-C tag. |

Three lines are right: TU-D_2, TU-D_5 and TU-C_1 each sit under gypsum board with an AP24 panel already drawn at the unit. So the corrected answer is 3 panels at $465.00, or $1,395.00, which is $2,790.00 under the proposal.

The planted errors turned out to be the easy part. Every valid test run caught TU-D_1, TU-D_3, TU-D_6 and both extra lines, and two of three also cleared TU-C_14. The hard part is what the proposal inherits by copying the schedule: room numbers that don't match where the plans put the units. See `crux.md`.
