import matplotlib.pyplot as plt
import pandas as pd

df = pd.read_csv("results/monthly_pnl.csv", parse_dates=["month"]).set_index("month")
fig, ax = plt.subplots(figsize=(9, 4.5), dpi=150)
for t, c in (("1000", "#9aa5b1"), ("1200", "#4c78a8"), ("1300", "#72b7b2"), ("1400", "#d1495b"), ("1530", "#e8a33d")):
    ax.plot(df.index, df[f"strad_{t}"].cumsum() / 1000, color=c, lw=1.5, label=f"short straddle, {t[:2]}:{t[2:]}")
ax.plot(df.index, df["fly_1400"].cumsum() / 1000, color="#d1495b", lw=1.2, ls="--", label="short iron fly, 14:00")
ax.axvline(pd.Timestamp("2022-05-16"), color="k", lw=0.6, ls=":")
ax.text(pd.Timestamp("2022-06-15"), ax.get_ylim()[1] * 0.92, "daily expiries", fontsize=8)
ax.axhline(0, color="k", lw=0.5)
ax.set_ylabel("cumulative P&L, $k per 1 lot (sold at bid)")
ax.set_title("SPXW 0DTE, sold intraday and held to the close")
ax.legend(frameon=False, fontsize=8, loc="upper left")
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
fig.tight_layout()
fig.savefig("results/cumulative_pnl.png")
