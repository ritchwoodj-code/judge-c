# Difficulty predictor calibration

`python3 -I evals/calibration.py` wrote this file and calibration.svg from evals/task-manifest.csv, evals/runs/g3-panel, evals/runs/full and the private holdout runs.
The predictor reads the claude-haiku-5-5 panel and the generator's difficulty score for each task.
It predicts claude-opus-5-5 pass@1, and the full eval run supplies the actual value.

## Method

The feature prior maps each difficulty score linearly onto its tier band from plan section 6.
The lowest score in a tier's range gets the band's top, and the highest score gets the band's bottom.
The predicted value is the mean of the panel pass@1 and the feature prior, at equal weights.
The script fits no weight to the actual results.
The method was chosen after the full evals had run, so it isn't a blind forecast.

![Predicted against actual pass@1 per public task](calibration.svg)

## Per-task predictions, public split

| Task | Tier | Difficulty score | claude-haiku-5-5 panel pass@1 | Feature prior | Predicted | Band | In band | claude-opus-5-5 pass@1 |
|---|---|---|---|---|---|---|---|---|
| T01-1 | easy | 5 | 1.000 | 0.733 | 0.867 | 0.60 to 0.90 | yes | 1.000 |
| T01-3 | medium | 20 | 1.000 | 0.386 | 0.693 | 0.30 to 0.60 | no | 1.000 |
| T01-4 | hard | 54 | 1.000 | 0.050 | 0.525 | 0.05 to 0.30 | no | 1.000 |
| T01-5 | hard | 54 | 1.000 | 0.050 | 0.525 | 0.05 to 0.30 | no | 1.000 |
| T02-2 | easy | 3 | 1.000 | 0.800 | 0.900 | 0.60 to 0.90 | yes | 1.000 |
| T02-3 | medium | 18 | 1.000 | 0.429 | 0.714 | 0.30 to 0.60 | no | 1.000 |
| T02-4 | medium | 18 | 1.000 | 0.429 | 0.714 | 0.30 to 0.60 | no | 1.000 |
| T02-5 | hard | 51 | 0.667 | 0.076 | 0.371 | 0.05 to 0.30 | no | 1.000 |
| T03-1 | easy | 5 | 1.000 | 0.733 | 0.867 | 0.60 to 0.90 | yes | 1.000 |
| T03-2 | easy | 5 | 1.000 | 0.733 | 0.867 | 0.60 to 0.90 | yes | 1.000 |
| T03-4 | medium | 13 | 1.000 | 0.536 | 0.768 | 0.30 to 0.60 | no | 1.000 |
| T03-5 | hard | 25 | 1.000 | 0.300 | 0.650 | 0.05 to 0.30 | no | 1.000 |
| T04-1 | easy | 3 | 1.000 | 0.800 | 0.900 | 0.60 to 0.90 | yes | 1.000 |
| T04-2 | easy | 3 | 1.000 | 0.800 | 0.900 | 0.60 to 0.90 | yes | 1.000 |
| T04-3 | medium | 10 | 1.000 | 0.600 | 0.800 | 0.30 to 0.60 | no | 1.000 |
| T04-4 | medium | 10 | 1.000 | 0.600 | 0.800 | 0.30 to 0.60 | no | 1.000 |
| T05-1 | easy | 6 | 1.000 | 0.700 | 0.850 | 0.60 to 0.90 | yes | 1.000 |
| T05-2 | medium | 21 | 0.667 | 0.364 | 0.515 | 0.30 to 0.60 | yes | 1.000 |
| T05-3 | medium | 21 | 0.333 | 0.364 | 0.349 | 0.30 to 0.60 | yes | 1.000 |
| T05-5 | hard | 52 | 1.000 | 0.067 | 0.534 | 0.05 to 0.30 | no | 1.000 |
| T06-2 | easy | 3 | 1.000 | 0.800 | 0.900 | 0.60 to 0.90 | yes | 1.000 |
| T06-3 | medium | 10 | 1.000 | 0.600 | 0.800 | 0.30 to 0.60 | no | 1.000 |
| T06-4 | medium | 10 | 1.000 | 0.600 | 0.800 | 0.30 to 0.60 | no | 1.000 |
| T06-5 | hard | 25 | 0.667 | 0.300 | 0.483 | 0.05 to 0.30 | no | 1.000 |
| T07-1 | easy | 3 | 1.000 | 0.800 | 0.900 | 0.60 to 0.90 | yes | 1.000 |
| T07-2 | easy | 3 | 1.000 | 0.800 | 0.900 | 0.60 to 0.90 | yes | 1.000 |
| T07-4 | medium | 10 | 1.000 | 0.600 | 0.800 | 0.30 to 0.60 | no | 1.000 |
| T07-5 | hard | 25 | 0.667 | 0.300 | 0.483 | 0.05 to 0.30 | no | 1.000 |
| T08-2 | medium | 10 | 0.333 | 0.600 | 0.467 | 0.30 to 0.60 | yes | 1.000 |
| T08-3 | medium | 10 | 0.667 | 0.600 | 0.633 | 0.30 to 0.60 | no | 1.000 |
| T08-4 | hard | 25 | 0.333 | 0.300 | 0.317 | 0.05 to 0.30 | no | 1.000 |
| T08-5 | hard | 25 | 0.667 | 0.300 | 0.483 | 0.05 to 0.30 | no | 1.000 |
| T09-1 | easy | 5 | 1.000 | 0.733 | 0.867 | 0.60 to 0.90 | yes | 1.000 |
| T09-3 | medium | 13 | 0.667 | 0.536 | 0.601 | 0.30 to 0.60 | no | 0.800 |
| T09-4 | hard | 25 | 1.000 | 0.300 | 0.650 | 0.05 to 0.30 | no | 1.000 |
| T09-5 | hard | 25 | 1.000 | 0.300 | 0.650 | 0.05 to 0.30 | no | 1.000 |
| T10-1 | easy | 3 | 0.667 | 0.800 | 0.733 | 0.60 to 0.90 | yes | 1.000 |
| T10-2 | medium | 10 | 1.000 | 0.600 | 0.800 | 0.30 to 0.60 | no | 1.000 |
| T10-3 | medium | 10 | 0.667 | 0.600 | 0.633 | 0.30 to 0.60 | no | 1.000 |
| T10-5 | hard | 25 | 0.667 | 0.300 | 0.483 | 0.05 to 0.30 | no | 1.000 |

## Spearman and MAE per split

The holdout row shows aggregates only, and the holdout task ids and scores stay private.
The script prints undefined when a split has fewer than 2 tasks or constant ranks.

| Split | Scored tasks | Spearman | MAE | Out of band |
|---|---|---|---|---|
| public | 40 | 0.105 | 0.308 | 25 of 40 |
| holdout | 10 | undefined | 0.277 | 7 of 10 |

## Preflight check 6

25 of 40 public predictions fall outside their tier band.
claude-opus-5-5 scored pass@1 above 0.90 on 39 of 40 public tasks.
No tier band reaches above 0.90, so an exact predictor would put those tasks out of band.
