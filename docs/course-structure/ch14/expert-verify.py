"""Re-run all submissions to modified checkers. Assert everyone else saw identical exports."""
from pathlib import Path
import json, os, sys, tempfile, contextlib, collections
here=Path(__file__).resolve().parent
root=here.parents[2]
sys.path.insert(0,str(root/'site/assets'))
import harness
def taskmap(path):
    return {t['lesson'].split('/')[-1]+'/'+t['id']:t for t in json.loads((here/path).read_text()) if t['kind']=='task' and t['lesson'].startswith('ch14/')}
def log(name):
    return [json.loads(line) for line in (here/('expert-'+name+'.jsonl')).read_text().splitlines()]
a,b,c=[taskmap(path) for path in ('before-export.json','expert-round1-export.json','expert-final-export.json')]
assert a.keys()==b.keys()==c.keys()
updated={k for k in c if c[k]!=b[k]}
assert updated=={'05-project/'+x for x in ('light','fix','hours')}
for k in updated:
    assert {field for field in c[k] if c[k][field]!=b[k][field]}=={'check'}
def rerun(r):
    key=r['id']
    t=c[key]
    code=r.get('code',t['solution'])
    with tempfile.TemporaryDirectory() as temp:
        for name in t['files']:
            (Path(temp)/name).symlink_to(root/'site/data'/name)
        with contextlib.chdir(temp):
            got=harness.run(code,t['check'],t['setup'])
    return dict(r,passed=got['check']['passed'],msg=got['check']['msg'],error=got['error'],out=got['out'][:900] if r['case']=='author' else '')
counts=collections.Counter()
with (here/'expert-recheck.jsonl').open('w') as stream:
    for label in ('author','project','lessons','threshold'):
        prev=log('warm' if label=='author' else label)
        old={(r['id'],r['case']):r for r in prev}
        assert len(old)==len(log(label+'-after'))
        for after in log(label+'-after'):
            before=old.pop((after['id'],after['case']))
            for field in ('id','case','expected','code'): assert before.get(field)==after.get(field)
            fresh=after['id'] in updated
            record=rerun(after) if fresh else after
            assert record['expected']==record['passed'],record
            counts[(label,'rerun' if fresh else 'unchanged')]+=1
            if label!='author' and before['passed']!=record['passed']:counts['corrected']+=1
            print(json.dumps(dict(record,rerun=fresh),ensure_ascii=False),file=stream,flush=True)
print(counts)
for label in ('followup','precision'):
    for old,new in zip(log(label+'-after'),log(label+'-fixed'),strict=True):
        assert old['id']==new['id'] and old['case']==new['case']
        if 'passed' not in new:
            if new['case']=='tasks': assert new['obtained']==new['expected']
            continue
        assert old['code']==new['code'] and old['expected']==new['expected']==new['passed']
        if old['passed']!=new['passed']:print('Corrected',new['id'],new['case'])
