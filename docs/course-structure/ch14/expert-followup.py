"""Supplemental submissions for the changed checks, frozen before rechecks."""
from pathlib import Path
import os
here=Path(__file__).resolve().parent
os.environ['MODE']='followup'
# Reuse the runner without executing the original batch.
probe=(here/'expert-probes.py').read_text().split("if os.environ.get('MODE','all')")[0]
ns={'__file__':str(here/'expert-probes.py')}
exec(probe,ns)
run=ns['run']
run('05-project/hours','nullable numbers and reversed axes',True,suffix='empty_hours=empty_hours.astype("Float64").iloc[::-1,::-1]')
run('05-project/hours','nullable missing',False,suffix='empty_hours=empty_hours.astype("Float64")\nempty_hours.iloc[0,0]=pd.NA')
run('05-project/fix','evening fraction',True,suffix='acc_evening_n=round(np.mean(pred_norm[ev]==yD[ev]),3)')
run('05-project/fix','extra denominator frame',False,suffix='acc_evening_n=round(np.sum(pred_norm[ev]==yD[ev])/(ev.sum()+1),3)')
run('01b-files/quality','old author',True)
run('04-cnn/layer','coordinate pooling',True,'return maps.reshape(c, h // 2, 2, w // 2, 2).max(axis=(2, 4))','return np.maximum.reduce([maps[:,i::2,j::2] for i in range(2) for j in range(2)])')
run('04-cnn/layer','fixed shape',False,'c, h, w = maps.shape','c, h, w = 6, 32, 32')
run('04-cnn/layer','fixed filters',False,'zip(W, b)','zip(W1, b1)')
run('05-project/restock','observations reversed',True,suffix='observed_by_product=observed_by_product.iloc[::-1]')
run('05-project/restock','missing product',False,suffix='observed_by_product=observed_by_product.iloc[1:]')
run('05-project/day','numpy counts',True,suffix='n_empty_evening=np.int64(n_empty_evening)\nn_found_evening=np.int32(n_found_evening)')
run('05-project/alerts','truth when available',False,'values="pred").eq(0)','values="true" if "true" in frame else "pred").eq(0)')
