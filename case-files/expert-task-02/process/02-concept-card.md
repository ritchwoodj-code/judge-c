# 02 Concept card

AI agents drafted the submittal (quote BFL-118 and Project Instruction PI-07), the rubric and both truth reads under Joseph Ritchwood's direction. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

The concept is one question: which quote line does each drawn symbol belong to, under authored rules? The model must find every symbol on 18 sheets and then sort it into a line.

## The sorting rules

Project Instruction PI-07 is authored and fictional. It gives these rules.

- The Addendum 2 plans set the quantity. The spec, notes, keynotes and quote can't add or remove a device.
- A device drawn on two area sheets at one place counts once.
- The nearest photoelectric detector on each side of a marked opening is a door-release detector. The rest are area detectors.
- A device whose keynote leader says it may be omitted leaves the base price and becomes an alternate.
- An in-duct detector is note-located when a plan note covers its room.
- A plain relay in a room with an elevator recall or shunt trip keynote belongs to the elevator contractor.
- A conflict at a quoted device goes to the open questions, and the price stays with the symbols drawn.

## Where the quote is wrong

The quote's arithmetic is right, and its quantities are wrong.

| Line | Quoted | Key |
|---|---:|---:|
| 1 | 140 | 125 |
| 2 | 46 | 55 |
| 3 | 81 | 65 |
| 4 | 27 | 40 |
| 5 | 52 | 13 |
| 6 | 29 | 26 |
| 7 | 7 | 6 |
| 8 | 2 | 3 |
| 9 | 16 | 20 |
| Base price | $141,081.00 | $132,799.00 |

## What the earlier runs showed

An opus run solved revision 0, which asked only for a count and a conflict list. `04-blind-solve-and-review.md` gives the detail. The later probe found that opus passed every number row, as `05-local-probe.md` shows.
