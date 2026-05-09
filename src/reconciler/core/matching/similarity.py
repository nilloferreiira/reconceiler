from __future__ import annotations

from rapidfuzz import fuzz

_DEFAULT_THRESHOLD = 85


def find_similar(values: list[str], threshold: float = _DEFAULT_THRESHOLD) -> list[list[str]]:
    """Return groups of similar strings from `values`.

    Two strings are similar when their ratio (0–100) meets `threshold`.
    Groups contain at least 2 items; items may appear in multiple groups.
    """
    if len(values) < 2:
        return []

    groups: list[list[str]] = []
    visited: set[int] = set()

    for i in range(len(values)):
        if i in visited:
            continue
        group = [values[i]]
        for j in range(i + 1, len(values)):
            score = fuzz.ratio(values[i], values[j])
            if score >= threshold:
                group.append(values[j])
                visited.add(j)
        if len(group) >= 2:
            visited.add(i)
            groups.append(group)

    return groups
