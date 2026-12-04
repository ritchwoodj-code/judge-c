# License note for the Fort Donelson elevator references

The public version of this case file ships text and the two Word files that AI agents drafted under Joseph Ritchwood's direction. It doesn't redistribute the drawing sheets. Readers download those from the public SAM.gov notice below.

This is the same limit as `case-files/expert-task-01`. The author doesn't ship the drawing PDFs the model got, and `references/` holds only the two Word files.

## What the model got

The model got 9 reference files. AI agents drafted two of them under Joseph Ritchwood's direction. The other seven are renders of public bid sheets.

| File | Ships publicly | Where it came from |
|---|---|---|
| `Section_14_24_00_Hydraulic_Elevator.docx` | Yes | A specification excerpt that AI agents drafted for this case file under Joseph Ritchwood's direction. Its articles are new text, built to match what the drawings show. It isn't the project's real Section 14 24 00. |
| `Submittal_14_24_00-003_Elevator_Product_Data_and_Layout.docx` | Yes | A synthetic elevator submittal that AI agents drafted under Joseph Ritchwood's direction. Bramblegate Elevator Company, LLC is a fictional company, and its submittal numbers, dates and lead time are invented. Its capacity, speed and car size are chosen values that no drawing prints, set so they create no departure the review would have to flag. |
| `FODO_VC_Drawings_Part1.pdf` to `Part7.pdf` | No | 32 sheets of the public bid set, which the author rendered at 150 dpi grayscale with no text layer |

The rubric's sheet citations use drawing numbers from the public set, such as A5.1 and E8.2, so a reader can check each one there.

## How to get the drawings

- Notice title: `Z--FODO 253278 - Fort Donelson VC Rehabilitation`
- Solicitation: `140P2025R0054`, from the US Department of the Interior, National Park Service
- SAM.gov notice: https://sam.gov/opp/c4410b042e324df3b093096a572980a0/view
- Attachment used: `B08_Attach_2-Drawings_FODO_253278_Final.pdf`, listed as public on the notice, posted Sep 26, 2025
- File download, `B08_Attach_2-Drawings_FODO_253278_Final.pdf`: https://sam.gov/api/prod/opps/v3/opportunities/resources/files/bb1973fd207a4fabbbaf3c3f4c5c7749/download
- Public attachment list: https://sam.gov/api/prod/opps/v3/opportunities/c4410b042e324df3b093096a572980a0/resources

The attachment is a single 130-page PDF. The seven reference files are 32 of its pages, listed in the sheet order table in `sample-task/prompt.md`. Each sheet's title block numbers it "N of 130," which matches its page in the attachment.

## Where the drawings came from

NPS posted the drawings as a public attachment to the solicitation, which the notice now shows as archived. The set covers the rehabilitation of the visitor center at Fort Donelson National Battlefield in Dover, Tennessee. The title blocks name the National Park Service as owner, GWWO, Inc. of Baltimore as the prime architect, with VHB, EwingCole and Henry Adams LLC as consultants, and carry a date of 06/01/2021.

## Later amendments

The notice lists five amendments, 0001 to 0005. On 3 Dec 2026 the author read each one through the notice's resources listing (https://sam.gov/api/prod/opps/v3/opportunities/c4410b042e324df3b093096a572980a0/resources). Amendments 0001, 0004 and 0005 move dates. Amendments 0002, 0003 and 0004 attach bidder questions and answers. None of them reissues or revises a drawing sheet, so no deciding sheet changed after the posted set and there's no sheet to diff.

One answer bears on the case file. In Amendment 0003, the response to RFI 004 item 21 says the elevator is a machine-room-less hydraulic unit, that the pit is the machine room, and that the controller goes in the door jamb. That answers the power unit and controller question, so the rubric no longer grades it. The same answer says the fire alarm control relays are coordinated with the controller location, so the rubric no longer grades the shunt trip interface either. The other rubric rows were checked against Amendments 0002 to 0004, and none of them is answered there. The same responses also say the government furnishes the real elevator. The installer and its submittal in this case file are fiction.

## SAM.gov attachment terms

On 3 Dec 2026 the notice's resources listing returned the drawings attachment with access level public, and it downloaded without a login. SAM.gov restricts some attachments as controlled, and those need a signed-in account. This one needed no account.

The SAM.gov Terms of Use (https://sam.gov/about/terms-of-use) bar bots from copying restricted or sensitive data and bar building public views from sensitive or non-public API data. This set falls under neither rule, because NPS posted it as a public attachment.

## Public domain under 17 U.S.C. 105, and its limit

Section 105 of the Copyright Act denies copyright to works of the US government. Section 101 defines such a work as one a federal employee prepares as part of official duties.

The title blocks name private design firms, so these sheets look like contractor work prepared for NPS. Section 105 alone doesn't put contractor work in the public domain. No copyright notice appears on the sheets, but that doesn't settle the question either.

That open question is why the public version ships text only. The author cites the public notice instead, where anyone can download the set.

## Who drafted the case file

AI agents drafted the prompt, the specification excerpt, the submittal, the golden memo, the rubric, the cascade check and the crux under Joseph Ritchwood's direction. The agents rebuilt the task on the public SAM.gov drawing set above. AI agents also ran the blind reviews and graded the runs. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

The specification and submittal restate technical facts the drawings decide, such as the landing elevations, the hoistway size and the pit depth. Their wording, structure, company name and invented values are new.
