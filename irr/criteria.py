"""The 5 transmittal-note criteria that raters grade 0 or 1.

The irr tools read the criteria here, so they run without the judgec_preflight package. The text
matches judgec_preflight.rubric.CRITERIA, and tests/test_criteria.py checks that whenever the
package is installed.
"""

CRITERIA = {
    1: "names each conflict by ID",
    2: "cites the table or row evidence",
    3: "states the required action",
    4: "makes no claim the data doesn't support",
    5: "is addressed to the correct party",
}
