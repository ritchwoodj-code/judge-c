# The crux

**A construction administrator has to find ten doors on a security plan that carries no door marks, read three small symbols at each one against a legend that draws one of them turned the other way, then find five open questions the integrator never asked. The hardware set notes the integrator priced from point the wrong way at nine of the ten doors.**

## The job

The integrator wants $15,570.00 for one card reader with keypad and one door position switch at each of ten doors, because the hardware sets for those doors say "Card reader by integrator." The rule for counting is one article in the specification: devices are counted where the drawings show them, and a hardware set note doesn't add one the drawings leave out. Two more articles say a reader's built-in keypad doesn't count twice and a pair takes two switches when both leaves are monitored.

So for each door you need the devices the security plan draws there. That answer isn't printed at the door.

- The devices are drawn on TY101 as symbols with no tags, and TY101 prints no door marks.
- The door marks are on A-101 and A-102, and the door to hardware set table is on A-601. You line TY101 up with them on the column grid.
- T-001 defines the symbols. A card reader with keypad is a grid with a bar beside it, a stand-alone keypad is the bare grid, and a balanced magnetic switch is a circle with two parallel lines. The legend draws the lines horizontal. TY101 turns the switch with the wall, so at four of the listed doors the lines run vertical.
- The set ships as 150 dpi raster with no text layer, so no script can do the lookup. The model has to look.

## Why it's fair

Every graded fact is drawn or printed in the files the model gets. Two independent reads of the drawings, each locating the doors from the architectural plans and reading TY101 against the T-001 legend, agreed on all ten doors: 9 card readers with keypad, 9 stand-alone keypads and 11 switches. Both reads found the same pier switch that could belong to door 107A or to the overhead door beside it, and the rubric accepts either answer. The specification gives the counting rule in plain words, so the model never has to guess whether a hardware set note or the drawing wins. The one place the set leaves open, the power plan note at 107A, is graded as an RFI, and the rubric accepts a price that holds 107A out pending it.

## Why it's hard

There are two layers, and they fail differently.

**Layer 1, the symbols.** The integrator's schedule is wrong at nine of the ten listed doors, and the errors take five forms.

| What the drawings show | What makes it hard |
|---|---|
| Nine stand-alone keypads | The submittal carries none. Each sits on the secure side of its door, a bare grid easy to take for part of the reader across the wall. |
| No keypad at 104A | The one door with a reader and no separate keypad. A run that assumes a pattern adds a tenth. |
| No reader at 121C | The hardware set calls for one. TY101 draws only a keypad and a switch. |
| Two switches at pair 102A | The submittal carries one. The pair has a switch at each leaf. |
| Turned switches at 107A, 115A, 121A and 127A | The legend shows the lines horizontal and TY101 draws them vertical here. A run that matches symbols literally holds these four as undefined. |

The scope line adds a quieter error. TY101 draws four more switches at overhead doors and a tool room door that TPS-0614 doesn't list. They don't belong in the count.

**Layer 2, printed open questions.** None of these changes the price, so a model chasing the total has no reason to look.

| Open question | What the drawings show |
|---|---|
| Release devices at the magnetically locked doors | Eight listed doors get a magnetic lock from four hardware sets, and each set asks for the AHJ to confirm no push button release is needed. TY101 shows a request-to-exit symbol at none of the eight. |
| Door 107A future rough-in | A keynote on the power plan treats the junction box beside 107A as an empty conduit run for access control to be added later. TY101 and the hardware set treat the 107A devices as current work. |
| Door 102A locking hardware | The double secured door detail on T-502 shows electrified exit devices and no magnetic lock. The hardware set for 102A, the only listed pair, lists a magnetic lock, a flush bolt and a fail secure lock. |
| Lock power at door 104A | The hardware set for 104A lists an electrified fail secure lock and no power supply, while the other electrified sets list one. The specification puts power supplies in door hardware, so the gap isn't the integrator's to fill. |
| Release buttons at the Reception counter | The security plan draws two door release buttons on the counter between 102A and 104A. No sheet says which door they release, and no document puts them in anyone's work. |

These sit where the device count never sends you: a hardware set note, the item lists in the hardware sets, the power plan, a telecom detail sheet and a keynote on the security plan away from the door symbols. Three of them are absences, which no search for a conflicting value can find. A model that has fixed the planted device errors has every reason to think the review is finished.

## The trap that costs points

The submittal leaves out field panels, head-end software, programming and commissioning, all of which the specification puts in the integrator's work. That looks like a gap. The submittal says in its own notes that those items are carried on a companion submittal, and the specification asks this schedule only for the devices at each door. Returning TPS-0614 over them costs two points.
