"""Проверка итоговых программ на независимом месяце. Из корня, после сдачи."""
from pathlib import Path
import tempfile, subprocess, sys, json, re
here=Path(__file__).resolve().parent
head='order_id,date,city,drink,amount\n'
rows=['007,2027-02-01,Омск,Чай,90','007,2027-02-01,Пермь,Чай,130',
      '007,2027-02-01,Пермь,Чай,130','7,2027-02-02,Омск,Кофе,200',
      '023,2027-02-03,Уфа,Раф','024,2027-02-04,Уфа,Сок,']
for mode in ('core','full'):
    attempts=[json.loads(line) for line in (here/mode/'attempts.jsonl').read_text().splitlines()]
    code=next(r['answer'] for r in attempts if r['name']=='14-project' and r['id']=='file' and r['passed'])
    for case,data,expected in [
        ('сентябрь',Path('site/data/orders.csv').read_text(),(37,16370,3,1,1,0)),
        ('новый месяц',head+'\n'.join(rows)+'\n',(2,290,2,2,0,2)),
        ('перестановка',head+'\n'.join([rows[1],rows[0],*rows[2:]])+'\n',(2,330,2,2,1,1)),
    ]:
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            source=folder/'orders.csv'
            source.write_text(data)
            (folder/'student.py').write_text(code)
            proc=subprocess.run([sys.executable,'student.py'],cwd=d,text=True,capture_output=True,timeout=10)
            if proc.returncode:
                print(mode,case,proc.stderr.splitlines()[-1])
                continue
            assert source.read_text()==data
            text=(folder/'report.md').read_text()
            values=[]
            for key in ['Принято заказов','Учтённая выручка','Битых строк','Дублей','Точных повторов','Конфликтующих строк']:
                m=re.search(key+r'\s*[:—-]\s*([0-9 \u00a0\u202f]+)',text,flags=re.I)
                values.append(int(''.join(m[1].split())) if m else None)
            print(mode,case,'ожидание',expected,'получено',tuple(values),'совпало',expected==tuple(values))
            if tuple(values)!=expected or case!='сентябрь':
                print(text.strip())
