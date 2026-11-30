# How I build eval tasks

A good eval task does two things at once. A careful expert gets it 100% right, and a frontier model gets it mostly wrong for a real reason, not a trick. This guide walks through the eight steps I use, with one real task as the worked example, failures included. The failures taught me more than the task that survived.

The worked example: a construction administrator reviews a general contractor's ceiling access panel proposal against a 32-sheet public VA bid set. Files are in `../sample-task/`.

## The bar

Two numbers decide whether a task ships.

- The answer key scores 100%, and a second, independent read of the sources agrees with it.
- The strongest model available, run with the same access and step limit as the test, averages under 50% across at least three valid runs.

If a run blows past the line, the task isn't done. My final sample task averages 57.8%. It's over the line, and this guide says so plainly. The method is the product here, and an honest score is part of the method.

## M1. Source first

Most of the time goes into finding sources, not building. I use public material only: HABS measured drawings from loc.gov, and federal bid sets posted on SAM.gov.

What I look for:

- A real, full set. Tasks I wrote myself with planted gotchas got solved every time. Real sets are messy, sheets reference each other, and things don't line up. That mess is the work a real reviewer does.
- A population of 10 or more items. One item per category gets solved outright.
- An answer that lives on a different sheet from the item it decides.

**In the example.** I screened four HABS houses first (French House, Vowles Townhouses, Lazy Lawn twice) and ruled four more near-misses. All failed. House drawings draw shutter leaves at every window or at none, so there's no per-item variation to test. So I switched to big federal bid sets: a BIA school, then two VA medical center renovations. The final set has 146 sheets and 44 new terminal units.

**Rule it produced:** when a source family keeps failing the same way, change the family, not the question.

## M2. Screen before building

Before writing anything, I give a model the source the way the test will present it and ask the core question cold. If it gets it right, I drop the source or change the concept.

I also check for a text layer or vector linework. Either one can leak the answer to code without the model ever looking at the sheet. "No text layer" isn't the same as "raster": a CAD export can have no text and still carry linework a script can count.

**In the example.** Try 2 used this very set with a cold question: which units need a panel? The model matched my key exactly. The answer was drawn right at the element, an AP24 panel symbol under every gypsum-ceiling unit. Try 3 went the other way: on the Spokane set the dampers are scheduled but never drawn, so the core couldn't be decided at all.

**Rules it produced:**

- If the deciding mark sits on the item, some model will read it.
- Confirm the population is drawn before you build anything.
- Screen with the same access the model gets in the test. My try 2 screen fed an agent only the 19 deciding sheets, with no proposal and no distractors. That isn't the access the test gives, so from then on I judged tries only by calibrated 30-step runs on the full package.

## M3. Find the crux

What doesn't work: answers sitting in text, notes hidden somewhere less obvious, dense counting on its own, or a made-up reason for doubt.

What does work: a number that depends on something drawn and decoded across sheets, a printed note that only matters against a drawing on another sheet, and real open issues a professional flags and a model reads past.

**In the example.** Try 4 reused the try 2 set with a new concept. Instead of asking for panels cold, the model reviews a GC proposal that priced off the schedule. That gives two layers:

1. **The overlay.** Place each of 44 units from the 1/8" HVAC plans onto the 3/16" ceiling plans, unregistered, and read the ceiling legend at each one. Four proposal lines put a panel over lay-in tile.
2. **Printed open items the proposal copies.** Four schedule room entries don't match where the plans put the units (TU-E_4, TU-E_5, TU-E_19, TU-C_17), and TU-C_18 sits at a gypsum band edge with no panel drawn. None of these change the panel count, which is exactly why a model chasing the price never checks them.

Layer 1 turned out to be within reach of a strong vision model. Layer 2 is where every run failed.

**Rule it produced:** real open issues that cost nothing in the headline number are where models stop looking. Put the crux there, inside ordinary lines.

## M4. Golden first

Every value in the key traces to a sheet and a spot on it. Then a second read recomputes everything from the sources alone, without seeing the key. Anything that can't be read for certain from the exact files the model gets stays out of the grading.

**In the example.** Two separate agents read the drawings in isolated folders. They agreed on all 44 units and on the three gypsum units with panels drawn. They disagreed on TU-P_18: one put it in the gypsum band, the other on tile. My own crop showed its centre on the band edge, inside the mapping error of both reads.

