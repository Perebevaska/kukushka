"""Generate chapter 4 test submissions from the pre-edit export."""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
base = json.loads(Path(sys.argv[1]).read_text())
tasks = {
    item["lesson"][5:] + "/" + item["id"]: item
    for item in base if item["lesson"].startswith("ch04/") and item.get("solution")
}
cases = []


def add(task, name, expected, code=None, tail="", fixture=None):
    if code is None:
        code = tasks[task]["solution"]
    cases.append(dict(task=task, name=name, expected=expected,
                      code=code + "\n" + tail, fixture=fixture or {}))


def replace(task, name, expected, old, new, fixture=None):
    code = tasks[task]["solution"]
    assert old in code, (task, old)
    add(task, name, expected, code.replace(old, new), fixture=fixture)


def labels(ax, dim):
    return (
        f"{ax}.set_{dim}ticks({ax}.get_{dim}ticks(), "
        f"[t.get_text() for t in {ax}.get_{dim}ticklabels()][::-1])"
    )


line = "01-plots/line"
replace(line, "left-title", True, 'ax.set_title("Выручка по дням")', 'ax.set_title("Выручка по дням", loc="left")')
replace(line, "shift-dates", False, "ax.plot(daily.index,", "ax.plot(daily.index + pd.Timedelta(days=1),")
cities = "01-plots/cities"
replace(cities, "reverse-cities-with-labels", True, "pv.plot(", "pv.iloc[:, ::-1].plot(")
add(cities, "swap-legend", False, tail='ax.legend(list(pv.columns)[::-1])')
add(cities, "move-revenue-between-dates", False, tail='line = ax.lines[0]\ny = line.get_ydata().copy()\ny[0] += 10\ny[1] -= 10\nline.set_ydata(y)')

pies = "07-readable/no-pie"
historical = ROOT / "docs/course-improvements/ch04/readability-2026-11-25/attempts-before.jsonl"
historical_codes = []
if historical.exists():
    for row in map(json.loads, historical.read_text().splitlines()):
        if row["id"] == pies:
            historical_codes.append(row["code"])
else:
    # Preserved program strings when the local November archive is absent.
    historical_codes = json.loads(Path(__file__).with_name("expert-no-pie.json").read_text())
assert len(historical_codes) == 2
for i, program in enumerate(historical_codes, start=1):
    add(pies, f"november-attempt-{i}", True, program)
add(pies, "largest-below", False, tail="ax.invert_yaxis()")
add(pies, "swap-drink-labels", False, tail=labels("ax", "y"))
small = "07-readable/small-multiples"
replace(small, "panels-reordered", True, "zip(axes.flat, w.columns)", "zip(axes.flat, w.columns[::-1])")
replace(small, "shift-panel-dates", False, "ax.plot(w.index, ", "ax.plot(w.index + pd.Timedelta(days=7), ")

grouped = "04-slices/grouped"
replace(grouped, "reverse-couriers-with-labels", True, "pv.plot(", "pv.iloc[:, ::-1].plot(")
add(grouped, "swap-guarantees", False, tail=labels("ax", "x"))
add(grouped, "swap-couriers", False, tail="ax.legend(list(pv.columns)[::-1])")
add(grouped, "change-height", False, tail="ax.patches[0].set_height(ax.patches[0].get_height() + 50)")
stacked = "04-slices/stacked"
replace(stacked, "reverse-segments-and-legend", True, "ct.plot(", "ct.iloc[:, ::-1].plot(")
add(stacked, "swap-month-labels", False, tail=labels("ax", "x"))
add(stacked, "false-month-table", False, tail="ct.index = ct.index[::-1]")
heat = "04-slices/heatmap"
add(heat, "swap-weekday-labels", False, tail=labels("ax", "y"))
add(heat, "change-image-data", False, tail="im.set_data(1 - pv.values)")

smooth = "05-time/two-lines"
add(smooth, "swap-legend-texts", False, tail='ax.legend(["7 дней", "по дням"])')
add(smooth, "shift-smooth-dates", False, tail='ax.lines[1].set_xdata(daily.index + pd.Timedelta(days=1))')
twin = "05-time/twin"
replace(twin, "date-numbers", True, 'ax2.plot(day.index,', 'from matplotlib.dates import date2num\nax2.plot(date2num(day.index),')
add(twin, "shift-dates", False, tail='ax2.lines[0].set_xdata(day.index + pd.Timedelta(days=7))')
add(twin, "late-line-values", False, tail='ax2.lines[0].set_ydata(day["mean"].rolling(7).mean() * 200)')
index100 = "05-time/index100"
replace(index100, "reverse-cities-with-labels", True, "idx.plot(", "idx.iloc[:, ::-1].plot(")
add(index100, "swap-legend-texts", False, tail="ax.legend(list(idx.columns)[::-1])")
replace(index100, "shift-dates", False, "idx = pv / pv.iloc[0] * 100", 'idx = pv / pv.iloc[0] * 100\nidx.index += pd.Timedelta(days=7)')

