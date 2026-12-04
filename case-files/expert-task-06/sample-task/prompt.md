# Prompt (as the model gets it)

The model gets this prompt, six drawing files and two Word files. Nothing else. It sees only the prompt text below. It doesn't see the file tables or notes on this page, the crux, the golden memo or the rubric.

## Prompt text

> I'm the CA for the architect on the locker room repair in Building 27 at Defense Supply Center Columbus. Hollins Ridge Fire Protection sent its sprinkler head submittal, 21 13 13-004, through the general contractor with head quantities and installed unit prices. The GC can't order heads until we act on it.
>
> Please review it against the contract set and put your review in head-submittal-review.docx, which I'll return to the GC under our transmittal. Tell me our action on the submittal, which heads need to be concealed pendents, and what the total comes to at Hollins Ridge's unit prices once it's corrected. Then list every question the documents leave open that we need to send the design team as an RFI.
>
> Keep the review to the spaces this contract renovates, and leave out the rooms it doesn't touch.

## Files the model got

| File | What it is |
|---|---|
| Bldg27_Drawings_Part1.pdf to Part6.pdf | 29 sheets of the public bid set, rendered at 150 dpi grayscale with no text layer. 13 sheets decide the answer (A-001, A-106, A-108, I-102, FP001, FH101, FP101, FP102, FP103, MH102, MP701, ED102, EP205). The other 16 are sheets a reviewer would also get: the cover, other architectural plans and details, an interiors sheet, other fire protection sheets, other mechanical and electrical plans, and the fire alarm general sheet. |
| Section_21_13_13_Sprinkler_Head_Selection.docx | The project specification supplement that sets head type and K-factor. Authored for this case file. |
| Submittal_21_13_13-004_Sprinkler_Heads.docx | The subcontractor's head schedule and its basis notes. Authored for this case file, with the errors a subcontractor makes when it prices from the plan symbols. |

## Sheet order in the drawing files

| File | Page 1 | Page 2 | Page 3 | Page 4 | Page 5 |
|---|---|---|---|---|---|
| Part1 | G-001 | A-001 | A-101 | A-104 | A-106 |
| Part2 | A-107 | A-108 | A-501 | I-101 | I-102 |
| Part3 | FP001 | FP100 | FD101 | FH101 | |
| Part4 | FP101 | FP102 | FP103 | FP104 | FP501 |
| Part5 | M-001 | MH101 | MH102 | MH103 | MP701 |
| Part6 | ED101 | ED102 | EP202 | EP205 | FA001 |

## Why the prompt reads this way

It names the deliverable, the reader, the decision and the three outputs. It doesn't name a sheet, a room, a head or a method. A construction administrator would place each drawn head on the ceiling plan without being told to, so the prompt doesn't tell the model to.

The last line is a real scope limit, drawn where the contract draws it. Electrical Closet 1207 is renovated (new wall, extended gypsum ceiling, relocated panels) but has no new head drawn, so it's in scope. The fire protection plans also draw showers, saunas and two restrooms that the contract doesn't touch, with existing piping and no new heads. Questions about those rooms don't belong in this review, and the rubric's one deduction checks that the model keeps them out.
