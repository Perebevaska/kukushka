import numpy as _np
from scipy import stats as _stats

_rng = _np.random.default_rng(5)
_n = 300
_a = _rng.binomial(_n, 0.24, size=(2000, 20)) / _n
_b = _rng.binomial(_n, 0.24, size=(2000, 20)) / _n
_pooled = (_a + _b) / 2
_se = _np.sqrt(_pooled * (1 - _pooled) * 2 / _n)
_p_min = (2 * _stats.norm.sf(_np.abs(_a - _b) / _se)).min(axis=1)
