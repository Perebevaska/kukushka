// From repository root: node docs/course-structure/ch05/review.mjs /tmp/ds05/final.json
import {readFileSync as read} from "node:fs"
import {loadPyodide} from "../../../site/assets/vendor/pyodide/pyodide.mjs"
import {createHash} from "node:crypto"
const path="docs/course-structure/ch05/"
const load=p=>JSON.parse(read(p)).filter(q=>q.lesson.startsWith('ch05/'))
const before=load(path+"before-export.json"), after=load(process.argv[2])
const runtime=await loadPyodide({indexURL:process.cwd()+"/site/assets/vendor/pyodide/"})
runtime.FS.writeFile("harness.py",read("site/assets/harness.py"))
runtime.runPython("import harness")
const run=runtime.pyimport("harness").run
const selected=(items,id)=>items.find(q=>q.kind==="task"&&q.id===id&&(id!=="decision"||q.lesson.endsWith("/09-project")))
const src=id=>selected(after,id).solution
const cases=[]
function check(id,label,code,expect=true) {
 if (typeof code==="function") {
  const alt=code(src(id))
  if (alt===src(id)) throw Error(label)
  code=alt
 }
 cases.push({id,label,code,expect})
}
check("design","index retained",s=>s+'\nab = ab.set_index("session_id", drop=False)')
check("design","index only",s=>s+'\nab = ab.set_index("session_id")')
check("design","far A only",s=>s.replace("far_same =", "far = far.query(\"group == 'A'\")\nfar_same ="),false)
check("design","far 2 to 5 only",s=>s.replace("far_same =", "far = far[far.distance_km < 5]\nfar_same ="),false)
check("design","far orders only",s=>s.replace("far_same =", "far = far[far.ordered == 1]\nfar_same ="),false)
check("design","short orders only",s=>s.replace("promise_ok =","short = short[short.ordered == 1]\npromise_ok ="),false)
check("design","all by arrays",`import pandas as pd, numpy as np
from scipy.stats import chisquare
ab=pd.read_csv("ab_promise.csv", parse_dates=["ts"]).sort_values("ts")
srm_p=chisquare(ab.groupby('group').size()).pvalue
near=ab.distance_km.lt(2)
correct=ab.promise_min.eq(np.select([near & ab.group.eq("A"),near,ab.distance_km.lt(5)],[30,40,45],default=60))
promise_ok=correct[near].all()
far_same=correct[~near].all()`)
const nov=[
  "import numpy as np\np, n = 0.24, 5\nrng = np.random.default_rng(5)\ncounts=rng.binomial(n,p,size=100_000)\np_formula=round(1-(1-p)**n,3)\np_sim=round((counts>=1).mean(),3)",
  "import numpy as np\np, n = 0.24, 5\nrng = np.random.default_rng(5)\nsims=rng.random((100_000,n))<p\nhas_late=sims.any(axis=1)\np_formula=round(1-(1-p)**n,3)\np_sim=round(float(has_late.mean()),3)"
]
check("at-least","November binomial",nov[0])
check("at-least","November matrix",nov[1])
check("at-least","wrong tail",nov[0].replace('>=1','>1'),false)
check("decision","late defined on orders",s=>s.replace('ab[ab["ordered"] == 1]',"ab.dropna(subset=['late'])"))
check("decision","equivalent branches",s=>s.replace("not (late_p < 0.05 and late_d < 0)","late_d >= 0 or late_p >= 0.05").replace("srm_p < 0.01","not srm_p >= .01"))
check("decision","no SRM",s=>s.replace("srm_p < 0.01 or ",""),false)
check("decision","no late direction",s=>s.replace(" and late_d < 0",""),false)
check("decision","no significance",s=>s.replace("late_p < 0.05 and ",""),false)
check("decision","no primary",s=>s.replace("not (late_p < 0.05 and late_d < 0) or ",""),false)
check("decision","rounded p",s=>s.replace("late_p <","round(late_p,4) <"),false)
for(const [limit,sign] of [["rev_lo",">"],["rev_hi","<"]]){
 const part=limit+" "+sign
 check("decision",limit+" equality",s=>s.replace(part,part+"="),false)
 check("decision",limit+" display",s=>s.replace(part,"round("+limit+",1) "+sign),false)
}
check("late","Pearson",s=>s+'\nfrom scipy.stats import chi2_contingency\np_late=chi2_contingency(__import__("pandas").crosstab(orders.group,orders.late),correction=False).pvalue')
check("late","divide by sessions",s=>s.replace("orders.groupby","ab.fillna({'late':0}).groupby"),false)
check("late","absolute reduction",s=>s.replace('d = b["mean"] - a["mean"]','d = -abs(b["mean"] - a["mean"])'),false)
check("money","standard errors",s=>s.replace(/^se = .*$/m,"se = np.sqrt(stats.sem(A)**2+stats.sem(B)**2)"))
check("money","population",s=>s.replaceAll("ddof=1","ddof=0"),false)
check("money","rounded",s=>s+"\nrev_lo,rev_hi=np.round([rev_lo,rev_hi],1)",false)
check("money","buyers only",s=>s.replaceAll("ab.loc","orders.loc").replaceAll('ab["group"]','orders["group"]'),false)
check("money","near only",s=>"ab = ab[ab.distance_km < 2]\n"+s,false)
check("shift","integer mode",s=>s.replace('np.bincount(counts).argmax()', 'int(__import__("collections").Counter(counts).most_common(1)[0][0])'))
check("shift","arithmetic mean",s=>s.replace('np.bincount(counts).argmax()','np.mean(counts)'),false)
check("tail","sum",s=>s.replace('stats.binom.sf(7, 20, 0.24)','sum(stats.binom.pmf(k,20,.24) for k in range(8,21))'))
check("tail","strict",s=>s.replace('sf(7','sf(8'),false)
check("many","row loop",s=>s.replace('(p < 0.05).any(axis=1).mean()','sum(any(row<.05) for row in p)/len(p)'))
check("many","theory",s=>s+"\np_any = p_formula",false)
check("many","tests",s=>s.replace(".any(axis=1)",""),false)
check("holm-rescue","row loop",s=>s.replace('(p.min(axis=1) <= 0.05 / 20).mean()','sum(any(row<=.0025) for row in p)/len(p)'))
check("holm-rescue","tests",s=>s+"\np_any_holm = (p < .05).mean()",false)
check("holm-rescue","theory",s=>s+"\np_any_raw=1-.95**20\np_any_holm=1-(1-.05/20)**20",false)
check("boot-arpu","resample indices A first",s=>s.replace(/^boot = .*$/m,"boot=[-np.mean(a[rng.choice(a.size,a.size)])+np.mean(b[rng.choice(b.size,b.size)]) for _ in range(3000)]"))
check("boot-arpu","fixed A",s=>s.replace('rng.choice(a, len(a), replace=True).mean()','np.mean(a)'),false)
check("boot-arpu","no zeros",s=>s.replace("a = ab.loc","ab=ab.query('revenue > 0')\na = ab.loc"),false)

