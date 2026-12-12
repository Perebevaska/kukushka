# Shared by chapter 4 chart checks through include-check; no student-code execution here.
def _check_category_bars(ax, expected, *, horizontal=False, value_atol=1e-6):
    import numpy as _np

    ax.figure.canvas.draw()
    patches = list(ax.patches)
    ticks = ax.get_yticks() if horizontal else ax.get_xticks()
    texts = ax.get_yticklabels() if horizontal else ax.get_xticklabels()
    labels = [(float(position), text.get_text()) for position, text in zip(ticks, texts) if text.get_visible()]
    assert len(patches) == len(expected), f'Столбцов {len(patches)}, а категорий {len(expected)}: нужен столбец для каждой категории.'
    assert len(labels) == len(expected) and {name for _, name in labels} == set(expected), 'Подпишите каждую категорию ровно один раз; названия должны соответствовать данным.'
    result = []
    seen = set()
    for patch in patches:
        position = (patch.get_y() + patch.get_height() / 2 if horizontal
                    else patch.get_x() + patch.get_width() / 2)
        matching = [name for tick, name in labels if _np.isclose(tick, position, rtol=0, atol=1e-7)]
        assert len(matching) == 1, 'Подпись категории должна стоять напротив своего столбца.'
        name = matching[0]
        assert name not in seen, f'Для категории «{name}» нарисовано несколько столбцов.'
        seen.add(name)
        origin = patch.get_x() if horizontal else patch.get_y()
        assert _np.isclose(origin, 0, rtol=0, atol=1e-7), f'«{name}»: количественный столбец должен начинаться от 0, а не от {origin:g}.'
        value = patch.get_width() if horizontal else patch.get_height()
        assert _np.isfinite(value) and _np.isclose(value, expected[name], rtol=1e-9, atol=value_atol), f'«{name}»: на графике {value:g}, а по данным нужно {expected[name]:g}. Проверьте пару «подпись — значение».'
        screen = ax.transData.transform((0, position) if horizontal else (position, 0))
        # Read the chart as the viewer sees it: top to bottom, or left to right.
        visual_position = -float(screen[1]) if horizontal else float(screen[0])
        result.append((visual_position, name, float(value)))
    return [(name, value) for _, name, value in sorted(result)]


def _check_table_bars(ax, expected, *, stacked=False):
    import numpy as _np

    def style(patch):
        return patch.get_facecolor(), patch.get_edgecolor(), patch.get_hatch()

    ax.figure.canvas.draw()
    legend = ax.get_legend()
    assert legend, 'Добавьте легенду для рядов данных.'
    names = [text.get_text() for text in legend.get_texts()]
    assert sorted(names) == sorted(expected.columns), 'В легенде нужна подпись для каждого ряда данных.'
    legend_styles = {style(handle): name for handle, name in zip(legend.legend_handles, names)}
    assert len(legend_styles) == len(names), 'Оформите ряды так, чтобы их можно было различить по легенде.'
    labels = [(tick, text.get_text()) for tick, text in zip(ax.get_xticks(), ax.get_xticklabels())]
    wanted_labels = {str(key): key for key in expected.index}
    ticks = {tick: wanted_labels[label] for tick, label in labels if label in wanted_labels}
    assert len(ticks) == len(expected) and set(ticks.values()) == set(expected.index), 'Подпишите категории на горизонтальной оси.'
    seen = set()
    segments = {key: [] for key in expected.index}
    for patch in ax.patches:
        center = patch.get_x() + patch.get_width() / 2
        tick = min(ticks, key=lambda x: abs(x - center))
        name = legend_styles.get(style(patch))
        row = ticks[tick]
        assert name is not None, 'Каждый столбец должен соответствовать своему ряду в легенде.'
        key = (row, name)
        assert key not in seen, f'Для {row} и «{name}» нужен один столбец.'
        seen.add(key)
        height = patch.get_height()
        bottom = patch.get_y()
        assert _np.isclose(height, expected.loc[key]), f'Проверьте значение для {row} и «{name}» по таблице.'
        if stacked:
            assert _np.isclose(tick, center), 'Сегменты одного столбца должны быть над одной подписью.'
            if height > 0:
                segments[row].append((bottom, height))
        else:
            assert _np.isclose(bottom, 0), 'Сгруппированные столбцы начинают от нуля.'
    assert all((row, name) in seen for row in expected.index for name in expected.columns
               if expected.loc[row, name] != 0), 'Покажите все ненулевые значения из сводной таблицы.'
    if stacked:
        for row in segments.values():
            end = 0
            for bottom, height in sorted(row):
                assert _np.isclose(bottom, end), 'Поставьте сегменты друг на друга, начиная с нуля.'
                end += height
