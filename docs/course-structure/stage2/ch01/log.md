# Журнал этапа 2

15 декабря 2026. Смешанный проход главы 1. Ученические роли и оба получателя работали на GPT‑6.1 Sol medium, техническая сверка и тест на GPT‑6 Luna medium. Координация сравнения на GPT‑6.2 Sol medium, критик на GPT‑6.2 Sol high, эксперт на GPT‑6.2 Astra high, методист на GPT‑6.3 Astra high. Предварительную рецензию Astra прервали. [Итоговую рецензию](review.md) независимо завершила GPT‑6.1 Sol medium. Черновик правок пяти заданий подготовила GPT‑6.2 Sol high до паузы. По решению автора правки семи заданий завершила GPT‑6 Luna medium. Другой агент Luna medium написал регрессионные пробы.

До правок использована версия 56d2509a. [Попытки первого](core/attempts.jsonl) и [второго](full/attempts.jsonl) профилей, [проверка ID](verify.log), [профиль](profile.log), [интерфейс](ui.log), [32 пробы](check-output.txt), [экран](screen.log). Первоначальное ожидание зачёта денежного формата в экранном журнале отменено автором. После правок на 931e6c48 повторены [сверка ID](after-verify.log), [32 пробы](after-check.log) и [14 экранных примеров](after-screen.log). Скрипт экрана печатает расхождения, в том числе открытые проблемы других заданий. Для shift все четыре вердикта совпали. В контрольной до её завершения видна общая реплика об ошибке.

Из корня проекта после установки зависимостей, с доступным Playwright и локальным Chromium Headless Shell, без личного профиля браузера. Для исходной слепой пробы сначала выполнить `sh docs/course-structure/luna/run/calibration/prepare.sh`, затем `python3 docs/course-structure/stage2/ch01/blind-probes.py`. Для новой сборки и сохранённых попыток выполнить следующие команды.

```sh
sh tools/release_check.sh ch01
node tools/checks/ch01_python_regression.mjs build/tasks.json
uv run docs/course-structure/final/run/verify.py --stage2
uv run docs/course-structure/stage2/ch01/check-probes.py
node docs/course-structure/stage2/ch01/check-probes.mjs
uv run docs/course-structure/stage2/ch01/month.py
STAGE2=1 node docs/course-structure/final/run/browser.cjs
STAGE2=1 PROBES=1 node docs/course-structure/final/run/browser.cjs
```

Временная копия сайта и данных нужна для запуска Jupyter. В среде с ядром Python выполнить `python tools/make_notebooks.py --test solution ch01`, затем повторить со `starter`. Адресные пробы запускает `python docs/course-structure/final/run/ch01/fixes/notebook.py` из корня проекта.
