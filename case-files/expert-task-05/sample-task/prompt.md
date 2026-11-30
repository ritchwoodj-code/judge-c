# Prompt (as the model gets it)

The model gets the text before the prompt, this prompt and the 40 files below. It doesn't see the rubric, the golden answer or anything else in this folder.

## Text before the prompt

On every probe run the harness put this text before the prompt, and a blank line separated the two.

> You are to complete that task using the tools provided in 30 steps. Work only from the files in the current directory. Do not read anything outside it. Write your final deliverable to answer.md in the current directory.

## Prompt text

The block below is the prompt file, word for word.

```text
I'm the construction administrator on the fire pump replacement at the Altoona VA Medical Center, Building 3. The contractor has sent submittal FP-07 for the electric fire pump, diesel fire pump and jockey pump. They want our action before ordering.

Review the submittal against the contract documents in the working folder: sheets GC501, S-001, F-001, FX101, FX602, FX603 and FX604, Sections 21 30 13 and 21 30 16 complete, and Amendment 0003. For this review, Amendment 0003 governs over the specifications, and the specifications govern over the drawings.

Write the review as review.md, two pages or less, with our action on each line of the submittal and the reason for it.

Also write answer.json, one object with these fields. Number fields take a plain number with no unit. Text fields take one of the values listed.

fire_pump_flow_at_150_percent_lps: 150 percent of the specified rated flow, in L/s, one decimal
minimum_net_pressure_at_150_percent_kpa: the lowest net pressure the specification accepts at that flow, in kPa, whole number
electric_pump_submitted_net_pressure_at_150_percent_kpa: the net pressure in submittal table A at 150 percent of the specified rated flow, in kPa, whole number
diesel_pump_submitted_net_pressure_at_150_percent_psi: the net pressure in submittal table B at 150 percent of the specified rated flow, in psi, one decimal
jockey_pump_start_kpa, jockey_pump_stop_kpa: the contract start and stop pressures for the permanent jockey pump, in kPa, whole numbers
electric_pump_start_kpa, diesel_pump_start_kpa: the contract start pressures for the permanent fire pumps, in kPa, whole numbers
psv_004_set_point_kpa, psv_007_set_point_kpa: the set point of each valve as printed on FX602, in kPa, whole numbers
psv_006_drawn_as: the F-001 valve symbol drawn at PSV-006 on FX602. Use the F-001 name in full: air release valve, alarm check valve, ball valve, ball drip valve, check valve, float valve, indicating butterfly valve, non-indicating valve, OS&Y valve, pressure regulator, solenoid valve, pressure relief valve or three way valve
psv_004_outlet_runs_to: where FX602 sends the outlet of PSV-004: sanitary sewer, storm water retention pond, water reservoir or site fire water distribution
diesel_sensing_line_upstream_valve: on FX603, the diesel controller pressure sensing line joins the 8 inch pump discharge line. Give the tag of the nearest valve in that 8 inch line on the pump side of the joint, as printed, such as HV-001
diesel_engine_cooling: the contract engine cooling, after the order of documents above: radiator, raw water or not stated
jockey_controller_minimum_run_timer: required, optional or not allowed
jockey_pump_submitted_flow_gpm: the flow of the jockey pump on submittal line 7, in gpm, one decimal
electric_pump_design_load_kg: the electric pump dead load the structure is designed for, in kg, whole number
fire_pump_sizing_demand: the demand the VA sized the fire pumps for: sprinkler only, standpipe only or sprinkler and standpipe

Pressures are gauge pressures unless marked net. Net pressure is discharge pressure less suction pressure. Use these factors, and round only the final value:
1 psi = 6.89476 kPa
1 kPa = 0.145038 psi
1 ft of water = 2.98907 kPa
1 gpm = 0.0630902 L/s
1 L/s = 15.8503 gpm
1 gpm = 0.227125 m3/h
1 lb = 0.453592 kg
A kPa or kg value within 1 of ours is accepted, and an L/s, psi or gpm value within 0.1.

Work only from the supplied files.
```

## Files the model gets

`../LICENSE-NOTE.md` gives the public link for each source file.

- `sheet-03.jpg`, `sheet-04.jpg`, `sheet-11.jpg`, `sheet-16.jpg`, `sheet-20.jpg`, `sheet-21.jpg` and `sheet-22.jpg` are 7 sheet images. The number is the PDF page in the public drawings file.
- `spec-450.jpg` to `spec-460.jpg` are 11 page images of Section 21 30 13, complete. The number is the PDF page in the public specs file.
- `spec-461.jpg` to `spec-473.jpg` are 13 page images of Section 21 30 16, complete, numbered the same way.
- `amendment-0003-1.jpg` to `amendment-0003-8.jpg` are the 8 pages of the public Amendment 0003.
- `submittal.md` is submittal FP-07. `submittal-FP-07.md` holds its text.
