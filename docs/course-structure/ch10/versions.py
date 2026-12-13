"""Сверка RMSE с ноябрьской работой без загрузки сохранённых моделей."""
from pathlib import Path
import sys

import joblib
import numpy as np
import pandas as pd
import scipy
import sklearn

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here / 'student/project'))
from forecast import CALENDAR, fit_release, make_plan, read_table

sales = read_table(here.parents[2] / 'site/data/daily_sales.csv')
print('numpy', np.__version__, 'pandas', pd.__version__, 'sklearn', sklearn.__version__,
      'joblib', joblib.__version__, 'scipy', scipy.__version__)
for start, end in [('2025-04-01', '2025-07-01'), ('2025-07-01', '2026-01-01')]:
    history = sales.loc[sales.date < start]
    future = sales.loc[(sales.date >= start) & (sales.date < end)]
    plan = make_plan(fit_release(history, start), future[CALENDAR])
    check = plan.merge(future, on=['date', 'shop_id'], validate='one_to_one')
    assert len(check) == len(future) == len(plan)
    print(start, len(check), 'RMSE', np.sqrt(np.mean((check.pred_k - check.revenue_k)**2)))
