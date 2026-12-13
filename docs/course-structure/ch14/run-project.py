"""После просмотра работы запустить в учебном окружении с ядром python3."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import nbformat
from nbclient import NotebookClient
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

HERE = Path(__file__).resolve().parent
SITE = HERE.parents[2] / 'site'
STUDENT = HERE / 'student'
PROJECT = STUDENT / 'project'
DATA = SITE / 'data'
ARCHIVE, FIRST, SECOND = ('showcase.npz', 'showcase_day.npz', 'showcase_day_next.npz')
KEY = ['time', 'slot']


def chronology():
    names = {
        'rule': ['project/rule.md', 'project/policy.csv', 'project/predict.py', 'project/first.csv'],
        'release': ['project/second.csv'],
        'check': ['project/check.csv', 'project/letter.md', 'project/README.md', 'change.md'],
        'transfer': ['transfer.md'], 'open': ['open.md']
    }
    records = [json.loads(row) for row in (STUDENT / 'chronology.jsonl').read_text().splitlines()]
    assert [(r['stage'], r['file']) for r in records] == [
        (stage, f) for stage, files in names.items() for f in files]
    for r in records:
        assert hashlib.sha256((STUDENT / r['file']).read_bytes()).hexdigest() == r['sha256']
    print('Проверено зафиксированных файлов', len(records))


def masked(source, path, *, gap=False, shuffle=True):
    with np.load(source) as sample:
        keep = np.ones(len(sample['time']), dtype=bool)
        if gap:
            keep = (sample['slot'] != 0) | (sample['time'] != '20:45')
        pos = np.flatnonzero(keep)
        if shuffle:
            np.random.default_rng(1405).shuffle(pos)
        np.savez(path, **{k: sample[k][pos] for k in ('X', 'time', 'slot')})


def transform(images):
    rows = (images / 255).reshape(len(images), -1)
    return (rows - rows.mean(1, keepdims=True)) / rows.std(1, keepdims=True)


def classify(model, source, gap=False):
    with np.load(source) as sample:
        pred = model.predict(transform(sample['X']))
        frame = pd.DataFrame(dict(time=sample['time'], slot=sample['slot'], true=sample['y'], pred=pred))
    assert len(frame) == 732 and not frame.duplicated(KEY).any()
    if gap:
        frame = frame[(frame.time != '20:45') | (frame.slot != 0)]
    return frame.sort_values(['slot', 'time'])


def evaluate(frame, k, price):
    # Две независимые серии. Разрыв времени обрывает обе.
    calls, delays = [], []
    false = missed = repeated = 0
    for slot, batch in frame.groupby('slot'):
        last = start = None
        run = 0
        reached = False
        for row in batch.itertuples():
            hour, minute = map(int, row.time.split(':'))
            now = hour * 60 + minute
            gap = last is None or now != last + 15
            if gap or row.true != 0:
                missed += int(start is not None and not reached)
                start, reached = None, False
            if row.true == 0 and start is None:
                start = now
            if gap or row.pred != 0:
                run = 0
            run += int(row.pred == 0)
            last = now
            if run != k:
                continue
            calls.append((row.time, slot))
            if start is None:
                false += 1
            elif reached:
                repeated += 1
            else:
                reached = True
                delays.append(now - start)
        missed += int(start is not None and not reached)
    cost = price * false + 300 * missed + 30 * repeated + sum(delays)
    metrics = dict(price=price, k=k, n_alerts=len(calls), false=false, missed=missed,
                   repeated=repeated, delay_total=sum(delays),
                   delay_minutes=np.mean(delays) if delays else None, cost=cost)
    return metrics, set(calls)


def release(frame, choices=None):
    predictions = frame[KEY + ['pred']].copy()
    metrics, winners = [], {}
    for price in [120, 20]:
        options = [choices[price]] if choices else [1, 2, 3]
        trials = [evaluate(frame, k, price) for k in options]
        metrics.extend(m for m, _ in trials)
        winner, calls = min(trials, key=lambda x: (x[0]['cost'], x[0]['k']))
        winners[price] = winner['k']
        predictions[f'call{price}'] = [int(pair in calls) for pair in zip(frame.time, frame.slot)]
    return predictions, pd.DataFrame(metrics), winners


def expected():
    with np.load(DATA / ARCHIVE) as sample:
        model = RandomForestClassifier(n_estimators=100, random_state=0)
        model.fit(transform(sample['X']), sample['y'])
    first, policy, selected = release(classify(model, DATA / FIRST))
    assert selected == {120: 2, 20: 1}
    second, check, _ = release(classify(model, DATA / SECOND), selected)
    changed, costs, _ = release(classify(model, DATA / SECOND, gap=True), selected)
    for result in [policy, check, costs]:
        print(result.to_string(index=False))
    return {'first.csv':first, 'policy.csv':policy, 'second.csv':second, 'check.csv':check}, changed


def match(path, target):
    actual = pd.read_csv(path)
    keys = KEY if 'time' in target else ['price', 'k']
    assert set(actual) == set(target), path.name
    assert not actual.duplicated(keys).any(), path.name
    pd.testing.assert_frame_equal(actual[target.columns].set_index(keys).sort_index(),
                                  target.set_index(keys).sort_index(), check_dtype=False,
                                  rtol=0, atol=1e-8, obj=path.name)


def verify_cli(files, changed):
    for gap, shuffle in [(False, False), (False, True), (True, True)]:
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            shutil.copy(DATA / ARCHIVE, work)
            shutil.copy(PROJECT / 'predict.py', work)
            masked(DATA / SECOND, work / 'camera.npz', gap=gap, shuffle=shuffle)
            subprocess.run([sys.executable, '-B', 'predict.py', ARCHIVE, 'camera.npz', 'output.csv'],
                           cwd=work, check=True, timeout=100)
            match(work / 'output.csv', changed if gap else files['second.csv'])
    print('Снимки без меток, перестановка и пропуск проверены')


def notebook(template=False, save=False):
    source = SITE / 'notebooks/ch14-project-template.ipynb' if template else PROJECT / 'project.ipynb'
    if not template:
        files, changed = expected()
        for file, target in files.items():
            match(PROJECT / file, target)
        verify_cli(files, changed)
        second = files['second.csv']
        files['alerts_next.csv'] = second.loc[second.call120 == 1, KEY]
        if (PROJECT / 'alerts_next.csv').exists():
            match(PROJECT / 'alerts_next.csv', files['alerts_next.csv'])

    with tempfile.TemporaryDirectory() as name:
        base = Path(name)
        for key in ('MPLCONFIGDIR', 'IPYTHONDIR', 'JUPYTER_CONFIG_DIR', 'JUPYTER_RUNTIME_DIR',
                    'JUPYTER_DATA_DIR'):
            os.environ[key] = str(base / key)
        work = base / 'work'
        (work / 'data').mkdir(parents=True)
        for file in [ARCHIVE, FIRST] if template else [ARCHIVE, FIRST, SECOND, 'showcase_inventory.npz']:
            shutil.copy(DATA / file, work / 'data')
        if not template:
            shutil.copy(PROJECT / 'predict.py', work)
        nb = nbformat.read(source, 4)
        for cell in nb.cells:
            if cell.cell_type == 'code':
                cell.outputs = []
                cell.execution_count = None
        path = work / source.name
        nbformat.write(nb, path)
        NotebookClient(nb, kernel_name='python3', timeout=240).execute(cwd=str(work))
        nbformat.validate(nb)
        if not template:
            for file, target in files.items():
                match(work / file, target)
                (work / file).unlink()
            for cell in nb.cells:
                for out in cell.get('outputs', []):
                    if out.output_type == 'stream':
                        for folder in (work, work.resolve()):
                            out.text = out.text.replace(str(folder) + '/', '')
            nbformat.write(nb, path)
            subprocess.run([sys.executable, str(SITE / 'notebooks/check_notebook.py'),
                            path.name, '--timeout', '240'], cwd=work, check=True, timeout=600)
            for file, target in files.items():
                match(work / file, target)
            if save:
                shutil.copyfile(path, source)
        print(source.name, 'исполнено ячеек', sum(c.get('execution_count') is not None for c in nb.cells))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--template', action='store_true', help='Только стартовый блокнот')
    mode.add_argument('--camera', type=Path, help='Выдать перемешанные снимки второй смены без меток')
    mode.add_argument('--save-project', action='store_true', help='Проверить проект и записать выводы')
    args = parser.parse_args()
    if args.camera:
        masked(DATA / SECOND, args.camera)
    elif args.template:
        notebook(template=True)
    elif args.save_project:
        notebook(save=True)
    else:
        chronology()
        notebook()
        chronology()
