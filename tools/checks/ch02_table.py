def _indexed(frame, key):
    """Accept an identifier stored in a column or in the index."""
    if key in frame.columns:
        return frame.set_index(key)
    return frame


def _check_table(actual, expected, label):
    """Compare values by both axes, allowing row/column order and numeric dtype differences."""
    import pandas as pd

    assert isinstance(actual, pd.DataFrame), f'{label}: нужна таблица DataFrame.'
    assert actual.index.is_unique and set(actual.index) == set(expected.index), f'{label}: проверьте состав ключей строк и повторы.'
    assert actual.columns.is_unique and set(actual.columns) == set(expected.columns), f'{label}: проверьте названия столбцов.'
    actual = actual.reindex(index=expected.index, columns=expected.columns)
    for column in expected:
        try:
            pd.testing.assert_series_equal(actual[column], expected[column], check_dtype=False,
                                           check_index_type=False, check_names=False, check_categorical=False,
                                           check_exact=False, atol=1e-7, rtol=0)
        except AssertionError:
            raise AssertionError(f'{label}: значения столбца {column} должны соответствовать исходным данным по ключу строки.') from None