check("design","far B only",s=>s.replace("far_same =", "far = far[far.group == 'B']\nfar_same ="),false)
check("design","far >=5 only",s=>s.replace("far_same =", "far = far[far.distance_km >= 5]\nfar_same ="),false)
check("design","near mixed variants",s=>s+"\npromise_ok=set(short.promise_min)=={30,40}",false)
check("design","far mixed bands",s=>s+"\nfar_same=set(far.promise_min)=={45,60}",false)
check("design","SRM on buyers",s=>s.replace('ab["group"].value_counts()', 'ab[ab.ordered==1].group.value_counts()'),false)
const edgeCases={
 "diff-ci":[[70,23,13],[54,31,21]],
 "alt-rain":[[91,44,33],[75,37,27]],
 "segments":[[65,23,13],[53,28,18]]
}
// For each card the first input separates unrounded and displayed values.
// A second input has the same displayed value on the other side of the boundary.
function fixtureCsv(id,[n,x,y]){
 const city=id==="segments"
 const lines=[city?"city,group,ordered":"created,shop_id,weather,actual_min,promised_min"]
 for(const g of [0,1]) for(let i=0;i<n;++i) {
  const high=Number(i<(g?y:x))
  if(city)lines.push("Казань,"+"AB"[g]+","+high,"Пермь,"+"AB"[g]+","+Number(i<x))
  else lines.push("2026-09-10 "+(g?"16":"13")+":00,KZN-2,"+(g?"ясно":"дождь")+","+(30+high)+",30")
 }
 return lines.join("\n")+"\n"
}
const alternatives={
 "diff-ci":src("diff-ci").replace("lower <= 0 <= upper","abs(d_) <= 1.96 * se"),
 "alt-rain":src("alt-rain").replaceAll("rain, clear","clear, rain").replaceAll('"greater"','"opposite"').replaceAll('"less"','"greater"').replaceAll('"opposite"','"less"'),
 "segments":src("segments").replace("cities = list(p_raw)", "cities = sorted(p_raw,reverse=True)")
}
for(const [id,pairs] of Object.entries(edgeCases)){
 for(const [index,fixture] of pairs.entries()){
  cases.push({id,label:"original, compare then round",code:src(id),expect:true,fixture})
  cases.push({id,label:"alternative, compare then round",code:alternatives[id],expect:true,fixture})
  cases.push({id,label:"old, round then compare",code:selected(before,id).solution,expect:index===1,fixture})
 }
}
check("diff-ci","sign reversed",s=>s.replace("d_ = p1 - p2","d_ = p2 - p1"),false)

const manifest=items=>createHash("sha256").update(JSON.stringify(items)).digest("hex")
console.error(JSON.stringify({version:runtime.version,node:process.version,base:manifest(before),current:manifest(after)}))
for (const test of cases){
 const {id,code,label,expect}=test
 const row={...test}
 for (const [phase,items] of [["before",before],["after",after]]) {
  const t=selected(items,id)
  for(const name of t.files||[])runtime.FS.writeFile(name,test.fixture?fixtureCsv(id,test.fixture):read("site/data/"+name))
  await runtime.loadPackagesFromImports([t.setup,code,t.check].join("\n"),{messageCallback(){}})
  const out=run(code,t.check,t.setup??null,!!t.display)
  const result=out.toJs({dict_converter:Object.fromEntries});out.destroy()
  row[phase]=result.check??result.error
 }
 console.log(JSON.stringify(row))
 if(row.after?.passed!==expect){console.error(id,label,row.after);process.exitCode=1}
}
