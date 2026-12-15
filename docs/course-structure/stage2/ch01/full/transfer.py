"""Самостоятельный отчёт фонда за апрель 2026 года."""
import csv
import datetime as dt
import io
import json
from pathlib import Path


DATA = """payment_id,date,program,amount
009,2026-04-04,Книги,—
012,2026-04-12,Книги,80
009,2026-04-04,Питание,110
014,2026-04-15,Питание,240
012,2026-04-12,Книги,80
014,2026-04-15,Книги,240
017,2026-04-19,Книги,
018,2026-05-01,Питание,300
"""


def calculate(rows):
    first, bad, conflicts = {}, [], []
    outside = exact = april_rows = 0
    for raw in rows:
        date = dt.date.fromisoformat(raw["date"])
        if (date.year, date.month) != (2026, 4):
            outside += 1
            continue
        april_rows += 1
        try:
            amount = int(raw["amount"])
        except (ValueError, TypeError):
            bad.append(dict(raw))
            continue
        row = dict(raw)
        row["amount"] = amount
        key = row["payment_id"]
        if key in first:
            if row == first[key]:
                exact += 1
            else:
                conflicts.append([first[key], row])
            continue
        first[key] = row
    programs = {}
    for row in first.values():
        name = row["program"]
        programs[name] = programs.get(name, 0) + row["amount"]
    duplicates = exact + len(conflicts)
    assert april_rows == len(first) + len(bad) + duplicates
    return {
        "april_rows": april_rows, "outside": outside,
        "accepted": len(first),
        "total": sum(row["amount"] for row in first.values()),
        "programs": programs, "bad": bad, "exact": exact,
        "conflicts": conflicts, "duplicates": duplicates,
    }


rows = list(csv.DictReader(io.StringIO(DATA)))
original = calculate(rows)
reordered = list(rows)
reordered[3], reordered[5] = reordered[5], reordered[3]
changed = calculate(reordered)
base = Path(__file__).resolve().parent
(base / "transfer_result.json").write_text(
    json.dumps({"original": original, "reordered_014": changed},
               ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
print(json.dumps({"original": original, "reordered_014": changed},
                 ensure_ascii=False, indent=2))