preorders = pd.read_csv(ROOT / "site/data/preorders.csv")
zero_day = {"preorders.csv": preorders[preorders.date != "2026-01-07"].to_csv(index=False)}
zero_month = {"preorders.csv": preorders[~(preorders.date.str.startswith("2026-04") & preorders.guest_id.isin(
    preorders.loc[preorders.date.str.startswith("2026-01"), "guest_id"]
))].to_csv(index=False)}
duplicate_orders = {"preorders.csv": pd.concat([preorders, preorders.iloc[:100].assign(
    order_id=[f"REPEAT-{i}" for i in range(100)]
)]).to_csv(index=False)}
cohort = "05b-cohorts/retention"
add(cohort, "cohorts-reordered-with-keys", True, tail="ret = ret.iloc[::-1, ::-1]")
add(cohort, "swap-cohort-labels", False, tail="ret.index = ret.index[::-1]")
add(cohort, "future-as-zero", False, tail="ret = ret.fillna(0)")
add(cohort, "new-orders-from-existing-guests", True, fixture=duplicate_orders)
add(cohort, "zero-observed-versus-future", True, tail='ret.loc["2026-01", 3] = 0', fixture=zero_month)
add("05b-cohorts/age", "count-orders-not-guests", False, tail='active = o.pivot_table(index="cohort", columns="age", values="guest_id", aggfunc="size")')
duck = "05c-dau-mau/duckdb-ret"
add(duck, "reorder-wide-with-keys", True, tail="wide = wide.iloc[::-1, ::-1]")
add(duck, "wide-ages-swapped", False, tail="wide.columns = wide.columns[::-1]")
add(duck, "wide-zero", False, tail="wide.iloc[:, :] = 0")
add(duck, "duplicate-cohort-age-key", False, tail="sql = pd.concat([sql, sql.iloc[:1]], ignore_index=True)")
add("05c-dau-mau/reconcile", "shift-ages", False, tail="b.columns += 1")
dau = "05c-dau-mau/dau-max"
add(dau, "preserve-day-labels", True, tail="dau = dau.iloc[::-1]")
add(dau, "shift-day-labels", False, tail="dau.index += pd.Timedelta(days=1)")
sticky = "05c-dau-mau/sticky"
add(sticky, "zero-day-correct", True, fixture=zero_day)
replace(sticky, "skip-zero-day", False, '.reindex(pd.date_range("2026-01-01", "2026-06-30"), fill_value=0)', "", zero_day)
add(sticky, "reverse-months-preserve-keys", True, tail="monthly = monthly.iloc[::-1]")
add(sticky, "reverse-only-month-labels", False, tail="monthly.index = monthly.index[::-1]")
replace(sticky, "use-unrounded-dau", True, 'monthly["dau"] / monthly["mau"]', 'dau_avg / monthly["mau"]')
add("05c-dau-mau/wau-full", "full-week-with-zero-day", True, fixture=zero_day)

funnel_data = pd.read_csv(ROOT / "site/data/app_funnel.csv")
extra = funnel_data[funnel_data.step == "заказ"].head(50).copy()
extra["ts"] = (pd.to_datetime(extra["ts"]) + pd.Timedelta(seconds=5)).astype(str)
duplicate_events = {"app_funnel.csv": pd.concat([funnel_data, extra]).to_csv(index=False)}
funnel = "07c-metrics/funnel"
add(funnel, "duplicate-order-events", True, fixture=duplicate_events)
replace(funnel, "events-instead-of-sessions", False, 'f.groupby("step")["session_id"].nunique()', 'f["step"].value_counts()', duplicate_events)
add("07c-metrics/funnel-rows", "row-sessions-gap-changes", True, fixture=duplicate_events)
platform = "07c-metrics/funnel-platform"
add(platform, "duplicate-events-and-reorder-platforms", True, tail="pay_conv = pay_conv.iloc[::-1]", fixture=duplicate_events)
add(platform, "swap-platform-labels", False, tail="pay_conv.index = pay_conv.index[::-1]", fixture=duplicate_events)

factors = "09-project/factors"
add(factors, "swap-courier-labels", False, tail=labels("ax", "x"))
add(factors, "wrong-bar-annotation", False, tail='ax.texts[0].set_text("100.0")')
weeks = "09-project/weekly"
replace(weeks, "reordered-legend-with-lines", True, 'weeks.plot(', 'weeks.iloc[:, ::-1].plot(')
replace(weeks, "shift-graph-dates", False, 'weeks.plot(', '(weeks.set_axis(weeks.index + pd.Timedelta(days=7))).plot(')
add(weeks, "swap-legend-texts", False, tail="ax.legend(list(weeks.columns)[::-1])")
raw = pd.read_csv(ROOT / "site/data/deliveries.csv")
period = {"deliveries.csv": raw[raw.created.str.slice(0, 10).between("2026-09-07", "2026-09-20")].to_csv(index=False)}
replace(weeks, "two-full-edge-weeks", True,
        'weeks = ok.set_index("created").resample("W")[["late", "snow"]].mean().iloc[1:-1] * 100',
        's = ok.set_index("created")\ndays = s.resample("W")["late"].apply(lambda v: v.index.normalize().nunique())\n'
        'weeks = s.resample("W")[["late", "snow"]].mean().loc[days == 7] * 100', period)
report = "09-project/report"
add(report, "change-courier-mix", True, tail='print(delivery_report(raw))',
    fixture={"deliveries.csv": raw.assign(
        actual_min=raw["actual_min"].where(raw.courier != "авто", raw.promised_min + 7)
    ).to_csv(index=False)})
replace(report, "fixed-leader", False,
        'leader = ok.groupby("courier", sort=True)["late"].mean().idxmax() if len(ok) else None',
        'leader = "пеший" if len(ok) else None')
replace(report, "fixed-full-period-recommendation", False,
        'math.ceil(selected30["actual_min"].quantile(0.8) / 5) * 5 if len(selected30) else None',
        '40 if len(selected30) else None')

json.dump(cases, sys.stdout, ensure_ascii=False)
