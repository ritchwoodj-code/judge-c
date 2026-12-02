# Scene 10: Grader validation, 4 misses of 40, then 0 of 49

<!-- V1 scene 10. The plan titled this scene "kappa before and after". No published file holds a grader kappa before and after, so this scene shows the published validation result instead. One row per spoken sentence. SAY is read word for word. Webcam PiP sits bottom-right on every row unless SHOW says webcam full frame. -->

| SAY | SHOW | SOURCE |
|---|---|---|
| I don't trust a grader until it grades answers where I already know the truth. | webcam full frame | |
| So I ran mine on 49 known answers, 29 good ones and 20 bad ones. | validation/report.md on GitHub, line 3 highlighted | validation/report.md line 3 |
| A good answer must score exactly 1.0, and a bad answer must score below it. | validation/report.md lines 4 and 5 highlighted | validation/report.md lines 4 to 5 |
| On the first run, the grader missed 4 of 40 answers. | validation/report.md "## Confusion matrix on the first run", the two off-diagonal 2 cells highlighted amber (point: up-left toward the matrix) | validation/report.md "## Confusion matrix on the first run" |
| It rejected 2 good answers and accepted 2 bad ones. | same matrix, each 2 cell pulses as it is named | validation/report.md "## Confusion matrix on the first run" |
| I made three grader fixes, one for each kind of miss, then added nine more cases. | REPORT.md "## Grader and validation" paragraph 3 highlighted (U10 fixes, cases G21 to G29) | REPORT.md "## Grader and validation" paragraph 3 |
| After the fixes, the grader missed 0 of 49 answers. | validation/report.md "## Confusion matrix after the fixes", diagonal 29 and 20 highlighted, off-diagonal 0 cells | validation/report.md "## Confusion matrix after the fixes" and line 16 |
