"""Instrument reference programs to check the numbers in explanations."""
import json
from pathlib import Path
src=json.loads(Path(__file__).with_name("before-export.json").read_text())
items={t["id"]: t for t in src if t["kind"]=="task"}
trials=[]
names={
'01-value':'rule-vs-model margin best-threshold sensitivity calib per-guest',
'01a-pilot':'pilot-extra pilot-pnl pnl-range min-effect',
'01b-metric-tree':'tree-shift check-pct tree-no-kzn',
'02-budget':'at-k profit-k random-base lift budget-cap two-offers rule-gains',
'03-risk':'binom boot-profit broken-pairs pilot binom-sd compare-risk unsure-retain break-retain',
'04-monitoring':'monthly-auc output-alarm fix-retrain psi',
'04b-segments':'metric-report seg-table rule-base report-text',
'05-explain':'pd-tenure coefs guest-card top-guest sum-check what-if-app pd-two',
'05b-fairness':'fair-recall missed quiet-churn proxy-check',
'06-project':'boot forest',
'07-final-project':'fp-models fp-money fp-portrait fp-groups fp-honest'}
for lesson,ids in names.items():
    for key in ids.split():
        code=items[key]["solution"]
        code+="""
import numbers as _numbers
for _name, _v in list(globals().items()):
    if _name.startswith('_') or callable(_v): continue
    if isinstance(_v,(int,float,str,bool,dict)) or isinstance(getattr(_v,'size',None),_numbers.Integral) and 0<_v.size<=120:
        print(_name, str(_v)[:800])
"""
        if key=='fair-recall':
            code+="""
print(g.groupby("age_group").agg(n=("guest_id","size"),churned=("churned","sum")))
for t in (1/3,.25):
    a=g.assign(hit=p>t)
    print(a.groupby("age_group").hit.agg(["sum","mean"]))
    print(a[a.churned==1].groupby("age_group").hit.agg(["size","sum","mean"]))
    print(a[a.hit].groupby("age_group").churned.mean())
"""
        trials.append({"id":key,"code":code})
        items[key]["check"]=""
print(json.dumps(dict(current=items,trials=trials)))
