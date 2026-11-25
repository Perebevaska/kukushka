"""Check the amount density and fitted normal curve on the learner's axes."""
import numpy as _np
from matplotlib.container import BarContainer as _BarContainer
from matplotlib.patches import Polygon as _Polygon, StepPatch as _StepPatch


def _edges_for_bars(bars):
    left = _np.array([bar.get_x() for bar in bars])
    widths = _np.array([bar.get_width() for bar in bars])
    centers = left + widths / 2
    yield _np.r_[left, left[-1] + widths[-1]]
    # A shrunken bar (rwidth) leaves space inside its statistical interval.
    # Infer bin widths from spacing, allowing all three hist alignments.
    for offset in (0.5, 0., 1.):
        if len(bars) < 2:
            continue
        gap = (1 - offset) * widths[:-1] + offset * widths[1:]
        ratio = _np.median(_np.diff(centers) / gap)
        if ratio < 1 - 1e-9:
            continue
        bin_widths = widths * ratio
        edges = centers - offset * bin_widths
        if _np.allclose(edges[1:], (edges + bin_widths)[:-1]):
            yield _np.r_[edges, edges[-1] + bin_widths[-1]]


def _drawn_densities(axis):
    for container in axis.containers:
        if isinstance(container, _BarContainer) and container.patches:
            bars = sorted(container.patches, key=lambda bar: bar.get_x())
            if all(bar.get_visible() and bar.get_alpha() != 0 and _np.isclose(bar.get_y(), 0) and bar.get_width() > 0 for bar in bars):
                for edges in _edges_for_bars(bars):
                    yield edges, _np.array([bar.get_height() for bar in bars])
    for patch in axis.patches:
        if not patch.get_visible() or patch.get_alpha() == 0:
            continue
        if isinstance(patch, _StepPatch) and patch.orientation == 'vertical':
            data = patch.get_data()
            if data.baseline is None or _np.allclose(data.baseline, 0):
                yield data.edges, data.values
        elif isinstance(patch, _Polygon):
            points = patch.get_xy()
            runs = [(a, b) for a, b in zip(points, points[1:])
                    if b[0] > a[0] and _np.isclose(a[1], b[1])]
            if runs and _np.allclose([b[0] for _, b in runs[:-1]], [a[0] for a, _ in runs[1:]]):
                yield _np.r_[[a[0] for a, _ in runs], runs[-1][1][0]], _np.array([a[1] for a, _ in runs])


def _fits_histogram(edges, heights, values):
    # Rectangle positions may reconstruct an integer bin boundary one ULP away.
    snapped = _np.where(_np.isclose(edges, _np.rint(edges), rtol=0, atol=1e-10),
                        _np.rint(edges), edges)
    for bins in (edges, snapped):
        if not (_np.diff(bins) > 0).all() or bins[0] > values.min() or bins[-1] < values.max():
            continue
        counts, _ = _np.histogram(values, bins=bins)
        if _np.allclose(heights, counts / len(values) / _np.diff(bins), rtol=1e-6, atol=1e-12):
            return True
    return False


_ax = ax_of()
assert any(_fits_histogram(edges, heights, _a) for edges, heights in _drawn_densities(_ax)), 'Проверьте гистограмму amount: высоты равны числу заказов в интервале, делённому на число всех заказов и ширину интервала.'

def _fits_curve(line):
    x, y = line.get_xdata(), line.get_ydata()
    if not line.get_visible() or line.get_alpha() == 0 or len(x) < 3 or not min(x) < _a.mean() < max(x):
        return False
    return any(_np.allclose(y, _st.norm.pdf(x, _a.mean(), scale), rtol=1e-5, atol=1e-12)
               for scale in (_a.std(), _a.std(ddof=0)))

assert any(_fits_curve(line) for line in _ax.lines), 'Поверх гистограммы нужна нормальная плотность с центром и стандартным отклонением суммы заказа по обе стороны от среднего.'
