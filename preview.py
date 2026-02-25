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
