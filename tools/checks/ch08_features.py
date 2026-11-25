# Проверяем результат по ключам и фактически исполненный связанный запрос.
import sqlite3 as _sq, pandas as _pd, numpy as _np
import builtins as _bi, types as _types, re as _re
_sql = """
SELECT guest_id, COUNT(*) AS orders_n,
       julianday(:cutoff) - julianday(MAX(ordered_at)) AS recency_days,
       AVG(channel = 'доставка') AS delivery_share,
       AVG(CAST(strftime('%H', ordered_at) AS INTEGER) < 10
           AND strftime('%w', ordered_at) NOT IN ('0', '6')) AS morning_share
FROM orders WHERE ordered_at < :cutoff GROUP BY guest_id
"""
def _expected(_date):
    with _sq.connect('final1.db') as _c:
        return _pd.read_sql_query(_sql, _c, params={'cutoff': _date}).set_index('guest_id')
def _same(_got, _ref):
    if not isinstance(_got, _pd.DataFrame) or not {'guest_id', *_ref.columns}.issubset(_got.columns):
        return False
    _got = _got.set_index('guest_id')
    return (_got.index.is_unique and set(_got.index) == set(_ref.index)
            and _np.allclose(_got.loc[_ref.index, _ref.columns], _ref, rtol=0, atol=1e-5))
_a = need('agg', _pd.DataFrame)
assert _same(_a, _expected('2026-07-01')), 'agg: одна строка на guest_id с заказами до среза; проверьте ключи, число заказов и все доли по каждому гостю.'
# Повторяем только эту SQL-карточку в отдельном namespace. Локальный import-hook
# не меняет sqlite3/pandas глобально; subclass работает в CPython/Jupyter и Pyodide.
_bound = []
def _record(_query, _args):
    _clean = _re.sub(r'/\*.*?\*/|--[^\n]*', '', _query, flags=_re.S)
    if not _re.search(r'\borders\b', _clean, _re.I):
        return
    if isinstance(_args, dict):
        _keys = [k for k, v in _args.items() if v == '2026-07-01' and _re.search(r'[:@$]' + _re.escape(k) + r'\b', _clean)]
        _other = dict(_args)
        for _k in _keys:
            _other[_k] = '2026-06-15'
    else:
        _keys = [i for i, v in enumerate(_args) if v == '2026-07-01'] if '?' in _clean else []
        _other = tuple('2026-06-15' if i in _keys else v for i, v in enumerate(_args))
    if not _keys:
        return
    try:
        with _sq.connect('final1.db') as _c:
            _original = _pd.read_sql_query(_query, _c, params=_args)
            _shifted = _pd.read_sql_query(_query, _c, params=_other)
        _bound.append(_same(_original, _expected('2026-07-01')) and _same(_shifted, _expected('2026-06-15')))
    except Exception:
        _bound.append(False)
class _Cursor(_sq.Cursor):
    def execute(self, sql, parameters=()):
        _result = super().execute(sql, parameters)
        _record(sql, parameters)
        return _result
class _Connection(_sq.Connection):
    def cursor(self, factory=_Cursor):
        return super().cursor(factory)
    def execute(self, sql, parameters=()):
        return self.cursor().execute(sql, parameters)
def _connect(*args, **kwargs):
    kwargs['factory'] = _Connection
    return _sq.connect(*args, **kwargs)
_proxy = _types.ModuleType('sqlite3')
_proxy.__dict__.update(_sq.__dict__)
_proxy.connect = _connect
def _import(name, globals=None, locals=None, fromlist=(), level=0):
    return _proxy if name == 'sqlite3' else _bi.__import__(name, globals, locals, fromlist, level)
_ns = {'__builtins__': dict(vars(_bi), __import__=_import)}
exec(compile(_code, '<повтор SQL>', 'exec'), _ns)
assert any(_bound), 'Передайте дату среза связанным параметром реально выполненного SQL: pandas params= или con.execute(sql, {"cutoff": CUTOFF}). При изменении связанной даты должны меняться и отбор, и давность.'
