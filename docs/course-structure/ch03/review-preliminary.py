"""Две отрицательные пробы на копии предварительной работы в памяти."""
from pathlib import Path
from runpy import run_path
import nbformat
import pandas as pd

chapter = Path(__file__).parent
notebook = nbformat.read(chapter / "preliminary/guests.ipynb", as_version=4)
tools = run_path("site/notebooks/check_notebook.py")


def errors():
    report = tools["Report"]()
    tools["check_sections"](notebook, report)
    return report.errors


assert not errors()
comparison = next(c for c in notebook.cells if "november_report = report(" in c.source)
comparison.source = comparison.source.split("display(Markdown(")[0]
comparison.outputs = [o for o in comparison.outputs if "text/markdown" not in o.get("data", {})]
issues = errors()
assert len(issues) == 1 and "4.6" in issues[0]
print(issues[0])

line = next(line for c in notebook.cells for line in c.source.splitlines() if line.startswith("raw_bonus = "))
raw = pd.read_csv("site/data/clients_raw.csv").assign(bonus=100)
try:
    exec(line.replace('.astype("string")', ''))
except AttributeError as exc:
    assert ".str" in str(exc)
    print("Без приведения к строке", exc)
else:
    raise AssertionError("Ожидалась ошибка .str на числах")
scope = {"raw": raw, "pd": pd}
exec(line, scope)
bonus = scope["raw_bonus"]
assert len(bonus) == 307 and bonus.eq(100).all()
assert (~bonus.between(0, 10000)).sum() == 0
print("Исходные анкеты", len(bonus), "нарушения", (~bonus.between(0, 10000)).sum())
