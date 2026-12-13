"""Проверки проектных карточек. Передайте путь к экспорту после --check."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile

root = Path.cwd()
sys.path.insert(0, str(root / "docs/course-structure/ch06"))
spec = importlib.util.spec_from_file_location("probes", root / "docs/course-structure/ch06/expert-probes.py")
probes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probes)

tasks = [entry for entry in json.loads(Path(sys.argv[1]).read_text())
         if entry["lesson"] == "ch06/09-project" and entry["kind"] == "task"]
runtime = probes.harness()
folder = root / "site/data"

checks = []

def run(row, label, expected, code, fixture=None):
    value = probes.run_probe(runtime, row, code, fixture, folder, fixtures)
    result = value.get("check", {})
    assert not value.get("error"), (row["id"], label, value["error"])
    assert result.get("passed") == expected, (row["id"], label, value)
    print(row["id"], label, "принят" if expected else "отклонён", result.get("msg", ""))
    checks.append((row["id"], label))

with tempfile.TemporaryDirectory() as work:
    fixtures = Path(work)
    for name in probes.DATA:
        (fixtures / name).write_bytes((folder / name).read_bytes())
    probes.make_fixtures(fixtures)
    for row in tasks:
        solution = row["solution"]
        run(row, "решение карточки", True, solution)
        if row["id"] in {"final", "top"}:
            for label, expected, code, fixture in probes.pairs("09-project/" + row["id"], solution):
                run(row, label, expected, code, fixture)
        if row["id"] == "models":
            run(row, "выборочное std", False, solution.replace("ddof=0", "ddof=1"))
        if row["id"] == "top":
            by_id = probes.top_explicit()
            run(row, "guest_id в столбце, индекс сброшен", True,
                by_id + "\ntop = top.reset_index()")
            run(row, "маска давности на всём тесте при guest_id в индексе", False,
                by_id + "\nalready_gone = round(X_test['days_since_last'].gt(45).mean(), 3)")
print(f"Всего: {len(checks)}")
