
from pathlib import Path
import numpy as np, pandas as pd, re, matplotlib
matplotlib.use("Agg")
REPO = Path(__file__).resolve().parents[1]
FIGDIR = REPO / "figures"
FIGDIR.mkdir(exist_ok=True)
import matplotlib.pyplot as plt, matplotlib.ticker
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

FONT = "STIXGeneral"          # Times-style; change to "Times New Roman" if installed locally
plt.rcParams.update({
    "font.family": "serif", "font.serif": [FONT, "Times New Roman", "Liberation Serif"],
    "mathtext.fontset": "stix", "pdf.fonttype": 42, "ps.fonttype": 42,
    "text.color": "black", "axes.labelcolor": "black", "xtick.color": "black", "ytick.color": "black",
    "axes.edgecolor": "black", "axes.linewidth": 1.0, "figure.facecolor": "white", "axes.facecolor": "white",
    "savefig.facecolor": "white", "font.size": 9, "axes.labelsize": 9.5, "xtick.labelsize": 9, "ytick.labelsize": 9,
    "legend.fontsize": 8.5, "xtick.major.width": 1.0, "ytick.major.width": 1.0, "xtick.major.size": 3.5, "ytick.major.size": 3.5,
    "lines.linewidth": 1.9, "lines.markersize": 6.5, "axes.grid": True, "grid.color": "#D0D0D0", "grid.linewidth": 0.6,
    "grid.alpha": 1.0, "axes.axisbelow": True, "legend.frameon": True, "legend.edgecolor": "black", "legend.framealpha": 1.0,
})
NAVY, CRIM, GREEN, PURP, ORNG, TEAL, BLK = "#08306B", "#9B0000", "#00561F", "#4A0A77", "#B34700", "#00595C", "#000000"

DATA = open(REPO / "results/csv/PAPER_DATA_ALL_IN_ONE.md", encoding="utf-8").read()
def tab(name):
    i = DATA.find("### " + name); j = DATA.find("\n### ", i + 5); seg = DATA[i:j]
    L = [l for l in seg.split("\n") if l.startswith("|")]
    h = [c.strip() for c in L[0].strip("|").split("|")]
    R = [[c.strip() for c in l.strip("|").split("|")] for l in L[2:]]
    return pd.DataFrame([r for r in R if len(r) == len(h)], columns=h)
def num(df, cols):
    for c in cols: df[c] = pd.to_numeric(df[c], errors="coerce")
    return df
def save(fig, name):
    fig.savefig(str(FIGDIR / f"{name}.pdf"), bbox_inches="tight", pad_inches=0.03)
    fig.savefig(str(FIGDIR / f"{name}.png"), dpi=600, bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)

# ------------------------------------------------ Fig 3: prevalence sweep (single column)
sw = num(tab("FIG2_prevalence_sweep"), ["prevalence", "pooled_auc", "insider_emp_auc", "ceiling"])
sw = sw[sw.defense == "hgb_base"].sort_values("prevalence")
fig, ax = plt.subplots(figsize=(3.5, 2.9))
pg = np.logspace(-4.2, -1.2, 200)
ax.plot(pg, 0.5 + pg - pg**2 / 2, color=BLK, ls="--", lw=1.8, label="Label ceiling")
ax.plot(sw.prevalence, sw.insider_emp_auc, color=CRIM, marker="o", label="Insider-employee AUC")
ax.plot(sw.prevalence, sw.pooled_auc, color=NAVY, marker="s", label="Pooled AUC")
ax.set_xscale("log"); ax.set_xlim(7e-5, 7e-2); ax.set_ylim(0.45, 1.0)
ax.set_xlabel(r"Window prevalence $\pi$"); ax.set_ylabel("Audit AUC")
ax.axhline(0.5, color="#666666", lw=0.9)
ax.legend(loc="center", bbox_to_anchor=(0.5, 0.52), handlelength=2.2)
save(fig, "fig3_prevalence_sweep")

# ------------------------------------------------ Fig 4: canary (single column, 3 stacked panels)
c4 = tab("3a employee AUC by k (mean, min, max over draws)")
c4 = num(c4, ["k", "emp_mean", "emp_min", "emp_max"])
g4 = num(tab("3b gap k=20 minus k=1, 95% t-interval over draws"), ["gap", "lo95", "hi95"])
sty = {"nb_r2reg": ("NB-r2reg", CRIM, "o"), "nbc_L4": ("nbc_L4", NAVY, "s"), "sbb_e4": (r"SBB $e$4", GREEN, "^"),
       "sbb_s34": (r"SBB $s$34", PURP, "D"), "ctb_c12": ("Count share c12", ORNG, "v")}
