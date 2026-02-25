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
