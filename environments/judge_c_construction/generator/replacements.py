"""Seeds that preflight rejected, mapped to the seed that replaced each one.

Plan section 6 sets the rejected-seed rule. When preflight rejects a task, the generator swaps in the next
unused seed of the same template and tier. The keys are (template, tier, rejected seed) and the values are
the replacement seeds. The preflight report replays every entry, so each rejection stays listed in it.
"""

from __future__ import annotations

# Preflight check 3 rejected T03-2 (T03 easy seed 9) because keyword_grep scored 1.0 on it.
REPLACED_SEEDS: dict[tuple[str, str, int], int] = {("T03", "easy", 9): 40}


def replaced(template: str, tier: str, seed: int) -> int:
    """Return the seed that replaced (template, tier, seed), or the seed itself when preflight kept it."""
    return REPLACED_SEEDS.get((template, tier, seed), seed)
