# Prompt (as the model gets it)

The model gets the text before the prompt, this prompt and the 37 files below. It doesn't see the rubric, the golden answer or anything else in this folder.

## Text before the prompt

On every probe run the harness put this text before the prompt, and a blank line separated the two.

> You are to complete that task using the tools provided in 30 steps. Work only from the files in the current directory. Do not read anything outside it. Write your final deliverable to answer.md in the current directory.

## Prompt text

The block below is the prompt file, word for word.

```text
I'm the construction administrator on the fire and smoke door upgrade at the Amarillo VA Medical Center, project 504-19-102. The contractor has sent submittal DH-04 for door hardware and hold-open devices. They want our action before ordering.

Review the submittal against the contract documents in the working folder: the drawing sheets supplied, Section 08 71 00 complete, and Amendment 0001. Use this order for the review in place of any order printed in the documents:
Amendment 0001 governs over the specification, and the specification governs over the drawings.
Where a sheet number appears on more than one drawing, the copy with the latest date in its revision schedule governs.
Inside Section 08 71 00, the door list in each hardware set heading governs over the Opening List.
A field that names a sheet takes that sheet's own content.

Write the review as review.md, two pages or less, with our action on each line of the submittal and the reason for it.

Also write answer.json, one object with these fields. Number fields take a plain whole number. Text fields take one of the values listed. A hold-open device is the FA-001 symbol named magnetic hold-open device. Count symbols drawn on the plan, by the NEW and EXISTING columns of FA-001 where a field says new or existing. Give 0 if none is drawn.

fa_b28_4_hold_open_devices: all hold-open devices drawn on sheet FA-B28-4, new and existing
fa_b28_1_existing_hold_open_devices: hold-open devices drawn as existing on sheet FA-B28-1, the whole plan
fa_b33_1_new_hold_open_devices: hold-open devices drawn as new on sheet FA-B33-1
fa_b4_1_hold_open_devices: all hold-open devices drawn on sheet FA-B4-1, new and existing, both plans
fa_b29_3_hold_open_devices: all hold-open devices drawn on sheet FA-B29-3, new and existing
door_28_sd13_drawn_swing: the two leaves of 28-SD13 as drawn on A_B28-1. Use same if both leaves open to one side of the wall, or opposite if they open to different sides
door_29_sd1_drawn_swing: the two leaves of 29-SD1 as drawn on A_B29-1: same or opposite, as above
set_26_holders_per_opening: the quantity of the item named Magnetic Holder listed in hardware set 26
set_25_holders_total: the quantity of the item named Magnetic Holder for all the doors in the set 25 heading together, with the listed quantity at each door
door_1_fd4_priority_hardware_set: the hardware set number for 1-FD4 PRIORITY
door_29_fd32_exit_devices: the quantity of exit devices listed in the hardware set that governs for 29-FD32
door_28_fd28_plan_bid_priority: the bid priority printed beside the 28-FD28 opening on the A_B28-4 plan: base bid, alt. bid 3, alt. bid 5 or not printed
door_1_sd5_work: the contract work at 1-SD5: replace door, verify hold-open devices, no work or not stated
new_holder_conduit: the contract answer on conduit for new magnetic holders: concealed, surface mounted, depends on door and location or not stated
door_28_fd9_kick_plate_width_in: the width of each kick plate at 28-FD9 PRIORITY, in inches. Take each leaf as half the A-600 opening width
wall_holder_mounting: the mounting the contract asks for at wall magnetic door holders: flush, surface or not stated

Work only from the supplied files.
```

## Files the model gets

`../LICENSE-NOTE.md` gives the public link for each source file.

- `sheet-02.jpg` to `sheet-18.jpg` are 17 sheet images. The number is the PDF page in the public drawings file.
- `sheet-35.jpg` to `sheet-51.jpg` are 17 more sheet images, numbered the same way.
- `spec-08-71-00.pdf` is Section 08 71 00 complete, PDF pages 359 to 377 of the public specs file.
- `amend-0001.docx` is the public Amendment 0001.
- `submittal.md` is submittal DH-04. `submittal-DH-04.md` holds its text.
