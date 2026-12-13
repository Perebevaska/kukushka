"""Регрессии на исходных решениях и свежих проверках. Аргумент — путь к экспорту."""
import contextlib
import json
import sys
import tempfile
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'site/assets'))
import harness


def load(path):
    return {t['lesson'][5:] + '/' + t['id']: t for t in json.loads(Path(path).read_text())
            if t['lesson'].startswith('ch05/') and t['kind'] == 'task'}


before = load(HERE / 'before-export.json')
tasks = load(sys.argv[1]) if len(sys.argv) > 1 else before
cases = []


def add(card, label, expected, code, fixture=None):
    cases.append((card, label, expected, code, fixture))


def author(card):
    add(card, 'эталон', True, tasks[card]['solution'])
    return before[card]['solution']


def paired_file(n, left, right, mode):
    if mode == 'segments':
        return pd.DataFrame([{'city': c, 'group': g, 'ordered': int(i < k)}
                             for c in ('Казань', 'Пермь')
                             for g, k in [('A', left), ('B', right if c == 'Казань' else left)]
                             for i in range(n)])
    rows = []
    for group, k in enumerate([left, right]):
        for i in range(n):
            rows.append(dict(shop_id='KZN-2', weather=['дождь', 'ясно'][group],
                             created=f'2026-09-01 {12 + 2 * group}:15',
                             actual_min=30 + int(i < k), promised_min=30))
    return pd.DataFrame(rows)


k = '01-probability/at-least'
s = author(k)
add(k, 'встроенный binomial', True, s[:s.index('sims =')] +
    'p_sim = round((rng.binomial(n,p,100000)>0).mean(),3)')
add(k, 'неправильная ось', False, s.replace('axis=1', 'axis=0'))

k = '01-probability/shift'
s = author(k)
add(k, 'биномиальная симуляция', True, s.replace('late.sum(axis=1)', 'rng.binomial(20,.24,200000)'))
add(k, 'среднее вместо моды', False, s + '\ntypical = counts.mean()')
add(k, 'строгий порог', False, s.replace('>= 8', '> 8'))

k = '02-distributions/tail'
s = author(k)
add(k, 'дополнение', True, s.replace('stats.binom.sf', '1 - stats.binom.cdf'))
add(k, 'без восьми', False, s.replace('sf(7', 'sf(8'))

k = '02b-normal/tails'
s = author(k)
add(k, 'ступенчатая гистограмма', True, s.replace('bins=40', 'bins=28, histtype="step"'))
add(k, 'ошибка в одной точке', False, s + '\ny=ax.lines[0].get_ydata().copy()\ny[99] *= 2\nax.lines[0].set_ydata(y)')

k = '03-sampling/hall-survey'
s = author(k)
add(k, 'взвешенное среднее', True, s.replace('(v ** 2).sum() / v.sum()', '__import__("numpy").average(v,weights=v)'))
add(k, 'отклонение опроса', False, s.replace('expected - v.mean()', 'hall_mean - v.mean()'))

k = '04-confidence/diff-ci'
s = author(k)
edge = paired_file(77, 41, 29, 'peak')
raw = s.replace('lo <= 0 <= hi', 'abs(d_) <= 1.96 * se')
add(k, 'другая запись границ', True, raw)
add(k, 'обратное направление', False, raw.replace('p1 - p2', 'p2 - p1'))
add(k, 'эталон при lo около нуля', True, tasks[k]['solution'], edge)
add(k, 'точная граница', True, raw, edge)
add(k, 'округление до решения', False, s, edge)

k = '05-hypotheses/many'
s = author(k)
add(k, 'минимум в исследовании', True, s.replace('(p < 0.05).any(axis=1).mean()', '(p.min(axis=1)<.05).sum()/2000'))
add(k, 'формула вместо симуляции', False, s + '\np_any = 1 - .95**20')
add(k, 'округлённая формула', False, s + '\np_any = p_formula')
add(k, 'знаменатель тесты', False, s.replace('.any(axis=1)', ''))

