"""Run from repo root in the project notebook environment (pandas and IPython)."""
from contextlib import chdir, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from unittest.mock import patch

from IPython.display import Markdown
import pandas as pd

student = Path(__file__).resolve().parent / "preliminary"
source = Path("site/data").resolve()
transfer = (student / "transfer.md").read_text().split("~~~python\n")[1].split("~~~")[0]
scope = {}
exec(transfer, scope)
totals = scope["totals"]
events = scope["two_refunds"]
assert scope["results"].values.tolist() == [[1, 100, 700], [1, 100, 700], [1, 200, 600]]
assert totals(events.iloc[::-1]) == totals(events)
for label, change in [("conflicting event", {"amount_rub": -75}),
                      ("wrong sign", {"event_id": "E-005", "amount_rub": 25})]:
    try:
        totals(pd.concat([events, scope["refund"].assign(**change)]))
    except AssertionError:
        print(label, "rejected")
    else:
        raise AssertionError(label)

cells = ["".join(c["source"]) for c in json.loads((student / "guests.ipynb").read_text())["cells"]
         if c["cell_type"] == "code"]
original = pd.read_csv(source / "clients_raw.csv", dtype={"phone": str})
key = original.client_id.str.strip().str.upper()
latest = original[key.eq("C1215")].sort_values("signup_date").tail(1).assign(
    client_id=" c1215 ", signup_date="2026-11-30", city="Уфа", source="от друзей")
extra = latest.assign(client_id="REVIEW-NEW")
changed = pd.concat([original, latest, extra, extra], ignore_index=True).iloc[::-1]
unknown = changed[changed.client_id.str.strip().str.upper().ne("C1237")]
numeric = original.assign(bonus=100)
for name, raw in [("base", original), ("changed", changed), ("unknown", unknown), ("numeric", numeric)]:
    with TemporaryDirectory() as work, chdir(work):
        data = Path("data")
        data.mkdir()
        for file in ("orders_3m.csv", "shops.csv"):
            shutil.copyfile(source / file, data / file)
        raw.to_csv(data / (name + ".csv"), index=False)
        outputs = []
        ns = {}
        with patch("IPython.display.display", outputs.append), redirect_stdout(StringIO()):
            for i, code in enumerate(cells):
                if i == 0:
                    code = code.replace("clients_raw.csv", name + ".csv")
                exec(compile(code, f"cell {i+1}", "exec"), ns)
        result = pd.read_csv("private/clients_clean.csv").set_index("client_id")
        assert result.index.is_unique and len(result) == (294 if name == "changed" else 293)
        if name in ("changed", "unknown"):
            assert result.loc["C1215", "source"] == "друзья"
            assert ns["guests"].set_index("client_id").loc["REVIEW-NEW", "orders"] == 0
        if name == "numeric":
            assert result.bonus.eq(100).all()
        balance = ns["balance"]
        assert balance.sum().tolist() == [2089, 710195]
        assert (balance.iloc[1, 0] > 0) == (name == "unknown")
        last = [o.data for o in outputs if isinstance(o, Markdown)][-1].replace(",", ".")
        assert all(str(ns[k]) in last for k in ("active_pct", "home_matches", "home_comparable"))
        assert str(len(result)) in last
        print(name, "cards", len(result), "active", ns["active_pct"], "home", ns["home_matches"],
              ns["home_comparable"], "cash", balance.values.tolist())
