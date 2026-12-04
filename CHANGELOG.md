# Changelog

This file follows the Keep a Changelog format, and Judge-C uses semantic versioning.

## [1.3.1] - 2026-12-04

### Added

- `case-files/README.md` indexes case files 01 to 09, with each task's Opus mean and a link to the file that records it.

### Fixed

- The `README.md` Layout section links each measured mean on case files 06 to 09 to its `results.md`, so the number trace passes.
- `README.md`, `REPORT.md` and `docs/predictor.md` scope Joseph's "it read them over my bar" quote to case files 01 to 05. He wrote it before case files 06 to 09 existed, and those four read under the bar.
- `case-files/expert-task-06/results.md` shows the Storage 1301 price step behind the run 2 and run 3 totals. No score changes.
- `case-files/expert-task-08/README.md` describes runs 1 and 2 separately, because run 2 corrected the GFCI count. It and `sample-task/crux.md` count 285 new receptacles, because one drawn duplex is existing.
- `case-files/expert-task-09/sample-task/crux.md` says no open question shows on A5.1 alone, because the hoist beam question pairs A5.1 with S4.1.
- `CITATION.cff` moves to version 1.3.1.

No prompt, rubric, golden answer or score changes in this release.

## [1.3.0] - 2026-12-04

### Added

- Case files `case-files/expert-task-06/` to `case-files/expert-task-09/`. Each one rebuilds a submittal review task on a public SAM.gov drawing set. Each folder holds the prompt, the golden memo, the rubric, the cascade check, the crux, the reference documents and three measured runs in `results.md`.
- An Opus model's measured means are 30.3 on 06, 31.5 on 07, 28.6 on 08 and 30.0 on 09, over three runs each.
- AI agents drafted these case files under Joseph Ritchwood's direction. No human expert has reviewed them yet.
- `case-files/expert-task-07/results.md` reports the earlier version of task 07, which measured a mean of 64.8. The author then revised its rubric.

### Changed

- The `README.md` Layout section lists case files 01 to 09 and the measured means on 06 to 09.
- `video/record-scene.ps1` uses the recording laptop's real camera name and microphone device id as its defaults.
- `CITATION.cff` moves to version 1.3.0.

## [1.2.3] - 2026-12-03

### Added

- Judge B's grades for the 40 IRR notes in `irr/grades/rater-b.json`. Judge B is `gemini-2.5-flash` through the Gemini API, pinned with `irr/raters.py --model`, because gemini-3.8-flash and gemini-3.6-flash returned HTTP 503 all day on 3 Dec.
- `irr/kappa/v1.log`, Cohen's kappa for all 3 rater pairs on rubric v1, and `irr/disagreements.md`, which checks each of the 24 splits against the note, the truth packet or a rebuilt task database.
- Rubric v2: `irr/rules/joseph-rule-set-v2.md` adds Joseph's 3 Dec rulings to C2.1 and new rules C1.6, C4.6 and C4.7. `irr/sample/packets-v2.json` gives both judges every table and workspace file of the task, which rater J already had in v1.
- The v2 regrade: rater J's blind v2 pass and diff, both judges on v2, a v2-rules-only run, and a v1 rerun of each judge for run-to-run noise. `irr/kappa/before-after.md` compares the sets.
- `irr/compare.py` prints the before and after table, and `irr/retest.py` prints each judge's run-to-run agreement.
- `evals/preflight/check6.md` records that check 6 fails on the v1 tasks, with 0 of 40 inside their band for claude-opus-5-5, and that Joseph accepted v1 as measured under a frozen-v1 exemption.

### Changed

- `irr/raters.py` waits out HTTP 503 overloads, drops a model that runs out of quota, saves each graded note as soon as it finishes, records each call's list price, and records the real rules and packets paths in each grade file.
- `irr/packets.py --data --match-v1` builds packets with the task data and refuses to write when any v1 field differs.
- `CITATION.cff` moves to version 1.2.3.

### Fixed

- `irr/raters.py` treats a network timeout as a stopped run, so notes graded before it are saved.

## [1.2.2] - 2026-12-02

### Added

- `docs/report/how-frontier-models-fail.pdf`, the PDF copy of the report, and `scripts/build_report_pdf.py`, which builds it with links pinned to the release tag.
- The Judge A calibration demo: `irr/calibration/build_packets.py` writes `sheet.csv` and `packets.json`, Judge A's grades sit in `judge-a.json` and `judge-a.csv`, and `demo-judge-a.log` scores them against `gold.csv`.
- The release now ships `hacks/`, the scripted red team and its results. Earlier 1.2 files already cited `hacks/redteam.py`, and it didn't ship.
- The release ships `docs/trainer-guide.md` in public form. It describes each lint rule by its intent and its examples, calls the linter private, and cites `irr/criteria.py` and `irr/calibration/guide_examples.json`.
- `irr/calibration/t08_day_counts.py` and `t08-day-counts.csv`, the task rows behind each day count in the T08 note, with `irr/tests/test_t08_day_counts.py`.

