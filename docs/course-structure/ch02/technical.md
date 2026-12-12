# Глава 2. Проверки

Исходный экспорт на c785fb0c с уже изменённой навигацией содержал 378 записей главы. После добавления демонстрации в 07 — 379. Глава 1 и общий интерфейс отправлены в 8306140f. Сравнение количества задач и вопросов — [реестр](before.json) и [журнал](log.md).

Из корня курса при наличии локального Pyodide выполнить следующие команды.

```sh
.venv/bin/python tools/build.py --check --export /tmp/tasks.json
.venv/bin/python tools/build.py
.venv/bin/python tools/make_notebooks.py
.venv/bin/python docs/course-structure/ch02/verify.py /tmp/tasks.json
node tools/verify.mjs /tmp/tasks.json ch02/
node docs/course-structure/ch02/replay.mjs /tmp/tasks.json
node docs/course-structure/ch02/expert-probes.mjs /tmp/tasks.json
node docs/course-structure/ch02/review-probes.mjs /tmp/tasks.json
```

- Node 26.8.1, Pyodide 314.0.7, Python 3.14.2, pandas 3.0.2, DuckDB 1.5.1. Штатный запуск 379/379. Совпало 174 вердикта для 173 карточек, включая отказ. 43/43 предметные и 41/41 независимые пробы. Для вопросов воспроизведено перемешивание с зерном 12302.
- Jupyter в отдельной копии. Python 3.12.14, pandas 3.0.6, DuckDB 1.5.6. По 157 ячеек в режимах solution и starter без проблем. Сборка после текстовых уточнений повторена, ID и содержимое HTML, экспорта и блокнота сверены. В tools/checks/ch02_acceptance.py проверены шаблон, Markdown и три случая summary — функции нет, ошибочная, корректная.
- Чистый запуск по [README](student/autumn/README.md) через uv sync из отдельной папки, без прежних выводов. Оба блокнота прошли обычную проверку без замечаний. У осеннего проекта проверка по шагам полная для шести шагов, частичная для двух. Для SQLite дополнительная сверка по переменным DuckDB ожидаемо дала отказы, включая order_items вместо items. Указали, когда её пропустить. Проверили расчёты независимо в [осеннем](review-autumn.py) и [SQL](review-sql.py) сценариях.
- Chrome и Playwright, тестовый профиль. [Сценарий](browser.cjs) проверяет выбор и восстановление маршрута, заметку, вопросы, экспорт и импорт, реальную ошибку чтения CSV и успешную сдачу. [18 уроков](screens/core.png) · [23 урока](screens/full.png) · [390 пикселей](screens/mobile.png) · [проект](screens/project.png) · [рубеж](screens/stage.png). Повторена проверка главы 1. Проверка сочетаний клавиш в интерфейсе JupyterLab и замер времени с человеком остаются открытыми.
