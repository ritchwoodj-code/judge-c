# License note for the Birmingham receptacle references

The public version of this case file ships text and the two Word files that AI agents drafted under Joseph Ritchwood's direction. It doesn't redistribute the drawing sheets. Readers download those from the public SAM.gov notice below.

This is the same limit as `case-files/expert-task-01`. The author doesn't ship the drawing PDFs the model got, and `references/` holds only the two Word files.

## What the model got

The model got 13 reference files. AI agents drafted two of them under Joseph Ritchwood's direction. The other eleven are renders of public bid sheets.

| File | Ships publicly | Where it came from |
|---|---|---|
| `Section_26_27_26_Receptacle_Pricing.docx` | Yes | A specification part that AI agents drafted for this case file under Joseph Ritchwood's direction. Its scope, precedence and pricing rules are new text, built to match what the drawings show. It isn't the project's real Section 26 27 26. |
| `Submittal_26_27_26-05_Receptacle_Schedule.docx` | Yes | A synthetic subcontractor submittal that AI agents drafted under Joseph Ritchwood's direction. Ruffner Ridge Electric, LLC is a fictional company, and its quantities, unit prices and submittal number are invented. |
| `Birmingham_Wards_Drawings_Part1.pdf` to `Part11.pdf` | No | 26 sheets of the public bid set, which the author rendered in grayscale with no text layer, the two power plans at 300 dpi and the rest at 150 dpi |

The rubric's sheet citations use drawing numbers from the public set, such as EP102A and EPD102, so a reader can check each one there.

## How to get the drawings

- Notice title: `Y1DA | 521-24-102 | Renovate Wards 2K and 2B for Optometry/Ophthalmology Clinical Use`
- Solicitation: `36C24726R0134`, from the Department of Veterans Affairs, VISN 7 Network Contracting Activity, Augusta, Georgia
- SAM.gov notice: https://sam.gov/opp/8f0c90b43099494cb8a8201cd475406f/view
- Attachment used: `Attachment 9- IFB - Drawings REV.pdf`, listed as public on the notice, posted Oct 13, 2026
- File download, `Attachment 9- IFB - Drawings REV.pdf`: https://sam.gov/api/prod/opps/v3/opportunities/resources/files/c0d6ce3998ad4d5eb55398ff07174620/download
- Addendum No. 001, `Attachment 0002B- Addendum 1.pdf`, which this note covers below: https://sam.gov/api/prod/opps/v3/opportunities/resources/files/95377015a20942b99c10b213af41bbef/download
- Public attachment list: https://sam.gov/api/prod/opps/v3/opportunities/8f0c90b43099494cb8a8201cd475406f/resources

The attachment is a single 141-page PDF. The eleven reference files are 26 of its pages, listed in the sheet order table in `sample-task/prompt.md`.

## Which issue of the sheets this is, and what changed later

Every shipped sheet carries the revision block "ISSUED FOR BID 05/15/2026". That is the issue the model sees and the rubric grades.

On Nov 9, 2026, Amendment 0002 posted `Attachment 0002B- Addendum 1.pdf`, which is Addendum No. 001, dated 11/06/2026. It reissued several sheets the model gets: AE102.2, AE601, E001, E002, EPD102, ED500, EP102A, E601 and E602. The author compared each reissued sheet that decides a rubric row against the bid issue, by text and by a pixel overlay.

- E001: general note 18 on temporary power and wire sizes was reworded. General note 24 on receptacles is unchanged.
- E002: one homerun note was removed. Every receptacle symbol is unchanged.
- EP102A: a revision cloud marks a revised conduit route from the waiting area, and riser and breaker labels were added in the electrical room. No receptacle symbol was added, moved or removed. General notes C, E and F are unchanged.
- EPD102: the same riser and breaker labels were added. General note B, keynote 3 and the light solid duplex under the chamfered shaft are unchanged.
- ED500: detail 2 gained a 600 A label. Keynote 2 is unchanged.
- E602: breaker types were added. The circuit entries are unchanged.

So every graded count, the totals and the five open questions are the same on either issue. AE102.2, AE601 and E601 are distractor sheets, and the author didn't compare them. Amendment 0003, posted Nov 18, 2026, only extended the bid date.

Amendment 0002 also posted a consolidated log of bidder questions and design team replies. Some replies answer questions this case file grades as open. The case file grades the documents as issued for bid, before those replies, and the model doesn't get the log.

## Where the drawings came from

The VA posted the drawings as a public attachment to the solicitation. The set covers the renovation of wards 2K and 2B for optometry and ophthalmology at the Birmingham VA Medical Center, Birmingham, Alabama, VA project 521-24-102. The title blocks use the VA Office of Construction and Facilities Management drawing form and name Bancroft Architects + Engineers, of Mount Prospect, Illinois, as architect and engineer of record. The sheets carry professional seals.

## SAM.gov attachment terms

On 3 Dec 2026 the notice's public attachment list returned the drawings attachment with access marked public, with no login. SAM.gov restricts some attachments as controlled, and those need a signed-in account. This one needed no account.

The SAM.gov Terms of Use (https://sam.gov/about/terms-of-use) bar bots from copying restricted or sensitive data and bar building public views from sensitive or non-public API data. This set falls under neither rule, because the VA posted it as a public attachment.

## Public domain under 17 U.S.C. 105, and its limit

Section 105 of the Copyright Act denies copyright to works of the US government. Section 101 defines such a work as one a federal employee prepares as part of official duties.

The title blocks name a private design firm as architect and engineer of record, so these sheets look like contractor work prepared for the VA. Section 105 alone doesn't put contractor work in the public domain. No copyright notice appears on the sheets, but that doesn't settle the question either.

That open question is why the public version ships text only. The author cites the public notice instead, where anyone can download the set.

## Who drafted the case file

AI agents drafted the prompt, the specification part, the submittal, the golden memo, the rubric, the cascade check and the crux under Joseph Ritchwood's direction. The agents rebuilt the task on the public SAM.gov drawing set above. AI agents also ran the blind reviews and graded the runs. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

The specification and submittal restate technical facts the drawings decide, such as the receptacle types, the drawing set dates and room numbers. Their wording, structure, company name, quantities, prices and submittal number are new.
