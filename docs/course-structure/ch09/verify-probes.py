"""Сверка исходных вердиктов с сохранёнными ожиданиями и новой формулировкой."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name, count):
    rows = [json.loads(line) for line in (HERE / f'{name}.jsonl').read_text().splitlines()]
    cases = [row for row in rows if 'expected' in row]
    assert len(cases) == count, name
    return cases


# В этих трёх программах прежний эталон перестал отвечать условию.
retired = {
    ('03b-own-model/group-mean', 'author'),
    ('03b-own-model/group-mean', 'alternative'),
    ('05-project/bad-key', 'author'),
}
missed = {
    ('02-matrices/gram', 'population-covariance'),
    ('03b-own-model/class-cv', 'missing-scaler'),
    ('05-project/hidden-quality', 'round-before-call'),
    ('05-project/bad-key', 'subtract-rounded-r2'),
}
for runtime in ('cpython', 'pyodide'):
    for stage, differences in [('before', missed), ('after', retired)]:
        rows = read(f'expert-{stage}-{runtime}', 72)
        pairs = {(r['id'], r['case']): r for r in rows}
        assert len(pairs) == 72
        assert {k for k, r in pairs.items() if r['passed'] != r['expected']} == differences
        if stage == 'after':
            for key, row in pairs.items():
                target = row['expected'] and key not in retired
                assert row['passed'] == target, key
        print(runtime, stage, 'принято', sum(r['passed'] for r in rows), 'из', len(rows))

for name, count, mismatches in [
    ('previous-before', 59, 0), ('previous-after', 59, 0),
    ('lessons-probes', 44, 0), ('review-before', 29, 7), ('review-after', 30, 0),
]:
    rows = read(name, count)
    assert sum(r['passed'] != r['expected'] for r in rows) == mismatches, name
    print(name, count, 'расхождений', mismatches)
