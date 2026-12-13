"""Проверки карточек проекта по экспорту tools/build.py --check."""

import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
CASES = (
    "05-project/release-row",
    "05-project/compare",
    "06-libraries/speed-table",
)
DELEGATE = """class Delegate:
    def __init__(self, base):
        self.base = base

    def fit(self, X, y):
        self.base.fit(X.copy(), y.copy())
        return self

    def predict(self, X):
        return self.base.predict(X.copy())
"""


def submissions(answers):
    release, compare, speed = [answers[task]["solution"] for task in CASES]
    for task, answer in zip(CASES, (release, compare, speed)):
        yield task, "author", True, answer

    sorted_release = release.replace(
        'same_day.loc[same_day["date"].idxmax()]',
        'same_day.sort_values("date", ascending=False).iloc[0]',
    )
    yield CASES[0], "sort-and-select", True, sorted_release
    yield CASES[0], "sort-and-select-without-empty-case", True, sorted_release.replace(
        '    if same_day.empty:\n        raise ValueError(f"{shop_id}: до {as_of} нет кассы за нужный день недели.")\n',
        '',
    )
    yield CASES[0], "target-minus-14", False, release.replace(
        'same_day = known[known["date"].dt.weekday == weekday]',
        'same_day = known[known["date"] == pd.Timestamp(target) - pd.Timedelta(days=14)]',
    )
    yield CASES[0], "last-seven-days-only", False, release.replace(
        'same_day = known[known["date"].dt.weekday == weekday]',
        'same_day = known[(known["date"].dt.weekday == weekday) & '
        '(known["date"] >= pd.Timestamp(as_of) - pd.Timedelta(days=7))]',
    )
    yield CASES[0], "release-day-is-future", False, release.replace(
        '< pd.Timestamp(as_of)', '<= pd.Timestamp(as_of)',
    )
    yield CASES[0], "weekday-of-release", False, release.replace(
        'pd.Timestamp(target).weekday()', 'pd.Timestamp(as_of).weekday()',
    )

    for task, answer, train, test, metric_line in (
        (CASES[1], compare, 'X[tr], y[tr]', 'X[~tr]', '    rows.append'),
        (CASES[2], speed, 'X_tr, y_tr', 'X_te', '    rmse ='),
    ):
        wrapped = DELEGATE + '\n' + answer.replace(
            '    fit_s = timed_fit(', '    model = Delegate(model)\n    fit_s = timed_fit(',
        )
        yield task, "same-estimator-through-wrapper", True, wrapped
        substitute = 'from sklearn.linear_model import LinearRegression\n' + answer
        substitute = substitute.replace(
            '    fit_s = timed_fit(name, model, ', '    fake = LinearRegression()\n    fit_s = timed_fit(name, fake, ',
        ).replace('pred, predict_ms = timed_predict(name, model,', '_, predict_ms = timed_predict(name, fake,')
        substitute = substitute.replace(metric_line, f'    pred = model.fit({train}).predict({test})\n' + metric_line)
        yield task, "measured-linear-with-other-metrics", False, substitute
        yield task, "wrapper-calls-correct-estimator-with-other-training-rows", False, wrapped.replace(
            'X.copy(), y.copy()', 'X.iloc[:-1], y.iloc[:-1]',
        )
        yield task, "wrapper-calls-correct-estimator-with-other-test-rows", False, wrapped.replace(
            'X.copy())', 'X.iloc[::-1])[::-1]',
        )
        yield task, "wrapper-returns-different-prediction", False, wrapped.replace(
            'return self.base.predict(X.copy())', 'return self.base.predict(X.copy()) + 1',
        )
        yield task, "fabricated-interval", False, answer + '\ntable["fit_s"] = 0.01\n'
        yield task, "table-metrics-from-other-prediction", False, answer.replace(
            metric_line, f'    pred = pred + 10\n' + metric_line,
        )
        if task == CASES[1]:
            yield task, "select-final-winner", False, answer + '\nbest = table["rmse"].idxmin()\n'
            yield task, "july-features-for-april", False, answer.replace(
                "prep(s, as_of='2025-04-01')", "X",
            )
        else:
            keyword_wrapper = wrapped.replace('fit(X.copy(), y.copy())', 'fit(X=X.copy(), y=y.copy())')
            keyword_wrapper = keyword_wrapper.replace('predict(X.copy())', 'predict(X=X.copy())')
            yield task, "other-model-seed", True, keyword_wrapper.replace('random_state=0', 'random_state=19')
            yield task, "other-split", False, answer.replace('random_state=42', 'random_state=19')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('export', type=Path)
    parser.add_argument('--prepare', action='store_true', help='Подготовить те же пробы для запуска в Pyodide.')
    args = parser.parse_args()
    answers = {f"{t['lesson'][5:]}/{t['id']}": t for t in json.loads(args.export.read_text())
               if t['lesson'].startswith('ch10/') and t['kind'] == 'task'}
    trials = list(submissions(answers))
    if args.prepare:
        print(json.dumps({"current": {task: answers[task] for task in CASES},
                          "trials": [dict(id=task, case=label, expected=wanted, code=source)
                                     for task, label, wanted, source in trials]}, ensure_ascii=False))
        return 0
    sys.path.insert(0, str(ROOT / 'site/assets'))
    import harness

    starting_dir = Path.cwd()
    mismatches = 0
    with tempfile.TemporaryDirectory(prefix='project-probes-') as stage:
        os.chdir(stage)
        try:
            for task, label, wanted, source in trials:
                card = answers[task]
                for filename in card['files']:
                    shutil.copyfile(ROOT / 'site/data' / filename, filename)
                result = harness.run(source, card['check'], card['setup'], card['display'])
                check = result['check'] or {}
                got = bool(check.get('passed'))
                mismatches += got != wanted
                print(json.dumps(dict(id=task, case=label, expected=wanted, passed=got, reply=check.get('msg'),
                                      error=result['error']), ensure_ascii=False), flush=True)
        finally:
            os.chdir(starting_dir)
    print(json.dumps(dict(probes=len(trials), mismatches=mismatches)))
    return int(bool(mismatches))


if __name__ == '__main__':
    raise SystemExit(main())
