# Rater J, rubric v1 to v2: every changed call

The blind v2 pass and the v1 grades agree on 114 of 120 calls for c1, c2 and c4. Five of the 6 differences come from the v2 room-by-room source in C2.1, so `rater-j-v2.json` takes them. The sixth is a miss in the blind pass, so the v1 call stays.

## How the v2 grades were made

Claude, the build agent, applied rule set v2 ([../rules/joseph-rule-set-v2.md](../rules/joseph-rule-set-v2.md)) to all 40 notes in 5 batches of 8. Each batch read only the rules, the note and the note's entry in `irr/sample/packets-v2.json`, including the task data block. No batch opened a grade file, so the pass in [rater-j-v2-blind.json](rater-j-v2-blind.json) was made blind to v1.

The build agent then compared every c1, c2 and c4 call with [rater-j.json](rater-j.json). A changed call goes into `rater-j-v2.json` only when a named v2 rule explains it. Any other change keeps the v1 call, which Joseph spot-checked. No v2 rule touches c3 or c5, so those calls carry forward unchanged.

## Changed by a v2 rule: 5 calls, taken into rater-j-v2.json

| Note | Crit | v1 | v2 | Why it changed |
|---|---|---|---|---|
| N03 | c2 | 0 | 1 | The JSON gives each room with its proposed and required counts. v1 found no sheet, row or tag. v2's C2.1 counts a room-by-room breakdown as a source. |
| N10 | c2 | 0 | 1 | Each conflict gives the room, the counts and a reason such as "the ceiling is ACT". v1 found no sheet, row or tag. v2's C2.1 counts the breakdown. |
| N22 | c2 | 0 | 1 | Room 104 is "a VAV on an ACT ceiling", proposed 1, required 0. v1 found no sheet, row or tag. v2's C2.1 counts the room and the value the conflict turns on. |
| N24 | c2 | 0 | 1 | The table gives each room, its counts and the reason. Rooms 109 and 306 say only "Both units are above an open ceiling." v2's C2.1 counts the breakdown. |
| N25 | c2 | 0 | 1 | The JSON gives each room with its proposed and required counts. v2's C2.1 counts the breakdown. |

Joseph's 3 Dec ruling named N38, a room breakdown without the table name. The build agent read the same clause as reaching these 5 notes, and asked Joseph. On 3 Dec 2026, Joseph ruled that his room-breakdown ruling reaches all 5. Three of them reverse v1 calls Joseph agreed with on 2 Dec in [joseph-spotcheck.md](joseph-spotcheck.md): N03 c2, N22 c2 and N25 c2. His 3 Dec ruling supersedes those 3 calls.

## Kept from v1: 1 call

| Note | Crit | v1 | Blind v2 | Why v1 stays |
|---|---|---|---|---|
| N25 | c4 | 0 | 1 | The note says "The 24 × 24 panel size matches the spec," and `submittal_items` holds no size row. C4.4, unchanged in v2, fails a compliance claim that no data row supports. The blind pass listed the claims it checked and left this one out. |

## Calls the blind pass matched

The blind pass reached the same value as v1 on every other c1, c2 and c4 call. That includes every v1 zero outside the 6 above, such as N18 c4, N19 c1 and c2, N20 c4, N27 c2, N34 c4 and N35 c4.
