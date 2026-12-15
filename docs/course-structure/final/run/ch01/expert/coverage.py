"""Сверка первой главы по программе, исходникам, экспорту, HTML и Jupyter."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

import yaml


def read(path):
    return Path(path).read_text(encoding="utf-8")


def code(value):
    return (value or "").strip()


chapter = yaml.safe_load(read("content/course.yaml"))["chapters"][0]
assert chapter["id"] == "ch01"
assert all(lesson.get("core") for lesson in chapter["lessons"])
lessons = [lesson["id"] for lesson in chapter["lessons"]]
order = lessons.copy()
for exam in chapter["exams"]:
    order.insert(order.index(exam["after"]) + 1, exam["id"])
order = ["intro", *order, "test"]
assert {path.stem for path in Path("content/ch01").glob("*.md")} == set(order)
exported = [entry for entry in json.loads(read(sys.argv[1])) if entry["lesson"].startswith("ch01/")]
notebook_tasks = json.loads(read("site/notebooks/tasks/ch01.json"))["tasks"]
notebook = json.loads(read("site/notebooks/ch01-practice.ipynb"))
notebook_ids = [cell["source"][0].split()[1] for cell in notebook["cells"]
                if cell["cell_type"] == "code" and cell["source"] and cell["source"][0].startswith("%%task ")]
assert notebook_ids == [task_id for task_id, task in notebook_tasks.items() if not task["parsons"]]
seen_ids = set()
all_counts = Counter()
print("# Охват главы 1")
print()
print("Версия учебных файлов `04db136e`. Порядок взят из программы.")
print("Штатная проверка охватывает карточки, примеры и прогнозы. Вопросы посчитаны отдельно.")
print()
print("| Урок | Карточки | Обязательные | ★ | Parsons | Примеры | Прогнозы | Вопросы |")
print("|---|---:|---:|---:|---:|---:|---:|---:|")
for index, name in enumerate(order):
    source = read(f"content/ch01/{name}.md")
    site_name = "index" if name == "intro" else name
    html = read(f"site/ch01/{site_name}.html")
    task_specs = re.findall(r"^## task:\s*(\S+)\s*\|[^|]*\|\s*([^|\n]+)", source, re.M)
    task_specs = [(task_id, level.strip()) for task_id, level in task_specs]
    before = len(seen_ids)
    seen_ids.update(f"ch01/{name}/{task_id}" for task_id, _ in task_specs)
    assert len(seen_ids) - before == len(task_specs), name
    counts = Counter(entry["kind"] for entry in exported if entry["lesson"] == f"ch01/{name}")
    assert counts["task"] == len(task_specs), name
    quiz_count = len(re.findall(r"^::: quiz\b", source, re.M))
    assert quiz_count == len(re.findall(r'class="quiz-c" data-q=', html)), name
    quiz_blocks = re.findall(r"^::: quiz[^\n]*\n(.*?)^:::\s*$", source, re.M | re.S)
    assert all(len(re.findall(r"^- \[x\] ", block, re.M)) == 1 for block in quiz_blocks), name
    assert len(quiz_blocks) == quiz_count
    if name == "test":
        assert re.findall(r"^::: quiz (\S+)", source, re.M) == lessons
        assert re.findall(r'class="quiz-c" data-q="c\d+" data-lesson="([^"]+)"', html) == lessons
    if name == "intro":
        assert re.findall(r'<(?:input|select) name="([^"]+)"', html) == ["count", "city", "total", "result"]
    else:
        page = json.loads(re.search(r'id="lesson-data">(.*?)</script>', html, re.S)[1])
        assert re.findall(r'data-task="([^"]+)"', html) == [task_id for task_id, _ in task_specs], name
        assert [(task["id"], task["level"]) for task in page["tasks"]] == task_specs, name
        previous = "index" if order[index - 1] == "intro" else order[index - 1]
        following = order[index + 1] if index + 1 < len(order) else "../ch02/index"
        pager = re.search(r'<nav class="pager">(.*?)</nav>', html, re.S)[1]
        assert re.findall(r'href="([^"]+)"', pager) == [previous + ".html", following + ".html"], name
        records = {entry["id"]: entry for entry in exported
                   if entry["lesson"] == f"ch01/{name}" and entry["kind"] == "task"}
        for task in page["tasks"]:
            task_id = task["id"]
            notebook_record = notebook_tasks[f"ch01/{name}/{task_id}"]
            for field in ("check", "setup", "starter", "solution"):
                assert code(task.get(field)) == code(records[task_id].get(field)) == code(notebook_record.get(field)), (name, task_id, field)
        predict_ids = [entry["id"] for entry in exported if entry["lesson"] == f"ch01/{name}" and entry["kind"] == "predict"]
        assert Counter(re.findall('data-q="([^"]+)"', html)) == Counter(
            predict_ids + [f"c{number}" for number in range(1, quiz_count + 1)]), name
    stars = sum(level == "star" for _, level in task_specs)
    assert set(level for _, level in task_specs) <= {"warmup", "base", "plus", "star"}, name
    counts["star"] = stars
    counts["required"] = len(task_specs) - stars if name != "exam-1" else len(task_specs)
    counts["parsons"] = sum(bool(notebook_tasks[f"ch01/{name}/{task_id}"]["parsons"])
                           for task_id, _ in task_specs)
    counts["quiz"] = quiz_count
    all_counts.update(counts)
    print(f"| {name} | {counts['task']} | {counts['required']} | {stars} | {counts['parsons']} | {counts['cell']} | {counts['predict']} | {quiz_count} |")
assert seen_ids == set(notebook_tasks)
assert len(notebook_ids) == 149
assert (all_counts["task"], all_counts["cell"], all_counts["predict"], all_counts["quiz"]) == (161, 156, 28, 30)
print(f"| Всего | 161 | {all_counts['required']} | {all_counts['star']} | 12 | 156 | 28 | 30 |")
print()
print("На введении четыре вопроса добровольной диагностики без зачёта. В колонке «Вопросы» они отсутствуют.")
print("Звёздочка контрольной входит в 12 обязательных заданий, поэтому эта карточка учтена одновременно в двух колонках.")
print("В блокноте 149 программных ячеек. Двенадцать заданий Parsons доступны через HTML, и служебный JSON содержит все 161 карточку.")
print("Тексты проверок, настроек среды, заготовок и эталонов совпадают в экспорте, HTML и JSON блокнота.")
print("Сверка новой ведомости ученических попыток ведётся координатором.")
