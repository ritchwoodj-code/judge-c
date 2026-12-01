"""The v2 template sets, declared once.

V2_TEMPLATES_BUILT have a generator and tier knobs. V2_TEMPLATES_PLANNED also covers the templates still to
come, so the grader and the preflight mutations dispatch them before they are built. The v1 templates T01 to T10
stay in generator/knobs.py, which the v1 freeze locks.
"""

V2_TEMPLATES_BUILT = ("T11",)
V2_TEMPLATES_PLANNED = ("T11", "T12", "T13", "T14", "T15")
