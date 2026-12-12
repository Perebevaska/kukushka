import csv
from collections import Counter
from pathlib import Path


source = Path(__file__).resolve().parents[4] / "site/data/deliveries.csv"
with source.open(encoding="utf-8", newline="") as file:
    rows = list(csv.DictReader(file))

period_rows = [
    row for row in rows
    if "2026-09-01" <= row["created"][:10] < "2026-12-01"
]
assert len(period_rows) == len({row["delivery_id"] for row in period_rows})

total = Counter()
with_times = Counter()
late = Counter()
missing_times = 0
nonpositive_times = 0

for row in period_rows:
    courier = row["courier"]
    total[courier] += 1
    if not row["actual_min"] or not row["promised_min"]:
        missing_times += 1
        continue

    actual = int(row["actual_min"])
    promised = int(row["promised_min"])
    if actual <= 0 or promised <= 0:
        nonpositive_times += 1
        continue

    with_times[courier] += 1
    if actual > promised:
        late[courier] += 1

print(f"Строк в периоде: {len(period_rows)}")
print(f"Пустое время: {missing_times}; неположительное: {nonpositive_times}")
print("Курьер | Всего | С известным результатом | Опоздали | Доля")
for courier in total:
    share = late[courier] / with_times[courier]
    print(f"{courier} | {total[courier]} | {with_times[courier]} | {late[courier]} | {share:.1%}")
