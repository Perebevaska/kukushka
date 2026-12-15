"""Сверка журналов и выдачи по ID. Из корня, аргумент chNN."""
import json,sys,collections
from pathlib import Path
root=Path(__file__).resolve().parent/sys.argv[1]
summary=[]
for m in ('core','full'):
    d=root/m
    if not d.exists():continue
    index=json.loads((d/'ids.json').read_text())
    ids={(name,i):'код' if i in tasks else 'тест' if name=='test' else 'вопрос' for name,(keys,tasks) in index.items() for i in keys+tasks}
    journal=d/'attempts.jsonl'
    attempts=collections.defaultdict(list)
    if journal.exists():
        for l in journal.read_text().splitlines():
            row=json.loads(l)
            key=row['name'],row['id']
            assert key in ids,key
            attempts[key].append(row)
    lines=['# Повторная сверка '+m,'','| Урок | Выдано | Есть ответ | Верно сразу | Доп. отправок | Нет зачёта после попытки |','|---|---:|---:|---:|---:|---:|']
    def stats(subset):
        a=[attempts[k] for k in subset if attempts.get(k)]
        return [len(subset),len(a),sum(bool(rows[0]['passed']) for rows in a),sum(len(rows)-1 for rows in a),sum(not any(x['passed'] for x in rows) for rows in a)]
    for name in index:
        lines.append('| '+' | '.join(map(str,[name]+stats([k for k in ids if k[0]==name])))+' |')
    lines+=['| **Всего** | '+' | '.join(map(str,stats(ids)))+' |','']
    for kind in ('код','вопрос','тест'):
        subset=[k for k,v in ids.items() if v==kind]
        lines.append(f'- {kind.capitalize()} — '+', '.join(map(str,stats(subset)))+' в порядке столбцов таблицы.')
    for label,subset in [('Пропуски',[k for k in ids if not attempts.get(k)]),('Без зачёта',[k for k in attempts if not any(r['passed'] for r in attempts[k])]),('Повторы',[k for k in attempts if len(attempts[k])>1])]:
        if subset: lines+=['',label+' — '+', '.join('/'.join(k) for k in subset)]
    (d/'coverage.md').write_text('\n'.join(lines)+'\n')
    print(m,stats(ids), list(attempts)[-1:] or '-')
    summary.append(m+' — '+str(stats(ids))+' (задано, сдано, верно сразу, повторных отправок, без зачёта после попытки).')
(root/'checkpoint.md').write_text('# Сверка по журналам\n\n'+'\n\n'.join(summary)+'\n')