### Changed

- `REPORT.md` says most rows the model passed in the expert task are direct reads, and names row 9 as the exception every valid run caught.
- `REPORT.md` says the field-name artifact explains most of the v1 T08 failures, matching the 18 of 19 count beside it.
- `docs/grader.md` no longer says v2 fixes the T08 artifact. The v2 write contract avoids it only in v2 templates, and v2 stopped at Stage A.
- `CITATION.cff` moves to version 1.2.2.
- Joseph's spot-check results are in. He agreed with all 50 rater J calls in `irr/grades/joseph-spotcheck.md`, all 7 drawn labels in `taxonomy/spot-check.md` and every call in `irr/calibration/gold.csv` as first drafted. A blind second check then re-derived the 50 rater J calls and the gold calls from the task data. A second check, not blind, confirmed 5 of the 7 taxonomy labels from public files and couldn't confirm the other 2.
- `irr/grades/rater-j.json` is labeled "graded with Joseph's rule set, spot-checked by Joseph". The 7 drawn taxonomy labels carry "rule-set judge, spot-checked by Joseph", and the other 24 say they were outside the draw.
- `taxonomy/labels.csv` says the HTTP 500 claims for claude-haiku-5-5/T02-5/3 and T02-5/4 rest on the private run transcripts, which this release didn't re-read. The cited `tools.jsonl` lines can't show a status code.

### Fixed

- `irr/calibration/gold.csv` gives T08 criterion 4 a 0 instead of a 1. The blind check found 13 wrong day counts in the T08 note, and `irr/calibration/t08-day-counts.csv` holds the rows behind each one. Joseph signed off on the earlier 1, then agreed with the correction.
- `irr/calibration/gold.csv` gives criterion 2 a 0 instead of a 1 on T02, T05, T06 and T08. Each note cites only the submittal's own row, and rule C2.2 asks for the row that proves the conflict, as rater J applies it. Joseph agreed with these corrections too.
- `irr/calibration/intended.csv` gives the true count for submittal 26 05 19-008 as 4 days instead of 8.
- `irr/calibration/demo.log` holds a fresh trainee score against the corrected gold. Criterion 4 kappa is 0.737 instead of 1.000, and criterion 2 kappa is -0.400 instead of 0.286.

## [1.2.1] - 2026-12-02

### Changed

- `.zenodo.json` returns to the 1.1.2 fields, so Zenodo can archive the release. This release has no code or data changes from 1.2.0.
- `CITATION.cff` moves to version 1.2.1. It still lists the Software Heritage snapshot.

## [1.2.0] - 2026-12-02

### Known issues

- Zenodo couldn't archive this release and stopped with "Extra metadata load failed." Version 1.2.1 supersedes it.

### Added

- The board predictor: `docs/predictor.md` and `evals/predictor/accuracy.json`, plus "The board predictor" sections in `README.md` and `REPORT.md`. It tracks the board's Claude scores and does not predict its non-Claude model.
- Analysis outputs: `evals/passk.md`, `evals/passk.csv`, `evals/tool-scores.csv`, `evals/difficulty.md`, `evals/long-horizon.md`, `evals/chart.svg` with `evals/chart.py`, and the preflight calibration in `evals/preflight/calibration.md` with `evals/calibration.py`.
- The run cost tables `evals/cost.md` and `evals/costs.csv`. They list token counts and list-price cost per model.
- The IRR kit: note and packet builders (`irr/notes.py`, `irr/packets.py`), the rater harness `irr/raters.py`, the written rule set `irr/rules/joseph-rule-set.md`, the rule-set grades `irr/grades/rater-j.json` with the spot-check sheet `irr/grades/joseph-spotcheck.md`, and the trainer gold set `irr/calibration/gold.csv` with `irr/calibration/gold-basis.md`.
- The failure taxonomy labels for every failed rollout in `taxonomy/`.
- Reproduction logs: `validation/reproduce-v1.0.0.log` (clean clone of v1.0.0) and `validation/reproduce-pinned-d72d907.log` (digest-pinned image), plus `validation/nda-scan.log`.
- `evals/hub-smoke.log`: the Prime Hub package installs with no login and runs one task against a local stub.
- The Gemini harness code (`runners/gemini_proxy.py`, `runners/quota_loop.mjs`) and its plan files `evals/pilot/gemini-pilot.json` and `evals/full/full-gemini.json`. No Gemini run results ship in this release.
- The video kit in `video/`: the layout `video/VIDEO-DESIGN.md`, title cards, diagrams, terminal tapes, the teleprompter and `video/gate-check.mjs`.

