"""Paper figures from results/ -> results/figures/*.png and *.pdf (white background, validated categorical palette: blue, orange, aqua, yellow).
  python make_figures.py"""
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
R = Path("results"); OUT = R / "figures"; OUT.mkdir(exist_ok=True)
BLUE, ORANGE, AQUA, YELLOW, INK, MUTED, GRID = "#257de0", "#f47230", "#00b894", "#f2a600", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK, "text.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
                     "axes.axisbelow": True, "figure.facecolor": "white", "axes.facecolor": "white", "font.family": "DejaVu Sans"})
UNI = {"core4": ("Core4", BLUE, "o"), "3iq": ("broad14 (14 coins)", ORANGE, "s"), "equity_control": ("Equity control (8 ETFs)", AQUA, "^")}


def save(fig, name):
    for ext in ("png", "pdf"): fig.savefig(OUT / f"{name}.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig); print("saved", name)


# ---- Figure 1: long memory is largely break-driven (raw vs break-adjusted GPH d on |r|)
fig, axes = plt.subplots(1, 3, figsize=(10, 4.2), sharex=True)
for ax, u in zip(axes, ("core4", "3iq", "equity_control")):
    d = pd.read_csv(R / f"diagnostics_{u}/memory_diagnostics.csv").iloc[::-1].reset_index(drop=True); y = np.arange(len(d))
    ax.hlines(y, d.d_abs_break_adjusted, d.d_abs, color=MUTED, lw=1.2, zorder=1)
    ax.scatter(d.d_abs, y, s=34, color=BLUE, zorder=3, label="raw GPH d on |r|")
    ax.scatter(d.d_abs_break_adjusted, y, s=34, color=ORANGE, marker="D", zorder=3, label="after variance-break adjustment")
    ax.set_yticks(y); ax.set_yticklabels(d.asset); ax.axvline(0, color=MUTED, lw=0.8); ax.set_title(UNI[u][0], fontsize=9.5, loc="left"); ax.set_xlim(-0.08, 0.7)
    ax.set_xlabel("d")
h_, l_ = axes[0].get_legend_handles_labels(); fig.legend(h_, l_, loc="lower center", ncol=2, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, -0.02))
for ax in axes: ax.set_xticks([0, 0.2, 0.4, 0.6])
fig.suptitle("Long memory in absolute returns shrinks for most assets once variance breaks are allowed for", x=0.01, ha="left", fontsize=10.5)
fig.tight_layout(rect=(0, 0.06, 1, 0.97)); save(fig, "fig1_memory_raw_vs_break_adjusted")

# ---- Figure 2: forecast accuracy relative to FIGARCH (mean FZ0 gap, positive = model worse than FIGARCH)
srcs = {"core4": {1: "core4_w500", 5: "md_fixed_a", 10: "md_fixed_a"}, "3iq": {1: "3iq_w500_3iq", 5: "md_fixed_3iq", 10: "md_fixed_3iq"},
        "equity_control": {1: "eq_w500_equity_control", 5: "md_fixed_equity_control", 10: "md_fixed_equity_control"}}
har = {"core4": "har_w500", "3iq": "har_w500_3iq"}
lab = {"EWMA": "EWMA", "GARCH_t": "GARCH", "GJR_t": "GJR", "EGARCH_t": "EGARCH", "GAS_t": "GAS", "MS_var": "MS-var", "HAR_RV": "HAR-RV"}
order = ["HAR_RV", "GJR_t", "GARCH_t", "GAS_t", "MS_var", "EGARCH_t", "EWMA"]
fig, axes = plt.subplots(1, 3, figsize=(10, 3.9), sharey=True)
for ax, h in zip(axes, (1, 5, 10)):
    for k, u in enumerate(UNI):
        b = pd.read_csv(R / srcs[u][h] / "backtest_summary.csv"); b = b[b.horizon == h]
        if u in har: hb = pd.read_csv(R / har[u] / "backtest_summary.csv"); b = pd.concat([b, hb[hb.horizon == h]])
        m = b.groupby("model").fz0.mean(); gap = m - m["FIGARCH_t"]
        for i, mod in enumerate(order):
            if mod in gap.index: ax.scatter(gap[mod], i + (k - 1) * 0.18, s=30, color=UNI[u][1], marker=UNI[u][2], zorder=3, label=UNI[u][0] if (mod == "EWMA" or (mod == "HAR_RV" and u == "equity_control")) and False else None)
    ax.axvline(0, color=INK, lw=0.9); ax.set_yticks(range(len(order))); ax.set_yticklabels([lab[o] for o in order]); ax.invert_yaxis()
    ax.set_title({1: "1 day", 5: "5 days", 10: "10 days"}[h], fontsize=9.5, loc="left"); ax.set_xlabel("mean FZ0 minus FIGARCH\n(right of zero = worse than FIGARCH)")
for u in UNI: axes[0].scatter([], [], s=30, color=UNI[u][1], marker=UNI[u][2], label=UNI[u][0])
h_, l_ = axes[0].get_legend_handles_labels(); fig.legend(h_, l_, loc="lower center", ncol=3, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, -0.02))
from matplotlib.ticker import MaxNLocator
for ax in axes: ax.xaxis.set_major_locator(MaxNLocator(5))
fig.suptitle("Against FIGARCH: HAR-RV and GJR are as good or better; EWMA and EGARCH are clearly worse", x=0.01, ha="left", fontsize=10.5)
fig.tight_layout(rect=(0, 0.05, 1, 0.95)); save(fig, "fig2_fz0_gap_vs_figarch")

