# Changelog

This file follows the Keep a Changelog format, and Judge-C uses semantic versioning.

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
