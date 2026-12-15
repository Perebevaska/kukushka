import json, importlib.util, pathlib
cards=json.load(open('build/luna-old-cards.json'))
ids={'median','fix-return','count-by','long-line','tidy','markup','filter','total','report','file'}
cs=[c for c in cards if c['id'] in ids and c['lesson'] in {'ch01/04-lists','ch01/05-for','ch01/06-if','ch01/07-tables','ch01/09-functions','ch01/09b-style','ch01/11-comprehensions','ch01/13-files'}]
spec=importlib.util.spec_from_file_location('harness','site/assets/harness.py'); h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
for c in cs:
 code=c['solution']; check=c['check']; setup=c['setup']
 # Exercise explanatory comments and parenthesized arithmetic/line formatting.
 comment='# Проверка на исходных данных из задания; расчёт оставлен рядом с переменными.\n'
 if c['id'] in {'median','fix-return','count-by','long-line','tidy','markup','filter','total'}: code=comment+code
 r=h.run(code,check,setup)
 print(c['lesson'],c['id'],'baseline+comment',r['ok'],r['check'])
 if c['id']=='median':
  bad=code.replace('s = sorted(revenue)','s = revenue').replace('median = (s[mid - 1] + s[mid]) / 2','median = (s[mid - 1] + s[mid]) / 2')
  q=h.run(bad,check,setup); print(' method-error',q['check'])
 if c['id']=='fix-return':
  bad=code.replace('return cups * price','print(cups * price)');print(' method-error',h.run(bad,check,setup)['check'])
 if c['id']=='count-by':
  bad=code.replace('counts[x] = counts.get(x, 0) + 1','counts[x] = 1');print(' method-error',h.run(bad,check,setup)['check'])
 if c['id']=='filter':
  bad=code.replace('c < 300','c <= 300');print(' boundary-error',h.run(bad,check,setup)['check'])
