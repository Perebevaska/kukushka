def _check_time_line(line, expected, *, allow_omitted_nan=False):
    import matplotlib.dates as _dates
    import numpy as _np
    import pandas as _pd

    x = _pd.Index(line.get_xdata())
    dates = expected.index
    if isinstance(x, _pd.PeriodIndex):
        x = x.to_timestamp(how='end').normalize()
    elif _pd.api.types.is_numeric_dtype(x.dtype):
        dates = _pd.Index(_dates.date2num(dates))
    else:
        x = _pd.to_datetime(x, errors='coerce')
    if allow_omitted_nan:
        keep = dates.isin(x) | expected.notna().to_numpy()
        dates = dates[keep]
        expected = expected.iloc[keep]
    assert x.equals(dates), 'Проверьте даты по оси X и их порядок.'
    y = line.get_ydata()
    assert len(y) == len(expected) and _np.allclose(y, expected.values, equal_nan=True, rtol=0, atol=1e-6), 'Проверьте значение по оси Y для каждой даты.'


def _check_named_time_lines(ax, expected, *, aliases=None, omit_nan_for=()):
    from matplotlib.colors import to_rgba as _rgba

    def style(line):
        return _rgba(line.get_color()), line.get_linestyle(), line.get_marker()

    legend = ax.get_legend()
    assert legend, 'Добавьте легенду с подписями линий.'
    canonical = {alias: name for name, options in (aliases or {}).items() for alias in options}
    names = [canonical.get(text.get_text(), text.get_text()) for text in legend.get_texts()]
    assert sorted(names) == sorted(expected.columns), 'В легенде нужна ровно одна подпись для каждого ряда данных.'
    matches = {}
    for name, handle in zip(names, legend.legend_handles):
        lines = [line for line in ax.lines if style(line) == style(handle)]
        assert len(lines) == 1, f'У линии «{name}» должно быть различимое оформление, совпадающее с легендой.'
        matches[name] = lines[0]
        try:
            _check_time_line(lines[0], expected[name], allow_omitted_nan=name in omit_nan_for)
        except AssertionError as error:
            raise AssertionError(f'Линия «{name}». {error}') from None
    return matches
