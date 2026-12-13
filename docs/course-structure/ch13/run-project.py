"""Исполнить проверенные вручную материалы в чистой папке с двумя учебными CSV."""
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
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline

HERE = Path(__file__).resolve().parent
SITE = HERE.parents[2] / 'site'
STUDENT = HERE / 'student'
PROJECT = STUDENT / 'project'
HISTORY = SITE / 'data/reviews_text.csv'
INPUT = SITE / 'data/reviews_new.csv'


def chronology():
    records = [json.loads(r) for r in (STUDENT / 'chronology.jsonl').read_text().splitlines()]
    steps = {'brief': ['brief.md', 'brief.csv'], 'rule': ['rule.md'],
             '05-project': ['project/predictions.csv', 'project/summary.csv', 'project/letter.md'],
             'transfer': ['transfer.md', 'period.csv', 'period.py'],
             'truth': ['check.md'], 'open': ['open.md']}
    assert [(r['stage'], r['file']) for r in records] == [
        (stage, f) for stage, files in steps.items() for f in files]
    for r in records:
        assert hashlib.sha256((STUDENT / r['file']).read_bytes()).hexdigest() == r['sha256']
    print('Зафиксированные материалы', len(records))


def read(path):
    frame = pd.read_csv(path, index_col='review_id')
    assert frame.index.is_unique and not frame.index.hasnans and not frame.isna().any().any()
    return frame


def match(path, frame):
    got = read(path)
    assert set(frame) == set(got)
    pd.testing.assert_frame_equal(got[frame.columns].sort_index(), frame.sort_index(),
                                  check_dtype=False, atol=1e-8, rtol=0)


def predict(batch, brief=False):
    history = read(HISTORY)
    low = history.rating.le(3).astype(int)
    if brief:
        train, _ = train_test_split(history.index, random_state=42, test_size=.25, stratify=low)
        history, low = history.loc[train], low.loc[train]

    def model(y):
        return make_pipeline(TfidfVectorizer(ngram_range=(1, 1 if brief else 2)),
                             LogisticRegression(max_iter=1000)).fit(history.text, y)

    result = pd.DataFrame(index=batch.index)
    result['p_neg'] = model(low).predict_proba(batch.text)[:, 1]
    result['neg'] = result.p_neg.ge(.5).astype(int)
    if brief:
        return result[['neg']]
    result['topic'] = model(history.topic).predict(batch.text)
    return result


def summarize(batch, preds, *, pair):
    rows = batch.join(preds, validate='one_to_one')
    dates = pd.to_datetime(rows.date)
    week = dates.dt.to_period('W-SUN')
    complete = week.dt.start_time.ge(dates.min()) & week.dt.end_time.dt.normalize().le(dates.max())
    counts = rows[complete].groupby(['shop_id', week[complete]]).neg.agg(['mean', 'size'])
    rates = counts['mean'].where(counts['size'].ge(30)).unstack()
    calendar = pd.period_range(week.min(), week.max(), freq='W-SUN')
    changes = rates.reindex(columns=calendar).diff(axis=1)
    shop, monday = changes.stack().idxmax()
    day = monday.start_time.strftime('%Y-%m-%d')
    focus = rows[rows.shop_id.eq(shop)]
    if pair:
        # Ученик до выдачи проекта выбрал две соседние недели для письма.
        # В карточке why и в дополнительной сверке используются обе части всего окна.
        focus = focus.loc[week.loc[focus.index].isin([monday - 1, monday])]
    before = focus.date.lt(day)
    topic = focus.loc[~before & focus.neg.eq(1), 'topic'].value_counts().idxmax()
    result = []
    for period, group in [('до', focus[before]), ('после', focus[~before])]:
        signals = group[group.neg.eq(1)]
        result.append(dict(shop_id=shop, change_date=day, period=period, reviews=len(group),
                           signals=len(signals), topic=topic, topic_signals=signals.topic.eq(topic).sum()))
    return pd.DataFrame(result)


