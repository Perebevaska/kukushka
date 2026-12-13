"""Парные пробы 09-project до и после редакции и перезапуск проектного блокнота."""
import contextlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import nbformat
import numpy as np
import pandas as pd
import scipy
import statsmodels

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LESSON = 'ch05/09-project'
DATA = ROOT / 'site/data/ab_promise.csv'
NOTEBOOKS = ROOT / 'site/notebooks'
sys.path[:0] = [str(ROOT / 'site/assets'), str(ROOT / 'tools')]
import harness
from make_notebooks import CH05_TEMPLATE, make_template


def load_export(path):
    return {
        row['id']: row for row in json.loads(path.read_text())
        if row['lesson'] == LESSON and row['kind'] == 'task'
    }


def verdict(task, code):
    checked = harness.run(code, task['check'], task['setup'], task['display'])
    assert checked['ok'], checked.get('error')
    return checked['check']


def pair(before, after, frame, name, card, code, was, becomes):
    frame.to_csv(DATA.name, index=False)
    old, new = verdict(before[card], code), verdict(after[card], code)
    assert (old['passed'], new['passed']) == (was, becomes), (card, name, old, new)
    print(f'{card} · {name} · {old["passed"]} → {new["passed"]} · {new["msg"]}', flush=True)


def probe_cards(before, after, frame):
    def exercise(label, card, code, was=True, becomes=True):
        pair(before, after, frame, label, card, code, was, becomes)

    for card, task in before.items():
        exercise('исходное решение', card, task['solution'])
        exercise('актуальное решение', card, after[card]['solution'])

    design = before['design']['solution']
    ordered_only = design.replace('short = ab[ab["distance_km"] < 2]',
                                  'short = ab[(ab["distance_km"] < 2) & ab["ordered"].eq(1)]')
    exercise('проверяет близкие обещания только у заказавших', 'design', ordered_only, becomes=False)
    exercise('подставляет True', 'design', design + '\npromise_ok = True', becomes=False)
    exercise('сравнивает множества дальних обещаний', 'design',
             design + '\nfar_same = set(far["promise_min"]) == {45, 60}', was=False, becomes=False)
    exercise('сортирует сессии и использует векторные ожидаемые сроки', 'design',
             design.replace('ab = pd.read_csv("ab_promise.csv", parse_dates=["ts"])',
                            'ab = pd.read_csv("ab_promise.csv", parse_dates=["ts"]).sort_values("ts", ascending=False)')
                   .replace('far["distance_km"].map(lambda x: 45 if x < 5 else 60)',
                            '45 + 15 * far["distance_km"].ge(5)'))
    exercise('ключ сессии в индексе и столбце', 'design',
             design + '\nab = ab.set_index("session_id", drop=False)')
    exercise('ключ сессии только в индексе', 'design', design + '\nab = ab.set_index("session_id")')
    exercise('дальние обещания только в A', 'design',
             design.replace('far_same =', 'far = far[far["group"].eq("A")]\nfar_same ='), becomes=False)
    exercise('дальние обещания только от 2 до 5 км', 'design',
             design.replace('far_same =', 'far = far[far["distance_km"].lt(5)]\nfar_same ='), becomes=False)
    exercise('дальние обещания только у заказавших', 'design',
             design.replace('far_same =', 'far = far[far["ordered"].eq(1)]\nfar_same ='), was=False, becomes=False)
    design_ns = {}
    exec(design, design_ns)
    exercise('подставляет p SRM из исходной выгрузки', 'design',
             design + f'\nsrm_p = {float(design_ns["srm_p"])!r}', becomes=False)

    late = before['late']['solution']
    exercise('эквивалентный χ² без поправки Йейтса', 'late', late + '''
from scipy.stats import chi2_contingency
p_late = chi2_contingency([[x["sum"], x["size"] - x["sum"]] for x in (a, b)], correction=False).pvalue
''')
    exercise('всегда отрицательный знак разницы', 'late',
             late + '\ndiff_pp = -abs(diff_pp)\nci = tuple(sorted(-abs(bound) for bound in ci))',
             becomes=False)
    exercise('опоздания в расчёте на сеансы без заказа', 'late',
             late.replace('orders.groupby', 'ab.fillna({"late": 0}).groupby'), was=False, becomes=False)

    money = before['money']['solution']
    exercise('через стандартные ошибки групп', 'money',
             money.replace('np.sqrt(A.var(ddof=1) / len(A) + B.var(ddof=1) / len(B))',
                           'np.hypot(stats.sem(A), stats.sem(B))'))
    exercise('дисперсия с ddof=0', 'money', money.replace('ddof=1', 'ddof=0'), becomes=False)
    exercise('денежные границы округлены', 'money',
             money + '\nrev_lo, rev_hi = round(rev_lo, 1), round(rev_hi, 1)', becomes=False)
    exercise('средняя выручка только среди заказов', 'money',
             money.replace('ab.loc', 'orders.loc'), was=False, becomes=False)
    exercise('всегда отрицательный центр денежного интервала', 'money', money + '''
center = -abs((rev_lo + rev_hi) / 2)
rev_lo, rev_hi = center - 1.96 * se, center + 1.96 * se
''', becomes=False)

    decision = before['decision']['solution']
    exercise('выбирает заказы по заполненному late', 'decision',
             decision.replace('ab[ab["ordered"] == 1]', 'ab.dropna(subset=["late"])'),
             was=False)
    exercise('считает late по фактическому и обещанному времени', 'decision',
             decision.replace('    late_d, late_p = share_test(ab[ab["ordered"] == 1], "late")', '''
    orders = ab.dropna(subset=["actual_min"]).copy()
    orders["late"] = orders["actual_min"].gt(orders["promise_min"]).astype(float)
    late_d, late_p = share_test(orders, "late")
'''.lstrip('\n')), was=False)
    exercise('обратный порядок выборок в двустороннем тесте', 'decision',
             decision.replace('ttest_ind(B, A', 'ttest_ind(A, B'))
    exercise('сравнивает после округления', 'decision',
             decision.replace('rev_lo > -DELTA', 'round(rev_lo, 1) > -DELTA'), was=False, becomes=False)
    exercise('внедряет при равенстве нижней границы', 'decision',
             decision.replace('rev_lo > -DELTA', 'rev_lo >= -DELTA'), was=False, becomes=False)
    exercise('отклоняет при равенстве верхней границы', 'decision',
             decision.replace('rev_hi < -DELTA', 'rev_hi <= -DELTA'), was=False, becomes=False)
    exercise('пропускает SRM', 'decision',
             decision.replace('srm_p < 0.01 or ', ''), was=False, becomes=False)
    exercise('голосует только по денежной границе', 'decision',
             decision.replace('not (late_p < 0.05 and late_d < 0) or ', ''), becomes=False)
    exercise('достаточно значимости без направления', 'decision',
             decision.replace(' and late_d < 0', ''), becomes=False)
    exercise('достаточно направления без значимости', 'decision',
             decision.replace('late_p < 0.05 and ', ''), becomes=False)

    for delta, label, expected in (
        (0, 'исходная выгрузка', 'неопределённо'),
        (80, 'плюс 80 ₽ к заказам B', 'внедрять'),
        (-80, 'минус 80 ₽ к заказам B', 'не внедрять'),
    ):
        shifted = frame.copy()
        shifted.loc[shifted['group'].eq('B') & shifted['ordered'].eq(1), 'amount'] += delta
        shifted.to_csv(DATA.name, index=False)
        task = after['money']
        ns = {}
        exec(task['setup'] + '\n' + task['solution'], ns)
        assert verdict(task, task['solution'])['passed']
        exec(after['decision']['solution'], ns)
        got = ns['promise_report'](shifted)['decision']
        assert got == expected, (label, got)
        print(f'{label} · денежный интервал [{ns["rev_lo"]:.8f}, {ns["rev_hi"]:.8f}] · {got}', flush=True)


