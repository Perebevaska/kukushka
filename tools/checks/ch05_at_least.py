"""Check the simulated series, accepting stored arrays and ordinary inline draws."""
import numpy as _np

_expected = 1 - (1 - .24) ** 5
assert close(need('p_formula'), round(_expected, 3)), 'p_formula: используйте 1 − (1 − p)ⁿ.'
_probability = need('p_sim')
assert abs(_probability - _expected) < .02, 'p_sim: посчитайте долю серий хотя бы с одним опозданием.'

def _matches_series(_candidates):
    _matched = False
    for _value in _candidates:
        if not isinstance(_value, (_np.ndarray, list, tuple)):
            continue
        try:
            _series = _np.asarray(_value, dtype=float)
        except (TypeError, ValueError):
            continue
        if not _np.isfinite(_series).all():
            continue
        if _series.shape in ((100_000, 5), (5, 100_000)):
            if not _np.isin(_series, [0, 1]).all():
                continue
            _flags = _series.any(axis=1 if _series.shape[0] == 100_000 else 0)
        elif _series.shape == (100_000,):
            if not ((_series >= 0) & (_series <= 5) & (_series == _np.floor(_series))).all():
                continue
            _flags = _series > 0
        else:
            continue
        _matched = _matched or close(_probability, round(_flags.mean(), 3))
    return _matched

# The visible contract asks to retain series. Also accept previous inline
# random/uniform/binomial solutions by recording their actual intermediate arrays.
_candidates = list(globals().values())
_recorded = []

class _Generator:
    def __init__(self, generator):
        self._generator = generator

    def __getattr__(self, name):
        method = getattr(self._generator, name)
        if name not in ('random', 'uniform', 'binomial'):
            return method
        def draw(*args, **kwargs):
            result = method(*args, **kwargs)
            values = _np.asarray(result)
            _recorded.append(values.copy())
            # Uniform draws identify the same Bernoulli trials in either tail.
            # Return the untouched ndarray; learner operations retain NumPy types.
            if name in ('random', 'uniform'):
                low = kwargs.get('low', args[0] if args else 0) if name == 'uniform' else 0
                high = kwargs.get('high', args[1] if len(args) > 1 else 1) if name == 'uniform' else 1
                unit = (values - low) / (high - low)
                _recorded.extend([unit < .24, unit > .76])
            return result
        return draw

if not _matches_series(_candidates):
    _original_factory = _np.random.default_rng
    try:
        _np.random.default_rng = lambda *a, **kw: _Generator(_original_factory(*a, **kw))
        _repeat = rerun_with()
        _candidates.extend(_repeat.values())
    finally:
        _np.random.default_rng = _original_factory
    _candidates.extend(_recorded)

_matched = _matches_series(_candidates)
assert _matched, ('Сохраните 100 000 серий: таблицу флагов пяти доставок, '
                  'счётчик опозданий или флаг «хотя бы одна» для каждой серии. '
                  'p_sim — доля серий с опозданием, округлённая до трёх знаков; '
                  'проверьте размер и ось any().')
