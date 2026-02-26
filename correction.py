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


def replace(previous, book, sheet):
    if previous.state != "open" or previous.stale(book):
        raise RuntimeError("restart review")
    revised = Review(book, sheet)
    previous.cancel()
    return revised


def reconciled(before, review, after):
    if review.state != "applied" or review.stale(before) or before.keys() != after.keys():
        return False
    expected = {key:value for _,key,value,state in review.rows if state == "ready"}
    changed = {k:v for k,v in after.items() if before[k] != v}
    return changed == expected and len(changed) == receipt(review)["applied"]
