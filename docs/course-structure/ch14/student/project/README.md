# Вызовы пекаря по кадрам витрины

`predict.py` принимает обучающий архив, архив одной смены и путь к выходному CSV. Для прогноза нужны `X`, `time`, `slot`, а метки `y` нужны при оценке в блокноте. Выход содержит исходные ключи, предсказанный класс и решения для двух тарифов.

Для воспроизведения положите `predict.py` и `project.ipynb` в свою папку проекта. В её подпапку `data` положите `showcase.npz`, `showcase_day.npz` и `showcase_day_next.npz`. Команды выполняйте из этой папки в своём окружении Python 3.12.14 с NumPy 2.4.6, pandas 3.0.6 и scikit-learn 1.8.0. Для запуска блокнота также нужны Jupyter и Matplotlib.

```sh
python predict.py data/showcase.npz data/showcase_day.npz first.csv
python predict.py data/showcase.npz data/showcase_day_next.npz second.csv
jupyter nbconvert --to notebook --execute project.ipynb --output project.executed.ipynb
```

Блокнот заново создаёт `first.csv`, `policy.csv`, `second.csv`, `check.csv` и короткий список вызовов `alerts_next.csv` в рабочей папке. Для сравнения сохраните выданные CSV отдельно или запустите блокнот в копии. Варианты в `rule.md` выбраны по первой смене, цифры письма относятся к локальному запуску в указанной среде. Итоги браузерной карточки считаются отдельно.
