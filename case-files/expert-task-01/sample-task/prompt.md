# Prompt (as the model gets it)

The model gets this prompt, the drawings and the proposal workbook. Nothing else. It doesn't see the crux, the golden memo or the rubric.

## Prompt text

> I'm the VA's construction administrator on the Renovate Building 204 Cath Lab II project at the Mountain Home VA Medical Center, project 621-22-121. The general contractor has sent its ceiling access panel proposal for the new terminal units, GC-access-panel-proposal.xlsx, and before we accept it I need it checked against the bid documents in the attached files. I'll forward your review-memo.docx to the contracting officer's representative.
>
> Please write review-memo.docx covering three things. First, every proposal line that disagrees with the drawings, giving the unit, what the proposal says and what the drawings show. Second, the corrected number of access panels and the corrected price at the proposal's unit price. Third, the open items we need to resolve with the designer before the proposal can be accepted.
>
> This review covers ceiling access panels for the new terminal units only.

## Files the model got

| File | What it is |
|---|---|
| Cath_Lab_II_Bid_Drawings_Part1.pdf to Part7.pdf | 32 sheets of the public Addendum 01 bid set, rendered at 150 dpi grayscale with no text layer. 19 sheets decide the answer (GI001, GI101, GI102, GI110, AE112, AE112.1 to AE112.5, M001, MH102.1 to MH102.5, M601 to M603). The other 13 are ordinary distractors a reviewer would also get: other architectural plans, electrical, plumbing, demolition and details. |
| Addendum_02_Summary.pdf | The public Addendum 02 summary, as text. |
| GC-access-panel-proposal.xlsx | The general contractor's proposal. I wrote it, with errors a real GC makes when it prices off the schedule. See `proposal-summary.md`. |

This public folder holds only the workbook. `../LICENSE-NOTE.md` gives the SAM.gov notice (ID 36C24926R0057) where a reader downloads the bid set.

## Source and rights

The drawings are the bid set for Renovate Bldg 204 Cath Lab II, Mountain Home VAMC, Tennessee (VA project 621-22-121), posted as a public attachment to a SAM.gov solicitation by the Department of Veterans Affairs. The notice and file links, and the license check, are in `../LICENSE-NOTE.md`. Federal bid documents posted for public download carry no access restriction and no copyright notice.

## Why the prompt reads this way

It names the deliverable, the reader, the three things to cover and the scope. It doesn't name a sheet, a unit, a room or a method. A careful construction administrator would do the overlay without being told to, so the prompt doesn't tell the model to either.

The last line is a real scope limit. The set also shows existing terminal units, boom panels from Addendum 02 and four AP24 panels that sit at no terminal unit. None of them belong in this count, and the rubric's one deduction checks that the model keeps them out.
