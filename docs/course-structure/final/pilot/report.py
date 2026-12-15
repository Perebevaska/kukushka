"""Месячный отчёт мастерских за май 2026 года."""
import csv
from collections import Counter

revenue = Counter()
with open('payments.csv', encoding='utf-8', newline='') as payments:
    for row in csv.DictReader(payments):
        revenue[row['date'][:7]] += int(row['amount'])

april, may = revenue['2026-04'], revenue['2026-05']
change = (may - april) / april * 100
print(f'Апрель — {april} ₽. Май — {may} ₽.')
print(f'Выручка мастерских выросла на {change:.0f}%.')