So I didn't grade a panel there either way. I graded the open question: the unit sits at the band, no panel is drawn, confirm access. That's what a careful reviewer would send back anyway. The full reconcile table is in `../sample-task/golden-check.md`.

**Rule it produced:** a disagreement between two careful reads isn't a coin to flip. It's an open item, or it's out.

## M5. Rubric

- One answer per row, checkable without judgment calls.
- Weight the crux. Keep the rows every run passes under 30% of the points.
- No single judgment worth more than about a quarter of the points.
- Every prohibition in the prompt gets a deduction.
- Two differently worded correct answers pass every row.

**In the example.** The final rubric has 14 positive rows worth 15 points and one deduction for pricing a panel at an existing unit (the prompt says new units only). The floor is 3 of 15 (20%), or 4 of 15 counting the price row. The biggest single misread, treating the gasketed grid as a hard ceiling, costs 4 of 15. Full table: `../sample-task/rubric.md`.

**Rule it produced:** do the floor and cascade math before testing, in writing. It's ten minutes and it catches rubrics that can't go under the line no matter how hard the crux is.

## M6. Test under real conditions

The strongest model, the same access the test gives it, at least three valid runs. A run counts only if it exits cleanly, stays in its folder and writes the deliverable.

**In the example.** Five runs on the final package. Two didn't count: one spent its 30 steps and wrote nothing, one escaped its folder. The three valid runs scored 53.3, 60.0 and 60.0, mean 57.8. Local open-model baselines weren't run, because the models weren't installed on this machine. I'm not going to guess at them.

Every valid run passed the gasketed-grid lines, both extra lines, the price, the tag families and the TU-D_1 room; two of three also cleared TU-C_14. Every run missed the four schedule-room conflicts and TU-C_18. Run 2 wrote it in its own words: the schedule matches the proposal, "the same rooms served." True, and that's the miss. The schedule is the thing that's wrong.

**Rule it produced:** read the passing runs as closely as the failing ones. The memo tells you which layer the model trusted.

## M7. Iterate the task, not the rubric

Log every version with its scores, the day it happens. Every surprise becomes a written rule the same day.

**In the example.**

| Try | What happened | Rule |
|---|---|---|
| 1, school fire alarm | Valid run 12 of 12 = 100 after a mock review fixed 4 MAJOR problems | One valid run past the line drops the source |
| 2, panels cold | Screen matched the key exactly | The answer can't be drawn at the item |
| 3, dampers | Dampers scheduled, never drawn | Unfair cores get killed, not graded |
| 4 v1, proposal review | 52.6 and 47.4 on a 19-point rubric | |
| 4 final | Mock review: 4 MAJOR accepted. Runs 53.3, 60.0, 60.0 | Fairness fixes raise the floor |

That last rule stings. The v1 runs sat near 50 partly because the rubric was unfair: two rows graded out-of-scope content and two rows rejected valid answers. Fixing them was right, and it handed points back to the model. Difficulty that comes from an unfair rubric isn't difficulty I want.

The next revision adds more true printed open items on the side the runs skipped. Each one gets crop-verified by two reads before it gets a row. Full log: `../sample-task/blind-run/iteration-log.md`.

## M8. Final checks

- Every failed call is backed by a line reference in the run's own memo.
- File metadata is scrubbed: authors, revisions, dates, hidden links.
- The independent key check is rerun after any change.
- Read the prompt the way the construction administrator who sends it would.

**In the example.** All four are recorded in `../sample-task/final-checks.md`, including the parts that aren't perfect.

## Rules I'd tell anyone starting out

- **Kill fast, and write down why.** Three of four tries died. Each death produced a rule that made the next try better.
- **Run a blind mock review before testing.** A reviewer with only the prompt, the files, the key and the rubric found 4 MAJOR problems on both tries it reviewed. I accepted all eight.
- **Freeze the evidence once it's graded.** Never edit a log or a score after a result cites it. Add a new entry.
- **A checker that crashes isn't a checker that passed.** Every check prints what it looked at, not only its verdict.
- **Report the number you got.** A portfolio that only shows wins teaches nothing about how the work actually goes.
