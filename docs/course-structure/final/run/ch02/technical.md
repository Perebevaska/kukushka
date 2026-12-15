# Техническая приёмка главы 2

Работа из корня проекта. Для интерфейса использован локальный Chromium Headless Shell в отдельных контекстах Playwright. Профиль автора не открывался. Для Jupyter использованы отдельные копии site/data, site/notebooks, site/assets/harness.py и tools/make_notebooks.py с ядром Python 3.12.14, pandas 3.0.6, DuckDB 1.5.6. Версии браузерного рантайма по журналу проб — Node 26.8.1, Pyodide 314.0.7, Python 3.14.2, pandas 3.0.2, DuckDB 1.5.1.

## До изменений, ecae8573

[379 штатных проверок](tech/official.log), [предметные пробы](../../../ch02/expert-probes.mjs) и [второй набор](../../../ch02/review-probes.mjs) завершились с кодом 0. Прежние пары воспроизводились без подмены свежих ученических работ. [Скрипт приёмки](tech/acceptance.log) запускался в окружении с nbformat и зависимостями сборки. В Jupyter [157 эталонов](tech/nb-solution.log) и [157 заготовок](tech/nb-starter.log) дали ожидаемые результаты.

[Навигация](tech/browser.log) охватила 18 и 23 урока, сохранение заметки при смене пути, повторное открытие теста, отказ и повторную сдачу pandas, экспорт и восстановление учебного профиля и ширину 390 пикселей. Первый запуск прочитал заметку до заполнения поля при возврате. Сценарий теперь дожидается исходного текста. После этого все проверки прошли. Реальные сочетания клавиш в JupyterLab не проверялись.

```sh
.venv/bin/python tools/build.py --check --export build/tasks.json
.venv/bin/python docs/course-structure/ch02/verify.py build/tasks.json --site
node tools/verify.mjs build/tasks.json ch02/
node docs/course-structure/ch02/expert-probes.mjs build/tasks.json
node docs/course-structure/ch02/review-probes.mjs build/tasks.json
python tools/checks/ch02_acceptance.py
python tools/make_notebooks.py --test solution ch02
python tools/make_notebooks.py --test starter ch02
node docs/course-structure/ch02/browser.cjs
.venv/bin/python docs/course-structure/final/run/verify.py --ch02
CH02=1 node docs/course-structure/final/run/browser.cjs
```

Команда повтора журнала ожидает исходные вердикты на ecae8573. Для запуска с другой статической копией указать DS_SITE, для одного профиля добавить PROFILE=core или PROFILE=full. В задачах на перестановку строк участники сначала вводили код текстом и иногда меняли синтаксис. При повторе интерфейс принимает только исходные плитки, поэтому используются отдельно записанные учениками порядки плиток. Это проверка достижимости результата на странице, а не идентичности текста программ.

## После изменений, 0242f0ae

[Выпуск](retake/release.log) и [проверки проекта](retake/acceptance.log) прошли. Из 2 461 записей экспорта изменились 12, все в главе 2. HTML остальных глав совпал после исключения версии статических ресурсов. [Заготовки](retake/nb-starter.log) и [эталоны](retake/nb-solution.log) проверены отдельно. [Старый журнал](retake/legacy.log) воспроизвёл все 174 вердикта. Оба прежних набора проб также завершились успешно.

[Исходный код из журналов](retake/raw2.log) дал два ожидаемых изменения. В [Chromium](retake/replay2.log) проверены те же исходы с учётом плиток, отдельно [навигация и восстановление](retake/browser2.log). После предварительной проверки с общим набором CSV повторили весь запуск на окончательной версии, где файлы передаются только пяти карточкам. Для сравнения в review.mjs каждому случаю выделено собственное соединение DuckDB, чтобы ранее созданная таблица shops не перекрывала одноимённый DataFrame.

В командах ниже OLD указывает на экспорт ecae8573, полученный в отдельной копии командой сборки выше. Для Jupyter нужно ядро python3 с pandas и duckdb, для браузера Playwright с локальным Chromium. Без --save повтор не перезаписывает блокноты.

```sh
D=docs/course-structure/final/run/ch02
node "$D/replay.mjs" build/tasks.json --after
CH02=1 AFTER=1 node docs/course-structure/final/run/browser.cjs
python "$D/critic_probes.py" build/tasks.json --candidate-export "$OLD"
node "$D/review.mjs" "$OLD" build/tasks.json
python "$D/retake/run.py"
sh tools/release_check.sh ch02
```
