# Rubric

The grader reads `grader/rubric.json`, and `process/make-tables.mjs` wrote this table from it. It holds 18 rows and 25 points. Each row compares one field with one value. Number rows take a number or a number in quotes. The tolerance is 1 for kPa and kg, and 0.1 for L/s, psi and gpm. For text rows the grader ignores case and extra spaces, and it reads `_` as a space.

| Row | Field | Expected value | Weight | Governing source | Nearest wrong answer | Why someone gives it |
| --- | --- | --- | --- | --- | --- | --- |
| R1 | fire_pump_flow_at_150_percent_lps | 94.6 | 1 | 21 30 13 2.4.A.1 and 21 30 16 2.4.A.1: capacity of 1000 gpm, 150% of the rated flow | 63.1 | rated flow converted |
| R2 | minimum_net_pressure_at_150_percent_kpa | 560 | 2 | 21 30 13 2.4.A.1 and 21 30 16 2.4.A.1: rated net pressure of 125 psi, not less than 65% | 493 | 65% of the FX602 set point |
| R3 | electric_pump_submitted_net_pressure_at_150_percent_kpa | 547 | 2 | Submittal table A, 340.7 m3/h row, 183 ft | 723 | 125% row read |
| R4 | diesel_pump_submitted_net_pressure_at_150_percent_psi | 82.1 | 2 | Submittal table B, 1500 gpm row, discharge 607 kPa less suction 41 kPa | 88 | discharge pressure used as net |
| R5 | jockey_pump_start_kpa | 827 | 1 | FX602, 03-B-B01-JP-001: START: 120 PSIG | 745 | GC501 temporary setup |
| R6 | jockey_pump_stop_kpa | 862 | 1 | FX602, 03-B-B01-JP-001: STOP POINT: 125 PSIG | 820 | GC501 temporary setup |
| R7 | electric_pump_start_kpa | 758 | 1 | 21 30 13 2.4.A.3: 10 psi below jockey pump start pressure; FX602 SET POINT: 110 PSIG agrees | 793 | 10 psi below the jockey stop |
| R8 | diesel_pump_start_kpa | 689 | 1 | 21 30 16 2.4.A.3: 10 psi below the electric-driven fire pump start pressure; FX603 SET POINT: 100 PSIG agrees | 758 | 10 psi below the jockey start |
| R9 | psv_004_set_point_kpa | 1034 | 1 | FX602, 03-B-B01-PSV-004: SET POINT: 150 PSIG | 965 | PSV-005 read |
| R10 | psv_007_set_point_kpa | 689 | 1 | FX602, 03-B-B01-PSV-007: SET POINT: 100 PSIG | 965 | PSV-005 read |
| R11 | psv_006_drawn_as | air release valve | 2 | FX602 symbol at PSV-006; F-001 VALVES AND PIPNG SYMBOLS | pressure relief valve | tag prefix trusted |
| R12 | psv_004_outlet_runs_to | sanitary sewer | 2 | FX602: PSV-004 to (A-A), (A-A) to the drain, TO SANITARY SEWER | storm water retention pond | grouped with the 6 inch relief valves |
| R13 | diesel_sensing_line_upstream_valve | FCV-001 | 2 | FX603: the 1/2 inch line joins the 8 inch discharge just past FCV-001 | HV-006 | the next 8 inch valve, past the joint |
| R14 | diesel_engine_cooling | radiator | 2 | 21 30 16 2.4.B.3: closed circuit, cooled with radiator and engine driven fan; governs over FX603 | raw water | FX603 loop trusted |
| R15 | jockey_controller_minimum_run_timer | not allowed | 1 | 21 30 13 2.9.C: No minimum run timer is allowed. | required | 21 30 13 2.5.C fire pump controller rule |
| R16 | jockey_pump_submitted_flow_gpm | 57.1 | 1 | Submittal line 7: 3.6 L/s | 60 | scheduled flow copied |
| R17 | electric_pump_design_load_kg | 907 | 1 | S-001 DESIGN DATA: ELECTRIC PUMP = 2000 LB. | 1361 | diesel line read |
| R18 | fire_pump_sizing_demand | sprinkler only | 1 | Amendment 0003, question 26: sized only for the sprinkler system demand | sprinkler and standpipe | the question taken as the answer |
