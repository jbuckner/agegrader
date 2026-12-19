#!/usr/bin/env python3
"""Convert the WMA/USATF road standards spreadsheets to the package's JSON.

Source: https://github.com/AlanLyttonJones/Age-Grade-Tables (CC0-1.0), files
``<year> Files/MaleRoadStd<year>.xlsx`` and ``FemaleRoadStd<year>.xlsx``. The
``AgeStdSec`` sheet (standards in seconds; spelled ``AgeStanSec`` in the
2025 female file) is read.

Requires openpyxl (not a dependency of the package)::

    python scripts/convert_tables.py 2025 Male=path/MaleRoadStd2025.xlsx \\
        Female=path/FemaleRoadStd2025.xlsx -o agegrader/data/2025.json
"""

from __future__ import annotations

import argparse
import json
import re

import openpyxl

KM_PER_MILE = 1.609344
NAMED = {
    "h. mar": 21.0975,
    "marathon": 42.195,
}


def column_distance(label: str) -> float:
    key = label.strip().lower()
    if key in NAMED:
        return NAMED[key]
    m = re.fullmatch(r"([\d.]+)\s*(km|mile)", key)
    if not m:
        raise ValueError(f"unrecognised distance column {label!r}")
    value = float(m.group(1))
    return value if m.group(2) == "km" else round(value * KM_PER_MILE, 6)


def number(value: float) -> int | float:
    value = round(float(value), 6)
    return int(value) if value == int(value) else value


def read_sheet(path: str, gender: str) -> list[dict]:
    wb = openpyxl.load_workbook(path, data_only=True)
    # The sheet name has a typo in some files ("AgeStanSec").
    name = next(n for n in wb.sheetnames if re.fullmatch(r"AgeSt(d|an)Sec", n))
    ws = wb[name]
    rows = list(ws.iter_rows(values_only=True))
    header_idx = next(i for i, r in enumerate(rows) if r[0] == "Age")
    header = rows[header_idx]
    oc = next(r for r in rows if r[0] == "OC sec")
    ages = [r for r in rows if isinstance(r[0], int)]
    entries = []
    for col, label in enumerate(header):
        if col == 0 or not label:
            continue
        entries.append(
            {
                "seconds": number(oc[col]),
                "distance": column_distance(label),
                "gender": gender,
                "ages": [{"seconds": number(r[col]), "age": r[0]} for r in ages],
            }
        )
    return entries


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("year")
    parser.add_argument("sources", nargs="+", help="Gender=path/to/file.xlsx")
    parser.add_argument("-o", "--output", required=True)
    args = parser.parse_args()
    entries: list[dict] = []
    for src in args.sources:
        gender, path = src.split("=", 1)
        entries += read_sheet(path, gender[0].upper())
    with open(args.output, "w", encoding="utf-8") as out:
        out.write("[\n")
        out.write(",\n".join(json.dumps(e, separators=(",", ":")) for e in entries))
        out.write("\n]\n")


if __name__ == "__main__":
    main()
