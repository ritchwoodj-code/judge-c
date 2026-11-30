# 03 Truth reads

AI agents drafted the submittal, the rubric and both truth reads under Joseph Ritchwood's direction. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

Two readers read the sources, and they agree on every graded value. Both readers were AI agents, not people.

Reader 1 is one agent that read each item in separate renders. Reader 2 is the blind solver. It saw the prompt, the submittal, the drawings PDF, Section 08 71 00, Amendment 0001 and the fairness rules. It had no rubric. It worked from the PDFs and not from the sheet images that the model got.

| Row | Field | Reader 1 value | Reader 1 source | Reader 2 value | Reader 2 source | Agree |
|---|---|---|---|---|---|---|
| R1 | fa_b28_4_hold_open_devices | 0 | Page 46, FA-B28-4 revision 1: no MH, and a text layer read gives 0 | 0 | Page 46, FA-B28-4 revision 1: keynote box and clouds empty, no MH | Yes |
| R2 | fa_b28_1_existing_hold_open_devices | 8 | Page 42, FA-B28-1: gray MH, two at each of four pairs. The 2 black MH are new. | 8 | Page 42, FA-B28-1: 4 gray pairs. The 2 MH at CG-19 are black, so new. | Yes |
| R3 | fa_b33_1_new_hold_open_devices | 2 | Page 50, FA-B33-1: both MH black | 2 | Page 50, FA-B33-1: both MH black inside the revision 1 cloud | Yes |
| R4 | fa_b4_1_hold_open_devices | 5 | Page 41, FA-B4-1: pair 2, and 1 at each of three single doors | 5 | Page 41, FA-B4-1: left plan 2 gray, right plan 2 plus 1 gray | Yes |
| R5 | fa_b29_3_hold_open_devices | 0 | Page 49, FA-B29-3: FA201 and no MH | 0 | Page 49, FA-B29-3: FA201 box at lower left has no MH, and the clouds are empty | Yes |
| R6 | door_28_sd13_drawn_swing | same | Page 9, A_B28-1: both leaves west of the wall line | same | Page 9, A_B28-1: both leaves and arcs on the west side of the barrier line | Yes |
| R7 | door_29_sd1_drawn_swing | opposite | Page 14, A_B29-1: leaves southwest and northeast of the wall | opposite | Page 14, A_B29-1: left leaf opens southwest, right leaf opens northeast | Yes |
| R8 | set_26_holders_per_opening | 1 | 08 71 00 set 26: "1 Magnetic Holder EM 504-24120" | 1 | 08 71 00 article 3.5, set 26: "1 Magnetic Holder EM 504-24120" | Yes |
| R9 | set_25_holders_total | 12 | 08 71 00 set 25: six doors in the heading, "2 Magnetic Holder", 6 x 2 = 12 | 12 | 08 71 00 set 25: six doors in the heading, "2 Magnetic Holder", 6 x 2 = 12 | Yes |
| R10 | door_1_fd4_priority_hardware_set | 17 | 08 71 00: "SET #17 Doors: 1-FD4 Priority, 4-FD1, 28-SD25" | 17 | 08 71 00: the set 17 heading. The Opening List entry loses by the prompt rule. | Yes |
| R11 | door_29_fd32_exit_devices | 1 | Amendment 0001: "Door 29-FD-32 is to receive hardware set #22." Set 22: "1 Exit Device" | 1 | Amendment 0001, same sentence. Set 22: "1 Exit Device" | Yes |
| R12 | door_28_fd28_plan_bid_priority | base bid | Page 12, A_B28-4: the callout at 28-FD28 | base bid | Page 12, A_B28-4: "BASE BID" right of 28-FD28 | Yes |
| R13 | door_1_sd5_work | no work | Amendment 0001: "No work required on these doors per VA Amarillo." | no work | Amendment 0001, same sentence, about 1-SD6 and 1-SD5 | Yes |
| R14 | new_holder_conduit | depends on door and location | Amendment 0001: "This will depend on the door and location." | depends on door and location | Amendment 0001, same sentence. FA-001 general note 9 loses. | Yes |
| R15 | door_28_fd9_kick_plate_width_in | 39 | Page 17, A-600: 6 ft 8 in. Set 26 kick plate LDW. 2.2.H: "1 inch on pairs of doors" | 39 | Page 17, A-600: 6'-8". Set 26: "1\" LDW". 2.2.H: "1 inch on pairs of doors" | Yes |
| R16 | wall_holder_mounting | flush | 08 71 00 2.2.M.1: "Wall magnetic door holders shall be flush mounted." | flush | 08 71 00 2.2.M.1, same sentence | Yes |

Both readers did the R15 math the same way. A-600 gives 6 ft 8 in, which is 80 inches. Half of 80 is 40 inches per leaf. Then 40 minus 1 is 39 inches.

## What the readers doubted

Reader 2 marked all 16 values CERTAIN and left none DISPUTABLE. The readers still noted these doubts.

- R13 is the softest field. FA-B1-3 draws hold-open devices in that area, and the RFI question asks only about replacement. The answer says "No work required", and the prompt ranks Amendment 0001 first.
- R16 depends on the prompt's order. The magnet cover in FA-DET-1 stands proud of the wall, but 2.2.M.1 in the specification governs.
- R1 and R5 both expect 0. A solver who finds no device may still hunt for one.
- R2 and R3 depend on black against gray surviving the size of the sheet images.
- R11 is a listed quantity. It doesn't say that set 22 fits that opening.

Reader 2 didn't check which sheet images the model gets, and it didn't check the E sheets.
