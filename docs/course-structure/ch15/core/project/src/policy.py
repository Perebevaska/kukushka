"""Правило очереди и согласованный сценарий расчёта денег."""
CALL_LIMIT = 150
CALL_COST = 1500
DISCOUNT = 0.20
MARGIN_RATE = 0.35
MARGIN_MONTHS = 12
RETENTION = 0.50


def score_calls(
    offices, retention=RETENTION, probability="p", *, margin=MARGIN_RATE,
    months=MARGIN_MONTHS, call_cost=CALL_COST, discount_rate=DISCOUNT,
):
    monthly = offices["revenue_90"].div(3).clip(lower=0)
    discount = discount_rate * monthly
    saved = offices[probability] * retention * margin * months * monthly
    return offices.assign(monthly_revenue=monthly, contact_cost=call_cost, discount_cost=discount,
                          saved_margin=saved, benefit=saved - call_cost - discount)


def choose_queue(scored, call_limit=CALL_LIMIT):
    return scored.loc[scored["benefit"].gt(0)].sort_values(
        ["benefit", "client_id"], ascending=[False, True],
    ).head(call_limit)


def format_release(queue):
    release = queue[["client_id", "city", "p", "benefit"]].rename(
        columns={"p": "p_churn", "benefit": "exp_profit"},
    ).copy()
    release["p_churn"] = release["p_churn"].map(lambda p: f"{p:.3f}")
    release["exp_profit"] = release["exp_profit"].round().astype(int)
    return release
