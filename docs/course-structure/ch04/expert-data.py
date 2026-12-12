"""Reproduce the chapter's data and decision references independently."""
import importlib.util
import io
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "site/data"
sys.path.insert(0, str(ROOT / "tools"))


def generate(module, folder):
    spec = importlib.util.spec_from_file_location(module, ROOT / "tools" / f"{module}.py")
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    gen.OUT = folder
    gen.main()


with tempfile.TemporaryDirectory(prefix="expert-generators-", dir=sys.argv[1]) as tmp:
    folder = Path(tmp)
    for module, files in (
        ("gen_data", ["orders_3m.csv", "deliveries.csv"]),
        ("gen_cohorts", ["preorders.csv", "preorder_guests.csv"]),
        ("gen_funnel", ["app_funnel.csv"]),
    ):
        with redirect_stdout(io.StringIO()):
            generate(module, folder)
        for name in files:
            assert (folder / name).read_bytes() == (DATA / name).read_bytes(), name
            print("GENERATOR MATCH", name)

orders = pd.read_csv(DATA / "orders_3m.csv", parse_dates=["datetime"])
rev = orders.groupby("drink").amount.sum()
print("\nREVENUE", len(orders), orders.order_id.nunique(), orders.amount.sum(), orders.client_id.isna().sum(),
      (100 * rev / rev.sum()).sort_values(ascending=False).round(3).to_dict())

o = pd.read_csv(DATA / "preorders.csv", parse_dates=["date"])
g = pd.read_csv(DATA / "preorder_guests.csv")
j = o.merge(g, on="guest_id", how="outer", validate="many_to_one", indicator=True)
print("\nPREORDERS", len(o), o.order_id.nunique(), len(g), g.guest_id.nunique(), j._merge.value_counts().to_dict(),
      "missing", sum(o.isna().sum()) + sum(g.isna().sum()), "guest-days", len(o[["date", "guest_id"]].drop_duplicates()),
      "amount", (o.amount.min(), o.amount.max()), "dates", (o.date.min().date(), o.date.max().date()))
print("PREORDER METRICS", "per order", o.amount.mean(), "per guest check", o.groupby("guest_id").amount.mean().mean(),
      "per shop", o.groupby("shop_id").amount.mean().mean(), "total per guest", o.amount.sum()/g.guest_id.nunique())
print("FIRST PROMO CHECKS", j[j.source.eq("акция")].drop_duplicates("guest_id").amount.agg(["min", "max"]).to_dict())
print("REVENUE 05b FIRST 3 MONTHS",
      (j.assign(first=j.groupby("guest_id").date.transform("min")).query(
          "'2026-03-01' <= first < '2026-04-01' and date < '2026-06-01'"
      ).groupby("source").amount.sum() / j.assign(first=j.groupby("guest_id").date.transform("min")).query(
          "'2026-03-01' <= first < '2026-04-01'"
      ).groupby("source").guest_id.nunique()).round().to_dict())

cohort = o.groupby("guest_id").date.transform("min").dt.to_period("M")
month = o.date.dt.to_period("M")
elapsed = month.astype("int64") - cohort.astype("int64")
active = o.assign(cohort=cohort, age=elapsed).pivot_table(index="cohort", columns="age", values="guest_id", aggfunc="nunique")
print("COHORT COUNTS\n", active)
print("RETENTION (%)\n", (active.div(active[0], axis=0)*100).round(1))
toy = pd.DataFrame({"guest_id": list("AAABBCCCD"), "date": pd.to_datetime([
    "2026-01-05", "2026-01-20", "2026-03-03", "2026-01-28", "2026-03-02",
    "2026-02-10", "2026-02-15", "2026-03-01", "2026-02-25"
])})
toy["month"] = toy.date.dt.to_period("M")
toy["cohort"] = toy.groupby("guest_id").month.transform("min")
toy["age"] = toy.month.astype("int64") - toy.cohort.astype("int64")
observed = toy.pivot_table(index="cohort", columns="age", values="guest_id", aggfunc="nunique")
opportunity = observed.index.astype("int64").to_numpy()[:, None] + observed.columns.to_numpy()
result = observed.fillna(0).where(opportunity <= toy.month.max().ordinal)
assert result.loc["2026-01", 1] == 0 and pd.isna(result.loc["2026-02", 2])
print("TOY ZERO VS FUTURE\n", result)

