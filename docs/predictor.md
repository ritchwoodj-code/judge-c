# The board predictor

With a local read under 50, the board scored my task packages 7.2 points higher on average. The board scored higher on 7 of 12 such pairs and lower on 4, and three tasks carry 64.4% of that lean. The 90% interval for that average runs from 1.6 to 13.0 points. A sign test finds that lean not significant (p = 0.549). The aggregates live in [accuracy.json](../evals/predictor/accuracy.json).

A local line 15.0 points below the board's bar would have covered 75.0% of those in-range misses (9 of 12). The 90% interval for that line runs from 5.2 to 24.6 points, per [accuracy.json](../evals/predictor/accuracy.json).

It estimates the board's strongest Claude model's score (average miss 11.9 points) and does not predict its non-Claude model. That figure comes from [accuracy.json](../evals/predictor/accuracy.json).

This predictor isn't the Judge-C G3 difficulty probe, which [difficulty-probe.md](difficulty-probe.md) covers.

## The board

The board is an outside review board that scores each task package I submit. It runs several models on a package, including Claude models and one non-Claude model. My bar asks the board's strongest Claude model to score under 50. The headline range in [accuracy.json](../evals/predictor/accuracy.json) cuts the local reads at the same line, `local<50`.

## The predictor

The predictor is my local probe system. It runs a Claude model on a task package before I submit that package. It reports the mean score of those local runs. Case files `expert-task-01` to `expert-task-05` were built and measured with my predictor; it read them over my bar; published as measured.

## Method

I fixed these steps before I computed any number.

1. I pair one task with one exact package.
2. The prediction is the mean of the last valid local runs on that package, read before any board result.
3. The outcome is the board's strongest Claude model score on the first board read of that package.
4. The error is the board score minus the local score, so a positive error means the predictor was harsh.
5. I keep one pair per task and package.
6. I drop revisions made after board feedback on the same package, replayed rescores and voided runs.
7. I count a pair as live only when the local read came before the board read.
8. Each interval is a 90% bootstrap interval, per [accuracy.json](../evals/predictor/accuracy.json).
9. Each pair carries an evidence tier, and all 14 pairs sit in tier 2, per [accuracy.json](../evals/predictor/accuracy.json).
10. A tier 2 pair traces to a recorded results file and a dated note, and tiers 1 and 3 hold 0 pairs, per [accuracy.json](../evals/predictor/accuracy.json).

## Accuracy

Across 14 live pairs on 12 task slots (13 task concepts), the predictor missed the board's strongest Claude model by 11.9 points on average. The 90% interval runs from 7.6 to 16.4, per [accuracy.json](../evals/predictor/accuracy.json).

The median miss was 9.3 points, and 10 of 14 misses were within 15.0 points, per [accuracy.json](../evals/predictor/accuracy.json).

The overall lean nets to +3.7, but that hides two opposite leans. With a local read under 50, the board scored 7.2 points higher on average (n 12). A sign test finds that lean not significant (p = 0.549). With a local read of 50 or more, the board scored 17.2 points lower (n 2). The source is [accuracy.json](../evals/predictor/accuracy.json).

The predictor called the under-50 line right on 11 of 14 pairs. A baseline that guesses under 50 every time also gets 11 of 14. So the call adds nothing over that baseline here (exact McNemar p = 1.000), per [accuracy.json](../evals/predictor/accuracy.json).

## Blind spot

Against the board's non-Claude model, the predictor missed by 34.5 points on 12 live pairs, per [accuracy.json](../evals/predictor/accuracy.json). That's why the hedge above names only the strongest Claude model.

## Trend

In the first half of November 2026, 9 live pairs missed by 12.0 points on average, with a lean of +7.4, per [accuracy.json](../evals/predictor/accuracy.json).

In the second half of November 2026, 5 live pairs missed by 11.6 points on average, with a lean of -2.9, per [accuracy.json](../evals/predictor/accuracy.json).

Both halves are small, so the gap between them doesn't show a trend. The file holds no in-sample rows from before the live period.

## Selection effects

- Packages that failed my local line never reached the board, so I can't measure the false-kill rate.
- I set the local line on calibration data, so the headline uses live pairs only.
- 95 probed packages with a valid local run have no board read on record, earlier revisions included, per [accuracy.json](../evals/predictor/accuracy.json).
- Of those, 22 had a recorded local mean of 50 or more, per [accuracy.json](../evals/predictor/accuracy.json). The private probe inventory holds the other two counts: 10 had a recorded mean under 50, and 63 have no recorded mean.
- Pairs above my local line are overrides only: 2 went to the board anyway, and 1 of those scored under 50, per [accuracy.json](../evals/predictor/accuracy.json).
- With samples this small, I publish the interval beside each average.

## What stays private

The probe code, its prompts and its rulebook stay private. The per-pair table stays private, with its task identities, package hashes, run ids and source citations. Only the aggregates in [accuracy.json](../evals/predictor/accuracy.json) cross into this repo.
