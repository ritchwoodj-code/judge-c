# Prompt (as the model gets it)

The model gets this prompt, six drawing files and two Word files. Nothing else. It doesn't see the crux, the golden memo or the rubric.

## Prompt text

> I'm the CA for the architect on the BLM Cahuilla Ranger Station Replacement. Tamarisk Point Security Systems, the security integrator, sent its access control door device schedule and price, TPS-0614, through the general contractor. The GC wants it back so the integrator can order devices.
>
> Please review it against the contract documents and put your review in access-device-submittal-review.docx, which I'll return to the GC under our transmittal. Tell me whether we can approve the schedule as submitted, what the integrator should be furnishing at each listed door, and what the device price comes to at Tamarisk Point's own unit prices for what they should be furnishing. Then list anything the documents leave unresolved that we need to send the design team as an RFI.
>
> Keep the review to the doors listed in TPS-0614.

## Files the model got

| File | What it is |
|---|---|
| Cahuilla_Drawings_Part1.pdf to Part6.pdf | 26 sheets of the public bid set, rendered at 150 dpi grayscale with no text layer. 9 sheets decide the answer (A-101, A-102, A-601, A-602, E-001, E-101, T-001, TY101, T-502). The other 17 are sheets a reviewer would also get: the cover, the sheet index, the life safety plan, general architectural notes and accessories, an elevation sheet, the enlarged restroom plan, the window schedule, the furniture plan, the fire alarm plan, plumbing, mechanical, the mechanical power plan, the telecom site and floor plans, the enlarged telecom room and the first telecom detail sheet. |
| Section_28_13_00_Access_Control_Devices.docx | The specification section that sets the integrator's scope and how door devices are counted. Authored for this case file. |
| Submittal_TPS-0614_Access_Device_Schedule.docx | The integrator's door device schedule, unit prices and notes. Authored for this case file, with the errors an integrator makes when it prices from the hardware set notes instead of the security plan. |

## Sheet order in the drawing files

| File | Page 1 | Page 2 | Page 3 | Page 4 | Page 5 |
|---|---|---|---|---|---|
| Part1 | G-001 | G-002 | G-101 | A-001 | |
| Part2 | A-002 | A-101 | A-102 | A-201 | |
| Part3 | A-401 | A-601 | A-602 | A-603 | |
| Part4 | I-101 | F-101 | P-101 | M-101 | |
| Part5 | E-001 | E-101 | E-102 | T-001 | TS101 |
| Part6 | T-101 | TY101 | T-401 | T-501 | T-502 |

## Why the prompt reads this way

It names the deliverable, the reader, the decision and the three outputs. It doesn't name a sheet, a door, a symbol or a method. It asks for the furnishing at each listed door because the review has to return the devices door by door, but it doesn't say where to find them. A construction administrator would check each listed door on the security plan without being told to, so the prompt doesn't tell the model to.

The last line is a real scope limit. The security plan also draws door position switches at overhead doors 107B, 107C and 127C and at door 108A, none of which TPS-0614 lists. Those switches don't belong in the corrected count or price.
