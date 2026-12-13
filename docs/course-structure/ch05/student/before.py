from math import sqrt
from pathlib import Path

import pandas as pd


source = Path(__file__).resolve().parents[4] / "site" / "data" / "ab_promise.csv"
sessions = pd.read_csv(source, parse_dates=["ts"])
required = [
    "session_id", "ts", "group", "city", "distance_km",
    "promise_min", "ordered", "amount",
]
orders = sessions[sessions["ordered"].eq(1)]
no_order = sessions[sessions["ordered"].eq(0)]

print("Строк:", len(sessions))
print("Повторные session_id:", sessions["session_id"].duplicated().sum())
print("Период:", sessions["ts"].min(), sessions["ts"].max())
print("Пропуски в полях сессии:")
print(sessions[required].isna().sum().to_string())
print("Пропуски у заказавших:")
print(orders[["late", "actual_min"]].isna().sum().to_string())
print("Статус покупки и опоздания:")
print(pd.crosstab(sessions["ordered"], sessions["late"], dropna=False).to_string())
print("Ненулевая выручка без заказа:", no_order["amount"].ne(0).sum())
print("Обещание в каждой части эксперимента:")
print(pd.crosstab(
    [sessions["distance_km"].lt(2).rename("Меньше 2 км"), sessions["group"]],
    sessions["promise_min"],
).to_string())

assert not sessions["session_id"].duplicated().any()
assert not sessions[required].isna().any().any()
assert not orders[["late", "actual_min"]].isna().any().any()
assert sessions["ordered"].isin([0, 1]).all()
assert orders["late"].isin([0, 1]).all()
assert no_order["amount"].eq(0).all()
assert sessions["group"].isin(["A", "B"]).all()

start = pd.Timestamp("2026-12-01")
end = pd.Timestamp("2026-12-22")
experiment = sessions[sessions["ts"].ge(start) & sessions["ts"].lt(end)]
close = experiment[experiment["distance_km"].lt(2)]
far = experiment[experiment["distance_km"].ge(2)]


def compare(rows):
    sessions_by_group = rows.groupby("group")
    purchases = rows[rows["ordered"].eq(1)].groupby("group")
    stats = pd.DataFrame({
        "сессии": sessions_by_group.size(),
        "заказы": purchases.size(),
        "опоздания": purchases["late"].sum(),
        "сумма, ₽": sessions_by_group["amount"].sum(),
        "медиана, мин": purchases["actual_min"].median(),
    })
    stats["опоздания, % заказов"] = 100 * stats["опоздания"] / stats["заказы"]
    stats["опоздания, % сессий"] = 100 * stats["опоздания"] / stats["сессии"]
    stats["заказы, % сессий"] = 100 * stats["заказы"] / stats["сессии"]
    stats["выручка, ₽/сессию"] = stats["сумма, ₽"] / stats["сессии"]
    print(stats.T.round(3).to_string())
    gap = stats.loc["B"] - stats.loc["A"]
    print("B минус A:")
    print(gap[["опоздания, % заказов", "опоздания, % сессий",
               "заказы, % сессий", "выручка, ₽/сессию"]].round(3).to_string())
    spread = 200 * sum(sqrt(row["опоздания"]) / row["заказы"]
                       for _, row in stats.iterrows())
    print(f"Грубый ориентир для разницы долей: {spread:.3f} п.п.")
    return gap["опоздания, % заказов"], gap["выручка, ₽/сессию"], spread


print("\nМеньше 2 км, весь период")
late_gap, revenue_gap, spread = compare(close)

weekly_gaps = []
for week_number in range(3):
    week_start = start + pd.Timedelta(weeks=week_number)
    week_end = week_start + pd.Timedelta(weeks=1)
    week = close[close["ts"].ge(week_start) & close["ts"].lt(week_end)]
    print(f"\nМеньше 2 км, неделя {week_number + 1}")
    weekly_gaps.append(compare(week))

print("\nОт 2 км, весь период")
compare(far)

late_pass = late_gap < -spread and all(gap[0] < 0 for gap in weekly_gaps)
revenue_pass = revenue_gap >= -10 and all(gap[1] >= -10 for gap in weekly_gaps)
print("\nКритерий опозданий выполнен:", late_pass)
print("Критерий выручки выполнен:", revenue_pass)
print("По моему плану:", "внедрять" if late_pass and revenue_pass else "отложить")
