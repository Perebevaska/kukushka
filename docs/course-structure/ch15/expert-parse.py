"""Follow-up pairs for parse-log. Use exported solution specific to the given revision."""
from expert import root, run, results, tasks, hashlib
import sqlite3
print('SHA256 parse-log check',hashlib.sha256(tasks['04','parse-log']['check'].encode()).hexdigest())
run('04/parse-log','correct paired reverse',True,append='log=log.iloc[::-1].reset_index(drop=True)\npayload_df=pd.json_normalize(log.payload.tolist())')
run('04/parse-log','wrong, log only reversed',False,append='log=log.iloc[::-1].reset_index(drop=True)')
run('04/parse-log','wrong, payload only reversed',False,append='payload_df=payload_df.iloc[::-1].reset_index(drop=True)')
run('04/parse-log','changed version',False,append='log["model_version"]=log.model_version.iloc[::-1].values')
run('04/parse-log','numeric version',False,append='log["model_version"]=log.model_version.astype(float)')
run('04/parse-log','columns reversed',True,append='payload_df=payload_df.iloc[:,::-1]')
print('Unmatched', [r for r in results if r[2]!=r[3]])
db=sqlite3.connect((root/'site/data/office.db').as_uri()+'?mode=ro',uri=True)
print('C0089, calendar delivered, left boundary, returns, final window count, revenue',db.execute("""
select round(sum(amount) filter(where status='доставлен'),2),sum(amount) filter(where order_date='2026-04-01'),
sum(amount) filter(where status='возврат'),count(*) filter(where order_date>'2026-04-01' and status!='отменён'),
round(sum(amount) filter(where order_date>'2026-04-01' and status!='отменён'),2)
from orders where order_date between '2026-04-01' and '2026-06-30' and client_id='C0089'
""").fetchone())
for date in ('2025-09-30','2025-12-31','2026-03-31'):
    print('C0175, cutoff, amount exactly 90 days ago',date, db.execute("select sum(amount) from orders where client_id='C0175' and order_date=date(?,'-90 day') and status!='отменён'",[date]).fetchone())
db.close()
