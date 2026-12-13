"""Probe the inclusive IoU threshold in the second evaluation of match."""
from pathlib import Path
import json,sys,contextlib,io
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[2]/'site/assets'))
import harness
def task(path):
    return next(t for t in json.loads(Path(path).read_text()) if t.get('id')=='match' and t['lesson']=='ch14/04c-detection')
q=task(sys.argv[1])
base=task(here/'before-export.json')['solution']
for method,expected,code in [
        ('descending',True,base.replace('key=lambda d: -d[1]','key=lambda d: d[1], reverse=True')),
        ('strict',False,base.replace('best_iou >= 0.5','best_iou > 0.5'))]:
    got=harness.run(code,q['check'],q['setup'])
    demo=code[code.index('used, tp, fp'):]
    env=dict(true=[(0,0,10,10)],dets=[((0,0,5,10),0.90)])
    with contextlib.redirect_stdout(io.StringIO()):
        exec(q['setup'],env)
        exec(demo,env)
    print(json.dumps(dict(id='04c-detection/match',case=method,expected=expected,passed=got['check']['passed'],msg=got['check']['msg'],error=got['error'],boundary=[env[k] for k in ('tp','fp','fn')],code=code),ensure_ascii=False))
