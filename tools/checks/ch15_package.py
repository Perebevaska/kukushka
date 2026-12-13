from pathlib import Path as _Path
import hashlib as _hashlib
import json as _json
import joblib as _joblib
import numpy as _np
import pandas as _pd
from sklearn.base import clone as _clone

# В практикуме файлы создаются в рабочей папке. При проверке проекта берём дерево из брифа.
_project = '_submission_dir' in globals()
_root = _Path(globals().get('_submission_dir', '.'))
_artifact = _root / 'models/office_churn/1.0' if _project else _root
_calls = _root / 'reports/call_list_2026-09-30.csv' if _project else _root / 'call_list.csv'
_db = _root / 'data/office.db' if _project else _root / 'office.db'
for _file in (_artifact / 'model.joblib', _artifact / 'passport.json', _artifact / 'golden.csv', _calls, _db):
    assert _file.is_file(), f'В сдаче отсутствует файл {_file.relative_to(_root)}.'
with (_artifact / 'passport.json').open(encoding='utf-8') as _f:
    _card = _json.load(_f)
_fields = CAT + NUM
for _key, _value in {'version': '1.0', 'cutoff': '2026-09-30', 'features': _fields,
                     'train_rows': len(_package_train), 'data_md5': _hashlib.md5(_db.read_bytes()).hexdigest()}.items():
    assert _card.get(_key) == _value, f'Проверьте поле {_key} в паспорте модели.'
assert type(_card['train_rows']) is int, 'train_rows в паспорте — целое число.'
assert isinstance(_card.get('model'), str) and _card['model'].strip(), 'Назовите модель в паспорте.'
_model = _joblib.load(_artifact / 'model.joblib')
_estimator = _model.steps[-1][1] if hasattr(_model, 'steps') else _model
_class = type(_estimator).__name__
if not _project or 'estimator_class' in _card:
    assert _card.get('estimator_class') == _class, 'В estimator_class запишите класс загруженного классификатора, например type(loaded.steps[-1][1]).__name__ для Pipeline.'
_course_classes = {'LogisticRegression', 'RandomForestClassifier', 'KNeighborsClassifier', 'GradientBoostingClassifier', 'HistGradientBoostingClassifier'}
_known_names = {'logreg': 'LogisticRegression', 'knn': 'KNeighborsClassifier', 'rf': 'RandomForestClassifier'}
_name = _card['model'].strip()
if _name in _course_classes or _name in _known_names:
    assert _known_names.get(_name, _name) == _class, 'В поле model назван другой классификатор. Сверьте имя с сохранённой моделью.'
_score = _package_score.set_index('client_id').sort_index()
_golden = _pd.read_csv(_artifact / 'golden.csv')
assert all(_c in _golden for _c in ['client_id', *_fields, 'expected']), 'В golden.csv нужны client_id, признаки и вероятность expected.'
assert len(_golden) == 20 and _golden.client_id.is_unique and _golden.client_id.isin(_score.index).all(), 'В контрольном наборе нужны 20 разных действующих офисов.'
_reference = _score.loc[_golden.client_id]
for _col in _fields:
    _a, _b = _golden[_col], _reference[_col]
    _same = _a.tolist() == _b.tolist() if _col in CAT else _np.allclose(_a, _b, rtol=1e-9, atol=1e-9)
    assert _same, f'Контрольные строки: признак {_col} не совпал с CRM по client_id.'
def _positive_probability(estimator, frame):
    assert 1 in getattr(estimator, 'classes_', []), 'Загруженный классификатор должен прогнозировать вероятность ухода для класса 1.'
    return estimator.predict_proba(frame[_fields])[:, list(estimator.classes_).index(1)]

assert _np.allclose(_positive_probability(_model, _golden), _golden.expected, rtol=0, atol=1e-9), 'Загруженная модель расходится с вероятностями из golden.csv.'
_p = _positive_probability(_model, _score)
assert _np.isfinite(_p).all() and ((_p >= 0) & (_p <= 1)).all(), 'Модель должна возвращать вероятности от 0 до 1.'

# Для свободного проекта обучение воспроизводит коллега в окружении из README.
if not _project:
    _panel = _package_train
    if 'fit_rows' in globals():
        _order = need('fit_rows', _pd.DataFrame)
        _keys = ['client_id', 'cutoff']
        assert set(_keys) <= set(_order.columns), 'fit_rows: укажите client_id и cutoff в порядке обучения.'
        _index = _pd.MultiIndex.from_frame(_order[_keys].assign(cutoff=_pd.to_datetime(_order.cutoff)))
        _panel = _panel.set_index(_keys)
        assert _index.is_unique and set(_index) == set(_panel.index), 'fit_rows: перечислите каждый офис и дату из четырёх обучающих срезов один раз.'
        _panel = _panel.loc[_index]
    _refitted = _clone(_model).fit(_panel[_fields], _panel.churn)
    assert _np.allclose(_p, _positive_probability(_refitted, _score), rtol=0, atol=1e-8), 'Прогноз не совпал с переобучением сохранённого конвейера на четырёх срезах. Проверьте train вместе с test, порядок строк и random_state.'

_r = (_score.revenue_90 / 3).clip(lower=0)
_score['p_churn'] = _p
_score['exp_profit'] = _p * .5 * .35 * 12 * _r - 1500 - .2 * _r
_limit = _card.get('call_limit', 150)
assert type(_limit) is int and 0 <= _limit <= 150, 'call_limit — целое число от 0 до 150.'
_rows = _pd.read_csv(_calls)
assert list(_rows.columns) == ['client_id', 'city', 'p_churn', 'exp_profit'], 'Список должен содержать client_id, city, p_churn и exp_profit.'
assert _rows.client_id.is_unique and _rows.client_id.isin(_score.index).all(), 'Проверьте уникальность и принадлежность ID рабочему срезу.'
_selected = _score.loc[_rows.client_id]
_eligible = _score.loc[_score.exp_profit > 0].reset_index()
_best = _eligible.sort_values(['exp_profit', 'client_id'], ascending=[False, True]).head(_limit)
assert _rows.client_id.tolist() == _best.client_id.tolist(), 'Проверьте состав и порядок очереди: положительная польза до округления, затем client_id по возрастанию при равенстве; после сортировки примените лимит.'
assert _rows.city.tolist() == _selected.city.tolist(), 'Город в списке должен совпадать с CRM по client_id.'
assert _np.allclose(_rows.p_churn, _selected.p_churn.round(3), rtol=0, atol=1e-10), 'Вероятность в списке должна совпадать с прогнозом загруженной модели для того же ID.'
assert _np.allclose(_rows.exp_profit, _selected.exp_profit.round(), rtol=0, atol=1e-8), 'Проверьте сумму в рублях для каждого офиса.'
assert type(_card.get('n_calls')) is int and _card['n_calls'] == len(_rows), 'n_calls в паспорте — число строк списка звонков.'
assert type(_card.get('expected_profit')) is int and _card['expected_profit'] == round(float(_selected.exp_profit.sum())), 'expected_profit в паспорте: сложите полную пользу выбранных офисов, затем округлите итог до рубля.'
