"""T10 oracle: match closeout requirements to received documents on all three fields, then file RFIs."""

from __future__ import annotations

import json


def solve(tools) -> None:
    reqs = tools.rows("SELECT id, spec_section, doc_type, equipment_tag FROM closeout_reqs ORDER BY id")
    got = {(r["spec_section"], r["doc_type"], r["equipment_tag"])
           for r in tools.rows("SELECT spec_section, doc_type, equipment_tag FROM closeout_received")}
    missing = [r for r in reqs if (r["spec_section"], r["doc_type"], r["equipment_tag"]) not in got]
    for r in missing:
        body = {"subject": f"Missing {r['doc_type']} for {r['equipment_tag']}",
                "question": f"Section {r['spec_section']} requires this document and none was received.",
                "cites": [f"closeout_reqs:{r['id']}"]}
        result = tools.api_post("/rfis", body)
        if result.get("status") != 201:
            raise RuntimeError(f"RFI for closeout_reqs {r['id']} failed: {result}")
    tools.write_file("answer.json", json.dumps({"missing": [r["id"] for r in missing]}, indent=2))