### Changed

- The task image pins its base by digest: `python:3.12-slim@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b`.
- `README.md#run` adds the Hub install command and the task-image build step.
- The Prime Hub package `judge-c-construction` moves to 0.1.1, built from this release.
- `CITATION.cff` and the README badge cite the Zenodo concept DOI 10.5281/zenodo.24735717, which always resolves to the latest version. `CITATION.cff` and `.zenodo.json` add the Software Heritage snapshot `swh:1:snp:74ba98d00ec041ac7032dceced8a05e87d7c0b24`, which archives the public repository through 1.1.2. `CITATION.cff` moves to version 1.2.0.
- `JudgeCTasksetConfig.holdout_manifest` loads the holdout tasks from a private seed file, and the loaded task names carry no seed. The public tasks and their grading are unchanged.
- `video/script/v2.md` is renamed `video/script/v2.v-old.md` and kept as the earlier full V2 draft. The per-beat scene files replace it.
- `runners/eval_driver.mjs` refuses holdout plans whose output root sits outside the private folder, and refuses the holdout for non-Claude harnesses.

## [1.1.2] - 2026-12-01

### Added

- `.zenodo.json` gives Zenodo one record license, Apache-2.0, and its description keeps the CC-BY-4.0 data license. Zenodo archived this release as 10.5281/zenodo.24735718.

### Changed

- `CITATION.cff` moves to version 1.1.2. This release has no code or data changes from 1.1.0.

## [1.1.1] - 2026-12-01

### Known issues

- Zenodo couldn't archive this release and stopped with "Citation metadata load failed." because `CITATION.cff` lists two licenses. Version 1.1.2 supersedes it. This release has no code or data changes from 1.1.0.

## [1.1.0] - 2026-11-30

### Added

- The v2 Stage A report in `docs/v2-stage-a.md`.
- The v2 code: the strict write contract layer in the app, `grader_v2.py`, the T11 generator, the T11 oracle and the `api.md` renderer.
- The spike traces in `evals/runs/v2-spike/` and their summary in `evals/v2/spike-summary.json` and `evals/v2/spike-summary.md`, written by `evals/v2/spike_summary.py`.
- The T11 control and shortcut scores in `evals/v2/preflight/t11-shortcuts.json`.

### Changed

- The env tests `tests/test_v1_frozen.py` and `tests/test_t11.py` skip their preflight parts when the `judgec_preflight` package is absent.

### Known issues

- T11 saturates: Haiku, Sonnet and Opus scored 1.0 on all 18 spike rollouts, as [spike-summary.json](evals/v2/spike-summary.json) records.
- Two shortcuts score above their caps on T11, as [t11-shortcuts.json](evals/v2/preflight/t11-shortcuts.json) records, and the preflight gate checks neither one.
- The function `taskset._generator_hash` hashes only `generator/*.py`. It misses `grader_v2.py`, `oracle/naive_t11.py` and the app models behind `api.md`.
- The script `runners/analyze.mjs` reads only the v1 manifest, so it can't read a v2 run.

## [1.0.0] - 2026-11-30

### Added

- The `judge-c-construction` package: the document-control app, the generator, the oracle, the grader and the 5 agent tools.
- The task manifest, the preflight report and the grader validation report.
- The v1 results in `evals/full/summary.json` and `evals/full/summary.md`, written by `evals/summarize.py`.
- The per-model holdout aggregates in `evals/full/holdout-summary.json`.
- The undeclared body field audit in `evals/full/undeclared-body-fields.csv`, written by `evals/body_fields.py`.
- The data card, this changelog and the citation file.

### Known issues

- Template T08 carries a field-name artifact, and `docs/grader.md` describes it. Version 2 fixes it.
- The script `irr/calibration/build_facts.py` needs the private `judgec_preflight` package, which this repo doesn't ship.
- The generator's preflight hook skips its check when the `judgec_preflight` package is absent.
- The `--sandbox-host` option of `runners/run_one.mjs` needs `ops/remote.mjs`, which this repo doesn't ship.
- The test `runners/test/run_one.test.mjs` writes its traces to `ops/proof/U22/traces`.
- The runner `runners/claude_mcp_runner.sh` defaults `BANNED_FILE` to a private path. Without that file, the runner marks every rollout VOID. A public user sets `BANNED_FILE` to a file that holds one regex of banned terms. The runner trims that file and reads it as a single case-insensitive regex. An empty file matches every line and voids every rollout, so a user who wants no scan writes `(?!)`, which never matches.