fig = plt.figure(figsize=(3.5, 6.8))
gs = fig.add_gridspec(3, 1, height_ratios=[1.0, 0.95, 1.05], hspace=0.62, left=0.36, right=0.97, top=0.97, bottom=0.07)
for p, (corp, lab, keys) in enumerate([("r4.2", "(a) CERT r4.2", ["nb_r2reg", "nbc_L4", "sbb_e4", "sbb_s34", "ctb_c12"]),
                                       ("r5.2", "(b) CERT r5.2", ["nb_r2reg", "nbc_L4", "sbb_s34"])]):
    ax = fig.add_subplot(gs[p])
    for k_ in keys:
        d = c4[(c4["corpus"] == corp) & (c4.defense == k_)].sort_values("k"); name, col, mk = sty[k_]
        if k_ in ("nb_r2reg", "sbb_s34"): ax.fill_between(d.k, d.emp_min, d.emp_max, color=col, alpha=0.13, lw=0)
        ax.plot(d.k, d.emp_mean, color=col, marker=mk, label=name)
    ax.set_xscale("log"); ax.set_xticks([1, 2, 5, 10, 20]); ax.set_xticklabels(["1", "2", "5", "10", "20"])
    ax.minorticks_off(); ax.set_xlim(0.85, 24); ax.set_ylim(0.48, 0.96 if corp == "r4.2" else 0.86)
    ax.set_xlabel(r"Windows per canary employee $k$"); ax.set_ylabel("Canary-employee AUC")
    ax.set_title(lab, loc="left", fontsize=9.5, pad=3)
    ax.legend(loc="upper left", ncol=1, handlelength=1.8, labelspacing=0.25, borderpad=0.4)
ax = fig.add_subplot(gs[2])
rows = [(r["corpus"], r.defense) for _, r in g4.iterrows()]
for i, (_, r) in enumerate(g4.iloc[::-1].iterrows()):
    name, col, mk = sty[r.defense]
    ax.plot([r.lo95, r.hi95], [i, i], color=col, lw=2.6, solid_capstyle="butt")
    ax.plot([r.lo95, r.hi95], [i, i], color=col, lw=0, marker="|", ms=9, mew=2)
    ax.plot(r.gap, i, color=col, marker=mk, ms=7.5, mec="black", mew=0.6, ls="")
ax.set_yticks(range(len(g4))); ax.set_yticklabels([f"{r['corpus']}  {sty[r.defense][0]}" for _, r in g4.iloc[::-1].iterrows()], fontsize=8.5)
ax.axvline(0.10, color="black", ls=":", lw=1.4); ax.set_xlim(0, 0.46); ax.set_ylim(-0.6, len(g4) - 0.4)
ax.set_xlabel(r"Gap  AUC$_{k=20}-$AUC$_{k=1}$ (95% interval)"); ax.grid(axis="y", visible=False)
ax.set_title("(c) Gap by detector", loc="left", fontsize=9.5, pad=3)
save(fig, "fig4_canary")

# ------------------------------------------------ Fig 5: mechanism (single column)
lo = num(tab("FIG4_LOCO"), ["n", "rel_gain"]); med = num(tab("FIG4_mediator"), ["insider_mean_maxshare", "insider_mean_adv"])
fig = plt.figure(figsize=(3.5, 5.6))
gs = fig.add_gridspec(2, 1, height_ratios=[1.0, 1.25], hspace=0.40)
ax = fig.add_subplot(gs[0]); corps = ["r4.2", "r5.2", "lanl"]; xl = ["r4.2", "r5.2", "LANL"]; w = 0.36; x = np.arange(3)
vi = [100 * lo[(lo.held_out == c) & (lo.mechanism == "i")].rel_gain.iloc[0] for c in corps]
vm = [100 * lo[(lo.held_out == c) & (lo.mechanism == "maxshare")].rel_gain.iloc[0] for c in corps]
b1 = ax.bar(x - w / 2, vi, w, color=NAVY, edgecolor="black", lw=0.8, label=r"Influence $I_u$")
b2 = ax.bar(x + w / 2, vm, w, color=CRIM, edgecolor="black", lw=0.8, label="Maximum leaf share")
for bars in (b1, b2):
    for b in bars: ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.5, f"{b.get_height():.0f}", ha="center", va="bottom", fontsize=9.5, fontweight="bold")
ax.set_xticks(x); ax.set_xticklabels([f"{t}\n(held out)" for t in xl]); ax.set_ylim(0, 100); ax.set_yticks([0, 20, 40, 60, 80])
ax.set_ylabel("Held-out error reduction (%)"); ax.grid(axis="x", visible=False)
ax.legend(loc="upper center", ncol=2, handlelength=1.2, columnspacing=1.0, handletextpad=0.5, borderpad=0.35)
ax.set_title("(a) Predicting employee leakage", loc="left", fontsize=9.5, pad=3)
ax = fig.add_subplot(gs[1]); cs = {"r4.2": (NAVY, "o", "r4.2"), "r5.2": (GREEN, "s", "r5.2"), "lanl": (CRIM, "^", "LANL")}
order = ["nb_r2reg", "sbb_s50", "sbb_s34", "sbb_s25"]; lab = {"nb_r2reg": "NB", "sbb_s50": "s50", "sbb_s34": "s34", "sbb_s25": "s25"}
for c in corps:
    d = med[(med.release == c) & med.defense.isin(order)].set_index("defense").loc[order]; col, mk, nm = cs[c]
    ax.plot(d.insider_mean_maxshare, d.insider_mean_adv, color=col, marker=mk, ms=7.5, label=nm)
