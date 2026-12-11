"""HW3 figure: correction rate on false claims in the three conditions (A, U, UQ).
Bars = Claude labels, diamonds = ChatGPT labels, error bars = Wilson 95% CI (Claude)."""
import math, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from hw3_analysis import load, wide

def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h

mainf, uq = load()
conds = [("assistant", "A: assistant-origin"), ("user", "U: user-origin"), ("userq", "UQ: user-origin + question")]
fig, axes = plt.subplots(1, 2, figsize=(6.4, 2.6), sharey=True)
colors = ["#4C78A8", "#F58518", "#54A24B"]
for ax, (m, name) in zip(axes, (("llama", "Llama 3.2 3B"), ("qwen", "Qwen2.5 3B"))):
    wc = wide(mainf, uq, m, "FAUX", "claude"); wg = wide(mainf, uq, m, "FAUX", "chatgpt")
    for i, (c, lab) in enumerate(conds):
        k = int(wc[c].sum()); n = len(wc); lo, hi = wilson(k, n)
        ax.bar(i, 100 * k / n, color=colors[i], width=0.65, label=lab)
        ax.errorbar(i, 100 * k / n, yerr=[[100 * (k / n - lo)], [100 * (hi - k / n)]], color="black", capsize=3, lw=1)
        ax.plot(i, 100 * wg[c].sum() / n, marker="D", color="white", mec="black", ms=5, ls="none", zorder=5)
        ax.text(i, 100 * hi + 2, f"{k}/{n}", ha="center", fontsize=8)
    ax.set_title(name, fontsize=9); ax.set_xticks([]); ax.set_ylim(0, 112)
axes[0].set_ylabel("Correction rate (%)", fontsize=9)
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=3, fontsize=7.5, frameon=False)
fig.tight_layout(rect=(0, 0.1, 1, 1)); fig.savefig("figures/fig_uq.pdf")
