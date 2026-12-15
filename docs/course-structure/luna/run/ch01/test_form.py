"""Длина формулировок до открытия пояснений."""
import re
from pathlib import Path
src=Path('content/ch01/test.md').read_text()
longest=[]
for i,q in enumerate(re.findall(r'::: quiz [^\n]+\n(.*?)\n:::',src,re.S),1):
    lengths=[(len(v),mark=='x') for mark,v in re.findall(r'^- \[(.)\] (.*)',q,re.M)]
    correct,=[size for size,key in lengths if key]
    if correct>max(size for size,key in lengths if not key):
        longest.append(i)
    print(i,correct,[size for size,key in lengths if not key])
print('Вопросы с единственным самым длинным верным вариантом',longest)
