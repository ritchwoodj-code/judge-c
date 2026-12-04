# The crux

**A construction administrator has to type 53 sprinkler heads by the ceiling drawn above each one, on a sheet at half the scale of the fire protection plans, then find three open questions the subcontractor never asked. The plan symbols point the wrong way at five heads.**

## The job

The subcontractor wants $9,098.00 for 53 new heads. The rule for head type is one article in the specification supplement: the ceiling above each head on the reflected ceiling plan sets the type, and that rule beats the plan symbol and the FP001 table. Acoustical panel takes a semi-recessed pendent, gypsum board takes a concealed pendent, and no ceiling takes an upright. The K-factor comes from the room's hazard class on FH101.

So for each head you need the ceiling directly above it. That answer isn't printed at the head.

- The heads are drawn on FP101, FP102 and FP103 at 1/8" scale.
- The ceilings are drawn on A-108, the overall reflected ceiling plan, at 1/16" scale.
- The sheets aren't registered to each other. You line them up on walls, doors and ceiling devices, scale by 2, and read the ceiling tags (GWB, APC-1, APC-2) and the gypsum board hatch from the A-001 legend.
- The set ships as 150 dpi raster with no text layer, so no script can do the lookup. The model has to look.

## Why it's fair

Every graded fact is drawn or printed in the files the model gets. Two independent reads of the drawings, each registering the fire protection plans onto A-108, agreed on all 53 heads: 34 semi-recessed pendents, 5 concealed pendents and 14 uprights. Both reads placed the five concealed heads in the same spots and both found the same three open questions. The specification gives the precedence rule in plain words, so the model never has to guess which sheet wins.

## Why it's hard

There are two layers, and they fail differently.

**Layer 1, the overlay.** Two of the five concealed heads are easy: the Vestibule 1202 ceiling carries a large GWB tag. The other three aren't.

| Location | What makes it hard |
|---|---|
| Men's 1206 southeast entry alcove, 1 head | A small GWB soffit at the entry door, surrounded by the APC-1 grid. The head sits just inside it. |
| Storage 1301, 2 heads | No ceiling tag. The room is filled with the gypsum board hatch, which only the A-001 legend identifies. FP103 draws a recessed symbol that invites a semi-recessed head. |
| Women's 1208 southwest entry alcove (a trap, not a concealed head) | The head sits about three feet north of a gypsum soffit, under APC-1. A loose overlay pulls it into the soffit and adds a sixth concealed head. |

The corridor adds a second, quieter error. The subcontractor prices all 14 uprights at K8.0, but FH101 classes the corridor light hazard, so five of them are K5.6.

**Layer 2, printed open questions.** None of these changes the price, so a model chasing the total has no reason to look.

| Open question | What the drawings show |
|---|---|
| Electrical Closet 1207 | A-106 puts it in the work area, A-108 extends gypsum board into it, the electrical sheets move panels onto its wall, and FP001 expects heads in electrical rooms. FP102 draws no head and FH101 gives no hazard class. |
| Vestibule 1202 heads beside UH1 | MH102 places a new hydronic unit heater about a foot from one head. MP701 schedules 160 degree F water and a 20 ft throw. The set's only rating is ordinary, in a table that points to FH101, which gives none. |
| Middle APC-2 cloud | Three clouds hang in the west strip of Basketball Court 1222 (391 SF on FH101). FP101 puts new heads below the first and third only, and keynote 1 covers only the space above the clouds. |

The open questions sit on sheets the head count never sends you to: an electrical plan, an HVAC plan and a unit heater schedule. A model that has fixed the five planted head types has every reason to think the review is finished.

## The trap that costs points

The fire protection plans also show showers, saunas and two restrooms in grey. They look like coverage gaps. They're outside the contract, and the prompt keeps the review to the spaces the contract renovates and leaves out the rooms it doesn't touch. An RFI on any of them costs a point. Electrical Closet 1207 is the opposite case: the contract renovates it, so it's in scope even though no new head is drawn there.
