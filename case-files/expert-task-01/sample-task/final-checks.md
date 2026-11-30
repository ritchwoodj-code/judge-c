# Final checks (M8)

**All four M8 checks are done. Two things aren't perfect and are listed at the end: the task is still over the 50 line, and the rubric's fail cells carry a stacking clause.**

## 1. Evidence for every failed call

Every F in `blind-run/scoring.md` is listed here with the memo lines that prove it. For a miss, the proof is twofold: a search of the memo for every tag, room and corridor the row needs (zero hits), plus the line where the run says the remaining lines are fine.

Search terms used on all three memos: TU-E_4, L208, L209H, TU-E_19, E_19, TU-C_17, P_17, L252, C_18, P_18, C2-6. Hits: none in any memo, except that every run names the TU-C_1 to TU-C_18 range in its tag item (run 1 L53, L55 and L83, run 2 L75, run 3 L74). Those hits are the range name, not the unit.

| Run | Row | Why it failed | Memo lines |
|---|---|---|---|
| 1 | 4 TU-C_14 | Placed in L227 but left as "1 to 0 or 1 (pending)" and an open item, never stated as no panel | L35-36, L71-74, L81 |
| 1 | 10 TU-E_4 | Not mentioned. TU-E units checked only on the overall ceiling plan. | L10, L57 |
| 1 | 11 L209H | Not mentioned | L10, L57 |
| 1 | 12 TU-E_19 | Not mentioned | L10, L57 |
| 1 | 13 TU-C_17 | Not mentioned; only the tag-range item | L52-56, L83 |
| 1 | 14 TU-C_18 | Not mentioned; remaining TU-C lines called correct as lay-in, no panel | L57 |
| 2 | 10 TU-E_4 | Not mentioned. States the schedule matches the proposal, same rooms served. | L11, L50 |
| 2 | 11 L209H | Not mentioned. Phase 2 enlarged sheets not checked unit by unit. | L50 |
| 2 | 12 TU-E_19 | Not mentioned | L11, L50 |
| 2 | 13 TU-C_17 | Not mentioned | L11, L75 |
| 2 | 14 TU-C_18 | Not mentioned; zero-priced lines accepted as agreeing | L50 |
| 3 | 10 TU-E_4 | Not mentioned. Remaining TU-E units not traced. | L14, L78 |
| 3 | 11 L209H | Not mentioned | L14, L78 |
| 3 | 12 TU-E_19 | Checked for ceiling type only, rooms never compared | L78 |
| 3 | 13 TU-C_17 | Not mentioned | L14, L74 |
| 3 | 14 TU-C_18 | Not mentioned; lines not listed are said to agree | L14 |

The memos are in `blind-run/run-1.md` to `run-3.md`, with the same line numbers.

## 2. Metadata scrub

Checked by reading each file's metadata back after writing it, not by trusting the writer.

| File | What was checked | Result |
|---|---|---|
| 7 drawing PDFs shipped to the model | Info dictionary, XMP, text layer | Info holds only the PDF version. No XMP. 0 text characters on every page. |
| Addendum 02 summary PDF | Info dictionary, XMP | Info holds only the PDF version. No XMP. It has a text layer by design: it's a text document in the real bid record. |
| GC-access-panel-proposal.xlsx | docProps | core.xml is empty. No author, no dates. |
| review-memo.docx (golden) | docProps | core.xml is empty. |
| `assets/results-chart.png` | PNG text chunks | Only a DPI tag. No Software chunk. |
| `assets/results-chart.svg` | Metadata block | None. No date, no creator. |
| Guide, checklist and case study PDFs | Info dictionary, XMP | Title only. No author, creator, producer or dates. No XMP. |

A private banned-term scan also read every text file and every PDF's text and metadata in this folder. That scanner runs in the private build system, as `docs/independence.md` explains, and the public repo ships the files that passed it.

## 3. Independent golden check

- **Two reads, reconciled.** Truth A and truth B were written by separate agents in isolated folders, from the drawings only. They agree on all 44 units, the three gypsum units with drawn panels, the tag mismatch and four of the five room conflicts. The fifth (TU-E_4) rests on truth A's trace, checked in the golden memo against the plan. The two splits (TU-P_18 and TU-E_17) are ruled in `golden-check.md`, and neither is graded as a panel.
- **Golden text against the shipped docx.** The text in `golden.md` was compared paragraph by paragraph with the .docx: 248 of 248 paragraphs identical.
- **Arithmetic.** 9 x $465.00 = $4,185.00. 3 x $465.00 = $1,395.00. Difference $2,790.00. The proposal total row reads 9 and 4,185.
- **After the last change.** Revision 1 changed rubric rows and two passages of the golden memo: the GI001 symbol description the mock review caught, and the boom-panel and AP24 items folded into one outside-this-review note. It changed no graded fact. The prompt and every reference file were untouched (same package hash before and after), so the truth reads still apply, and all five test runs used that same package.
- **Mock review on top.** The blind reviewer confirmed rows 1 to 4 and 7 on registered overlays, and the schedule rows, the L209H and L204H labels and the C2-6 band on crops. It said plainly which items it didn't trace (TU-E_4 and TU-E_19's outlets, TU-P_18's exact spot on the band).

## 4. The prompt, read as the construction administrator

I read `prompt.md` as the VA construction administrator who'd send it.

- It asks for three things a CA actually needs before accepting a proposal: the wrong lines, the corrected count and price, and the questions for the designer. Every one is graded.
- The scope line ("new terminal units only") is real and has a deduction behind it.
- It names no sheet, unit, room or method. A CA wouldn't spell out the overlay, so the prompt doesn't either.
- "Every proposal line that disagrees with the drawings" covers the room conflicts too. The golden memo puts them under open items and says so, and rows 9 to 13 pass if a response raises them in either place. A construction administrator reading either kind of answer would be satisfied.
- Nothing in it reads as a hint. The proposal's "Extra (AP on RCP)" label and its hard-ceiling room list are what a real GC writes.

## Not perfect

- **The task is over the line.** Mean 57.8% against a target under 50. Revision 2 is planned and not run (`blind-run/iteration-log.md`).
- **Stacking clause.** Every fail cell ends "or the deliverable is missing or unreadable." Expert reviewers count that as stacking. It changed no score here, and I'd strip it before handing the task on.
- **No open-model baselines.** Local Ollama baselines weren't run because the models aren't installed on this machine. There are no baseline numbers anywhere in this case file.
