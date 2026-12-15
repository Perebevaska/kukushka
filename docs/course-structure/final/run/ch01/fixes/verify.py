"""Сверка повторных попыток с текущей выдачей. Запуск из корня курса."""
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1]))
from lesson import RETAKE, materials

for mode in ('core', 'full'):
    keys = {}
    tasks = set()
    for name in RETAKE:
        _, questions, cards = materials('ch01', name, mode, retake=True)
        keys.update({(name, key): choice for key, choice in questions.items()})
        tasks.update((name, card['id']) for card in cards)
    records = [json.loads(line) for line in (here/mode/'attempts.jsonl').read_text().splitlines()]
    seen = set()
    for row in records:
        pair = row['name'], row['id']
        assert pair not in seen and row['passed'] and row['help'] == 0, pair
        seen.add(pair)
        if pair in keys:
            assert keys[pair] == row['answer'], pair
        else:
            assert pair in tasks and row['answer'].strip(), pair
    assert seen == tasks | set(keys)
    print(mode, 'всего', len(seen), 'программ', len(tasks), 'вопросов и прогнозов', len(keys))
