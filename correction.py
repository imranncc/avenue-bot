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


def walkthrough():
    import json
    from preview import display
    book, old = fixture()
    print("Initial review", *display(old), sep="\n")
    new = replace(old, book, "slot,score\nDEMO-01,86.5\nDEMO-02,0\nDEMO-03,77")
    print("Changed outcomes", changes(old,new))
    print("Replacement review", *display(new), sep="\n")
    try:
        answer = input("Type APPLY DEMO to confirm the replacement. ")
    except (EOFError, KeyboardInterrupt):
        answer = ""
    if allowed(new.rows) and answer == "APPLY DEMO":
        result = new.confirm(book,answer)
        if not reconciled(book,new,result):
            raise RuntimeError("review mismatch")
    else:
        new.cancel()
    print()
    print(json.dumps(receipt(new),sort_keys=True))


if __name__ == "__main__":
    walkthrough()
