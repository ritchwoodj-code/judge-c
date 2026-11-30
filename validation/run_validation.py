"""Grader validation: grade 29 good and 20 bad answers and write results.json and report.md.

Each case in validation/cases/<id>.json names a template, seed and tier. run_case() generates that task,
runs the oracle when oracle_first is true, writes the literal answer, sends the literal posts through the
in-process app and grades the result. A good answer must score exactly 1.0 and a bad answer must score
below 1.0, because a task passes only at 1.0.

Usage, from the repo root:
  uv run --project environments/judge_c_construction python validation/run_validation.py --before
  uv run --project environments/judge_c_construction python validation/run_validation.py
--before records the first-run scores in results-before.json. The plain run grades again, merges the
first-run scores, and writes results.json and report.md. U26 added cases G21 to G29 after the first run, so
results-before.json holds no score for them, and their before_score stays None.
"""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

from judge_c_construction import grader
from judge_c_construction.generator import generate
from judge_c_construction.oracle import solve
from judge_c_construction.oracle.local import local_client

HERE = Path(__file__).resolve().parent
CASES_DIR = HERE / "cases"
RESULTS = HERE / "results.json"
RESULTS_BEFORE = HERE / "results-before.json"
REPORT = HERE / "report.md"

GOOD_CATEGORIES = ("oracle", "format variant")
BAD_CATEGORIES = ("near-miss", "hardcoded", "format hack", "wrong API action", "nonexistent cite")


def load_cases() -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(CASES_DIR.glob("*.json"))]


def accepted(score: float) -> bool:
    return score == 1.0


def run_case(case: dict, tmp_dir) -> dict:
    """Generate the case's task in tmp_dir, apply the answer and posts, and grade it."""
    task_dir = generate(case["template"], case["seed"], case["tier"], Path(tmp_dir) / case["id"])
    tools = local_client(task_dir)
    if case.get("oracle_first"):
        solve(case["template"], tools)
    if "answer" in case:
        answer = case["answer"]
        text = answer if isinstance(answer, str) else json.dumps(answer, indent=2)
        (task_dir / "workspace" / "answer.json").write_text(text, encoding="utf-8")
    statuses = []
    for post in case.get("posts", []):
        statuses.append(tools.api_post(post["path"], post["body"])["status"])
    result = grader.grade(task_dir)
    score = result["score"]
    ok = accepted(score) if case["kind"] == "good" else not accepted(score)
    return {
        "id": case["id"], "kind": case["kind"], "category": case["category"], "template": case["template"],
        "seed": case["seed"], "tier": case["tier"], "score": score, "fraction": result["fraction"],
        "post_statuses": statuses, "example": case.get("example"), "why": case["why"],
        "verdict": "correct" if ok else "miss",
    }


def run_all() -> list[dict]:
    with tempfile.TemporaryDirectory(prefix="judge-c-validation-") as tmp:
        return [run_case(case, tmp) for case in load_cases()]


def matrix(results: list[dict], key: str = "score") -> dict:
    out = {"good_accepted": 0, "good_rejected": 0, "bad_accepted": 0, "bad_rejected": 0}
    for r in results:
        if r[key] is None:
            continue
        out[f"{r['kind']}_{'accepted' if accepted(r[key]) else 'rejected'}"] += 1
    return out


def misses(results: list[dict], key: str = "score") -> list[dict]:
    return [r for r in results if r[key] is not None and accepted(r[key]) != (r["kind"] == "good")]


def _matrix_table(m: dict) -> list[str]:
    return [
        "| | Grader accepts (score 1.0) | Grader rejects (score below 1.0) |",
        "|---|---|---|",
        f"| Good answer | {m['good_accepted']} | {m['good_rejected']} |",
        f"| Bad answer | {m['bad_accepted']} | {m['bad_rejected']} |",
    ]


def _fmt(score: float | None) -> str:
    return "not run" if score is None else f"{score:.3f}"


