def _check_time_line(line, expected):
    import matplotlib.dates as _dates
    import numpy as _np
    import pandas as _pd

    x = _pd.Index(line.get_xdata())
    if isinstance(x, _pd.PeriodIndex):
        x = x.to_timestamp(how='end').normalize()
    elif _pd.api.types.is_numeric_dtype(x.dtype):
        assert _np.array_equal(x, _dates.date2num(expected.index)), 'По оси X поставьте календарные даты из индекса сводки.'
    else:
        x = _pd.to_datetime(x, errors='coerce')
    if isinstance(x, _pd.DatetimeIndex):
        assert len(x) == len(expected) and (x == expected.index).all(), 'Проверьте даты по оси X и их порядок.'
    y = line.get_ydata()
    assert len(y) == len(expected) and _np.allclose(y, expected.values, equal_nan=True, rtol=0, atol=1e-6), 'Проверьте значение по оси Y для каждой даты.'
