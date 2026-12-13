"""Поздняя оценка замороженных прогнозов и сравнение списков."""
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from src.policy import CALL_LIMIT, choose_queue, score_calls


def test_metrics(frame):
    return {
        "offices": len(frame),
        "churned": int(frame["churn"].sum()),
        "rate": frame["churn"].mean(),
        "roc_auc": roc_auc_score(frame["churn"], frame["p"]),
        "pr_auc": average_precision_score(frame["churn"], frame["p"]),
    }


def summarize(frame, retention=0.5, observed=True):
    forecast = score_calls(frame, retention, "churn" if observed else "p")
    summary = {
        "calls": len(frame),
        "contacts": forecast["contact_cost"].sum(),
        "discounts": forecast["discount_cost"].sum(),
        "saved_margin": forecast["saved_margin"].sum(),
        "net": forecast["benefit"].sum(),
    }
    if observed:
        summary["left"] = int(frame["churn"].sum())
    return summary


def compare_strategies(frame, frozen_ids, call_limit=CALL_LIMIT):
    model = frame.set_index("client_id", drop=False).loc[frozen_ids]
    baseline = frame.sort_values(["revenue_trend", "client_id"])
    queues = {
        "Модель": model,
        "Ориентир, весь лимит": baseline.head(call_limit),
        "Ориентир, равное число": baseline.head(len(model)),
        "Без звонков": frame.iloc[:0],
        "Всем": frame,
    }
    return pd.DataFrame.from_dict({name: summarize(group) for name, group in queues.items()}, orient="index")


def retention_sensitivity(frame, frozen_ids, call_limit=CALL_LIMIT):
    initial = frame.set_index("client_id", drop=False).loc[frozen_ids]
    records = []
    for retention in (0.3, 0.5, 0.7):
        picked = choose_queue(score_calls(frame, retention), call_limit)
        picked_ids = picked["client_id"].tolist()
        common = set(frozen_ids).intersection(picked_ids)
        fixed = summarize(initial, retention)
        updated = summarize(picked, retention)
        records.append({
            "retention": retention, "fixed_profit": fixed["net"], "reselected_n": updated["calls"],
            "reselected_profit": updated["net"], "common": len(common),
            "same_position": sum(prev == new for prev, new in zip(frozen_ids, picked_ids)),
            "reselected_contacts": updated["contacts"], "reselected_discounts": updated["discounts"],
            "reselected_saved": updated["saved_margin"], "first_three": ", ".join(picked_ids[:3]),
        })
    return pd.DataFrame(records).set_index("retention")
