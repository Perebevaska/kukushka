import json
import sys

from acceptance_runner import Chapter, ROOT
import pandas as pd

sys.path.insert(0, str(ROOT / 'site/notebooks'))
import dsc


def probe_project_report(chapter):
    lesson = 'ch03/09-project'
    clean = chapter.tasks['09-project', 'clean']
    report = chapter.tasks['09-project', 'report']
    tasks = {f'{lesson}/{t["id"]}': {**t, 'title': t['id']} for t in (clean, report)}
    dsc.WORK = chapter.folder / 'project-work'
    dsc.DATA = chapter.folder / 'project-data'
    dsc.TASKS_DIR = chapter.folder / 'project-tasks'
    dsc.DATA.mkdir()
    dsc.TASKS_DIR.mkdir()
    for filename in clean['files']:
        (dsc.DATA / filename).write_bytes((ROOT / 'site/data' / filename).read_bytes())
    (dsc.TASKS_DIR / 'ch03.json').write_text(json.dumps({'tasks': tasks}), encoding='utf-8')

    required = {}
    exec(clean['solution'], required)
    solved = required.copy()
    exec(report['solution'], solved)
    for submission, status, total in [
        (required, 'optional', 1),
        ({**required, 'report': lambda raw, orders: {}}, 'fail', 2),
        (solved, 'ok', 2),
    ]:
        results = dsc.check_project(lesson, submission, show=False)
        assert [(r['id'], r['status']) for r in results] == [('clean', 'partial'), ('report', status)], list(results)
        assert f'из {total}' in dsc.project_summary(results), results
        print(f'OK project report: {status}')


def numeric_bonus_csv():
    path = 'clients_raw.csv'
    raw = pd.read_csv(path, dtype={'phone': str})
    raw['bonus'] = 100.5
    raw.loc[raw.index[:3], 'bonus'] = [0, -50, 20_000]
    raw.to_csv(path, index=False)


def unknown_shop_cities():
    path = 'shops.csv'
    pd.read_csv(path).assign(city=None).to_csv(path, index=False)


with Chapter('ch03') as chapter:
    for task, suffix in [
        ('age', "clients['age'] = clients['age'].shift(1, fill_value=clients['age'].iloc[-1])"),
        ('guests', "guests['orders'] = 1"),
        ('sources', "by_source.iloc[0, by_source.columns.get_loc('avg_revenue')] = float('nan')"),
        ('age-money', "by_age.iloc[0, by_age.columns.get_loc('avg_orders')] = float('nan')"),
    ]:
        chapter.probe('09-project', task, suffix)
    task = chapter.tasks['09-project', 'report']
    fixed = task['solution'].replace('def report(raw, orders):', 'def report(raw, orders):\n    raw = pd.read_csv("clients_raw.csv")')
    chapter.probe('09-project', 'report', code=fixed)
    for lesson, task in [('08-pipeline','full'), ('09-project','clean')]:
        chapter.probe(lesson, task, expected=True)
        source=chapter.tasks[lesson, task]['solution']
        bad=source.replace('return digits.where(ok).str[-10:]', 'return digits.str[-10:]')
        chapter.probe(lesson, task, code=bad)
        text_only = source.replace('s.astype(str).str.replace', 's.str.replace')
        chapter.probe(lesson, task, code=text_only)
    for lesson, task in [('08-pipeline', 'full'), ('08-pipeline', 'fix-chain'),
                         ('09-project', 'quality'), ('09-project', 'report')]:
        chapter.probe(lesson, task, prepare=numeric_bonus_csv, expected=True)
    chapter.probe('09-project', 'home', prepare=unknown_shop_cities, expected=True)
    chapter.probe('09-project', 'home', 'home_pct = 0', prepare=unknown_shop_cities)
    chapter.probe('09-project', 'report', expected=True)
    probe_project_report(chapter)
    chapter.probe('08-pipeline','fn-gender', code='def clean_gender(s):\n    return s.str.strip().str.lower().str[0].map({"м":"М","ж":"Ж"})')
    def extra_header():
        import openpyxl
        workbook=openpyxl.load_workbook('zerno_finance.xlsx')
        for sheet in ('План','Факт'):
            workbook[sheet].insert_rows(1)
            workbook[sheet].cell(1,1,'Предварительные данные')
        workbook.save('zerno_finance.xlsx')
    chapter.probe('03b-excel','auto-header',prepare=extra_header,expected=True)