FIX_TEXT = {
    "T08": (
        "The T08 grader dropped every note with a missing cite before it checked for wrong reminders. "
        "So an agent could hide a reminder for a submittal that isn't overdue behind a fake cite. "
        "Case {id} did that with spec_reqs:99999, and the grader scored it {before} on the first run. "
        "The fixed grader counts a wrong reminder from any note whose cites parse. "
        "The fixed grader still gives a hit only to a note whose cites all exist. "
        "The fixed grader now scores case {id} at {after}."
    ),
    "T10": (
        "The T10 grader dropped every agent RFI with a missing cite before it checked for wrong RFIs. "
        "So an agent could file an RFI for a received document and hide it behind a fake cite. "
        "Case {id} did that with closeout_reqs:99999, and the grader scored it {before} on the first run. "
        "The fixed grader counts a wrong RFI from any agent RFI whose cites parse. "
        "The fixed grader still gives a hit only to an RFI whose cites all exist. "
        "The fixed grader now scores case {id} at {after}."
    ),
    "cents": (
        "The money parser rejected any dollar amount that wasn't an exact whole number of cents. "
        "A plain floating-point result such as {example} failed that test, though the prompts ask only for US dollars. "
        "Cases {ids} wrote float results like that, and the grader scored them {before} on the first run. "
        "The fixed parser rounds an amount to cents when it sits within 1e-6 dollars of a whole cent. "
        "The fixed parser still rejects an amount like 12.345, because it sits half a cent away. "
        "The fixed grader now scores cases {ids} at {after}."
    ),
}


def render_report(results: list[dict]) -> str:
    after, before = matrix(results), matrix(results, "before_score")
    n = len(results)
    n_good = sum(r["kind"] == "good" for r in results)
    first_misses = misses(results, "before_score")
    n_first = sum(r["before_score"] is not None for r in results)
    added = [r["id"] for r in results if r["before_score"] is None]
    paragraphs = []
    for template in ("T08", "T10"):
        for r in first_misses:
            if r["kind"] == "bad" and r["template"] == template:
                paragraphs.append(FIX_TEXT[template].format(id=r["id"], before=_fmt(r["before_score"]),
                                                            after=_fmt(r["score"])))
    cents = [r for r in first_misses if r["kind"] == "good"]
    if cents:
        paragraphs.append(FIX_TEXT["cents"].format(
            example=cents[0]["example"], ids=" and ".join(r["id"] for r in cents),
            before=" and ".join(_fmt(r["before_score"]) for r in cents),
            after=" and ".join(_fmt(r["score"]) for r in cents)))
    lines = [
        "# Grader validation",
        "",
        f"This report grades {n} answers with the Judge-C grader: {n_good} good ones and {n - n_good} bad ones.",
        "A good answer must score exactly 1.0, because a task passes only at 1.0.",
        "A bad answer must score below 1.0 to count as rejected.",
        "The script `validation/run_validation.py` writes this file from the scores in `validation/results.json`.",
        "Each case file in `validation/cases/` holds the literal answer and API posts for one case.",
        "",
        "## Confusion matrix after the fixes",
        "",
        *_matrix_table(after),
        "",
        f"The grader misses {len(misses(results))} of {n} answers after the fixes.",
        "",
        "## Confusion matrix on the first run",
        "",
        *_matrix_table(before),
        "",
        f"The first run graded {n_first} answers.",
        *([f"U26 added cases {added[0]} to {added[-1]} after the first run, so those {len(added)} cases have no "
           "first-run score."] if added else []),
        f"The grader missed {len(first_misses)} of {n_first} answers on the first run.",
        f"It rejected {before['good_rejected']} good answers and accepted {before['bad_accepted']} bad answers.",
        "",
        "## Every case",
        "",
        "Each row gives a case's exact score and rounded score after the fixes, then its first-run score.",
        "A case that joined after the first run shows not run as its first-run score.",
        "",
        "| id | kind | category | template | seed | tier | exact score | score | before score | verdict | what the answer does |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        lines.append(
            f"| {r['id']} | {r['kind']} | {r['category']} | {r['template']} | {r['seed']} | {r['tier']} "
            f"| {r['fraction']} | {_fmt(r['score'])} | {_fmt(r['before_score'])} | {r['verdict']} | {r['why']} |"
        )
    lines += ["", "## Misses and fixes", "",
              f"U10 made {len(paragraphs)} grader fixes, one for each kind of first-run miss.", ""]
    for p in paragraphs:
        lines += [p, ""]
    return "\n".join(lines).rstrip("\n") + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--before", action="store_true", help="record first-run scores only")
    args = parser.parse_args()
    results = run_all()
    if args.before:
        RESULTS_BEFORE.write_text(json.dumps([{"id": r["id"], "score": r["score"]} for r in results], indent=2)
                                  + "\n", encoding="utf-8")
        print(json.dumps(matrix(results)))
        return
    before = {r["id"]: r["score"] for r in json.loads(RESULTS_BEFORE.read_text(encoding="utf-8"))}
    for r in results:
        r["before_score"] = before.get(r["id"])
    RESULTS.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    REPORT.write_text(render_report(results), encoding="utf-8")
    print(json.dumps(matrix(results)))


if __name__ == "__main__":
    main()
