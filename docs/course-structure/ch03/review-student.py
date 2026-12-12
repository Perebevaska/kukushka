"""Независимый повтор текущей работы в памяти. Запуск из корня проекта."""
from contextlib import chdir, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import re
import shutil

from IPython.display import Markdown
import pandas as pd

chapter = Path(__file__).resolve().parent
student = chapter / "student"
source = Path("site/data").resolve()
rows = [json.loads(row) for row in (student / "attempts.jsonl").read_text().splitlines()]
expected = {(r["lesson"], k) for r in json.loads((chapter / "before.json").read_text())
            for k in r["tasks"] + r["questions"]}
first = {(r["name"], r["id"]): r for r in reversed(rows)}
assert set(first) == expected and len(expected) == 143 and len(rows) == 144
assert [k for k in first if not first[k]["passed"]] == [("03-types", "q3")]
assert all(r["help"] == "без подсказки" for r in rows)

# Порядок четырёх вариантов в текстовой выдаче задан номерами строк исходного вопроса с единицы.
order = json.loads((chapter / "review-test-order.json").read_text())
html = Path("site/ch03/test.html").read_text()
questions = re.findall(r'<div class="quiz-c" data-q="(c\d+)"(.*?)</ul>', html, re.S)
assert len(questions) == 13
for key, block in questions:
    choice = first["test", key]["answer"]
    marks = re.findall(r"<li>\[([x ])\]", block)
    assert sorted(order[key]) == [1, 2, 3, 4]
    assert len(marks) == 4 and marks.count("x") == 1
    assert marks[order[key][choice-1]-1] == "x"
print("ID", len(expected), "первая попытка", sum(x["passed"] for x in first.values()), "тест", len(questions))

ns = {}
exec((student / "transfer.md").read_text().split("```python\n")[1].split("```")[0], ns)
summarize = ns["summarize"]
for label, result in [("raw", (1, 100, 700)), ("with_copy", (1, 100, 700)), ("with_new_refund", (1, 200, 600))]:
    events = ns[label].iloc[::-1]
    # Другой корректный способ — сверить поля по коду события и вычесть модули возвратов из суммы покупок.
    assert events.groupby("event_id").nunique(dropna=False).le(1).all().all()
    unique = events.drop_duplicates("event_id")
    refund = unique.event_type.eq("refund")
    returns = unique.loc[refund, "amount_rub"].abs().sum()
    sales = unique.loc[~refund, "amount_rub"].sum()
    alternative = (unique.order_id.nunique(), returns, sales - returns)
    assert summarize(events) == result == alternative
try:
    summarize(pd.concat([events, ns["refund"].assign(amount_rub=-60)]))
except AssertionError:
    print("Остановлен конфликт версий события")
else:
    raise AssertionError("Не обнаружен конфликт")

notebook = json.loads((student / "guests.ipynb").read_text())
cells = ["".join(c["source"]) for c in notebook["cells"] if c["cell_type"] == "code"]
saved = json.dumps([c["outputs"] for c in notebook["cells"] if c["cell_type"] == "code"], ensure_ascii=False)
assert not re.search(r"\bC1\d{3}\b|\b\d{10,11}\b", saved)
raw = pd.read_csv(source / "clients_raw.csv", dtype={"phone": str})
version = raw.loc[raw.client_id.str.strip().str.upper().eq("C1000")].sort_values("signup_date").tail(1).assign(
    client_id=" c1000 ", source="от друзей", city="Пермь", signup_date="2026-11-30")
extra = version.assign(client_id="REVIEW-NEW")
changed = pd.concat([raw, version, extra, extra], ignore_index=True).iloc[::-1]
removed = changed[changed.client_id.str.strip().str.upper().ne("C1237")]
for label, table, cards, active, same, comparable, orphan in [
    ("base", raw, 293, 260, 1007, 1183, (0, 0)),
    ("changed", changed, 294, 260, 1008, 1185, (0, 0)),
    ("removed", removed, 293, 259, 1002, 1179, (6, 2612)),
    ("numeric", raw.assign(bonus=100), 293, 260, 1007, 1183, (0, 0)),
]:
    with TemporaryDirectory() as work, chdir(work):
        data = Path("data")
        data.mkdir()
        for filename in ["orders_3m.csv", "shops.csv"]:
            shutil.copyfile(source / filename, data / filename)
        table.to_csv(data / (label + ".csv"), index=False)
        out, ns = [], {}
        with patch("IPython.display.display", out.append), redirect_stdout(StringIO()):
            for i, cell in enumerate(cells):
                if not i:
                    cell = cell.replace("clients_raw.csv", label + ".csv")
                exec(compile(cell, f"cell {i+1}", "exec"), ns)
        clean = pd.read_csv("private/clients_clean.csv").set_index("client_id")
        assert clean.index.is_unique and len(clean) == cards
        assert ns["active"].sum() == active
        assert ns["home_matches"] == same and ns["home_comparable"] == comparable
        assert ns["home_excluded"] == 2089 - comparable and ns["travelers"] == 73
        assert ns["reconciled"].values.tolist() == [[1247-orphan[0], 427950-orphan[1]], list(orphan), [842, 282245]]
        if label in ("changed", "removed"):
            assert clean.loc["C1000", "source"] == "друзья"
            assert ns["guests"].set_index("client_id").loc["REVIEW-NEW", "orders"] == 0
        assert ns["copies"] == len(table) - len(table.drop_duplicates())
        assert ns["older"] == len(table.drop_duplicates()) - cards
        assert ns["by_source"].clients.sum() == cards
        assert ns["by_age"].guests_n.sum() == ns["guests"].loc[ns["active"], "age_group"].notna().sum()
        if label == "base":
            assert ns["median_age"] == 39 and ns["usable_age"] == 85.7
            assert ns["by_age"].guests_n.sum() == 224
            assert ns["before_signup"].sum() == 30
            assert ns["orders"].loc[ns["before_signup"], "amount"].sum() == 11168
            assert re.search(r"\bC1\d{3}\b", Path("private/crm-tickets.md").read_text())
        if label == "numeric":
            assert clean.bonus.eq(100).all() and ns["raw_issues"][2][-1].sum() == 0
        narrative = [o.data.replace("**", "") for o in out if isinstance(o, Markdown)]
        assert f"{same} из {comparable}" in narrative[-1]
        assert f"карт после очистки — {cards}" in narrative[-1]
        assert f"карт с покупками — {active}" in narrative[-1]
        for period, frame in [("autumn", ns["orders"]), ("november", ns["november"])]:
            count = frame.loc[frame.client_id.isin(clean.index), "client_id"].nunique()
            pct = round(100 * count / cards, 1)
            assert ns[period+"_report"]["active_pct"] == pct and f"{pct:.1f}%" in narrative[-2]
        assert f"знаменатель — {cards}" in narrative[-2]
        print(label, ns["log"], ns["reconciled"].values.tolist(), narrative[-2], narrative[-1])
