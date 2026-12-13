"""Run author and paired submissions using the same harness as verify.mjs."""
from pathlib import Path
import json, os, sys, tempfile
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'site/assets'))
import harness
def load(path):
    return {t['lesson'].split('/')[-1]+'/'+t['id']:t for t in json.loads(Path(path).read_text()) if t['lesson'].startswith('ch14/') and t['kind']=='task'}
tasks=load(sys.argv[1])
baseline=load(sys.argv[2]) if len(sys.argv)>2 else tasks
os.chdir(ROOT/'site/data')
def run(key,case='author',expect=True,old='',new='',suffix='',prefix=''):
    q=tasks[key]
    code=(q if case=='author' else baseline[key])['solution']
    if old:
        assert old in code,(key,case,old)
        code=code.replace(old,new,1)
    if prefix: code=prefix+'\n'+code
    if suffix: code+='\n'+suffix
    with tempfile.TemporaryDirectory() as temp:
        for name in q['files']:
            (Path(temp)/name).symlink_to(ROOT/'site/data'/name)
        with __import__('contextlib').chdir(temp):
            got=harness.run(code,q['check'],q['setup'])
    chk=got['check'] or {}
    print(json.dumps(dict(id=key,case=case,expected=expect,passed=chk.get('passed',False),
      msg=chk.get('msg',''),error=got['error'],out=got['out'][:900] if case=='author' else '',
      **({'code':code} if case!='author' else {})),ensure_ascii=False),flush=True)

if os.environ.get('MODE','all') in ('all','author'):
    for key in tasks: run(key)
if os.environ.get('MODE')=='author': sys.exit()
if os.environ.get('MODE')!='lessons':
    day='05-project/day'
    run(day,'evening mask',True,'tm >= "18:00"','~(tm < "18:00")')
    run(day,'phantom true positive',False,suffix='n_found_evening += 1')
    run(day,'different wrong prediction',False,suffix='''i = np.flatnonzero((pred_raw != yD) & (pred_raw != 0) & (yD != 0))[0]
pred_raw[i] = 6 - pred_raw[i] - yD[i]''')
    run(day,'wrong scale',False,'flat(XD))','flat(XD/255))')
    light='05-project/light'
    run(light,'raw scatter',True,'ax = bright.plot(figsize=(9, 3), marker=".")','bright=bright*255\nfig,ax=plt.subplots()\nax.scatter(bright.index,bright)')
    run(light,'one bad point',False,suffix='yy=ax.lines[0].get_ydata().copy()\nyy[4]+=.01\nax.lines[0].set_ydata(yy)')
    run(light,'empty axes',False,suffix='ax.clear()')
    fix='05-project/fix'
    run(fix,'copy',True,suffix='pred_norm=list(pred_norm)')
    run(fix,'same counts',False,suffix='''i = np.flatnonzero((pred_norm != yD) & (pred_norm != 0) & (yD != 0))[0]
pred_norm[i] = 6 - pred_norm[i] - yD[i]''')
    hours='05-project/hours'
    run(hours,'keys',True,suffix='df=df.iloc[::-1]\nempty_hours=empty_hours.iloc[::-1]')
    run(hours,'columns',True,suffix='empty_hours=empty_hours.iloc[:,::-1]')
    run(hours,'wrong slots',False,suffix='df.slot=df.slot.to_numpy()[::-1]')
    run(hours,'extra category',False,suffix='empty_hours.loc["итого"]=empty_hours.sum()')
    alerts='05-project/alerts'
    run(alerts,'keys',True,suffix='alerts=alerts.iloc[::-1]\nP=P.iloc[::-1,::-1]\nT=T.iloc[::-1,::-1]\nnext_df=next_df.iloc[::-1]',prefix='df=df.sample(frac=1,random_state=5)')
    run(alerts,'rolling',True,'''confirmed = empty.copy()
    for lag in range(1, k):
        confirmed &= empty.shift(lag, fill_value=False)
    return confirmed & ~confirmed.shift(fill_value=False)''','''confirmed = empty.rolling(k).sum().eq(k)
    return (confirmed & ~confirmed.shift(fill_value=False)).astype("boolean")''')
    run(alerts,'fractional slots',False,suffix='alerts["slot"]=alerts["slot"]+0.5')
    run(alerts,'wrong keys',False,suffix='P.columns=P.columns[::-1]')
    run(alerts,'carry through gap',False,'values="pred").eq(0)','values="pred").ffill().eq(0)')
    run(alerts,'mean instead of sum',False,'+ m["delay_total"]','+ m["delay_minutes"]')
    run(alerts,'reused day one',False,suffix='next_metrics=episode_metrics(df, alert_table(df,chosen_k))')
    run(alerts,'shift next day predictions',False,suffix='next_df["pred"]=next_df.pred.to_numpy()[::-1]')
    run(alerts,'change choice',False,suffix='chosen_k=1\nnext_metrics=episode_metrics(next_df,alert_table(next_df,chosen_k))')
    run(alerts,'early call',False,prefix='early=predict_next_day()')
    run(alerts,'multiple calls per continuous run',False,'return confirmed & ~confirmed.shift(fill_value=False)','return confirmed')
    stock='05-project/restock'
    run(stock,'keys',True,suffix='half_empty=half_empty.iloc[::-1]\nschedule_scenarios=schedule_scenarios.iloc[::-1,::-1]')
    run(stock,'include end',False,'np.asarray(observations)[:60]','np.asarray(observations)')
    run(stock,'wrong scenario',False,suffix='schedule_scenarios.index=schedule_scenarios.index[::-1]')