k = '06-tests/alt-rain'
s = author(k)
edge = paired_file(66, 27, 18, 'rain')
raw = s.replace('p_greater < 0.05', 'stats.ttest_ind(rain,clear,equal_var=False,alternative="greater").pvalue < .05')
rev = raw.replace('rain, clear', 'clear, rain').replace('"greater"', '"x"').replace('"less"', '"greater"').replace('"x"', '"less"')
rev = rev.replace('rain,clear', 'clear,rain')
add(k, 'обратный порядок и хвост', True, rev)
add(k, 'перепутанные хвосты', False, raw.replace('rain, clear', 'clear, rain'))
add(k, 'эталон при p чуть меньше 0.05', True, tasks[k]['solution'], edge)
add(k, 'сравнить точное p', True, rev, edge)
add(k, 'сравнить округлённое p', False, s, edge)

k = '06-tests/choose'
s = author(k)
add(k, 'явное условие пары', True, s.replace('if paired:', 'if kind == "mean" and groups == 2 and paired:'))
add(k, 'асимметрия подменяет параметр', False, s.replace('if kind == "rank":','if skewed or kind == "rank":'))
add(k, 'игнорировать парность', False, s.replace('if paired:', 'if False:'))

k = '07-ab/boot-arpu'
s = author(k)
add(k, 'индексы и обратный порядок', True, s.replace('rng.choice(b, len(b), replace=True).mean() - rng.choice(a, len(a), replace=True).mean()',
    '-a[rng.integers(len(a),size=len(a))].mean() + b[rng.integers(len(b),size=len(b))].mean()'))
add(k, 'без нулей', False, s.replace('a = ab.loc', 'ab=ab.query("ordered==1")\na = ab.loc'))
add(k, 'нулевая ширина', False, s + '\nlo=hi=diff')
add(k, 'только одна группа', False, s.replace('rng.choice(a, len(a), replace=True).mean()', 'a.mean()'))

k = '08-pitfalls/segments'
s = author(k)
edge = paired_file(129, 42, 28, 'segments')
raw = s.replace('round(p, 4)', 'p') + '\np_city = {c: round(v,4) for c,v in p_city.items()}'
add(k, 'сначала сравнение', True, raw)
add(k, 'без поправки', False, raw + '\nholm_sig = raw_sig', edge)
add(k, 'эталон при p чуть меньше 0.05', True, tasks[k]['solution'], edge)
add(k, 'без округления при решении', True, raw, edge)
add(k, 'с округлением при решении', False, s, edge)

k = '08-pitfalls/peeking'
s = author(k)
add(k, 'минимум за неделю', True, s.replace('(p < 0.05).any()', 'min(p) < .05'))
add(k, 'вместо финального просмотра любой', False, s + '\nfinal_rate=peek_rate')
add(k, 'только впервые на седьмой день', False, s.replace('p[-1] < 0.05', '(p[-1] < 0.05) and (p[:-1] >= .05).all()'))

k = '09-project/design'
s = author(k)
add(k, 'другая запись дальней зоны', True, s.replace('far["distance_km"].map(lambda x: 45 if x < 5 else 60)', '45 + 15*(far.distance_km>=5)'))
add(k, 'перестановка дальних обещаний', False, s + '\nfar_same=set(far.promise_min)=={45,60}')
add(k, 'ближняя зона только заказы', False, s.replace('short = ab[ab["distance_km"] < 2]', 'short = ab[(ab.distance_km < 2)&(ab.ordered==1)]'))
add(k, 'проверены лишь 30 и 40 в целом', False, s + '\npromise_ok=set(short.promise_min)=={30,40}')

k = '09-project/late'
s = author(k)
add(k, 'Пирсон без поправки Йейтса', True, s + '\nfrom scipy.stats import chi2_contingency\np_late=chi2_contingency([[x["sum"],x["size"]-x["sum"]] for x in (a,b)],correction=False).pvalue')
add(k, 'все сессии', False, s.replace('orders.groupby', 'ab.fillna({"late":0}).groupby'))
add(k, 'обнулить малое p', False, s + '\np_late=0')

