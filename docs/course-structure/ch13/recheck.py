"""Сверить пары журналов с исходным и действующим условием пустого поиска."""
import json
from pathlib import Path
import sys

here = Path(__file__).parent
logs = Path(sys.argv[1]) if len(sys.argv) > 1 else here


def read(folder, name):
    return [json.loads(row) for row in (folder / (name + '.jsonl')).read_text().splitlines()]


for base, new, size, errors, changes in [
    ('previous-before', 'previous-after', 65, 0, 1),
    ('review-before', 'review-after', 87, 20, 2),
    ('expert-probes', 'expert-fixed', 118, 7, 2),
    ('expert-probes', 'expert-after', 118, 7, 0),
]:
    old, current = read(here, base), read(logs, new)
    assert len(old) == len(current) == size
    assert sum(t['expected'] != t['passed'] for t in old) == errors
    revised = 0
    for a, b in zip(old, current):
        for k in ('lesson', 'id', 'label', 'fixture', 'case', 'name', 'code', 'expected'):
            assert a.get(k) == b.get(k), (k, a['id'])
        assert b.get('ok', True) and not b.get('error'), b['id']
        expected = a['expected']
        if changes and a['id'].split('/')[-1] == 'char-search' and expected:
            assert a['passed'] and 'ъъъъъ' in b['msg']
            expected = False
            revised += 1
        assert b['passed'] is expected, b
    assert revised == changes
    print(new, 'проверено', size, 'из них по уточнённому условию', revised)
