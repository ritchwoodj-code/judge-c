# Prompt (as the model gets it)

The model gets the text before the prompt, this prompt and the 50 files below. It doesn't see the rubric, the golden answer or anything else in this folder.

## Text before the prompt

On every probe run the harness put this text before the prompt, and a blank line separated the two.

> You are to complete that task using the tools provided in 30 steps. Work only from the files in the current directory. Do not read anything outside it. Write your final deliverable to answer.md in the current directory.

## Prompt text

The block below is the prompt, word for word.

```text
I'm the architect's construction administrator on the elevator replacement at the Saginaw VA Medical Center. The elevator contractor has sent submittal ES-03, the car schedule for cars D and E in Building 22, and wants our action before ordering the plunger and starting pit work.

Review the submittal against the contract documents in the working folder: the drawing sheets, Section 14 24 00 through article 2.32, the first RFI answers and VA response P00005. Write the review as review.md, two pages or less, with the correct entry for each line, our action, and the questions the documents leave for the Contracting Officer.

Also write answer.json, one object of text fields. Car fields take D or E. Circuit fields take the circuit as printed, such as PP-5.
new_plunger_car: the car the contract documents give the new plunger
a302_section1_left_car: the car on the left side of A-302 section 1
a302_section1_new_plunger_drawn_on: the car A-302 section 1 draws the new plunger on
existing_sump_car: the car, by the A-102 letters, whose physical pit holds the existing sump
a102_north_car: the letter A-102 plan 1 puts on the north car
m102_north_car: the letter M-102 plan 1 puts on the north car, at grid 7
Pit circuit fields mean the pit light and receptacle circuit, not the sump pump.
e602_car_d_pit_circuit: the circuit E-602 lists for the car D pit
ep103_car_d_pit_circuit, ep103_car_e_pit_circuit: the circuit EP103 plan 1 draws at each pit
ep105_section1_car_e_circuit: the circuit EP105 section 1 draws at car E
new_car_d_unit_stands_where: old D unit or old E unit, comparing EP103 with ED103
pump_unit_type: submersible, dry or either
car_buffers, jambs_and_sills: new or existing

Work only from the supplied files.
```

## Files the model got

| Files | Count | What they are |
|---|---|---|
| Drawing sheets | 11 | AD102, A-102, A-201, A-202, A-302, FA101, M-102, ED103, EP103, EP105 and E-602, one image per sheet |
| Section 14 24 00 | 31 | PDF pages 320 to 350 of the public specifications, through article 2.32 |
| First RFI answers | 3 | PDF pages 1 to 3 |
| VA response P00005 | 4 | PDF pages 1 to 4 |
| Submittal ES-03 | 1 | `car-schedule-ES-03.md`, which AI agents drafted for this task under Joseph Ritchwood's direction. See `submittal-ES-03.md`. |
| Total | 50 | |

This folder ships the submittal text only. `../LICENSE-NOTE.md` tells a reader where to download the public files.
