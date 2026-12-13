import argparse

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline


def new_model():
    return make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2)), LogisticRegression(max_iter=1000)
    )


def main():
    parser = argparse.ArgumentParser(description="Сигналы модели в новой партии")
    parser.add_argument("archive")
    parser.add_argument("batch")
    parser.add_argument("output")
    args = parser.parse_args()
    archive = pd.read_csv(args.archive)
    batch = pd.read_csv(args.batch, parse_dates=["date"])
    assert archive["review_id"].is_unique and batch["review_id"].is_unique
    sent = new_model().fit(archive["text"], archive["rating"].le(3))
    topic = new_model().fit(archive["text"], archive["topic"])
    p_neg = sent.predict_proba(batch["text"])[:, 1]
    predictions = pd.DataFrame(
        {
            "review_id": batch["review_id"],
            "p_neg": p_neg,
            "neg": (p_neg >= 0.5).astype(int),
            "topic": topic.predict(batch["text"]),
        }
    )
    predictions.to_csv(args.output, index=False, encoding="utf-8")
    rows = batch.merge(predictions, on="review_id", validate="one_to_one")
    rows["week"] = rows["date"] - pd.to_timedelta(rows["date"].dt.dayofweek, unit="D")
    weeks = pd.date_range("2026-11-09", "2026-11-23", freq="W-MON")
    counts = (
        rows.groupby(["shop_id", "week"])["neg"]
        .agg(reviews="size", signals="sum").unstack("week")
        .reindex(columns=weeks, level="week").stack("week", future_stack=True)
        .reset_index()
        .sort_values(["shop_id", "week"])
    )
    counts["rate"] = counts["signals"] / counts["reviews"]
    by_shop = counts.groupby("shop_id")
    counts["previous_reviews"] = by_shop["reviews"].shift()
    counts["growth"] = by_shop["rate"].diff()
    ranked = counts.sort_values(["growth", "week", "shop_id"], ascending=[False, True, True])
    valid = ranked.loc[ranked["reviews"].ge(30) & ranked["previous_reviews"].ge(30)]
    print(counts.to_string(index=False))
    print("Без ограничения")
    print(ranked.iloc[0].to_string())
    print("При минимуме 30")
    choice = valid.iloc[0]
    print(choice.to_string())
    after = choice["week"]
    before = after - pd.Timedelta(days=7)
    pair = rows.loc[rows["shop_id"].eq(choice["shop_id"]) & rows["week"].isin([before, after])]
    topic_counts = pair.loc[pair["neg"].eq(1)].groupby(["week", "topic"]).size().unstack(fill_value=0)
    leading = topic_counts.loc[after].sort_index().idxmax()
    print("Ведущая тема", leading)
    print(topic_counts.to_string())
    print("Без точных повторов")
    print(pair.drop_duplicates(["week", "text"]).groupby("week")["neg"].agg(["sum", "size"]))
    print("Примеры")
    examples = pair.loc[pair["neg"].eq(1) & pair["topic"].eq(leading)]
    keys = ["review_id", "date", "text", "p_neg"]
    print(examples.sort_values("p_neg", ascending=False).groupby("week").head(5)[keys].to_string(index=False))


if __name__ == "__main__":
    main()
