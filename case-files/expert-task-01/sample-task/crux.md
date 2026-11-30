# The crux

**A construction administrator has to place 44 terminal units from the HVAC plans onto the ceiling plans by hand, then check the schedule against what the plans actually draw. Models do the first part well and skip the second.**

## The job

The GC wants $4,185.00 for 9 ceiling access panels. The rule for a panel is one printed sentence, the mechanical general note on M001: access panels go in hard ceilings or walls for access to valves, dampers, controls and equipment. Lay-in tile doesn't need one, because the tiles lift out.

So for each new terminal unit you need the ceiling directly under it. That answer isn't printed anywhere at the unit.

- The units are drawn on the HVAC plans MH102.1 to MH102.5 at 1/8" scale.
- The ceilings are drawn on the enlarged reflected ceiling plans AE112.1 to AE112.5 at 3/16" scale.
- The two sheets aren't registered to each other. You line them up on column grid lines and on the diffusers each unit feeds, scale by 1.5, and read the ceiling legend: a 2x2 grid is acoustical tile, a stipple is gypsum board.
- The set ships as 150 dpi raster with no text layer, so no script can do the lookup. The model has to look.

## Why it's fair

Every graded fact is drawn or printed in the files the model gets. Two independent reads of the drawings agreed on all 44 units and on the three gypsum units (`golden-check.md`). Where the two reads disagreed (TU-P_18 at the edge of a gypsum band), I didn't grade a panel either way. I graded the open question instead, which is what a real reviewer would raise.

## Why it's hard

There are two layers, and they fail differently.

**Layer 1, the overlay.** Four proposal lines put a panel over tile because the GC priced by room name. Catching them means placing each unit on the ceiling plan. Every valid run got TU-D_1, TU-D_3 and TU-D_6 right, and two of three got TU-C_14. Strong vision models can do this overlay. That's why I didn't stop at layer 1.

**Layer 2, printed open items the proposal copied.** The proposal lists the schedule's rooms. Four of those room entries don't match the plans, and one unit sits on a gypsum band edge with no panel drawn:

| Unit | Schedule says | Drawings show |
|---|---|---|
| TU-E_4 | L204, L206 | Diffusers in Nurse Manager L206 and Chief of Cardiology L208, adding to the scheduled 340 CFM |
| TU-E_5 | L204H | Exam Eight is L209H on AE112.1 and L204H on AE112.2 |
| TU-E_19 | L214, L216 | Feeds Electrical L226 and Equipment L216 (520 CFM). No L214 on any plan. |
| TU-C_17 (TU-P_17) | L225, L226 | Feeds Electrical L252 and Equipment L228 (520 CFM) |
| TU-C_18 (TU-P_18) | C2-6, lay-in, no panel | Drawn at the stippled gypsum band along the corridor edge, no panel drawn |

These sit inside ordinary-looking lines that claim lay-in tile and no panel, which holds for the panel count everywhere except, possibly, TU-C_18. That's the point. A model that has already caught the planted errors has every reason to think the remaining lines are fine.

## What the runs did

Every valid run missed all five. The memos show why:

- All three runs checked some or all of the TU-E units only on the overall ceiling plan, saw lay-in tile, and moved on. Run 1 wrote that the remaining lines are correct "subject to the limitation stated above."
- Run 2 wrote that the schedule matches the proposal, "the same 44 marks (...) and the same rooms served." That's true. It's also the mistake: the schedule is the thing that's wrong.

The units with a room conflict cost nothing in the panel count, so a model chasing the price never looks. A construction administrator flags them anyway, because a line you can't match to a unit is a line you can't accept.