k = '09-project/money'
s = author(k)
add(k, 'через стандартные ошибки', True, s.replace('np.sqrt(A.var(ddof=1) / len(A) + B.var(ddof=1) / len(B))', 'np.hypot(stats.sem(A),stats.sem(B))'))
add(k, 'без нулей', False, s.replace('ab.loc', 'orders.loc'))
add(k, 'делитель n', False, s.replace('ddof=1', 'ddof=0'))
add(k, 'границы до десятых', False, s + '\nrev_lo,rev_hi=round(rev_lo,1),round(rev_hi,1)')

k = '09-project/cities'
s = author(k)
add(k, 'переставлены строки и столбцы', True, s + '\nby_city=by_city.iloc[::-1,::-1]')
add(k, 'только метки', False, s + '\nby_city.index=by_city.index[::-1]')

k = '09-project/chart'
s = author(k)
add(k, 'иной порядок групп', True, s.replace('agg(["sum", "size", "mean"])', 'agg(["sum", "size", "mean"]).iloc[::-1]'))
add(k, 'только метки', False, s + '\naxes[0].set_xticks([0,1],["B","A"])')

k = '09-project/decision'
s = author(k)
add(k, 'поменять порядок аргументов Уэлча', True, s.replace('ttest_ind(B, A', 'ttest_ind(A, B'))
add(k, 'включить равенство', False, s.replace('rev_lo > -DELTA', 'rev_lo >= -DELTA'))
add(k, 'сравнение после округления', False, s.replace('rev_lo > -DELTA', 'round(rev_lo,1) > -DELTA'))
add(k, 'пропущен SRM', False, s.replace('srm_p < 0.01 or ', ''))
add(k, 'игнорировать главную метрику', False, s.replace('not (late_p < 0.05 and late_d < 0) or ', ''))


# Дополнительная сверка повторяющихся методов у других карточек.
k = '08-pitfalls/strict-peek'
s = author(k)
add(k, 'минимум по дням', True, s.replace('(p < 0.05 / days).any()', 'min(p) < .05 / days'))
add(k, 'без коррекции', False, s.replace('0.05 / days','0.05'))

k = '08-pitfalls/holm-rescue'
s = author(k)
add(k, 'эквивалентный первый шаг', True, s.replace('p.min(axis=1) <= 0.05 / 20', '(p <= .05/20).any(axis=1)'))
add(k, 'теория вместо обеих симуляций', False, s + '\np_any_raw=1-.95**20\np_any_holm=1-(1-.05/20)**20')
add(k, 'знаменатель тесты вместо исследований', False, s + '\np_any_holm = (p < .05).mean()')

k = '07-ab/ab-report'
s = author(k)
add(k, 'все знаки', True, s.replace('"p": round(p, 4)', '"p": p'))
add(k, 'забыть изменить метрику', False, s.replace('def ab_report(df, metric):', 'def ab_report(df, metric):\n    metric="ordered"'))

k = '09-project/decision'
s = before[k]['solution']
add(k, 'забыть про направление', False, s.replace(' and late_d < 0',''))
add(k, 'забыть про значимость', False, s.replace('late_p < 0.05 and ',''))


def run():
    data = ROOT / 'site/data'
    for card, label, expected, code, fixture in cases:
        t = tasks[card]
        for name in t['files']:
            if fixture is None:
                Path(name).write_bytes((data / name).read_bytes())
            else:
                fixture.to_csv(name, index=False)
        r = harness.run(code, t['check'], t['setup'] or None, t['display'])
        check, err = r.get('check') or {}, r.get('error') or {}
        print(json.dumps(dict(id=card, variant=label, expected=expected,
                              actual=bool(check.get('passed')), error=err.get('type'),
                              message=err.get('text') or check.get('msg')), ensure_ascii=False), flush=True)


with tempfile.TemporaryDirectory(prefix='exp') as tmp:
    with contextlib.chdir(tmp):
        run()
