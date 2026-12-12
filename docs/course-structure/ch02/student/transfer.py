import pandas as pd

sales = pd.DataFrame({"shop_id": ["X", "Y", "X", "Z"], "amount": [120, 70, 30, 90]})
shops = pd.DataFrame({"shop_id": ["Y", "X", "Z"], "city": ["B", "A", "C"]})
cases = {
    "original": shops,
    "reordered": shops.iloc[[2, 1, 0]],
    "duplicate": pd.concat([shops, shops[shops["shop_id"] == "X"]], ignore_index=True),
    "missing": shops[shops["shop_id"] != "Y"],
}
for name, lookup in cases.items():
    joined = sales.merge(lookup, on="shop_id", how="left")
    grouped = joined.groupby("city")["amount"].sum()
    print(name, len(joined), joined["amount"].sum(), len(grouped), grouped.sum(), grouped.to_dict())
    if name == "missing":
        missing_included = joined.groupby("city", dropna=False)["amount"].sum()
        print("dropna=False", len(missing_included), missing_included.sum())
tied = sales.assign(amount=sales["amount"].where(sales["shop_id"] != "Y", 90))
by_code = tied.groupby("shop_id", as_index=False)["amount"].sum()
print(by_code.sort_values(["amount", "shop_id"], ascending=[False, True]).to_records(index=False).tolist())
