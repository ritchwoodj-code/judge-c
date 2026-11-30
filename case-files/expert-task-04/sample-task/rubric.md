# Rubric

The grader reads `grader/rubric.json`, and `process/make-tables.mjs` wrote this table from it. It holds 14 rows and 21 points. Each row compares one field with one value. The grader ignores case and outer spaces, and it reads an underscore as a space.

| Row | Field | Expected value | Weight | Governing source | Nearest wrong answer |
| --- | --- | --- | --- | --- | --- |
| R1 | new_plunger_car | D | 2 | A-102 hoistway note 11; P00005 answer 2.a | E: the submittal, taken from A-302 section 1 as drawn |
| R2 | a302_section1_left_car | E | 2 | the section 2 mark sits on the left car of A-302 section 1; A-102 cuts section 2 through E | D: left assumed to be D |
| R3 | a302_section1_new_plunger_drawn_on | E | 2 | A-302 section 1 leader on the left car | D: the note is read and the drawing is not |
| R4 | existing_sump_car | E | 2 | A-102 plan 1 draws the existing sump in the E hoistway | D: M-102 letters trusted |
| R5 | m102_north_car | E | 2 | M-102 plan 1, the north car at grid 7 is lettered E | D: letters assumed to match A-102 |
| R6 | a102_north_car | D | 1 | A-102 plan 1 | E |
| R7 | e602_car_d_pit_circuit | PP-1 | 1 | E-602 panel schedule circuit 1 | PP-3: hoistway lights |
| R8 | ep103_car_d_pit_circuit | PP-3 | 1 | EP103 plan 1 | PP-1: copied from the schedule |
| R9 | ep105_section1_car_e_circuit | PP-3 | 2 | EP105 section 1: grid 6 is E and reads PP-3 | PP-9: left or right car misidentified |
| R10 | ep103_car_e_pit_circuit | PP-9 | 1 | EP103 plan 1 | PP-3: copied from EP105 |
| R11 | new_car_d_unit_stands_where | old E unit | 2 | ED103: P22-2 west; EP103: D west | old D unit: the submittal |
| R12 | pump_unit_type | either | 1 | P00005 answer 8.a | submersible: 14 24 00 2.16 alone |
| R13 | car_buffers | new | 1 | P00005 answer 9.a | existing: A-102 hoistway note 13 |
| R14 | jambs_and_sills | new | 1 | P00005 answer 14.a | existing: A-201 |
