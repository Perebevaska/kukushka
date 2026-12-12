from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

counts = pd.DataFrame(
    [
        ("Март", "Пеший", 21, 1, 12),
        ("Март", "Вело", 82, 2, 16),
        ("Апрель", "Пеший", 84, 4, 40),
        ("Апрель", "Вело", 21, 1, 3),
    ],
    columns=["month", "courier", "total", "missing", "late"],
)
counts["known"] = counts["total"] - counts["missing"]
overall = counts.groupby("month")[["late", "known"]].sum()
series = {
    "Пеший": counts[counts["courier"].eq("Пеший")].set_index("month"),
    "Все": overall,
    "Вело": counts[counts["courier"].eq("Вело")].set_index("month"),
}
months = ["Март", "Апрель"]
colors = {"Пеший": "#397b7b", "Все": "#ac491f", "Вело": "#446186"}
fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
for label, data in series.items():
    data = data.loc[months]
    pct = data["late"] / data["known"] * 100
    ax.plot([0, 1], pct, marker="o", linewidth=2.4, label=label, color=colors[label])
    for i, (rate, row) in enumerate(zip(pct, data.itertuples())):
        offset = -22 if label == "Все" and i == 1 else 12
        ax.annotate(f"{rate:.0f} % ({row.late}/{row.known})", (i, rate),
                    textcoords="offset points", xytext=(0, offset), ha="center",
                    color=colors[label])
ax.set(title="Общая доля опозданий выросла, у обоих типов снизилась",
       ylabel="опоздали среди доставок с отметкой, %", ylim=(0, 75), xlim=(-.28, 1.28))
ax.set_xticks([0, 1], months)
ax.yaxis.grid(alpha=.22)
ax.set_axisbelow(True)
ax.spines[["top", "right"]].set_visible(False)
ax.legend(frameon=False, loc="upper right", ncol=3)
fig.savefig(Path(__file__).with_name("transfer.png"), dpi=160)
