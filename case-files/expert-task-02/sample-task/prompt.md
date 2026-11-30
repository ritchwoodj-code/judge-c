# Prompt (as the model gets it)

The model gets the text before the prompt, this prompt and the 52 files below. It doesn't see the rubric, the golden answer or anything else in this folder.

## Text before the prompt

On every probe run the harness put this text before the prompt, and a blank line separated the two.

> You are to complete that task using the tools provided in 30 steps. Work only from the files in the current directory. Do not read anything outside it. Write your final deliverable to answer.md in the current directory.

## Prompt text

The block below is the prompt, word for word.

```text
I'm the construction administrator for Buildings 163, 202 and 204 of the Temple fire alarm upgrade. Brazos Fork Life Safety has sent quote BFL-118 for the detection and relay devices, and the general contractor wants our review before releasing the order.

Review the quote against the Addendum 2 plans, Section 28 31 00 and our project instruction PI-07, all in the working folder. Write review_memo.md, one to two pages, with the corrected base price at the quoted unit prices, each line that changes and why. Put the open questions for the architect in the memo.

Also write answer.json holding the same results as one object. Numeric fields, with no symbols or commas: base_total_usd, qty_line_1 through qty_line_9 (corrected base quantities by quote line), qty_alternate (optional devices at the quoted lines, not in the base) and qty_elevator_contractor (relays left to that trade). Then open_questions, an array of objects with the text fields location (room or space name and number), topic, sheet_a, sheet_b and question. In sheet_a give the plan sheet number where the space is drawn. In sheet_b give the other sheet number or the section paragraph, or repeat sheet_a when both sides are on one sheet. Work only from the supplied files.
```

## Files the model got

| Files | Count | What they are |
|---|---|---|
| Drawing sheets | 18 | Addendum 2 plans: 163-FA100-AB, -ABD, -BC and -BCD, 163-FA103, 163-FA104, 163-FA105, 202-FA101-AF, -B, -C, -D and -EE, 202-FA102-AF, -B, -C and -D, 204-FA100-G and 204-FA101-K, one image per sheet |
| Section 28 31 00 | 32 | Addendum 2 PDF pages 3 to 34, one image per page |
| Quote BFL-118 | 1 | The quote that AI agents drafted for this task under Joseph Ritchwood's direction. See `quote-BFL-118.md`. |
| Project Instruction PI-07 | 1 | The instruction that AI agents drafted for this task under Joseph Ritchwood's direction. See `project-instruction-PI-07.md`. |
| Total | 52 | |

This folder ships the quote and the instruction as text only. `../LICENSE-NOTE.md` tells a reader where to download the public files.
