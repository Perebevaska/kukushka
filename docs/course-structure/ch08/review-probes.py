"""Адресные проверки текущего экспорта. Один и тот же набор в Python и Node."""
import json
import os
from pathlib import Path
import sys

def run_probes(raw, harness):
    tasks = {r["id"]:r for r in json.loads(raw) if r["lesson"].startswith("ch08/") and r["kind"]=="task"}
    failed = []
    def probe(key, case, expected, old="", new="", tail="", setup=""):
        task = tasks[key]
        code = task["solution"]
        if old:
            assert code.count(old) == 1, (key, case)
            code = code.replace(old, new)
        result = harness.run(code+"\n"+tail, task["check"], (task["setup"] or "")+setup, task["display"])
        passed = result["check"]["passed"]
        if passed != expected or not result["ok"]:
            failed.append((key,case))
        print(json.dumps(dict(id=key,case=case,expected=expected,passed=passed,
                              msg=result["check"]["msg"], error=result["error"]), ensure_ascii=False))
    probe("cost-matrix","gross_minus_cost",True,"400 * tp - 200 * fp","600 * tp - 200 * sent")
    probe("cost-matrix","twice",False,"200 * fp","200 * sent")
    probe("pilot-delta","sums",True,'.mean()', '.agg(lambda x: x.sum()/len(x))')
    probe("pilot-delta","truncate",False,"round(d * 2400","int(d * 2400")
    probe("order-swap","multipliers",True,tail="""d_check=round(g0*cr0*(ac1-ac0))
d_conv=round(g0*(cr1-cr0)*ac1)
d_guests=round((g1-g0)*cr1*ac1)
total=d_check+d_conv+d_guests""")
    probe("order-swap","visitors_first",False,tail="""d_guests=round((g1-g0)*cr0*ac0)
d_conv=round(g1*(cr1-cr0)*ac0)
d_check=round(g1*cr1*(ac1-ac0))
total=d_check+d_conv+d_guests""")
    probe("budget-cap","stable",True,"risk.nlargest(k)",'risk.sort_values(ascending=False,kind="stable").head(k)')
    probe("budget-cap","reversed",False,"profit_cap - profit_all","profit_all - profit_cap")
    probe("broken-pairs","net",True,"400 * (s & (yy == 1)).sum() - 200 * (s & (yy == 0)).sum()","600 * yy[s].sum() - 200 * s.sum()")
    probe("broken-pairs","same_indices",False,"yv[j]","yv[i]")
    probe("monthly-auc","worst_first",True,tail='quality=quality.sort_values("auc")')
    probe("monthly-auc","month_permutation",False,tail='quality["month"]=quality["month"].to_numpy()[::-1]')
    probe("metric-report","base",True,"float(y.mean())","y.sum()/len(y)")
    probe("metric-report","all_as_base",False,'float(y.mean())','y.sum()/len(live)')
    probe("what-if-app","individual_deltas",True,"(risk_before - risk_after)","(p.loc[group.index] - forest.predict_proba(fixed)[:,1]).mean()")
    probe("what-if-app","relative",False,"(risk_before - risk_after)","(1-risk_after/risk_before)")
    probe("what-if-app","truncate",False,tail='drop_pp=int((risk_before-risk_after)*1000)/10')
    probe("fair-recall","reordered",True,tail="fair25=fair25.iloc[::-1]")
    probe("fair-recall","in_sample",False,'cross_val_predict(forest, X, y, cv=cv, method="predict_proba")','forest.fit(X,y).predict_proba(X)')
    probe("fair-recall","age_in_model",False,'"card_blocked", "age_group"','"card_blocked"')
    probe("boot","partition",True,"np.argsort(-p[i])[:K]","np.argpartition(-p[i], K-1)[:K]")
    probe("boot","oracle",False,"np.argsort(-p[i])","np.argsort(-f[i])")
    probe("boot","replacement",False,"replace=False","replace=True")
    probe("decision","max_key",True,'ok["mean"].idxmax()','max(passed,key=risk["mean"].get)')
    probe("decision","strict",False,'<= 0.025','< 0.025')
    probe("decision","unsafe",False,'ok["mean"].idxmax()','risk["mean"].idxmax()')
    probe("fp-features","reverse",True,"GROUP BY guest_id","GROUP BY guest_id ORDER BY guest_id DESC")
    probe("fp-features","fixed_date",False,"WHERE ordered_at < :cutoff","WHERE ordered_at < '2026-07-01'")
    probe("fp-eda","by_conversion",True,tail="by_morning=by_morning.sort_values(ascending=False)")
    probe("fp-eda","rotated",False,tail="by_morning.index=by_morning.index[::-1]")
    probe("fp-money","permuted",True,tail='incr=incr.sort_values("margin")\ncurve=curve.iloc[::-1]')
    probe("fp-money","shift_margin",False,tail='incr["margin"]=np.roll(incr["margin"],1)')
    probe("fp-money","no_organic",False,tail='incr["margin"]=curve["profit"]')
    probe("fp-honest","naive",False,tail="honest_profit=naive_profit")
    probe("fp-honest","rotate_id",False,tail='rest["guest_id"]=np.roll(rest["guest_id"],1)')
    probe("fp-portrait","missing_city",False,tail='rest=rest[["guest_id","p","send"]]')
    probe("fp-groups","rotated",False,tail="recall_by_city.index=recall_by_city.index[::-1]")
    chosen = 'best_t = None if supported.empty else float(supported.loc[supported["margin"].idxmax(), "threshold"])'
    for key in ["fp-money","fp-portrait","fp-groups","fp-honest"]:
        probe(key,"t10",True,chosen,"best_t=0.10")
        probe(key,"off_grid",False,chosen,"best_t=0.09")
        probe(key,"no_launch",True,setup='\npilot.loc[pilot.group_name=="контроль","bought"] = 1')
    if failed:
        print("Unexpected:", failed, file=sys.stderr)
    return len(failed)

if __name__=="__main__":
    raw = Path(sys.argv[1]).read_text()
    sys.path.insert(0,"site/assets")
    import harness
    os.chdir("site/data")
    raise SystemExit(run_probes(raw,harness))
