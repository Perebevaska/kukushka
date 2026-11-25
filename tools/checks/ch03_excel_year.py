"""Check the monthly sums and absolute gap on temporary copies of the workbook."""
import os as _os
from pathlib import Path as _Path
from tempfile import TemporaryDirectory as _TemporaryDirectory
import openpyxl as _xl

_book_path = _Path('zerno_finance.xlsx')
_workbook = _xl.load_workbook(_book_path)
_sheet = _workbook['План']
_headers = [cell.value for cell in _sheet[4]]
_year_column = _headers.index('Год') + 1
_code_column = _headers.index('Код') + 1
_rows = {_sheet.cell(i, _code_column).value: i for i in range(5, _sheet.max_row + 1)}
_previous = _Path.cwd()
_parse_original = _pd.ExcelFile.parse

def _observe_parse(self, *args, **kwargs):
    _header = kwargs.get('header')
    _header_rows = list(_header) if _pd.api.types.is_list_like(_header) else [_header]
    _headers_used.append(_header_rows)
    return _parse_original(self, *args, **kwargs)

with _TemporaryDirectory() as _folder:
    for _sign in (1, -1):
        # Make the largest discrepancy switch sides; either one-sided max will miss it.
        _changed_years = b['Год'].copy()
        for _key, _delta in zip(want.index[:2], (137.5, -283.0)):
            _changed_years.loc[_key] += _sign * _delta
            _sheet.cell(_rows[_key], _year_column).value = _changed_years.loc[_key]
        _gap = round((want - _changed_years).abs().max(), 1)
        _workbook.save(_Path(_folder) / _book_path)
        _env = {'__name__': '__main__'}
        _headers_used = []
        try:
            _os.chdir(_folder)
            _pd.ExcelFile.parse = _observe_parse
            exec(compile(_code, '<ваш код>', 'exec'), _env)
        except Exception as _error:
            raise AssertionError(f'При сверке книги с исправленными ячейками «Год» код завершился с ошибкой: {_error}') from None
        finally:
            _pd.ExcelFile.parse = _parse_original
            _os.chdir(_previous)

        assert [3] in _headers_used, 'Прочитайте лист через header=: строка с названиями столбцов имеет номер 3.'
        _revised = _env.get('year_sum')
        assert isinstance(_revised, _pd.Series) and _revised.index.is_unique and set(_revised.index) == set(want.index), 'Сохраните по одной сумме за двенадцать месяцев на каждую кофейню.'
        assert all(close(_revised[key], want[key], 0.00001) for key in want.index), 'Изменился только столбец «Год». Посчитайте year_sum независимо по двенадцати месячным столбцам.'
        assert close(_env.get('max_gap'), _gap, 0.00001), 'Годовой план может быть как завышен, так и занижен. Сравните абсолютные величины расхождений у всех кофеен.'
