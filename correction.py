"""Replace a complete fictional sheet and repeat confirmation."""
from collections import defaultdict
from preview import Review, allowed, fixture, receipt


def outcomes(review):
    grouped = defaultdict(list)
    for _, key, _, state in review.rows:
        grouped[key or "unmatched"].append(state)
    return {k: tuple(sorted(v)) for k,v in grouped.items()}


def changes(previous, replacement):
    left, right = outcomes(previous), outcomes(replacement)
    return {k:(left.get(k,()), right.get(k,()))
            for k in sorted(left.keys() | right.keys())
            if left.get(k) != right.get(k)}
