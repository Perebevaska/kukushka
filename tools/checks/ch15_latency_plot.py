from collections import Counter as _Counter
from collections import defaultdict as _defaultdict
from matplotlib import colors as _colors
from matplotlib import dates as _dates
import numpy as _np

def _points(times, delays):
    return _Counter((round(float(x), 9), round(float(y), 6)) for x, y in zip(times, delays))

_expected_groups = [_points(_dates.date2num(group['ts']), group['latency_ms'])
                    for _, group in ok.groupby('model_version')]
assert figs, 'Покажите задержку успешных запросов по времени, своим цветом для каждой версии.'
_axis = ax_of(0)
_groups = _defaultdict(_Counter)
_categories = getattr(_axis.xaxis.units, '_mapping', {})
_category_dates = {index: _pd.to_datetime(label, errors='coerce') for label, index in _categories.items()}

def _collect(xs, ys, colors):
    if len(colors) == 1:
        colors = list(colors) * len(xs)
    if len(colors) != len(xs):
        return
    for x, y, color in zip(xs, ys, colors):
        if _category_dates:
            if x not in _category_dates or _pd.isna(_category_dates[x]):
                continue
            x = _dates.date2num(_category_dates[x])
        rgba = _colors.to_rgba(color)
        if rgba[3] > 0 and _np.isfinite(x) and _np.isfinite(y):
            _groups[rgba[:3]][round(float(x), 9), round(float(y), 6)] += 1

for _artist in _axis.collections:
    if _artist.get_visible() and hasattr(_artist, 'get_offsets'):
        _xy = _artist.get_offsets()
        _values = _artist.get_array()
        _faces = _artist.to_rgba(_values) if _values is not None else _artist.get_facecolors()
        if len(_faces) == 0:
            _faces = _artist.get_edgecolors()
        _collect(_xy[:, 0], _xy[:, 1], _faces)
for _line in _axis.lines:
    if _line.get_visible() and _line.get_marker() not in (None, '', ' ', 'None', 'none'):
        _xy = _line.get_xydata()
        _ink = _line.get_markerfacecolor()
        if _colors.to_rgba(_ink)[3] == 0:
            _ink = _line.get_markeredgecolor()
        _collect(_xy[:, 0], _xy[:, 1], [_ink])
assert len(_groups) == len(_expected_groups) and all(points in _groups.values() for points in _expected_groups), (
    'Для каждой версии покажите своим цветом все успешные запросы: время ts по горизонтали и latency_ms по вертикали. '
    'Можно передать цвета в один scatter или нарисовать версии отдельно.'
)
