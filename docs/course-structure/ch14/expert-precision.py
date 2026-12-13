"""Probe ratio accuracy and the boundary of the quality calculation."""
from pathlib import Path
import contextlib, io, json
here=Path(__file__).resolve().parent
ns={'__file__':str(here/'expert-probes.py')}
exec((here/'expert-probes.py').read_text().split("if os.environ.get('MODE','all')")[0],ns)
run=ns['run']
run('05-project/light','means of twelve slots',True,suffix='ratio=round(float(bright[bright.index>="18:00"].mean()/bright[bright.index<"18:00"].mean()),3)')
run('05-project/light','wrong third digit',False,suffix='ratio=round(ratio+.001,3)')
# Keep both versions of the q_half calculation unchanged. Only vary the size
# returned by the mock JPEG encoder. This is a calculation, not a harness submission.
for size in (51160,51200):
    for name in ('baseline','tasks'):
        src=ns[name]['01b-files/quality']['solution']
        src=src.replace('size += n','size += n\n        if q==50: size=0')
        src=src.replace('    rows[q] =','    if q==50: size='+str(size)+'\n    rows[q] =')
        vals={}
        with contextlib.redirect_stdout(io.StringIO()):
            exec(src,vals)
        print(json.dumps(dict(id='01b-files/quality',case=name,size=size,raw=vals['raw'],expected=50 if size==51160 else 30,obtained=int(vals['q_half']))))
