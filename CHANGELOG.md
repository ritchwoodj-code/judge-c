# Changelog

This file follows the Keep a Changelog format, and Judge-C uses semantic versioning.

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
