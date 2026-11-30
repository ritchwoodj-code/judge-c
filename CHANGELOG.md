# Changelog

This file follows the Keep a Changelog format, and Judge-C uses semantic versioning.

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
