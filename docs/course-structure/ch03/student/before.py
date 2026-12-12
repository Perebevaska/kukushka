from pathlib import Path

import pandas as pd


data_dir = Path(__file__).resolve().parents[4] / "site" / "data"
start = pd.Timestamp("2026-09-01")
end = pd.Timestamp("2026-12-01")

clients = pd.read_csv(data_dir / "clients_raw.csv", dtype="string")
orders = pd.read_csv(data_dir / "orders_3m.csv", dtype={"client_id": "string"})
shops = pd.read_csv(data_dir / "shops.csv", dtype={"shop_id": "string"})

clients["client_id"] = clients["client_id"].str.strip().replace("", pd.NA)
with_id = clients.dropna(subset=["client_id"])
without_repeats = with_id.drop_duplicates().copy()
for column in ["city", "source"]:
    without_repeats[column] = (
        without_repeats[column].str.strip().str.lower().replace("", pd.NA)
    )

multiple_versions = without_repeats["client_id"].duplicated(keep=False)
versions = without_repeats.loc[multiple_versions]
conflicts = versions.groupby("client_id")[["city", "source"]].nunique().gt(1)
filled_fields = without_repeats.apply(
    lambda column: column.str.strip().ne("").fillna(False)
)
profiles = (
    without_repeats.assign(filled=filled_fields.sum(axis=1))
    .sort_values("filled", ascending=False, kind="stable")
    .drop_duplicates("client_id")
    .drop(columns="filled")
    .copy()
)
assert profiles["client_id"].is_unique
assert profiles["client_id"].notna().all()
assert profiles["client_id"].nunique() == with_id["client_id"].nunique()

missing_id = len(clients) - len(with_id)
exact_repeats = len(with_id) - len(without_repeats)
removed_versions = len(without_repeats) - len(profiles)
assert len(clients) == len(profiles) + missing_id + exact_repeats + removed_versions

raw_birth = profiles["birth_date"].str.strip().replace("", pd.NA)
birth = pd.to_datetime(raw_birth, format="%Y-%m-%d", errors="coerce").fillna(
    pd.to_datetime(raw_birth, format="%d.%m.%Y", errors="coerce")
)
age_reference = end - pd.Timedelta(days=1)
dubious_birth = birth.gt(age_reference) | birth.lt(age_reference - pd.DateOffset(years=120))
profiles["birth_date"] = birth.mask(dubious_birth)

dates = pd.to_datetime(orders["datetime"], format="%Y-%m-%d %H:%M")
assert dates.notna().all()
orders = orders.loc[dates.ge(start) & dates.lt(end)].copy()
orders["client_id"] = orders["client_id"].str.strip().replace("", pd.NA)
assert orders["order_id"].notna().all()
assert orders["order_id"].is_unique
assert orders["amount"].notna().all()

joined = orders.merge(
    profiles, on="client_id", how="left", validate="many_to_one", indicator=True
)
matched = joined["_merge"].eq("both")
with_card = joined["client_id"].notna()
unknown = with_card & ~matched
join_shops = orders.merge(
    shops[["shop_id"]], on="shop_id", how="left", validate="many_to_one", indicator=True
)

assert len(orders) == len(joined)
assert orders["order_id"].nunique() == joined["order_id"].nunique()
assert orders["amount"].sum() == joined["amount"].sum()
assert len(orders) == matched.sum() + unknown.sum() + (~with_card).sum()
cards_with_purchase = orders["client_id"].nunique()
matched_cards = joined.loc[matched, "client_id"].nunique()
unknown_cards = joined.loc[unknown, "client_id"].nunique()
assert cards_with_purchase == matched_cards + unknown_cards

print("Анкет в выгрузке:", len(clients))
print("Без кода, точных повторов, других снятых версий:",
      missing_id, exact_repeats, removed_versions)
print("Карт CRM после очистки:", len(profiles))
print("Карт с несколькими версиями:", versions["client_id"].nunique())
print("Из них с разными непустыми городом / источником:", *conflicts.sum().tolist())
print("Дат рождения пустых, не распознанных и сомнительных:",
      raw_birth.isna().sum(), (raw_birth.notna() & birth.isna()).sum(), dubious_birth.sum())
print("Без города / источника:", *profiles[["city", "source"]].isna().sum().tolist())
print("Карты с покупкой, найденные и неизвестные:", cards_with_purchase, matched_cards, unknown_cards)
print("Заказы, выручка:", len(joined), joined["amount"].sum())
print("Заказы с найденной картой, неизвестной картой и без карты:",
      matched.sum(), unknown.sum(), (~with_card).sum())
print("Заказы без пары в справочнике точек:", join_shops["_merge"].eq("left_only").sum())
