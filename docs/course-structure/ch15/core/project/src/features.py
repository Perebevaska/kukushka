"""Признаки офиса по событиям, известным к срезу."""
from contextlib import closing
from pathlib import Path
import sqlite3

import pandas as pd

DATE_COLUMNS = {
    "clients": ["created_at"],
    "contracts": ["start_date", "end_date"],
    "orders": ["order_date"],
    "tickets": ["created_at"],
    "invoices": ["due_date", "paid_date"],
}
MODEL_FEATURES = [
    "employees", "has_manager", "own_machine", "plan", "city", "industry",
    "tenure_days", "orders_90", "revenue_90", "revenue_trend", "days_since_order",
    "late_share_90", "tickets_90", "tickets_bill_90", "pay_late_last3", "overdue_now",
]


def load_tables(path):
    uri = Path(path).resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as connection:
        return {
            name: pd.read_sql_query(f"SELECT * FROM {name}", connection, parse_dates=dates)
            for name, dates in DATE_COLUMNS.items()
        }


def client_contracts(tables):
    clients = tables["clients"].loc[lambda t: t["is_test"].eq(0)]
    return clients.merge(tables["contracts"], on="client_id", validate="one_to_one")


def active_at(tables, cutoff):
    cutoff = pd.Timestamp(cutoff)
    base = client_contracts(tables)
    active = base["start_date"].le(cutoff) & (base["end_date"].isna() | base["end_date"].gt(cutoff))
    return base.loc[active].set_index("client_id").sort_index()


def build_target(tables, cutoff, months=3, observed_through="2026-09-30"):
    cutoff = pd.Timestamp(cutoff)
    end = cutoff + pd.offsets.MonthEnd(months)
    active = active_at(tables, cutoff)
    if end > pd.Timestamp(observed_through):
        return pd.Series(pd.NA, index=active.index, dtype="Int64", name="churn")
    return active["end_date"].le(end).astype(int).rename("churn")


def deduplicate_tickets(tickets):
    meaningful = ["client_id", "created_at", "category", "text", "resolved_hours"]
    duplicates = tickets[tickets["ticket_id"].duplicated(keep=False)]
    conflicts = duplicates.groupby("ticket_id")[meaningful].nunique(dropna=False).max(axis=1).gt(1)
    if conflicts.any():
        raise ValueError(f"Различающиеся повторы обращений: {conflicts[conflicts].index.tolist()}")
    return tickets.drop_duplicates("ticket_id")


def ticket_flags(tables):
    base = client_contracts(tables)[["client_id", "created_at", "start_date"]]
    dates = deduplicate_tickets(tables["tickets"])[["ticket_id", "client_id", "created_at"]]
    dates = dates.rename(columns={"created_at": "ticket_at"}).merge(
        base.rename(columns={"created_at": "client_at"}), on="client_id", validate="many_to_one"
    )
    dates["A"] = dates["ticket_at"].lt(dates["client_at"])
    dates["B"] = dates["ticket_at"].ge(dates["client_at"]) & dates["ticket_at"].lt(dates["start_date"])
    return dates.sort_values("ticket_id")


def ticket_features(tables, cutoff, index, excluded_ids=()):
    cutoff = pd.Timestamp(cutoff)
    tickets = deduplicate_tickets(tables["tickets"])
    in_window = tickets["created_at"].gt(cutoff - pd.Timedelta(days=90)) & tickets["created_at"].le(cutoff)
    scoped = tickets.loc[in_window & ~tickets["ticket_id"].isin(excluded_ids)]
    return pd.DataFrame({
        "tickets_90": scoped.groupby("client_id").size().reindex(index, fill_value=0),
        "tickets_bill_90": scoped.loc[scoped["category"].eq("счёт")].groupby("client_id").size()
                                .reindex(index, fill_value=0),
    }, index=index)


def build_features(tables, cutoff):
    cutoff = pd.Timestamp(cutoff)
    active = active_at(tables, cutoff)
    features = active[["employees", "has_manager", "own_machine", "plan", "city", "industry"]].copy()
    features["industry"] = features["industry"].fillna("нет данных")
    features["tenure_days"] = (cutoff - active["start_date"]).dt.days

    orders = tables["orders"]
    history = orders.loc[orders["order_date"].le(cutoff) & orders["status"].ne("отменён")]
    boundary = cutoff - pd.Timedelta(days=90)
    recent = history.loc[history["order_date"].gt(boundary)]
    older = history.loc[history["order_date"].le(boundary)
                        & history["order_date"].gt(cutoff - pd.Timedelta(days=180))]
    features["orders_90"] = recent.groupby("client_id").size().reindex(active.index, fill_value=0)
    features["revenue_90"] = recent.groupby("client_id")["amount"].sum().reindex(active.index, fill_value=0)
    previous = older.groupby("client_id")["amount"].sum().reindex(active.index, fill_value=0)
    denominator = features["revenue_90"] + previous + 1
    features["revenue_trend"] = ((features["revenue_90"] - previous) / denominator).where(denominator.ne(0), 0.0)
    last_order = history.groupby("client_id")["order_date"].max().reindex(active.index)
    features["days_since_order"] = (cutoff - last_order).dt.days.fillna(features["tenure_days"]).astype(int)
    delivered = recent.loc[recent["status"].eq("доставлен")]
    late = delivered["late_min"].gt(0).groupby(delivered["client_id"]).mean()
    features["late_share_90"] = late.reindex(active.index, fill_value=0.0)
    features = features.join(ticket_features(tables, cutoff, active.index), validate="one_to_one")

    invoices = tables["invoices"].loc[lambda t: t["due_date"].le(cutoff)].copy()
    paid = invoices["paid_date"].where(invoices["paid_date"].le(cutoff))
    invoices["late_days"] = (paid.fillna(cutoff) - invoices["due_date"]).dt.days.clip(lower=0)
    invoices = invoices.sort_values(["due_date", "invoice_id"], ascending=[False, True])
    last_three = invoices.groupby("client_id", sort=False).head(3)
    features["pay_late_last3"] = last_three.groupby("client_id")["late_days"].mean().reindex(active.index, fill_value=0.0)
    overdue = invoices.loc[paid.isna() & invoices["due_date"].lt(cutoff)]
    features["overdue_now"] = overdue.groupby("client_id").size().reindex(active.index, fill_value=0)
    return features[MODEL_FEATURES]
