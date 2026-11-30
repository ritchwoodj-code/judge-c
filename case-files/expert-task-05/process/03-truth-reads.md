# 03 Truth reads

AI agents drafted the submittal, the rubric and both truth reads under Joseph Ritchwood's direction. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

Two readers read the sources, and they agree on all 18 graded values. Both readers were AI agents, not people.

Reader 1 is one agent that read each item twice. For most rows it read the text layer and then the rendered page. For R11 to R13 no text read exists. There, read 1 was a sheet overview or FX604, and read 2 was a crop.

Reader 2 is the blind solver. It had the prompt, the submittal, the drawings, the specs, the 4 amendments, the fairness rules and section 05 of the author's candidate list. It opened no key file.

| Row | Field | Reader 1 value | Reader 1 source | Reader 2 value | Reader 2 source | Agree |
|---|---|---|---|---|---|---|
| R1 | fire_pump_flow_at_150_percent_lps | 94.6 | 21 30 13 2.4.A.1 and 21 30 16 2.4.A.1: "capacity of 1000 gpm", "150% of the rated flow capacity" | 94.6 | Same paragraphs: "capacity of 1000 gpm" | Yes |
| R2 | minimum_net_pressure_at_150_percent_kpa | 560 | 21 30 13 2.4.A.1 and 21 30 16 2.4.A.1: "rated net pressure of 125 psi", "not less than 65%" | 560 | Same paragraphs, same words | Yes |
| R3 | electric_pump_submitted_net_pressure_at_150_percent_kpa | 547 | Submittal table A: 340.7 m3/h, 183 ft | 547 | Submittal table A: 340.7 row, 183 ft | Yes |
| R4 | diesel_pump_submitted_net_pressure_at_150_percent_psi | 82.1 | Submittal table B: 1500 gpm, discharge 607, suction 41 | 82.1 | Submittal table B: 1500 gpm, 607 less 41 | Yes |
| R5 | jockey_pump_start_kpa | 827 | FX602, 03-B-B01-JP-001: "START: 120 PSIG" | 827 | FX602 header, JP-001: "START: 120 PSIG" | Yes |
| R6 | jockey_pump_stop_kpa | 862 | FX602, 03-B-B01-JP-001: "STOP POINT: 125 PSIG" | 862 | FX602: "STOP POINT: 125 PSIG" | Yes |
| R7 | electric_pump_start_kpa | 758 | 21 30 13 2.4.A.3: "10 psi (69 kPa) below jockey pump start pressure". FX602 "SET POINT: 110 PSIG" agrees. | 758 | 21 30 13 2.4.A.3, same words. FX602 "SET POINT: 110 PSIG" agrees. | Yes |
| R8 | diesel_pump_start_kpa | 689 | 21 30 16 2.4.A.3: "10 psi (69 kPa) below the electric-driven fire pump start pressure". FX603 "SET POINT: 100 PSIG" agrees. | 689 | 21 30 16 2.4.A.3, same words. FX603 "SET POINT: 100 PSIG" agrees. | Yes |
| R9 | psv_004_set_point_kpa | 1034 | FX602, 03-B-B01-PSV-004: "SET POINT: 150 PSIG" | 1034 | FX602, JP-001 outlet pressure relief valve: "SET POINT: 150 PSIG" | Yes |
| R10 | psv_007_set_point_kpa | 689 | FX602, 03-B-B01-PSV-007: "SET POINT: 100 PSIG" | 689 | FX602, EFP-001 casing pressure relief valve: "SET POINT: 100 PSIG" | Yes |
| R11 | psv_006_drawn_as | air release valve | F-001 "AIR RELEASE VALVE": a diamond between two bars. FX602 draws it at PSV-006, turned 90 degrees. | air release valve | FX602 at EFP-001: a diamond with a bar at each point. F-001 "AIR RELEASE VALVE" is the same symbol. | Yes |
| R12 | psv_004_outlet_runs_to | sanitary sewer | FX602: the outlet runs to "(A-A)", then to the drain and "TO SANITARY SEWER". FX604 agrees. | sanitary sewer | FX602: the outlet ends at "(A-A)", which drops in the drain to "TO SANITARY SEWER". FX604 agrees. | Yes |
| R13 | diesel_sensing_line_upstream_valve | FCV-001 | FX603: the line from FCV-003A meets the 8 inch line between FCV-001 and HV-006 | FCV-001 | FX603: the line tees into the 8 inch line right of FCV-001 and left of HV-006 | Yes |
| R14 | diesel_engine_cooling | radiator | 21 30 16 2.4.B.3: "closed circuit, cooled with radiator and engine driven fan". The FX603 water loop loses. | radiator | 21 30 16 2.4.B.3, same words. FX603 draws raw water, and the specification governs. | Yes |
| R15 | jockey_controller_minimum_run_timer | not allowed | 21 30 13 2.9.C: "No minimum run timer is allowed." | not allowed | 21 30 13 2.9.C, same sentence. Article 2.5.C is about the fire pump controller. | Yes |
| R16 | jockey_pump_submitted_flow_gpm | 57.1 | Submittal line 7: 3.6 L/s | 57.1 | Submittal line 7: 3.6 L/s | Yes |
| R17 | electric_pump_design_load_kg | 907 | S-001 DESIGN DATA: "ELECTRIC PUMP = 2000 LB." | 907 | S-001 Design Data 1: "ELECTRIC PUMP = 2000 LB." | Yes |
| R18 | fire_pump_sizing_demand | sprinkler only | Amendment 0003 question 26: "sized only for the sprinkler system demand" | sprinkler only | Amendment 0003 question 26, same words, and "The fire pumps were designed to provide appropriate sprinkler flow" | Yes |