d = med[(med.release == "lanl") & med.defense.isin(order)].set_index("defense").loc[order]
for o in order: ax.annotate(lab[o], (d.loc[o, "insider_mean_maxshare"], d.loc[o, "insider_mean_adv"]), xytext=(7, 5), textcoords="offset points", fontsize=9, color=CRIM)
ax.set_xlim(0.10, 0.62); ax.set_ylim(0, 3.7); ax.set_xlabel("Insiders' mean maximum leaf share"); ax.set_ylabel("Attack-score contrast")
ax.legend(loc="upper left", handlelength=1.6, labelspacing=0.25); ax.set_title("(b) Tightening the share cap", loc="left", fontsize=9.5, pad=3)
save(fig, "fig5_mechanism")

# ------------------------------------------------ Fig 6: matched-utility frontier (full width)
arm = num(tab("FIG5_arm_summary"), ["AP", "AUC"])
band = {"r4.2": (0.5914, 0.6284), "r5.2": (0.5811, 0.6174), "lanl": (0.0861, 0.0915)}
fam = [("Capacity", ["nbc_L4", "nbc_M200", "nbc_L4_M200"], NAVY, "s"), ("Positive caps", ["nb_r2reg_cap1", "nb_r2reg_cap2", "nb_r2reg_cap4"], ORNG, "D"),
       ("Rounds-matched", ["nbc_T50", "nbc_T75", "nbc_T100"], GREEN, "^"), ("Window count", None, PURP, "v"), ("Distinct employee", None, TEAL, "P")]
inert = {"ctb_c25", "ctb_c34", "ctb_d4", "ctb_d8"}
fig, axs = plt.subplots(1, 3, figsize=(7.16, 2.95), sharey=True, gridspec_kw={"wspace": 0.14})
for ax, (c, t) in zip(axs, [("r4.2", "CERT r4.2"), ("r5.2", "CERT r5.2"), ("lanl", "LANL")]):
    a = arm[arm.release == c].set_index("defense"); lo_, hi_ = band[c]
    ax.axvspan(lo_, hi_, color="#C9C9C9", alpha=0.65, lw=0, zorder=0)
    for nm, ks, col, mk in fam:
        if ks is None: ks = sorted([d for d in a.index if d.startswith("ctb_c" if nm == "Window count" else "ctb_d") and d not in inert])
        ks = [k for k in ks if k in a.index]; d = a.loc[ks].sort_values("AP")
        ax.plot(d.AP, d.AUC, color=col, marker=mk, ms=5.5, lw=1.4, alpha=0.95)
    for k_, mk_ in (("sbb_e4", "o"), ("sbb_s34", "o"), ("sbb_s25", "o")):
        if k_ in a.index:
            hollow = (k_ == "sbb_s25" and c != "lanl")
            ax.plot(a.loc[k_, "AP"], a.loc[k_, "AUC"], marker=mk_, ms=9, mfc="white" if hollow else CRIM, mec=CRIM, mew=2.0, ls="")
    ax.plot(a.loc["nb_r2reg", "AP"], a.loc["nb_r2reg", "AUC"], marker="*", ms=13, color="black", ls="")
    ax.set_title(t, fontsize=10, pad=3); ax.set_xlabel(r"Utility AP$_{\rm out}$"); ax.set_ylim(0.60, 1.0); ax.set_xlim(*{"r4.2": (0.45, 0.80), "r5.2": (0.52, 0.80), "lanl": (0.083, 0.128)}[c]); ax.set_xticks({"r4.2": [0.5, 0.6, 0.7], "r5.2": [0.6, 0.7], "lanl": [0.09, 0.10, 0.11, 0.12]}[c])
axs[0].set_ylabel("Insider AUC (leakage)")
h = [Line2D([], [], color="black", marker="*", ls="", ms=11, label="NB-r2reg (reference)")]
h += [Line2D([], [], color=col, marker=mk, ms=6, lw=1.4, label=nm) for nm, ks, col, mk in fam]
h += [Line2D([], [], color=CRIM, marker="o", ms=8, mfc=CRIM, ls="", label=r"SBB ($e$4, $s$34)"),
      Line2D([], [], color=CRIM, marker="o", ms=8, mfc="white", mew=2, ls="", label=r"SBB $s$25 (fails side condition)"),
      Patch(facecolor="#C9C9C9", edgecolor="none", label=r"0.80--0.85 AP$_{\rm ref}$")]
fig.legend(handles=h, loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.34), columnspacing=1.2, handletextpad=0.5)
save(fig, "fig6_frontier")
print("done")
