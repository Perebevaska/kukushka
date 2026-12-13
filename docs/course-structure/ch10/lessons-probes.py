"""Проверка правок уроков 01–04 главы 10 на свежем экспорте."""

import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
KEYS = {
    '01-gradient/stop-rule', '01b-numeric/promise-time',
    '02-gd-many/grad-vec', '02-gd-many/one-step', '02-gd-many/decay',
    '02b-optimizers/adam-step', '03-boosting/toy-boost', '04-tuning/early-stop',
}
SPEC = importlib.util.spec_from_file_location('expert_probes', HERE / 'expert-probes.py')
expert = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(expert)


def trials(frozen, current):
    yield from (trial for trial in expert.submissions(frozen) if trial['id'] in KEYS)
    for line in (HERE / 'previous.jsonl').read_text().splitlines():
        old = json.loads(line)
        if old['id'] in KEYS and old['name'] == 'november':
            yield dict(id=old['id'], case='november', code=old['code'], expected=True)

    def add(task, case, code, expected=False, fixture=None, expected_output=None):
        return dict(id=task, case=case, code=code, expected=expected,
                    fixture=fixture, expected_output=expected_output)

    task = '02b-optimizers/adam-step'
    adam = frozen[task]['solution']
    yield add(task, 'fixed-beta', adam.replace('    m = b1 * m', '    b1, b2 = .9, .999\n    m = b1 * m'))
    yield add(task, 'scalar-first-step', adam + '\nfirst_step = first_step[0]')
    yield add(task, 'scalar-raw-first', adam + '\nraw_first = raw_first[0]')
    yield add(task, 'column-history', adam + '\nhistory = [row[:, None] for row in history]')

    task = '04-tuning/early-stop'
    early = current[task]['solution']
    selection = 'mean_absolute_error(y_val, p)'
    yield add(task, 'validation-rmse', early.replace(selection, 'np.sqrt(np.mean((y_val-p)**2))'))
    yield add(task, 'rounded-validation-mae', early.replace(selection, f'round({selection}, 2)'))
    yield add(task, 'test-mae-original', early + '\nprint(best_n, test_mae)', True, expected_output='221 3.81')
    yield add(task, 'changed-test-labels', early + '\nprint(best_n, test_mae)', True,
              fixture='changed-test-labels', expected_output='221 70.47')
    pick_test = early.replace(selection, 'mean_absolute_error(y_test, p)').replace(
        'gb.staged_predict(X_val)', 'gb.staged_predict(X_test)')
    yield add(task, 'select-on-changed-test-labels', pick_test, fixture='changed-test-labels')


def change_test_labels(path):
    import pandas as pd
    from sklearn.model_selection import train_test_split

    data = pd.read_csv(path)
    retained = data.loc[data['actual_min'].between(1, 299)]
    _, held_out = train_test_split(retained.index, test_size=0.25, random_state=42)
    data.loc[held_out, 'actual_min'] = 105
    data.to_csv(path, index=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('export', type=Path)
    args = parser.parse_args()
    current = expert.records(args.export)
    prepared = list(trials(expert.records(expert.FROZEN), current))

    os.environ.update(expert.THREAD_LIMITS)
    sys.path.insert(0, str(ROOT / 'site/assets'))
    import harness
    import numpy as np
    import pandas as pd
    import sklearn

    print(json.dumps(dict(python=sys.version.split()[0], numpy=np.__version__, pandas=pd.__version__,
                          sklearn=sklearn.__version__, trials=len(prepared), export=str(args.export)),
                     ensure_ascii=False))
    failures = 0
    original_directory = Path.cwd()
    with tempfile.TemporaryDirectory(prefix='ds-course-ch10-lessons-') as folder:
        os.chdir(folder)
        try:
            for trial in prepared:
                task = current[trial['id']]
                fixture = trial.get('fixture')
                for name in task['files']:
                    destination = Path(folder) / name
                    shutil.copyfile(ROOT / 'site/data' / name, destination)
                    if name == 'deliveries.csv' and fixture:
                        if fixture == 'changed-test-labels':
                            change_test_labels(destination)
                        else:
                            expert.fixture(fixture, destination)
                result = harness.run(trial['code'], task['check'], task['setup'], task['display'])
                passed = result['check']['passed']
                expected_output = trial.get('expected_output')
                output = result['out'].strip()
                matched = result['ok'] and passed == trial['expected']
                if expected_output is not None:
                    matched = matched and output.splitlines()[-1:] == [expected_output]
                failures += not matched
                print(json.dumps(expert.metadata(trial) | dict(passed=passed, matched=matched,
                      message=result['check']['msg'], error=result['error'], out=output),
                      ensure_ascii=False), flush=True)
        finally:
            os.chdir(original_directory)
    print(json.dumps(dict(matched=len(prepared) - failures, total=len(prepared))))
    return int(bool(failures))


if __name__ == '__main__':
    raise SystemExit(main())