def notebook(template=False, save=False):
    source = SITE / 'notebooks/ch13-project-template.ipynb' if template else PROJECT / 'project.ipynb'
    batch = read(INPUT)
    assert len(batch) == 4800
    if not template:
        expected = predict(batch)
        summary = summarize(batch, expected, pair=True)
        print(summary.to_string(index=False))
        window = summarize(batch, expected, pair=False)
        print('Весь период наблюдения')
        print(window.to_string(index=False))
        assert window[['reviews', 'signals', 'topic_signals']].values.tolist() == [
            [440, 162, 39], [372, 222, 129]]

        def compare(folder):
            match(folder / 'predictions.csv', expected)
            got = pd.read_csv(folder / 'summary.csv')
            assert set(got) == set(summary)
            pd.testing.assert_frame_equal(got[summary.columns], summary, check_dtype=False)
        compare(PROJECT)

    with tempfile.TemporaryDirectory() as name:
        root = Path(name)
        for key in ('MPLCONFIGDIR', 'IPYTHONDIR', 'JUPYTER_CONFIG_DIR', 'JUPYTER_RUNTIME_DIR',
                    'JUPYTER_DATA_DIR'):
            os.environ[key] = str(root / key)
        work = root / 'work'
        (work / 'data').mkdir(parents=True)
        for src in (HISTORY, INPUT):
            shutil.copy(src, work / 'data')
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
            compare(work)
            for cell in nb.cells:
                for out in cell.get('outputs', []):
                    if out.output_type == 'stream':
                        for base in (work, work.resolve()):
                            out.text = out.text.replace(str(base) + '/', '')
            nbformat.write(nb, path)
            for filename in ['predictions.csv', 'summary.csv']:
                (work / filename).unlink()
            subprocess.run([sys.executable, str(SITE / 'notebooks/check_notebook.py'),
                            path.name, '--timeout', '240'], cwd=work, check=True, timeout=600)
            compare(work)
            if save:
                shutil.copyfile(path, source)
        print(source.name, 'исполнено ячеек', sum(c.get('execution_count') is not None for c in nb.cells))


def transfer():
    brief = read(HERE / 'brief.csv')
    match(STUDENT / 'brief.csv', predict(brief, brief=True))
    batch = read(HERE / 'period.csv')
    expected = predict(batch)
    match(STUDENT / 'period.csv', expected)
    print('Записка и перенос', len(brief), len(batch))
    for pair in [True, False]:
        print(summarize(batch, expected, pair=pair).to_string(index=False))
    altered = batch.iloc[::-1].copy()
    i = expected.neg.idxmin()
    altered.at[i, 'text'] = batch.at[expected.neg.idxmax(), 'text']
    assert predict(altered).at[i, 'neg'] != expected.at[i, 'neg']
    for frame in [batch, batch.iloc[::-1], altered]:
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            shutil.copy(HISTORY, work)
            shutil.copy(STUDENT / 'period.py', work)
            frame.to_csv(work / 'input.csv')
            subprocess.run([sys.executable, '-B', 'period.py', HISTORY.name, 'input.csv', 'out.csv'],
                           cwd=work, check=True, timeout=120)
            match(work / 'out.csv', predict(frame))
    print('Перенос проверен на исходной, переставленной и изменённой партиях')


def audit():
    cases = [
        (INPUT, SITE / 'data/reviews_new_gold.csv', PROJECT / 'predictions.csv', PROJECT / 'letter.md',
         ['N-52425', 'N-52999'], [(95, 95, 33, 33), (89, 89, 53, 53)]),
        (HERE / 'period.csv', HERE / 'sample.csv', STUDENT / 'period.csv', STUDENT / 'transfer.md',
         ['M-0245', 'M-0329'], [(60, 30, 6, 6), (60, 24, 20, 20)]),
    ]
    for data, labels, output, letter, quotes, counts in cases:
        batch, predictions = read(data), read(output)
        pair = summarize(batch, predictions, pair=True)
        truth = read(labels).complaint.iloc[::-1]
        assert truth.index.isin(batch.index).all()
        joined = batch.join(predictions, validate='one_to_one').join(truth, validate='one_to_one')
        print('Охват', len(truth), '/', len(joined))
        date = pd.to_datetime(joined.date)
        for i, key in enumerate(quotes):
            monday = pd.Timestamp(pair.change_date[i]) - pd.Timedelta(weeks=1-i)
            rows = joined[joined.shop_id.eq(pair.shop_id[i]) & date.ge(monday) &
                          date.lt(monday + pd.Timedelta(weeks=1))]
            assert key in rows.index and key in letter.read_text() and rows.at[key, 'text'] in letter.read_text()
            marked = rows.dropna(subset=['complaint'])
            assert (len(rows), len(marked), marked.neg.sum(), marked.complaint.sum()) == counts[i]
            print(key, monday.date(), counts[i])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--template', action='store_true', help='Только стартовый блокнот')
    mode.add_argument('--save-project', action='store_true', help='Только проект с записью выводов')
    args = parser.parse_args()
    if args.template:
        notebook(template=True)
    elif args.save_project:
        notebook(save=True)
    else:
        chronology()
        transfer()
        audit()
        notebook()
        chronology()