if os.environ.get('MODE')=='project': sys.exit()
run('01-pixels/overflow','float64',True,'img.astype(float)','np.asarray(img,dtype=np.float64)')
run('01-pixels/overflow','early cast',False,'np.round(img.astype(float) * k)','np.round(img.astype(float) * k).astype(np.uint8)')
run('01-pixels/cells','copy slices',True,'cells.append(frame[32 * r: 32 * (r + 1), 32 * c: 32 * (c + 1)])','cells.append(frame[32*r:32*r+32,32*c:32*c+32].copy())')
run('01-pixels/cells','wrong order',False,suffix='cells.reverse()')
for key in ('01b-files/formats','01b-files/quality'):
    run(key,'signed',True,'back.astype(int) - img.astype(int)','back.astype(np.int16)-img')
    run(key,'wrap',False,'back.astype(int) - img.astype(int)','back-img')
run('01b-files/quality','choose unrounded',True,'round(size / raw, 3)','size / raw',suffix='table=table.round({"share":3}).iloc[::-1]')
run('01b-files/quality','smaller quality',False,suffix='q_half=30')
run('02-filters/features','pool in two steps',True,'.max(axis=(2, 4))','.max(axis=4).max(axis=2)')
run('02-filters/features','lost sign',False,'if i < 3:','if i < 4:')
run('03-classic/augment','flip',True,'Z[:, :, ::-1]','np.flip(Z,axis=2)')
run('03-classic/augment','wrap both',False,suffix='cropped=wrapped.copy()')
run('03-classic/light','keepdims',True,'return (A - A.mean(axis=1, keepdims=True)) / A.std(axis=1, keepdims=True)','return ((Z-Z.mean((1,2),keepdims=True))/Z.std((1,2),keepdims=True)).reshape(len(Z),-1)')
run('03-classic/light','day twice',False,'raw.score(flat(X_dim)','raw.score(flat(X[te])')
run('04-cnn/p-shapes','formula',True,'n = n - 3 + 1','n -= 2')
run('04-cnn/p-shapes','padding',False,'n = n - 3 + 1','n = n')
run('04-cnn/layer','clip',True,'np.maximum(maps, 0)','maps.clip(min=0)')
run('04-cnn/layer','swapped channels',False,suffix='out=out[::-1]')
run('04b-transfer/folders','reversed',True,'for p in paths:\n    try:','for p in reversed(paths):\n    try:')
run('04b-transfer/folders','fraction',False,suffix='y=y.astype(float)\ny[0]+=.5')
run('04b-transfer/folders','extra label',False,suffix='y=np.append(y,0)')
run('04b-transfer/frozen-bug','key set',True,'if grad and k != "fc"','if grad and k not in {"fc"}')
run('04b-transfer/frozen-bug','missed layer',False,suffix='unfrozen=[]')
run('04c-detection/iou','swap',True,'round(iou(p, t), 3)','round(iou(t, p), 3)')
run('04c-detection/iou','double negative',False,'max(0, w) * max(0, h)','max(0, w*h)')
run('04c-detection/match','reverse',True,'key=lambda d: -d[1]','key=lambda d: d[1], reverse=True')
run('04c-detection/match','given order',False,'sorted(dets, key=lambda d: -d[1])','dets')
run('04c-detection/match','repeat target',False,'if j not in used','')