# ---- Figure 3: HAR-RV versus FIGARCH, 1 day, by asset (FZ0 FIGARCH minus HAR-RV; positive = HAR-RV better)
fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), gridspec_kw=dict(width_ratios=[4, 14]), sharey=True)
for ax, u in zip(axes, ("core4", "3iq")):
    c = pd.read_csv(R / f"har_compare_{u}.csv"); c = c[c.horizon == 1].copy(); c["gap"] = c.fz0_FIGARCH_t - c.fz0_HAR_RV
    g = c.groupby("asset").gap.mean().sort_values(); x = np.arange(len(g))
    for i, a in enumerate(g.index):
        v = c[c.asset == a].gap.values; ax.scatter(np.full(len(v), i), v, s=14, color=BLUE, alpha=0.35, zorder=2)
    ax.scatter(x, g.values, s=42, color=ORANGE, marker="D", zorder=3); ax.axhline(0, color=INK, lw=0.9)
    ax.set_xticks(x); ax.set_xticklabels(g.index, rotation=60, ha="right"); ax.set_title(UNI[u][0], fontsize=9.5, loc="left")
axes[0].set_ylabel("FZ0(FIGARCH) minus FZ0(HAR-RV)\n(above zero = HAR-RV better)")
axes[1].scatter([], [], s=14, color=BLUE, alpha=0.5, label="each level x tail cell"); axes[1].scatter([], [], s=42, color=ORANGE, marker="D", label="asset mean"); axes[1].legend(frameon=False, loc="upper left", fontsize=8.5)
fig.suptitle("HAR-RV has the lower one-day FZ0 than FIGARCH in 69 of 72 asset-cells (not significant after multiple-testing correction)", x=0.01, ha="left", fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.93)); save(fig, "fig3_har_vs_figarch_1day")

# ---- Figure 4: portfolios: FIGARCH-scaled minus LW Sharpe by configuration and rebalancing frequency
d = pd.read_csv(R / "robustness_summary.csv"); d = d[d.rule.isin(["IVOL", "MINVAR", "RP"])]
cfgs = ["base w500", "vol window 750", "vol window 1000", "excl 2022-05..12", "drop-one-coin"]
fig, axes = plt.subplots(2, 3, figsize=(10, 5.6), sharex="row")
for r, u in enumerate(("core4", "3iq")):
    for c, fr in enumerate(("M", "Q", "W")):
        ax = axes[r, c]; x = d[(d.universe == u) & (d.freq == fr)]
        for i, cf in enumerate(cfgs):
            if cf == "drop-one-coin":
                v = x[x.config.str.startswith("drop")].groupby("config").d_sharpe_vs_base.mean()
                if len(v): ax.hlines(i, v.min(), v.max(), color=MUTED, lw=4, alpha=0.5, zorder=1); ax.scatter(v.median(), i, s=36, color=INK, marker="|", zorder=3)
            else:
                v = x[x.config == cf].d_sharpe_vs_base.mean()
                if not np.isnan(v): ax.scatter(v, i, s=46, color=BLUE if v > 0 else ORANGE, zorder=3)
        ax.axvline(0, color=INK, lw=0.9); ax.set_yticks(range(len(cfgs))); ax.set_yticklabels(cfgs if c == 0 else [""] * len(cfgs)); ax.invert_yaxis()
        if r == 0: ax.set_ylim(len(cfgs) - 1.6, -0.5)
        ax.set_title(f"{UNI[u][0]}, {dict(M='monthly', Q='quarterly', W='weekly')[fr]}", fontsize=9, loc="left")
        if r == 1: ax.set_xlabel("Sharpe: FIGARCH-scaled minus LW")
fig.suptitle("FIGARCH-scaled minus Ledoit-Wolf Sharpe (mean of IVOL, MINVAR, RP): the sign flips with window and frequency\n(blue = FIGARCH better, orange = worse; bar = range over the 14 drop-one-coin runs, tick = median)", x=0.01, ha="left", fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.93)); save(fig, "fig4_sharpe_difference_robustness")

# ---- Figure 5: power of the portfolio volatility test (FIGARCH data-generating process)
p = pd.read_csv(R / "power_big/power_curve.csv")
fig, axes = plt.subplots(1, 2, figsize=(9, 3.6), sharey=True)
for ax, T in zip(axes, (1800, 3600)):
    for comp, col, mk in (("FIGARCH vs LW", BLUE, "o"), ("FIGARCH vs GARCH", ORANGE, "s"), ("FIGARCH vs EWMA", AQUA, "^")):
        q = p[(p["T"] == T) & (p.comparison == comp)].sort_values("d"); ax.plot(q.d, q.reject_5pct_figarch_better, color=col, marker=mk, lw=1.8, ms=6)
        e = q.iloc[-1]; ax.annotate(comp.replace("FIGARCH vs ", "vs "), (e.d, e.reject_5pct_figarch_better), xytext=(5, 0), textcoords="offset points", fontsize=8.5, color=INK, va="center")
    ax.axhline(0.05, color=MUTED, lw=1, ls="--"); ax.set_xlim(-0.03, 0.78); ax.set_xticks([0, 0.2, 0.4, 0.6]); ax.set_xlabel("true d in the FIGARCH data-generating process"); ax.set_title(f"T = {T:,} days", fontsize=9.5, loc="left")
axes[0].set_ylabel("share of 100 replications rejecting\n(5%, FIGARCH-scaled has lower volatility)")
fig.suptitle("The test can tell FIGARCH from a static covariance, but has little power against GARCH (dashed line: 5%)", x=0.01, ha="left", fontsize=10.5)
fig.text(0.01, 0.0, "At d = 0 the FIGARCH process has constant variance (no clustering), so beating EWMA there is expected; it is not a short-memory null.", fontsize=7.5, ha="left", color=MUTED)
fig.tight_layout(rect=(0, 0.04, 1, 0.92)); save(fig, "fig5_power_figarch_vs_baselines")
