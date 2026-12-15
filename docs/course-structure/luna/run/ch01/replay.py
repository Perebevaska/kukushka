"""Повтор последнего зачтённого кода проектов в чистой папке на переданных данных."""
from pathlib import Path
import tempfile,subprocess,sys,json,shutil,re,csv
root=Path(__file__).resolve().parent
def total(path):
    seen={}
    with path.open(encoding='utf-8-sig') as f:
        for record in csv.DictReader(f):
            try: value=int(record['amount'])
            except (TypeError,ValueError):continue
            seen.setdefault(record['order_id'],value)
    return len(seen),sum(seen.values())

for profile in ('core','full'):
    d=root/profile
    records=[json.loads(line) for line in (d/'attempts.jsonl').read_text().splitlines()]
    code=[r['answer'] for r in records if r['id']=='file' and r['passed']][-1]
    for path in [Path('site/data/orders.csv'),*sorted(d.glob('*.csv'))]:
        if not path.read_text().startswith('order_id,date,city,drink,amount'):continue
        n,value=total(path)
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)
            shutil.copyfile(path,folder/'orders.csv')
            (folder/'submission.py').write_text(code)
            subprocess.run([sys.executable,'submission.py'],cwd=folder,check=True,capture_output=True,timeout=10)
            assert path.read_bytes()==(folder/'orders.csv').read_bytes()
            report=(folder/'report.md').read_text()
            lines=[''.join(line.split()) for line in report.splitlines()]
            assert any(line.startswith('Принятозаказов:') and line.endswith(str(n)) for line in lines),lines
            assert any(line.startswith('Учтённаявыручка:') and line.endswith(f'{value}₽') for line in lines),lines
            print(profile,path.name,n,value)
