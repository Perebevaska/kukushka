// Из корня репозитория: node docs/course-structure/ch06/review.mjs /tmp/ds06/final.json
import {readFileSync as read, writeFileSync} from "node:fs"
import {loadPyodide} from "../../../site/assets/vendor/pyodide/pyodide.mjs"
const here = new URL(".", import.meta.url)
const py = await loadPyodide({indexURL: process.cwd()+"/site/assets/vendor/pyodide/"})
await py.loadPackage(["numpy","pandas","scikit-learn","matplotlib"], {messageCallback(){}})
py.FS.writeFile("review_harness.py",read("site/assets/harness.py"))
const run = py.runPython("import review_harness, sklearn, pandas, numpy, sys; review_harness.run")
const env = py.runPython("[sys.version.split()[0],sklearn.__version__,pandas.__version__,numpy.__version__]").toJs()
const sets = {before: new URL("before-export.json",here), after: process.argv[2]}
const cases = []
for(const [version,path] of Object.entries(sets)){
  const tasks = JSON.parse(read(path)).filter(t=>t.lesson.startsWith("ch06/") && t.kind==="task")
  function probe(id,name,want,transform,change="") {
    const t = tasks.find(t=>t.id===id)
    const code = transform(t.solution,t.starter)
    t.files.forEach(f=>py.FS.writeFile(f,read("site/data/"+f)))
    if(change)py.runPython("import pandas as pd\n"+change)
    const proxy = run(code,t.check,t.setup,t.display)
    const got = proxy.toJs({dict_converter:Object.fromEntries})
    proxy.destroy()
    const result = {version,id,name,want,pass:!!got.check?.passed,msg:got.check?.msg||got.error?.text||"",out:got.out}
    if(want!==result.pass || got.error) console.log(result)
    cases.push(result)
  }
  const add = text=>s=>s+"\n"+text
  const alt = text=>(s,starter)=>starter+"\n"+text
  const mean = `votes = np.column_stack([dt.predict_proba(X_test.values)[:,1] for dt in forest.estimators_])
manual = votes.sum(axis=1)/len(forest.estimators_)
official = forest.predict_proba(X_test)[:,1]
max_diff = max(abs(official - manual))
print(len(manual),max_diff)`
  const changed = 'pd.read_csv("deliveries.csv").sample(n=617,random_state=11).to_csv("deliveries.csv",index=False)'
  probe("avg-proba","stack",true,alt(mean))
  probe("avg-proba","stack-617",true,alt(mean),changed)
  probe("avg-proba","loop-617",true,alt(`manual = np.zeros(len(X_test))
for tr in forest.estimators_:
    manual += tr.predict_proba(X_test.to_numpy())[:,1]/len(forest.estimators_)
max_diff = np.linalg.norm(manual-forest.predict_proba(X_test)[:,1],ord=np.inf)
np.testing.assert_allclose(manual,forest.predict_proba(X_test)[:,1])
print(len(manual),max_diff)`),changed)
  probe("avg-proba","copied",false,alt("manual = forest.predict_proba(X_test)[:,1].copy()\nmax_diff = 0"))
  probe("avg-proba","constant",false,alt(mean+"\nmax_diff = 0"))
  probe("avg-proba","individual-labels",false,alt(mean.replace("dt.predict_proba(X_test.values)[:,1]","dt.predict(X_test.values)")))
  probe("avg-proba","signed-difference",false,alt(mean.replace("max(abs(official - manual))","max(official - manual)")))
  probe("avg-proba","signed-reversed",false,alt(mean.replace("max(abs(official - manual))","max(manual - official)")))
  probe("avg-proba","majority",false,alt(mean+"\nmanual = (manual >= .5).astype(float)"))
  probe("residuals","shuffle",true,add("res = res.sample(frac=1,random_state=8)"))
  probe("residuals","id-col",true,add("res = res.join(ok.delivery_id).sort_values('delivery_id').reset_index(drop=True)"))
  probe("residuals","id-index",true,add("res = res.join(ok.delivery_id).set_index('delivery_id').iloc[::-1]"))
  probe("residuals","scrambled-pred",false,add("res['pred'] = res.pred.values[::-1]"))
  probe("residuals","scrambled-courier",false,add("res['courier'] = res.courier.values[::-1]"))
  const balance = 'pd.read_csv("guest_orders.csv").groupby("guest_id").head(3).to_csv("guest_orders.csv", index=False)'
  const grouped = `a,b = next(GroupShuffleSplit(n_splits=1,test_size=.25,random_state=4).split(o, groups=groups))
left, right = groups.iloc[a],groups.iloc[b]
n_test_rows = right.size
n_test_guests = right.nunique()
common = pd.Index(right).intersection(left).size
a,b = train_test_split(o,test_size=.25, random_state=4)
common_plain = pd.Index(a.guest_id).intersection(b.guest_id).size
print(n_test_rows,n_test_guests,common,common_plain)`
  probe("group-split","natural",true,alt(grouped))
  probe("group-split","equal",true,alt(grouped),balance)
  probe("group-split","row-wise",false,alt(grouped.replace("groups.iloc[a],groups.iloc[b]","train_test_split(groups,test_size=.25,random_state=4)")),balance)
  probe("group-split","repeated-guest",true,alt(grouped),'d=pd.read_csv("guest_orders.csv")\npd.concat([d]+[d.iloc[:1]]*48).to_csv("guest_orders.csv",index=False)')
  probe("top","guest-index",true,add("top = top.to_frame('risk').join(g.guest_id).set_index('guest_id')['risk']\nrisk=risk.iloc[::-1]\nprint(top_rate,rule_top_rate,rule_top_ids[-1])"))
  probe("top","guest-col",true,add("top = top.to_frame('risk').join(g.guest_id).reset_index(drop=True)"))
  probe("top","wrong-tie",false,add("rule_top_ids[-1]='G-10527'"))
  probe("top","bad-share-with-guest-index",false,add("top.index = top_ids\nalready_gone=0"))
  probe("depth-curve","smallest-max",true,add("best_depth = max(range(1,11), key=lambda k:validation_scores[k-1])"))
  probe("depth-curve","train-only",false,add("best_depth = 1+train_scores.index(max(train_scores))"))
  probe("dummies","plain",true,add("dm = pd.get_dummies(ok.courier,dtype=int)"))
  probe("dummies","scrambled",false,add("dm.index = dm.index[::-1]"))
  probe("vote","count",true,add("acc_vote = round((y_test == (np.sum(votes,axis=0)>=4)).mean(),3)"))
  probe("vote","round3",false,add("tree_accs = [round(x,3) for x in tree_accs]"))
  probe("calib","descending",true,add("cal = cal.iloc[::-1]"))
  probe("calib","fractional",false,add("cal['n'] = cal.n + .1"))
}
writeFileSync(new URL("review.json",here), JSON.stringify({pyodide:py.version,env,cases},null,2)+"\n")
console.log(cases.length)