R3, R4 and R16 come from the authored submittal. So on those rows both readers did the math on numbers that AI agents drafted.

## The math

- R1: 1000 x 1.5 = 1500 gpm. Then 1500 x 0.0630902 = 94.64 L/s, which rounds to 94.6.
- R2: 125 x 0.65 = 81.25 psi. Then 81.25 x 6.89476 = 560.2 kPa, which rounds to 560.
- R3: 1500 x 0.227125 = 340.7 m3/h. That row gives 183 ft. Then 183 x 2.98907 = 547.0 kPa, which rounds to 547.
- R4: 607 - 41 = 566 kPa. Then 566 x 0.145038 = 82.09 psi, which rounds to 82.1.
- R5: 120 x 6.89476 = 827.4 kPa, which rounds to 827.
- R6: 125 x 6.89476 = 861.8 kPa, which rounds to 862.
- R7: 120 - 10 = 110 psi. Then 110 x 6.89476 = 758.4 kPa, which rounds to 758.
- R8: 110 - 10 = 100 psi. Then 100 x 6.89476 = 689.5 kPa. The exact product is 689.476, which rounds to 689.
- R9: 150 x 6.89476 = 1034.2 kPa, which rounds to 1034.
- R10: 100 x 6.89476 = 689.476 kPa, which rounds to 689.
- R16: 3.6 x 15.8503 = 57.06 gpm, which rounds to 57.1.
- R17: 2000 x 0.453592 = 907.2 kg, which rounds to 907.

## What limits Reader 2

Reader 2 wasn't blind to everything. The candidate list it read printed the 1000 gpm, 125 psi, 150% and 65% values, and the 110 and 100 psig set points. The list also printed the sprinkler-only answer, and it gave JP-001 the wrong 93 and 104 psi. Reader 2 flagged that error.

Reader 2 marked R10 and R14 LIKELY and the other 16 rows CERTAIN. It marked none DISPUTABLE. On R10 it noted that a casing relief at 100 psig looks low for this pump. On R14 it noted that FX603 keyed note 2 could be read as adding to the specification.

Reader 2 read the revision 1 wording. Nobody ran a separate blind solve of revision 2.