calendar = pd.date_range("2026-01-01", "2026-06-30")
for t, label in ((o, "base"), (o[o.date.ne("2026-01-07")], "zero orders January 7")):
    dau = t.groupby("date").guest_id.nunique().reindex(calendar, fill_value=0)
    avg = dau.groupby(dau.index.to_period("M")).mean()
    mau = t.groupby(t.date.dt.to_period("M")).guest_id.nunique()
    print("ACTIVITY", label, "Jan07", int(dau.loc["2026-01-07"]), "DAU", avg.round(3).to_list(),
          "MAU", mau.to_list(), "sticky", (avg/mau*100).round(1).to_list(),
          "zero_days", int(dau.eq(0).sum()))

f = pd.read_csv(DATA / "app_funnel.csv", parse_dates=["ts"])
steps = ["открыл", "меню", "корзина", "оплата", "заказ"]
print("\nFUNNEL", len(f), "session_id", f.session_id.nunique(), "missing", f.isna().sum().sum(),
      "exact duplicates", f.duplicated().sum(), "repeated steps", f.duplicated(["session_id", "step"]).sum(),
      "TS", f.ts.agg(["min", "max"]).to_dict())
minimal = f.drop_duplicates(["session_id", "step"]).pivot(index="session_id", columns="step", values="ts")[steps]
for prev, next_ in zip(steps, steps[1:]):
    assert (minimal[next_].isna() | ((minimal[prev] < minimal[next_]) & minimal[prev].notna())).all()
cut = pd.Timestamp("2026-06-15")
assert not ((minimal.min(axis=1) < cut) & (minimal.max(axis=1) >= cut)).any()
print("REPEAT EVENT TEST")
extra = f[f.step.eq("заказ")].head(50).copy()
extra["ts"] += pd.Timedelta(seconds=5)
for replay in (f, pd.concat([f, extra])):
    rows = replay.step.value_counts().reindex(steps)
    sessions = replay.groupby("step").session_id.nunique().reindex(steps)
    print("rows", rows.to_list(), "sessions", sessions.to_list(),
          "rows minus sessions p.p.", ((rows/rows.shift() - sessions/sessions.shift()) * 100).round(1).to_list())
slices = f.assign(period=np.where(f.ts < cut, "до", "после")).pivot_table(
    index=["platform", "period"], columns="step", values="session_id", aggfunc="nunique")[steps]
slices["conversion"] = slices.заказ / slices.оплата
print("PLATFORM\n", slices)
print("EXPECTED INCREMENT", round(slices.loc[("android", "после"), "оплата"] *
      (slices.loc[("android", "до"), "conversion"] - slices.loc[("android", "после"), "conversion"])))

d = pd.read_csv(DATA / "deliveries.csv", parse_dates=["created"])
historical = ROOT / "docs/course-improvements/ch04/readability-2026-11-25/data/alternative.csv"
alternate = pd.read_csv(historical, parse_dates=["created"]) if historical.exists() else None
for label, period in [
    ("autumn", d), ("september", d[d.created.dt.month.eq(9)]), ("october", d[d.created.dt.month.eq(10)]),
    ("november", d[d.created.dt.month.eq(11)]), ("october 7", d[d.created.dt.normalize().eq("2026-10-07")]),
    ("autumn November-25 alternative", alternate),
    ("two whole edge weeks", d[d.created.dt.normalize().between("2026-09-07", "2026-09-20")]),
]:
    if period is None:
        continue
    ok = period[period.actual_min.between(1, 299)].copy()
    ok["late"] = ok.actual_min > ok.promised_min
    ok["route_band"] = pd.cut(ok.distance_km, [0, 1.5, 3, np.inf], right=True)
    by = ok.groupby("courier").late.agg(["size", "sum", "mean"])
    leader = by["mean"].idxmax()
    t = ok.loc[(ok.courier == leader) & (ok.promised_min == 30), "actual_min"]
    candidate = int(np.ceil(t.quantile(.8) / 5) * 5) if len(t) else None
    fit = int(t.le(candidate).sum()) if len(t) else None
    counts = ok.set_index("created").resample("W").late.apply(lambda v: v.index.normalize().nunique())
    print("\nDELIVERY", label, "dates", (period.created.min().date(), period.created.max().date()),
          "known", len(ok), len(period), int(ok.late.sum()), round(100*ok.late.mean(), 2), "leader", leader,
          "walk_share", round(100*ok.courier.eq("пеший").mean(), 2),
          "pilot_minutes", candidate, "fits", fit, "n", len(t), "full_weeks", counts[counts.eq(7)].index.strftime("%m-%d").to_list())
    print(by.round(4))
    if label in ("september", "november"):
        print(ok.groupby(["courier", "route_band"], observed=True).late.agg(["size", "sum"]).to_string())
