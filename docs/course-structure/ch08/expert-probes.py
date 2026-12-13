"""Generate alternatives from the frozen source, apply checks from argv[1]."""
import json
import os
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")

def tasks(path):
    return {t["id"]: t for t in json.loads(Path(path).read_text())
            if t["lesson"].startswith("ch08/") and "solution" in t}

frozen = tasks(here / "before-export.json")
current = tasks(sys.argv[1])
trials = []

def add(key, *edits):
    source = frozen[key]["solution"]
    for ix, edit in enumerate((None,) + edits):
        if edit is None:
            code = source
        elif isinstance(edit, str):
            code = source + "\n" + edit
        else:
            assert edit[0] in source, edit
            code = source.replace(*edit)
        trials.append(dict(id=key, case=ix, expected=ix < 2, code=code))

add("cost-matrix", ("400 * tp - 200 * fp","600 * tp - 200 * sent"), "profit -= 200*tp")
add("pilot-delta", ('churn["контроль"] - churn["бонус"]', 'b.loc[b.group=="контроль","churned"].mean() - b.loc[b.group=="бонус","churned"].mean()'), 'online = int(d*2400 - 200)')
add("order-swap", 'd_check = round(g0*cr0*(ac1-ac0))\nd_conv = round(g0*ac1*(cr1-cr0))\nd_guests = round((g1-g0)*cr1*ac1)\ntotal = round(r3-r0)', 'd_guests = round((g1-g0)*cr0*ac0)', 'total += 1')
add("budget-cap", ('risk.nlargest(k)', 'risk.sort_values(ascending=False, kind="stable").head(k)'), 'saved = profit_all - profit_cap')
add("what-if-app", 'drop_pp = round((p.loc[group.index] - forest.predict_proba(fixed)[:, 1]).mean()*100,1)', 'drop_pp = round(100*(risk_before-risk_after)/risk_before,1)', 'drop_pp += 0.1')
add("broken-pairs", ('400 * (s & (yy == 1)).sum() - 200 * (s & (yy == 0)).sum()', '600 * yy[s].sum() - 200*s.sum()'), ('ok.append(profit(send[i], yv[i]))','ok.append(profit(send[i], yv[rng.integers(0,len(yv),len(yv))]))'))
add("monthly-auc", 'quality = quality.iloc[::-1]', 'quality["month"] = quality.month.to_numpy()[::-1]')
add("metric-report", ('roc_auc_score(y[i], p[i])','roc_auc_score(y.take(i),p.take(i))'), ('roc_auc_score(y[i], p[i])','roc_auc_score(y[i], p[rng.integers(0,len(y),len(y))])'))
add("fair-recall", 'fair25 = fair25.iloc[::-1]', 'fair25.index = fair25.index[::-1]')
add("boot", ('np.argsort(-p[i])[:K]', 'np.argsort(p[i])[-K:]'), ('replace=False', 'replace=True'), ('return np.array(out)', 'return np.repeat(out[:500],2)'), ('return np.array(out)', 'return np.array(out)[:, None]'))
add("decision", ('ok["mean"].idxmax()', 'ok.sort_values("mean",ascending=False,kind="stable").index[0]'), ('ok["mean"].idxmax()', 'risk["mean"].idxmax()'))
add("fp-tables", ('COUNT(*)','COUNT(1)'), ('2026-07-01', '2026-06-01'))
add("fp-features", ('agg = pd.read_sql_query(sql, con, params={"cutoff": CUTOFF})', 'cur = con.execute(sql, {"cutoff": CUTOFF})\nagg = pd.DataFrame(cur.fetchall()[::-1], columns=[x[0] for x in cur.description])'), ('ordered_at < :cutoff', "ordered_at < '2026-07-01'"), 'agg.guest_id = agg.guest_id.to_numpy()[::-1]')
add("fp-curve", ('(send & (y == 1)).sum()', 'np.asarray(y)[send].sum()'), ('cost * int(send.sum())','150 * int(send.sum())'), ('p > t', 'p >= t'))
add("fp-eda", 'by_city = by_city.iloc[::-1]', 'by_city.index = by_city.index[::-1]')
add("fp-leak", ("AVG(payment = 'абонемент')", "AVG(CASE WHEN payment = 'абонемент' THEN 1 ELSE 0 END)"), ('FROM orders GROUP', "FROM orders WHERE ordered_at < '2026-07-01' GROUP"))
add("fp-metric", ('round((co - cc) * V - C)', 'round(V*co - C - V*cc)'), 'honest_per_offer = round(co*V-C)')
add("fp-models", ('s.std()', 's.var()**0.5'), 'cv_table["model"] = cv_table.model.to_numpy()[::-1]')
add("fp-money", ('test_p = best.predict_proba(X_test)', 'curve = curve.iloc[::-1]\nincr = incr.iloc[::-1]\nbest_t = float(supported.threshold.iloc[-1])\ntest_p = best.predict_proba(X_test)'), 'curve["threshold"] = curve.threshold.to_numpy()[::-1]', 'incr["margin"] = curve.profit')
add("fp-portrait", 'rest = rest.iloc[::-1]', 'rest["guest_id"] = rest.guest_id.to_numpy()[::-1]')
add("fp-groups", 'recall_by_city = recall_by_city.iloc[::-1]', 'recall_by_city.index = recall_by_city.index[::-1]')
add("fp-honest", 'rest = rest.iloc[::-1]', 'honest_profit = naive_profit', 'rest["guest_id"] = rest.guest_id.to_numpy()[::-1]')

if "prepare" in sys.argv:
    print(json.dumps({"trials":trials, "current":{k:current[k] for k in {t["id"] for t in trials}}}))
    sys.exit()

sys.path.insert(0,str(Path("site/assets").resolve()))
import harness
import numpy, pandas, sklearn
os.chdir("site/data")
print(json.dumps(dict(python=sys.version.split()[0], numpy=numpy.__version__, pandas=pandas.__version__, sklearn=sklearn.__version__)))
for t in trials:
    it = current[t["id"]]
    result = harness.run(t["code"], it["check"], it["setup"], it["display"])
    check = result["check"]
    print(json.dumps({k:v for k,v in t.items() if k != "code"} | check | {"error":result["error"],"out":result["out"]},ensure_ascii=False), flush=True)
