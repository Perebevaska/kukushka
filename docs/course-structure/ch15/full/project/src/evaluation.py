"""Metrics and costed evaluation for the locked and operational queues."""
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from src.modeling import CALL_COST, CALL_LIMIT, DISCOUNT, HOLD, MARGIN, MONTHS, call_queue

OUTPUT_COLUMNS = ["client_id", "city", "p_churn", "exp_profit"]


def quality(rows):
    y = rows["churn"]
    p = rows["p"]
    return {
        "n": len(rows), "churned": int(y.sum()), "churn_rate": y.mean(),
        "roc_auc": roc_auc_score(y, p) if y.nunique() == 2 else float("nan"),
        "pr_auc": average_precision_score(y, p) if y.nunique() == 2 else float("nan"),
    }


def costed(rows, risk_column, hold=HOLD, margin=MARGIN, months=MONTHS, call_cost=CALL_COST, discount=DISCOUNT):
    monthly = (rows["revenue_90"] / 3).clip(lower=0)
    contacts = len(rows) * call_cost
    discounts = discount * monthly.sum()
    saved_margin = (rows[risk_column] * hold * margin * months * monthly).sum()
    return {"n": len(rows), "outcome_sum": rows[risk_column].sum(),
            "call_cost": contacts, "discount_cost": discounts, "saved_margin": saved_margin,
            "net": saved_margin - contacts - discounts}


def score_comparison(june, locked_queue, limit=CALL_LIMIT):
    model = locked_queue.merge(june, on="client_id", validate="one_to_one")
    trend = june.sort_values(["revenue_trend", "client_id"], ascending=[True, True])
    samples = {
        "locked_model": model,
        "trend_limit": trend.head(limit),
        "trend_equal_count": trend.head(len(model)),
        "no_calls": june.head(0),
        "call_all": june,
    }
    scenarios = pd.DataFrame({name: costed(rows, "churn") for name, rows in samples.items()}).T
    return model, scenarios


def sensitivity(june, locked, limit=CALL_LIMIT):
    base_ids = locked["client_id"].tolist()
    scenarios = []
    for hold in (0.3, 0.5, 0.7):
        queue = call_queue(june, limit=limit, hold=hold)
        ids = queue["client_id"].tolist()
        difference = set(ids) ^ set(base_ids)
        shares = [client for client in ids if client in base_ids]
        base_shares = [client for client in base_ids if client in set(ids)]
        scenarios.append({"hold": hold, "fixed_profit": costed(locked, "churn", hold)["net"],
                          "reselected_n": len(ids), "reselected_profit": costed(queue, "churn", hold)["net"],
                          "changed_ids": len(difference), "common_order": shares == base_shares})
    return pd.DataFrame(scenarios).set_index("hold")


def release_view(queue):
    return queue.assign(p_churn=queue["p"].round(3), exp_profit=queue["expected_profit"].round().astype("int64"))[
        OUTPUT_COLUMNS
    ]
