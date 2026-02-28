"""Rehearse a late interruption, fresh approval and undo with fixed data."""
from gradebook import CLEAN, ReversibleDesk, fail_on, receipt


def report(label, before, after):
    totals = receipt(before, after)
    print(f"{label:12} " + " ".join(f"{k}={v}" for k, v in totals.items()))


def main():
    desk = ReversibleDesk()
    start = desk.current
    desk.begin(CLEAN)
    try:
        desk.confirm("APPLY DEMO", fail_on(3))
    except RuntimeError as error:
        if str(error) != "interrupted":
            raise
    else:
        raise RuntimeError("Expected an interruption")
    if desk.current != start or desk.pending is not None:
        raise RuntimeError("The attempt left edits or a pending review")
    report("interrupted", start, desk.current)
    desk.begin(CLEAN)
    updated = desk.confirm("APPLY DEMO")
    if receipt(start, updated) != {"revision": 1, "changed": 3, "filled": 4}:
        raise RuntimeError("Unexpected retry result")
    report("retried", start, updated)
    restored = desk.undo()
    if restored.cells != start.cells or restored.revision != 2:
        raise RuntimeError("Undo failed to restore the roster at a fresh revision")
    report("undone", updated, restored)


if __name__ == "__main__":
    main()
