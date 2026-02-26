"""Offline rehearsal using only the bundled fictional gradebook."""
import csv
import io
from decimal import Decimal
import re


def slot(value):
    key = value.strip().upper()
    if not re.fullmatch(r"DEMO-0[1-6]", key):
        raise ValueError("unknown slot")
    return key


def score(text):
    text = text.strip()
    if not re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{1,2})?", text):
        raise ValueError("check score")
    value = Decimal(text)
    if value > 100:
        raise ValueError("check score")
    return value


def read_sheet(text):
    reader = csv.reader(io.StringIO(text), strict=True)
    try:
        if next(reader, []) != ["slot", "score"]:
            raise ValueError("check header")
        return list(reader)
    except csv.Error:
        raise ValueError("malformed sheet") from None


def parse(row):
    if len(row) != 2:
        try:
            key = slot(row[0]) if row else None
        except ValueError:
            key = None
        return key, None, "width"
    try:
        key = slot(row[0])
    except ValueError:
        return None, None, "unknown"
    try:
        return key, score(row[1]), "valid"
    except ValueError:
        return key, None, "invalid"


def candidates(rows):
    records = [parse(row) for row in rows]
    seen, duplicates = set(), set()
    for key, _, _ in records:
        if key in seen and key:
            duplicates.add(key)
        seen.add(key)
    return [(k, v, "duplicate" if k in duplicates else reason)
            for k, v, reason in records]


def roster(entries):
    book = {}
    for name, mark in entries:
        key = slot(name)
        if key in book:
            raise ValueError("duplicate roster slot")
        book[key] = None if mark is None else score(mark)
    return book


def classify(book, key, value):
    if key not in book:
        return "missing"
    if book[key] is None:
        return "ready"
    return "unchanged" if value == book[key] else "occupied"


def preview(book, text):
    rows = []
    for line, (key, value, reason) in enumerate(candidates(read_sheet(text)), 2):
        if reason == "valid":
            reason = classify(book, key, value)
        rows.append((line, key, value if reason == "ready" else None, reason))
    return tuple(rows)


def summary(rows):
    totals = {}
    for _, _, _, status in rows:
        totals[status] = totals.get(status, 0) + 1
    return totals


def allowed(rows):
    states = set(summary(rows))
    return "ready" in states and states <= {"ready", "unchanged"}


class Review:
    def __init__(self, book, text):
        self._start = dict(book)
        self._rows = preview(self._start, text)
        self._state = "open"

    @property
    def rows(self):
        return self._rows

    @property
    def state(self):
        return self._state

    def stale(self, book):
        return self._start != book


    def _require_open(self):
        if self.state != "open":
            raise RuntimeError("closed review")

    def cancel(self):
        self._require_open()
        self._state = "canceled"


    def confirm(self, book, phrase):
        self._require_open()
        if self.stale(book):
            self._state = "expired"
            raise RuntimeError("roster changed")
        if phrase != "APPLY DEMO" or not allowed(self.rows):
            raise ValueError("review blocked")
        updated = dict(book)
        for _, key, value, state in self.rows:
            if state == "ready":
                updated[key] = value
        self._state = "applied"
        return updated


def fixture(clean=False):
    book = roster([("DEMO-01",None), ("DEMO-02","0"), ("DEMO-03",None)])
    text = "slot,score\nDEMO-01,86.5\nDEMO-02,0\nDEMO-03,77"
    if not clean:
        text = "slot,score\nDEMO-01,86.5\nDEMO-02,80\nDEMO-03,77\nDEMO-03,75\nDEMO-04,10"
    return book, Review(book, text)


def display(review):
    for number, key, value, status in review.rows:
        shown = "-" if value is None else str(value)
        yield f"{number:>3}  {key or '-------'}  {shown:>6}  {status}"


def receipt(review):
    counts = summary(review.rows)
    return {"state":review.state, "counts":counts,
            "applied":counts.get("ready",0) if review.state == "applied" else 0}


def rehearse(clean, read=input, write=print):
    book, review = fixture(clean)
    for line in display(review):
        write(line)
    if allowed(review.rows):
        try:
            answer = read("Type APPLY DEMO to update a copy or Enter to cancel. ")
        except (KeyboardInterrupt, EOFError):
            answer = ""
        if answer == "APPLY DEMO":
            book = review.confirm(book, answer)
        else:
            review.cancel()
    else:
        write("Resolve blocked rows before confirmation.")
        review.cancel()
    return receipt(review), book


if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clean", action="store_true", help="show the confirmable batch")
    result, _ = rehearse(parser.parse_args().clean)
    print()
    print(json.dumps(result, sort_keys=True))
