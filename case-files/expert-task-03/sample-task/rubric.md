# Rubric

The grader reads `grader/rubric.json`, and `process/make-tables.mjs` wrote this table from it. It holds 16 rows and 24 points. Each row compares one field with one value. Number rows take a number or a number in quotes, and the tolerance is 0. For text rows the grader ignores case and extra spaces, and it reads `_` as a space.

| Row | Field | Expected value | Weight | Governing source | Nearest wrong answer | Why someone gives it |
| --- | --- | --- | --- | --- | --- | --- |
| R1 | fa_b28_4_hold_open_devices | 0 | 2 | FA-B28-4, copy with revision 1 dated 2/11/2021: no MH drawn | 6 | earlier copy with an empty revision schedule |
| R2 | fa_b28_1_existing_hold_open_devices | 8 | 2 | FA-B28-1 symbols, FA-001 legend: gray MH, two at each of four pairs | 10 | the two black MH at corridor CG-19 counted |
| R3 | fa_b33_1_new_hold_open_devices | 2 | 2 | FA-B33-1 symbols, FA-001 legend: two black MH | 0 | keynote FA201 taken to mean existing |
| R4 | fa_b4_1_hold_open_devices | 5 | 1 | FA-B4-1: two MH at the pair, one at each of three single doors | 2 | only the pair counted |
| R5 | fa_b29_3_hold_open_devices | 0 | 2 | FA-B29-3: keynote FA201 and no MH drawn | 2 | keynote taken as a pair of devices |
| R6 | door_28_sd13_drawn_swing | same | 2 | A_B28-1 at 28-SD13: both leaves on the west side of the wall | opposite | A-600 frame type HM-3 (A-841 double egress) trusted |
| R7 | door_29_sd1_drawn_swing | opposite | 1 | A_B29-1 at 29-SD1: one leaf on each side of the wall | same | leaves misread |
| R8 | set_26_holders_per_opening | 1 | 1 | 08 71 00 set 26: 1 Magnetic Holder EM 504-24120 | 2 | two MH drawn at set 26 doors copied |
| R9 | set_25_holders_total | 12 | 2 | 08 71 00 set 25: 2 Magnetic Holder; six doors in its heading; Opening List agrees | 10 | a door in the heading missed |
| R10 | door_1_fd4_priority_hardware_set | 17 | 1 | 08 71 00 set 17: Doors: 1-FD4 Priority, 4-FD1, 28-SD25 | 18 | Opening List trusted |
| R11 | door_29_fd32_exit_devices | 1 | 2 | Amendment 0001: Door 29-FD-32 is to receive hardware set #22; set 22: 1 Exit Device | 2 | set for a pair assumed |
| R12 | door_28_fd28_plan_bid_priority | base bid | 1 | A_B28-4 callout at 28-FD28: BASE BID | alt. bid 3 | A-600 trusted |
| R13 | door_1_sd5_work | no work | 1 | Amendment 0001: No work required on these doors per VA Amarillo. | verify hold-open devices | FA-B1-3 keynote FA201 trusted |
| R14 | new_holder_conduit | depends on door and location | 1 | Amendment 0001: This will depend on the door and location. | concealed | FA-001 general note 9 trusted |
| R15 | door_28_fd9_kick_plate_width_in | 39 | 2 | A-600: 6 ft 8 in pair; set 26: KO050 10" x 1" LDW; 2.2.H: 1 inch on pairs | 38 | 2 inches deducted, as in set 25 |
| R16 | wall_holder_mounting | flush | 1 | 08 71 00 2.2.M.1: Wall magnetic door holders shall be flush mounted. | surface | FA-DET-1 detail 6 cover read as surface |