def probe_submission(after, directory, student=None):
    fixture_site = directory / 'site'
    fixture_nb = fixture_site / 'notebooks'
    fixture_tasks = fixture_nb / 'tasks'
    fixture_tasks.mkdir(parents=True)
    for folder, source in (
        (fixture_nb, NOTEBOOKS / 'dsc.py'),
        (fixture_site / 'assets', ROOT / 'site/assets/harness.py'),
        (fixture_site / 'data', DATA),
        (directory / 'data', DATA),
    ):
        folder.mkdir(exist_ok=True)
        shutil.copyfile(source, folder / source.name)
    submission_tasks = {f'{LESSON}/{card}': {**task, 'title': card} for card, task in after.items()}
    (fixture_tasks / 'ch05.json').write_text(json.dumps({'tasks': submission_tasks}, ensure_ascii=False))

    env = os.environ.copy()
    for name in ('IPYTHONDIR', 'JUPYTER_CONFIG_DIR', 'JUPYTER_DATA_DIR', 'JUPYTER_RUNTIME_DIR', 'MPLCONFIGDIR'):
        env[name] = str(directory / name.lower())
    env['PATH'] = str(Path(sys.executable).parent) + os.pathsep + env['PATH']

    def solution(card):
        return after[card]['solution']

    design = solution('design').splitlines()[3:]
    late = solution('late').splitlines()[2:]
    money = solution('money').splitlines()[2:]
    diagnostics = '\n\n'.join(solution(card) for card in ('conversion', 'ratings', 'cities', 'chart'))
    report_definition = solution('decision').rsplit('\npromise_report(pd.read_csv', maxsplit=1)[0]
    fills = ['\n'.join(design), '\n'.join(late), '\n'.join(money), diagnostics]
    variants = [
        ('без функции', '', '', 0, 'Необязательная функция, шаг пропущен.'),
        ('с верной функцией', report_definition, '', 0, '✓ decision'),
        ('с неверной функцией', 'def promise_report(ab):\n    return {}', '', 1, '✗ decision'),
        ('с округлённым интервалом', '', 'rev_lo, rev_hi = round(rev_lo, 1), round(rev_hi, 1)', 1, '✗ money'),
        ('с испорченной таблицей дизайна', '', 'ab = ab.drop(index=ab.index[0])', 1, '✗ design'),
    ]

    def run_notebook(notebook):
        command = [sys.executable, str(NOTEBOOKS / 'check_notebook.py'), str(notebook),
                   '--project', LESSON, '--course', str(directory)]
        return subprocess.run(command, cwd=notebook.parent, env=env, text=True, capture_output=True)

    for label, decision, mutation, code, mark in variants:
        nb = nbformat.reads(json.dumps(make_template(CH05_TEMPLATE, 'project-probe')), as_version=4)
        blanks = [cell for cell in nb.cells if cell.cell_type == 'code' and not cell.source]
        assert len(blanks) == len(fills)
        for cell, body in zip(blanks, fills):
            cell.source = body
        blocks = [diagnostics, decision, mutation]
        blanks[-1].source = '\n\n'.join(block for block in blocks if block)
        for cell in nb.cells:
            cell.source = cell.source.replace('✎ ', '')
        notebook = directory / 'promise.ipynb'
        nbformat.write(nb, notebook)
        result = run_notebook(notebook)
        assert result.returncode == code and mark in result.stdout, (label, result.stdout, result.stderr)
        lines = [line.strip() for line in result.stdout.splitlines()
                 if any(f' {card} —' in line for card in after)]
        print(f'--project · {label} · код {result.returncode}', *lines, sep='\n', flush=True)
    if student:
        submitted = directory / student.name
        shutil.copyfile(student, submitted)
        result = run_notebook(submitted)
        assert result.returncode == 0, (result.stdout, result.stderr)
        print(f'--project · самостоятельный блокнот · код {result.returncode}\n{result.stdout}', flush=True)


def main():
    if len(sys.argv) not in (2, 3):
        raise SystemExit('Использование: project-probes.py ЭКСПОРТ [БЛОКНОТ_УЧЕНИКА]')
    latest = Path(sys.argv[1]).resolve()
    student = Path(sys.argv[2]).resolve() if len(sys.argv) == 3 else None
    before = load_export(HERE / 'before-export.json')
    after = load_export(latest)
    assert list(before) == list(after)
    frame = pd.read_csv(DATA)
    print(f'Python {sys.version.split()[0]} · pandas {pd.__version__} · NumPy {np.__version__} · '
          f'SciPy {scipy.__version__} · statsmodels {statsmodels.__version__}', flush=True)
    with tempfile.TemporaryDirectory(prefix='ch05-project-') as name:
        directory = Path(name)
        with contextlib.chdir(directory):
            probe_cards(before, after, frame)
        probe_submission(after, directory, student)


if __name__ == '__main__':
    main()
