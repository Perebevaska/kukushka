import csv
from pathlib import Path


BASE = Path(__file__).parent


def analyze(rows, period='2026-04'):
    accepted = {}
    bad = []
    repeats = []
    conflicts = []
    outside = []
    for row in rows:
        if row['date'][:7] != period:
            outside.append(row)
            continue
        try:
            payment = dict(row)
            payment['amount'] = int(row['amount'])
        except (ValueError, TypeError):
            bad.append(row)
            continue
        payment_id = payment['payment_id']
        if payment_id not in accepted:
            accepted[payment_id] = payment
        elif payment == accepted[payment_id]:
            repeats.append(payment)
        else:
            conflicts.append((accepted[payment_id], payment))
    by_program = {}
    for payment in accepted.values():
        program = payment['program']
        by_program[program] = by_program.get(program, 0) + payment['amount']
    return {
        'source_rows': len(rows),
        'outside_period': len(outside),
        'accepted': len(accepted),
        'revenue': sum(p['amount'] for p in accepted.values()),
        'by_program': by_program,
        'bad_ids': [r['payment_id'] for r in bad],
        'exact_repeats': len(repeats),
        'conflicts': conflicts,
    }


with (BASE / 'payments.csv').open(encoding='utf-8', newline='') as source:
    rows = list(csv.DictReader(source))
original = analyze(rows)
positions = [i for i, row in enumerate(rows) if row['payment_id'] == '014']
reordered = list(rows)
a, b = positions
reordered[a], reordered[b] = reordered[b], reordered[a]
changed = analyze(reordered)
text = f'Исходный порядок:\n{original}\n\nПосле перестановки 014:\n{changed}\n'
(BASE / 'transfer_result.txt').write_text(text, encoding='utf-8')
print(text)
