# Prompt (as the model gets it)

The model gets this prompt, seven drawing files and two Word files. Nothing else. It doesn't see the crux, the golden memo or the rubric.

## Prompt text

> I'm the CA for the architect on the visitor center rehabilitation at Fort Donelson National Battlefield. Bramblegate Elevator sent submittal 14 24 00-003, the product data and layout for the hydraulic elevator, through the general contractor. The GC wants it back this week so the elevator can be released to fabrication.
>
> Please review it against the contract documents and put your review in elevator-submittal-review.docx, addressed to the GC. Give our action on the submittal, and explain each place the submittal departs from the documents, with the sheet that governs. Then list every question the documents leave open at the elevator and its hoistway that the design team has to answer by RFI, with the sheets involved.
>
> Keep the review to the elevator and its hoistway; the cab finishes and car operating panel come in on a separate submittal.

## Files the model got

| File | What it is |
|---|---|
| FODO_VC_Drawings_Part1.pdf to Part7.pdf | 32 sheets of the public bid set, rendered at 150 dpi grayscale with no text layer. Nine sheets decide the graded answer (AC.1, A5.1, S4.1, M1.4, M7.1, P6.1, E6.2, E8.2, E8.4). A1.1 and A1.2 support the entrance answer with the room names. The other 21 are sheets a reviewer would also get: the cover sheet, the code sheet, the upper level plan, the existing and new structural plan, the basement ductwork plan, the mechanical sections, the controls sheet, the basement plumbing plan, the plumbing details, the basement sprinkler plan, the fire alarm general sheet, the three fire alarm floor plans, the fire alarm riser and matrix, the electrical legend, the basement and upper level power plans, the basement and upper level lighting plans and the normal power panelboard schedules. |
| Section_14_24_00_Hydraulic_Elevator.docx | An excerpt of the elevator specification section: what the elevator is, what the submittal must show and when the elevator is released. Authored for this case file. |
| Submittal_14_24_00-003_Elevator_Product_Data_and_Layout.docx | The elevator installer's product data and layout. Authored for this case file, with the error an installer makes when it lays out a standard front-opening car without reading the elevator plans. |

## Sheet order in the drawing files

| File | Page 1 | Page 2 | Page 3 | Page 4 | Page 5 |
|---|---|---|---|---|---|
| Part1 | G1 | G3 | AC.1 | A1.1 | |
| Part2 | A1.2 | A1.3 | A5.1 | S1.1 | S4.1 |
| Part3 | M1.1 | M1.4 | M3.1 | M6.1 | M7.1 |
| Part4 | P1.1 | P4.1 | P6.1 | FP1.1 | FA0.1 |
| Part5 | FA1.1 | FA1.2 | FA1.3 | FA6.1 | E0.1 |
| Part6 | E1.1 | E1.3 | E2.1 | E2.3 | E6.2 |
| Part7 | E8.2 | E8.3 | E8.4 | | |

## Why the prompt reads this way

It names the deliverable, the reader, the decision and the three outputs. It doesn't name a sheet, a level, a trade or a method. A construction administrator would check the layout against the elevator plans and then look through the other disciplines for anything at the hoistway that isn't settled, so the prompt doesn't tell the model to do either.

The last line is a real scope limit. Questions about the building away from the elevator don't belong in this review, and the cab finishes and car operating panel aren't part of this submittal.
