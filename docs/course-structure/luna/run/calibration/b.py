"""Reproducible checks for B's shortlisted edge cases (stdlib only).
Run with python3 /tmp/luna15/b.py. Runtime harness was not present in supplied tree.
"""
import json
from pathlib import Path

cards = json.loads(Path('build/luna-old-cards.json').read_text())
by_id = {(c.get('lesson', '').split('/')[-1], c.get('id')): c for c in cards}

# Static verification that data-changing reruns are represented in checks.
for key in [('11-comprehensions', 'filter'), ('11-comprehensions', 'top-key'),
            ('13-files', 'write'), ('13-files', 'loader'), ('14-project', 'file')]:
    c = by_id[key]
    print(key, 'check_has_rerun=', 'rerun_with' in c.get('check', ''),
          'check_mentions_temp=', 'TemporaryDirectory' in c.get('check', ''))

# The filter contract's boundary and fractional values.
checks = [300, 299.5, 25, 310]
assert [x for x in checks if x < 300] == [299.5, 25]

# 14 project regression fixtures include changed months / no accepted amounts.
check = by_id[('14-project', 'file')]['check']
for phrase in ['все суммы битые', 'пустой файл с заголовком', 'округление среднего чека']:
    assert phrase in check
print('14-project fixtures: all-bad months, header-only file, half-up/rounding sample present')

# Suspected cardinality issue worth probing if runtime becomes available:
# Python round(100.5) uses bankers' rounding (100), round(101.5) -> 102.
print('round(100.5)=', round(100.5), 'round(101.5)=', round(101.5))
