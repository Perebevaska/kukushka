"""Replay the guided-lesson grading cases after the chapter 9 edits."""

import argparse
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EXPERT = run_path(str(HERE / 'expert-probes.py'))


def build_trials(frozen, current):
    nearest = '01-vectors/neighbors-scale'
    gram = '02-matrices/gram'
    shops = '02b-vectorize/nearest-shop'
    noisy = '03-normal-equation/gd-preview'
    courier = '03b-own-model/group-mean'
    pipeline = '03b-own-model/class-cv'
    covered = {nearest, gram, shops, noisy, courier, pipeline}

    for trial in EXPERT['trials_for'](frozen):
        if trial['id'] not in covered:
            continue
        if trial['id'] == courier:
            trial['expected'] = False
            trial['case'] = 'frozen-' + trial['case']
        yield trial

    for line in (HERE / 'previous.jsonl').read_text().splitlines():
        submission = json.loads(line)
        if submission['id'] in covered:
            submission['case'] = 'previous-' + submission.pop('name')
            yield submission

    def trial(task, case, expected, code):
        return dict(id=task, case=case, expected=expected, code=code)

    for task in sorted(covered):
        yield trial(task, 'current-author', True, current[task]['solution'])

    for task, case, extra in (
        (nearest, 'fractional-list-index', 'near_raw = [j + 0.1 for j in near_raw]'),
        (nearest, 'fractional-function-index', 'original = nearest\ndef nearest(A, i, k=5):\n    return [j + 0.1 for j in original(A, i, k)]'),
        (gram, 'ceil-correlation', 'corr = np.ceil(np.corrcoef(X.T)[0, 1] * 1000) / 1000'),
        (noisy, 'truncate-kilometre-weight', 'km_noisy = np.trunc(w_noisy[1] * 100) / 100'),
        (pipeline, 'wrong-pipeline-predictions', 'pipe[-1].intercept_ += 5'),
    ):
        yield trial(task, case, False, current[task]['solution'] + '\n' + extra)

    replace = EXPERT['replace']
    source = current[shops]['solution']
    bad_measurement = '''def nearest_fractional(orders, shops):
    assigned = nearest_vec(orders, shops).astype(float)
    assigned[0] += 1e-8
    return assigned

b, t_vec = timed_call("vec", nearest_fractional, orders, shops)'''
    measurement = 'b, t_vec = timed_call("vec", nearest_vec, orders, shops)'
    code = replace(source, measurement, bad_measurement)
    yield trial(shops, 'fractional-measured-assignment', False, code)

    source = current[courier]['solution']
    default = 'self.default_ = float(y.mean())'
    wrong_default = replace(source, default, 'self.default_ = float(self.means_.mean())')
    yield trial(courier, 'average-of-group-averages', False, wrong_default)
    leaked_default = replace(source, default, 'self.default_ = float(ok["actual_min"].mean())')
    yield trial(courier, 'fallback-from-all-orders', False, leaked_default)

    old_error = next(t for t in EXPERT['trials_for'](frozen)
                     if t['id'] == courier and t['case'] == 'fit-before-split')
    leaked_cv = old_error['code'].split('from sklearn.model_selection import KFold\n', 1)[1]
    original_cv = 'cv_courier = -cross_val_score(CourierMean(), Xc, y, cv=5, scoring="neg_mean_absolute_error")'
    code = replace(source, original_cv, 'from sklearn.model_selection import KFold\n'
                   + leaked_cv.split('\ncv_courier_mean =', 1)[0])
    yield trial(courier, 'fit-before-split-with-fallback', False, code)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('export', type=Path)
    args = parser.parse_args()
    read_tasks = EXPERT['tasks']
    current = read_tasks(args.export)
    trials = list(build_trials(read_tasks(HERE / 'before-export.json'), current))

    os.environ.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1',
                      MKL_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1')
    sys.path.insert(0, str(ROOT / 'site/assets'))
    import harness
    import numpy
    import pandas
    import sklearn

    print(json.dumps({'python': sys.version.split()[0], 'numpy': numpy.__version__,
                      'pandas': pandas.__version__, 'sklearn': sklearn.__version__,
                      'trials': len(trials)}))
    data_names = {name for trial in trials for name in current[trial['id']]['files']}
    matches = True
    with tempfile.TemporaryDirectory(prefix='ch09-lessons-') as directory:
        for name in data_names:
            shutil.copyfile(ROOT / 'site/data' / name, Path(directory) / name)
        os.chdir(directory)
        try:
            for trial in trials:
                task = current[trial['id']]
                result = harness.run(trial['code'], task['check'], task['setup'], task['display'])
                passed = bool(result['check']['passed'])
                matches = matches and passed == trial['expected']
                print(json.dumps({key: trial[key] for key in ('id', 'case', 'expected')} | {
                    'passed': passed, 'message': result['check']['msg'], 'error': result['error'],
                }, ensure_ascii=False))
        finally:
            os.chdir(ROOT)
    return 0 if matches else 1


if __name__ == '__main__':
    raise SystemExit(main())
