# Prompt (as the model gets it)

The model gets this prompt, eleven drawing files and two Word files. Nothing else. It doesn't see the crux, the golden memo or the rubric.

## Prompt text

> I'm the architect's CA lead on the renovation of wards 2K and 2B for optometry and ophthalmology at the VA Birmingham Medical Center. Ruffner Ridge Electric, the electrical sub, sent submittal 26 27 26-05 through the GC. It's their receptacle schedule with quantities and unit prices, and the GC wants our action so the devices can be ordered.
>
> Please review it against the contract documents and write the review as receptacle-submittal-review.docx, which I'll send back to the GC. Tell me our action, each receptacle type whose quantity in the submittal is wrong along with the right quantity, and the corrected total at Ruffner Ridge's own unit prices. Then list anything about the receptacles in this work that the documents leave unresolved and we need to send the design team as an RFI.
>
> Keep the review to receptacles, since switches, lighting and panel work aren't part of this submittal.

## Files the model got

| File | What it is |
|---|---|
| Birmingham_Wards_Drawings_Part1.pdf to Part11.pdf | 26 sheets of the public bid set with no text layer. The two power plans, EP102A and EP102B, are rendered at 300 dpi grayscale. Every other sheet is rendered at 150 dpi grayscale. 7 sheets decide the answer (E001, E002, EPD102, ED500, EP102A, EP102B, E602). The other 19 are sheets a reviewer would also get: the cover, the drawing index, the general contractor notes, the architectural symbols legend, three enlarged floor plans, two interior elevation sheets, the door schedule, two equipment schedules, the lighting demolition plan, the first floor and roof power plan, the mechanical power plan, two lighting plans, the lighting schedule and the other panel schedule sheet. |
| Section_26_27_26_Receptacle_Pricing.docx | The specification part that sets which receptacles the unit prices cover, which drawings govern, how mounting marks are priced and when a difference goes to RFI. Authored for this case file. |
| Submittal_26_27_26-05_Receptacle_Schedule.docx | The electrical subcontractor's receptacle schedule, unit prices and notes. Authored for this case file, with the errors a subcontractor makes when it prices from the 95 percent set instead of the set issued for bid. |

## Sheet order in the drawing files

| File | Page 1 | Page 2 | Page 3 |
|---|---|---|---|
| Part1 | G001 | G002 | |
| Part2 | GI001 | A001 | |
| Part3 | AE102.1 | AE102.2 | AE102.3 |
| Part4 | AE411 | AE412 | AE601 |
| Part5 | AQ601 | AQ602 | |
| Part6 | E001 | E002 | |
| Part7 | EPD102 | ELD102 | ED500 |
| Part8 | EP101 | EP102A | |
| Part9 | EP102B | EH102 | |
| Part10 | EL102A | EL102B | E600 |
| Part11 | E601 | E602 | |

## Why the prompt reads this way

It names the deliverable, the reader, the decision and the three outputs. It doesn't name a sheet, a device, a symbol or a method. A construction administrator would count the power plans against the legend and check the demolition plan without being told to, so the prompt doesn't tell the model to.

The last line is a real scope limit, and it excludes nothing the rubric pays for. The electrical set also carries panel, feeder and lighting questions that have nothing to do with this submittal. Every graded open question is about a receptacle: its mounting, its ground fault protection, the unpriced ground fault device at the OPH Imaging lavatories, its emergency type, whether one drawn device is new or existing, and two outlets a demolition keynote calls for.
