"""Point-in-time features for the quarterly office queue."""
from contextlib import closing
from pathlib import Path
import sqlite3

import pandas as pd

TABLE_DATES = {
    "clients": ["created_at"],
    "contracts": ["start_date", "end_date"],
    "orders": ["order_date"],
    "tickets": ["created_at"],
    "invoices": ["due_date", "paid_date"],
}
EARLY_CUTOFFS = ("2025-09-30", "2025-12-31", "2026-03-31")
CATEGORICAL = ["plan", "city", "industry"]
FEATURES = [
    "employees", "has_manager", "own_machine", "plan", "city", "industry", "tenure_days",
    "orders_90", "revenue_90", "revenue_trend", "days_since_order", "late_share_90",
    "tickets_90", "tickets_bill_90", "pay_late_last3", "overdue_now",
]


def load_tables(path):
    uri = Path(path).resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as connection:
        return {
            table: pd.read_sql_query(f"SELECT * FROM {table}", connection, parse_dates=dates)
            for table, dates in TABLE_DATES.items()
        }


def active_at(tables, cutoff):
    cutoff = pd.Timestamp(cutoff)
    clients = tables["clients"].loc[lambda table: table["is_test"].eq(0)]
    base = clients.merge(tables["contracts"], on="client_id", validate="one_to_one")
    active = base["start_date"].le(cutoff) & (base["end_date"].isna() | base["end_date"].gt(cutoff))
    return base.loc[active].set_index("client_id").sort_index()


def build_target(tables, cutoff, months=3, observed_through="2026-09-30"):
    cutoff = pd.Timestamp(cutoff)
    active = active_at(tables, cutoff)
    horizon = cutoff + pd.offsets.MonthEnd(months)
    if horizon > pd.Timestamp(observed_through):
        return pd.Series(pd.NA, index=active.index, dtype="Int64", name="churn")
    return active["end_date"].le(horizon).astype("int64").rename("churn")


def deduplicate_tickets(tickets):
    columns = ["ticket_id", "client_id", "created_at", "category", "text", "resolved_hours"]
    counts = tickets.loc[:, columns].drop_duplicates()["ticket_id"].value_counts()
    conflicts = counts[counts.gt(1)].index
    if len(conflicts):
        raise ValueError(f"Расходятся записи обращений: {conflicts.tolist()}")
    return tickets.drop_duplicates("ticket_id").copy()


def ticket_flags(tables):
    tickets = deduplicate_tickets(tables["tickets"]).rename(columns={"created_at": "ticket_at"})
    clients = tables["clients"][["client_id", "created_at"]].rename(columns={"created_at": "client_at"})
    contracts = tables["contracts"][["client_id", "start_date"]]
    result = tickets.merge(clients, on="client_id", how="left", validate="many_to_one")
    result = result.merge(contracts, on="client_id", how="left", validate="many_to_one")
    result["flag_a"] = result["ticket_at"].lt(result["client_at"])
    result["flag_b"] = result["ticket_at"].ge(result["client_at"]) & result["ticket_at"].lt(result["start_date"])
    return result[["ticket_id", "client_id", "ticket_at", "client_at", "start_date", "flag_a", "flag_b"]]


def ticket_features(tickets, cutoff, ids):
    cutoff = pd.Timestamp(cutoff)
    start = cutoff - pd.Timedelta(days=90)
    valid = deduplicate_tickets(tickets)
    recent = valid.loc[valid["created_at"].gt(start) & valid["created_at"].le(cutoff)].copy()
    recent["bill"] = recent["category"].eq("счёт")
    counts = recent.groupby("client_id").agg(tickets_90=("ticket_id", "size"), tickets_bill_90=("bill", "sum"))
    return counts.reindex(ids, fill_value=0)


def build_features(tables, cutoff):
    cutoff = pd.Timestamp(cutoff)
    active = active_at(tables, cutoff)
    out = active[["employees", "has_manager", "own_machine", "plan", "city", "industry"]].copy()
    out["industry"] = out["industry"].fillna("нет данных")
    out["tenure_days"] = (cutoff - active["start_date"]).dt.days

    orders = tables["orders"]
    known_orders = orders.loc[orders["order_date"].le(cutoff) & orders["status"].ne("отменён")]
    start = cutoff - pd.Timedelta(days=90)
    prior_start = cutoff - pd.Timedelta(days=180)
    recent = known_orders.loc[known_orders["order_date"].gt(start)]
    prior = known_orders.loc[known_orders["order_date"].gt(prior_start) & known_orders["order_date"].le(start)]
    recent_totals = recent.groupby("client_id").agg(orders_90=("order_id", "size"), revenue_90=("amount", "sum"))
    out = out.join(recent_totals.reindex(out.index, fill_value=0), validate="one_to_one")
    prior_revenue = prior.groupby("client_id")["amount"].sum().reindex(out.index, fill_value=0)
    denominator = out["revenue_90"] + prior_revenue + 1
    out["revenue_trend"] = ((out["revenue_90"] - prior_revenue) / denominator.where(denominator.ne(0))).fillna(0)
    last_order = known_orders.groupby("client_id")["order_date"].max().reindex(out.index)
    out["days_since_order"] = (cutoff - last_order).dt.days.fillna(out["tenure_days"]).astype("int64")
    delivered = recent.loc[recent["status"].eq("доставлен")]
    out["late_share_90"] = delivered["late_min"].gt(0).groupby(delivered["client_id"]).mean().reindex(out.index, fill_value=0)

    out = out.join(ticket_features(tables["tickets"], cutoff, out.index), validate="one_to_one")
    invoices = tables["invoices"].loc[lambda table: table["due_date"].le(cutoff)].copy()
    paid = invoices["paid_date"].where(invoices["paid_date"].le(cutoff))
    invoices["late_days"] = (paid.fillna(cutoff) - invoices["due_date"]).dt.days.clip(lower=0)
    latest = invoices.sort_values(["due_date", "invoice_id"]).groupby("client_id").tail(3)
    out["pay_late_last3"] = latest.groupby("client_id")["late_days"].mean().reindex(out.index, fill_value=0)
    overdue = invoices.loc[paid.isna() & invoices["due_date"].lt(cutoff)]
    out["overdue_now"] = overdue.groupby("client_id").size().reindex(out.index, fill_value=0)
    return out.loc[:, FEATURES]


def build_early_sample(tables):
    parts = []
    for cutoff in EARLY_CUTOFFS:
        features = build_features(tables, cutoff)
        target = build_target(tables, cutoff, observed_through="2026-06-30")
        parts.append(features.join(target, validate="one_to_one").assign(cutoff=cutoff).reset_index())
    result = pd.concat(parts, ignore_index=True)
    return result.loc[:, ["client_id", "cutoff", *FEATURES, "churn"]]
