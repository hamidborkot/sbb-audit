
"""tifs_extra.py -- everything the original plan still needed (r6.2 boundary, E1 model families, capacity baselines, prevalence sweep,
meta-analysis, per-scenario recall, Detector E, dossier table, paper figures).  Pure helpers; heavy training goes through your core C."""
import re, hashlib
import numpy as np, pandas as pd
from scipy import stats
from sklearn.metrics import average_precision_score, roc_auc_score

VERSION = "tifs_extra_v1b"

# ------------------------------------------------------------------ sklearn model families + capacity baselines
def _slog(X): X = np.asarray(X, np.float64); return (np.sign(X) * np.log1p(np.abs(X))).astype(np.float32)
def _logit(p, eps=1e-3): p = np.asarray(p, np.float64); return np.log((p + eps) / (1 - p + eps))

class SkModel:
    """fit(X,y,emp) / decision_function(X) / predict_proba(X) wrapper so sklearn models run inside your LiRA games and detection_oof."""
    def __init__(self, kind, seed=0): self.kind, self.seed = kind, seed
    def fit(self, X, y, emp):
        from sklearn.preprocessing import StandardScaler
        Xs = _slog(X); self.sc_ = StandardScaler().fit(Xs); Z = self.sc_.transform(Xs); y = np.asarray(y).astype(int); self.const_ = None
        if y.sum() == 0 or y.sum() == len(y): self.const_ = -8.0; return self
        if self.kind == "rf":
            from sklearn.ensemble import RandomForestClassifier
            self.m_ = RandomForestClassifier(n_estimators=150, min_samples_leaf=3, max_features="sqrt", class_weight="balanced_subsample", n_jobs=-1, random_state=self.seed).fit(Z, y)
        elif self.kind == "lr":
            from sklearn.linear_model import LogisticRegression
            self.m_ = LogisticRegression(C=0.3, class_weight="balanced", max_iter=500).fit(Z, y)
        elif self.kind == "mlp":
            from sklearn.neural_network import MLPClassifier
            rng = np.random.default_rng(self.seed); pos = np.flatnonzero(y == 1); rep = int(np.clip((len(y) - len(pos)) / max(len(pos), 1) / 10, 1, 20))
            idx = np.r_[np.arange(len(y)), np.repeat(pos, rep - 1)] if rep > 1 else np.arange(len(y)); idx = idx[rng.permutation(len(idx))]
            self.m_ = MLPClassifier(hidden_layer_sizes=(64, 32), alpha=1e-3, max_iter=40, random_state=self.seed).fit(Z[idx], y[idx])
        else: raise ValueError(self.kind)
        return self
    def decision_function(self, X):
        if self.const_ is not None: return np.full(len(X), self.const_)
        Z = self.sc_.transform(_slog(X))
        return self.m_.decision_function(Z) if self.kind == "lr" else _logit(self.m_.predict_proba(Z)[:, 1])
    def predict_proba(self, X):
        p = 1 / (1 + np.exp(-np.clip(self.decision_function(X), -30, 30))); return np.column_stack([1 - p, p])

_NBC = re.compile(r"^nbc((?:_(?:L\d+|M\d+|lam\d+|T\d+|cap\d+))*)$")
def parse_nbc(name):
    m = _NBC.match(name)
    if not m: raise ValueError(f"bad capacity-baseline name {name!r}; grammar nbc[_L<leaves>][_M<min_leaf>][_lam<l2>][_T<rounds>][_cap<K>]")
    o = {}
    for tok in [t for t in m.group(1).split("_") if t]:
        k, v = re.match(r"([A-Za-z]+)(\d+)", tok).groups(); v = int(v)
        if k == "L": o["max_leaves"] = v
        elif k == "M": o["min_leaf"] = v
        elif k == "lam": o["lam"] = float(v)
        elif k == "T": o["rounds"] = v
        elif k == "cap": o["cap_k"] = v
    return o

def patch_make_fitter_extra(orig, base_getter):
    """Adds rf_base, lr_base, mlp_base and nbc_* capacity baselines (the R2REG booster with different leaves / min_leaf / lambda / rounds); delegates the rest."""
    import tifs_ecb as SB
    def make_fitter(name, *a, **k):
        name = str(name)
        if name in ("rf_base", "lr_base", "mlp_base"):
            kind = name.split("_")[0]
            def fit(Xx, yy, ee, mask, seed):
                idx = np.flatnonzero(mask); return SkModel(kind, seed).fit(Xx[idx], yy[idx], ee[idx])
            return fit
        if name.startswith("nbc"):
            track = bool(k.get("track", a[0] if a else False)); opts = parse_nbc(name)
            def fit(Xx, yy, ee, mask, seed):
                idx = np.flatnonzero(mask); kw = {kk: vv for kk, vv in dict(base_getter()).items() if kk in ("rounds", "lr", "max_leaves", "min_leaf", "lam", "n_bins", "pos_cap", "colsample")}
                kw.update(opts); return SB.ShareBoundedBooster(seed=seed, track=track, **kw).fit(Xx[idx], yy[idx], ee[idx])
            return fit
        return orig(name, *a, **k)
    return make_fitter

# ------------------------------------------------------------------ statistics
def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); adj = np.empty_like(p); run = 0.0
    for i, j in enumerate(o): run = max(run, min(1.0, p[j] * (len(p) - i))); adj[j] = run
    return adj

def g3_interp(ps, new_defs, base_defs, min_gain=0.03):
    """Gain = (insider-employee AUC of the baseline frontier interpolated at the new defense's AP_out) - (AUC of the new defense), per game seed."""
    rows = []
    for nd in new_defs:
        gains, skipped = [], 0
        for s in sorted(ps.game_seed.unique()):
            b = ps[(ps.game_seed == s) & ps.defense.isin(base_defs)][["AP_out", "insider_emp_auc"]].sort_values("AP_out", ascending=False); n = ps[(ps.game_seed == s) & (ps.defense == nd)]
            if n.empty or len(b) < 2: continue
            keep, best = [], np.inf
            for ap, au in b.itertuples(index=False):
                if au < best - 1e-12: keep.append((ap, au)); best = au
            f = np.array(sorted(keep)); ap, au = float(n.AP_out.iloc[0]), float(n.insider_emp_auc.iloc[0])
            if len(f) < 2 or ap < f[0, 0] or ap > f[-1, 0]: skipped += 1; continue
            gains.append(float(np.interp(ap, f[:, 0], f[:, 1])) - au)
        k = len(gains)
        if k < 2: rows.append(dict(defense=nd, seeds=k, skipped=skipped, gain=np.nan, gain_lo95=np.nan, p=np.nan, passes=False)); continue
        g = np.array(gains); sd = g.std(ddof=1); lo = g.mean() - stats.t.ppf(0.975, k - 1) * sd / np.sqrt(k); p = float(stats.ttest_1samp(g - min_gain, 0, alternative="greater").pvalue)
        rows.append(dict(defense=nd, seeds=k, skipped=skipped, gain=g.mean(), gain_lo95=lo, p=p, passes=bool(g.mean() >= min_gain and lo > 0)))
    return pd.DataFrame(rows)

def meta_stouffer(conf, p_col="p", gain_col="gain"):
    """Combine one-sided p-values of independent corpora per defense (Stouffer), then Holm across defenses."""
    rows = []
    for dn, g in conf.groupby("defense"):
        p = g[p_col].astype(float).clip(1e-12, 1 - 1e-12).dropna(); z = stats.norm.isf(p.to_numpy()); zc = z.sum() / np.sqrt(len(z)) if len(z) else np.nan
        rows.append(dict(defense=dn, corpora=len(z), mean_gain=g[gain_col].mean(), min_gain=g[gain_col].min(), z_combined=zc, p_combined=float(stats.norm.sf(zc)) if len(z) else np.nan,
                         corpora_passing=int(g["passes"].sum()) if "passes" in g else np.nan))
    out = pd.DataFrame(rows); ok = out.p_combined.notna()
    out.loc[ok, "p_holm"] = holm(out.loc[ok, "p_combined"]); return out

# ------------------------------------------------------------------ utility helpers
def recall_grid(y, s, fprs=(0.001, 0.005, 0.01, 0.02)):
    neg = s[y == 0]; pos = s[y == 1]; out = {}
    for f in fprs: out[f"recall_at_{f:g}_FPR"] = float((pos > np.quantile(neg, 1 - f)).mean()) if len(pos) else np.nan
    return out

def per_scenario_recall(y, s, scen, fpr=0.01):
    thr = np.quantile(s[y == 0], 1 - fpr); rows = []
    for sc in pd.unique(pd.Series(scen[y == 1]).dropna()):
        m = (y == 1) & (np.asarray(scen) == sc); rows.append(dict(scenario=sc, positives=int(m.sum()), recall=float((s[m] > thr).mean())))
    return pd.DataFrame(rows)

def load_scenarios(contract_csv, n_rows, y):
    head = pd.read_csv(contract_csv, nrows=3); cols = [c for c in head.columns if re.search(r"scen", c, re.I)]
    if not cols: return None
    s = pd.read_csv(contract_csv, usecols=[cols[0]])[cols[0]].to_numpy()
    return s if len(s) == n_rows else None

def mismatch_auc(g_target, g_shadow, y, emp, is_ins, llr_scores, employee_mean):
    g = dict(Ds=g_shadow["Ds"], dec_s=g_shadow["dec_s"], Dt=g_target["Dt"], dec_t=g_target["dec_t"]); llr, M = llr_scores(g, y, emp); S = employee_mean(llr, emp, len(is_ins)); IN = g["Dt"].astype(bool); es = np.flatnonzero(is_ins)
    return float(roc_auc_score(IN[:, es].ravel(), S[:, es].ravel()))

# ------------------------------------------------------------------ prevalence sweep
def subsample_prevalence(d, target_pi, seed=0, label=None):
    y = np.asarray(d["y"]).astype(int); emp = np.asarray(d["emp"]); n = len(y); n_emp_old = len(d["is_ins"]); rng = np.random.default_rng(seed)
    pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0); pi0 = len(pos) / n
    if target_pi >= pi0:
        neg_keep = rng.choice(neg, min(int(round(len(pos) * (1 - target_pi) / target_pi)), len(neg)), replace=False); pos_keep = pos
    else:
        pos_keep = rng.choice(pos, max(int(round(len(neg) * target_pi / (1 - target_pi))), 2), replace=False); neg_keep = neg
    keep = np.sort(np.r_[pos_keep, neg_keep]); ue, new = np.unique(emp[keep], return_inverse=True); ins = np.zeros(len(ue), bool); ins[np.unique(new[y[keep] == 1])] = True; out = {}
    for k, v in d.items():
        if k == "emp": out[k] = new
        elif k == "is_ins": out[k] = ins
        elif k == "y": out[k] = np.asarray(d["y"])[keep]
        elif isinstance(v, np.ndarray) and v.ndim >= 1 and len(v) == n: out[k] = v[keep]
        elif isinstance(v, np.ndarray) and v.ndim >= 1 and len(v) == n_emp_old: out[k] = v[ue]
        else: out[k] = v
    info = dict(d.get("info", {})); yy = out["y"]
    info.update(rows=int(len(yy)), positives=int(yy.sum()), employees=int(len(ue)), insider_employees=int(ins.sum()), prevalence=float(yy.mean()), sha256=hashlib.sha256(f"{label}-{target_pi}-{seed}".encode()).hexdigest())
    out["info"] = info; return out

# ------------------------------------------------------------------ Detector E (unfamiliar-PC features) from raw CERT logon.csv
def build_detector_e(logon_csv, windows, user_col, start_col, win_days=14, start_is_offset=None):
    lg = pd.read_csv(logon_csv, usecols=["date", "user", "pc", "activity"]); lg = lg[lg.activity.astype(str).str.lower().str.startswith("logon")].copy()
    lg["date"] = pd.to_datetime(lg["date"], errors="coerce"); lg = lg.dropna(subset=["date"]); lg["u"] = lg["user"].astype(str).str.upper().str.split("/").str[-1]
    day0 = lg["date"].min().normalize(); lg["day"] = (lg["date"].dt.normalize() - day0).dt.days; lg["hr"] = lg["date"].dt.hour
    first = lg.groupby(["u", "pc"])["day"].min().rename("first_day").reset_index(); lg = lg.merge(first, on=["u", "pc"]); lg["new"] = (lg["day"] == lg["first_day"]).astype(int); lg["ah"] = ((lg["hr"] < 7) | (lg["hr"] >= 19)).astype(int)
    w = windows[[user_col, start_col]].copy(); w["u"] = w[user_col].astype(str).str.upper().str.split("/").str[-1]; sv = w[start_col]
    if np.issubdtype(sv.dtype, np.number): w["s"] = sv.astype(int) if start_is_offset in (None, True) else (pd.to_datetime(sv) - day0).dt.days
    else: w["s"] = (pd.to_datetime(sv).dt.normalize() - day0).dt.days
    users = sorted(w.u.unique()); uix = {u: i for i, u in enumerate(users)}; nd = int(lg.day.max()) + 2; shape = (len(users), nd)
    def daily(vals): a = np.zeros(shape); m = lg.u.map(uix); ok = m.notna(); np.add.at(a, (m[ok].astype(int).to_numpy(), lg.day[ok].to_numpy()), vals[ok.to_numpy()]); return a
    newlog = daily(lg["new"].to_numpy(float)); newah = daily((lg["new"] * lg["ah"]).to_numpy(float))
    newpc = np.zeros(shape); fp = first[first.u.isin(uix)]; np.add.at(newpc, (fp.u.map(uix).astype(int).to_numpy(), fp.first_day.to_numpy()), 1.0)
    pcs = lg.groupby(["u", "day"])["pc"].nunique().reset_index(); dpc = np.zeros(shape); pcs = pcs[pcs.u.isin(uix)]; dpc[pcs.u.map(uix).astype(int).to_numpy(), pcs.day.to_numpy()] = pcs.pc.to_numpy()
    cs = lambda a: np.concatenate([np.zeros((a.shape[0], 1)), np.cumsum(a, 1)], 1)
    C1, C2, C3, C4 = cs(newlog), cs(newpc), cs(newah), cs(dpc); ui = w.u.map(uix).to_numpy(); s = w.s.to_numpy().clip(0, nd - 1); e = np.minimum(s + win_days, nd)
    F = np.stack([C1[ui, e] - C1[ui, s], C2[ui, e] - C2[ui, s], C3[ui, e] - C3[ui, s], C4[ui, e] - C4[ui, s]], 1); F[s < win_days] = 0.0
    matched = float(np.mean(np.isin(w.u, list(users)) & (w.s.to_numpy() >= 0)))
    return pd.DataFrame(F, columns=["E_new_pc_logons", "E_new_pcs", "E_new_pc_afterhours", "E_distinct_pc_days"]), matched

# ------------------------------------------------------------------ dossier + figures
def dossier(DATA, ceiling_fn=None, extra=None):
    rows = []
    for r, d in DATA.items():
        y, emp, ins = np.asarray(d["y"]), np.asarray(d["emp"]), np.asarray(d["is_ins"]); n = len(y); wpe = np.bincount(emp); posw = np.bincount(emp, weights=y)[ins]; pi = float(y.mean())
        rows.append(dict(release=r, windows=n, positives=int(y.sum()), employees=len(ins), insiders=int(ins.sum()), features=int(np.asarray(d["X"]).shape[1]), prevalence=pi,
                         windows_per_employee_median=float(np.median(wpe)), windows_per_employee_min=int(wpe.min()), positives_per_insider_mean=float(posw.mean()) if len(posw) else np.nan,
                         positives_per_insider_median=float(np.median(posw)) if len(posw) else np.nan, pooled_auc_ceiling=float(ceiling_fn(pi)) if ceiling_fn else 0.5 + (pi - pi * pi) / 2,
                         employee_audit_valid=bool(ins.sum() >= 50)))
    return pd.DataFrame(rows)

def _plt():
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; return plt

def fig_frontier(frs, path, highlight=("sbb_e4",)):
    plt = _plt(); n = len(frs); fig, axs = plt.subplots(1, n, figsize=(5.2 * n, 4.4), squeeze=False)
    for ax, (r, fr) in zip(axs[0], frs.items()):
        for _, x in fr.iterrows():
            fam = "SBB" if x.defense.startswith("sbb") else "capacity" if x.defense.startswith("nbc") else "cap/weight/clip" if x.defense.startswith("nb_r2reg_") else "R2REG" if x.defense == "nb_r2reg" else "base" if x.defense == "nb_base" else "other"
            col = {"SBB": "tab:red", "capacity": "tab:green", "cap/weight/clip": "tab:gray", "R2REG": "tab:blue", "base": "k", "other": "tab:orange"}[fam]
            ax.scatter(x.AP_out, x.insider_emp_auc, c=col, s=60 if x.defense in highlight else 28, marker="*" if x.defense in highlight else "o", label=fam)
            if x.defense in highlight or fam in ("R2REG", "base"): ax.annotate(x.defense, (x.AP_out, x.insider_emp_auc), fontsize=6)
        h, l = ax.get_legend_handles_labels(); u = dict(zip(l, h)); ax.legend(u.values(), u.keys(), fontsize=7); ax.set_title(r); ax.set_xlabel("utility: AP on held-out employees"); ax.set_ylabel("insider-employee membership AUC (lower = more private)"); ax.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(path, dpi=170); plt.close(fig)

def fig_dilution(tab, path):
    plt = _plt(); rels = list(tab.release.unique()); fig, ax = plt.subplots(figsize=(6.5, 4)); w = 0.35; x = np.arange(len(rels))
    pooled = [tab[tab.release == r].pooled_auc.mean() for r in rels]; ins = [tab[tab.release == r].insider_emp_auc.mean() for r in rels]; ceil = [tab[tab.release == r].ceiling.mean() for r in rels]
    ax.bar(x - w / 2, pooled, w, label="pooled AUC (standard audit)"); ax.bar(x + w / 2, ins, w, label="insider-employee AUC"); ax.scatter(x - w / 2, ceil, c="k", marker="_", s=300, label="benign-null ceiling")
    ax.axhline(.5, c="gray", ls=":"); ax.set_xticks(x); ax.set_xticklabels(rels); ax.set_ylim(.45, 1.02); ax.legend(fontsize=7); ax.set_ylabel("membership AUC"); fig.tight_layout(); fig.savefig(path, dpi=170); plt.close(fig)

def fig_release_heatmap(agg, path, defenses=None):
    plt = _plt(); rels = list(agg.release.unique()); fig, axs = plt.subplots(1, len(rels), figsize=(5.4 * len(rels), 3.6), squeeze=False)
    for ax, r in zip(axs[0], rels):
        p = agg[agg.release == r].pivot(index="defense", columns="policy", values="insider_emp_auc")
        if defenses: p = p.loc[[d for d in defenses if d in p.index]]
        ax.imshow(p.values, vmin=.5, vmax=1.0, cmap="viridis_r", aspect="auto"); ax.set_xticks(range(p.shape[1])); ax.set_xticklabels(p.columns, rotation=45, ha="right", fontsize=6); ax.set_yticks(range(p.shape[0])); ax.set_yticklabels(p.index, fontsize=6); ax.set_title(r)
        for i in range(p.shape[0]):
            for j in range(p.shape[1]): ax.text(j, i, f"{p.values[i, j]:.2f}", ha="center", va="center", fontsize=5, color="w")
    fig.tight_layout(); fig.savefig(path, dpi=170); plt.close(fig)

def fig_canary(grid, path, kind="L"):
    plt = _plt(); rels = list(grid.release.unique()); fig, axs = plt.subplots(1, len(rels), figsize=(5 * len(rels), 3.8), squeeze=False)
    for ax, r in zip(axs[0], rels):
        g = grid[(grid.release == r) & (grid.kind == kind)]
        for dn, gg in g.groupby("defense"):
            m = gg.groupby("k")["canary_emp_auc"].mean(); ax.plot(m.index, m.values, marker="o", label=dn)
        ax.set_xscale("log"); ax.set_xlabel("windows per canary employee k"); ax.set_ylabel("canary employee AUC"); ax.set_title(f"{r} ({kind})"); ax.legend(fontsize=6); ax.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(path, dpi=170); plt.close(fig)

def fig_mediator(med, path):
    plt = _plt(); rels = list(med.release.unique()); fig, axs = plt.subplots(1, len(rels), figsize=(4.6 * len(rels), 3.6), squeeze=False)
    for ax, r in zip(axs[0], rels):
        m = med[med.release == r]; ax.scatter(m.insider_mean_maxshare, m.insider_mean_adv, c="tab:red")
        for _, x in m.iterrows(): ax.annotate(x.defense, (x.insider_mean_maxshare, x.insider_mean_adv), fontsize=6)
        ax.set_yscale("log"); ax.set_xlabel("insider mean max share"); ax.set_ylabel("insider mean membership advantage"); ax.set_title(r); ax.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(path, dpi=170); plt.close(fig)

def lit_audit_template():
    cols = ["paper", "venue_year", "releases", "label_construction", "split", "scenario_coverage", "privacy_claim", "privacy_audit_unit", "audit_result_reported", "source_checked"]
    rows = [["Privacy-preserving UBA with FL+DP (PDPL/NCA-ECC)", "svedbergopen IJAIML 2026", "CERT v6.2-inspired synthetic corpus, 400 users", "to read", "hold-out + 5-seed CV", "15 archetypes", "FL + DP (eps 0.5..inf)", "pooled record-level MIA AUC (as reported)", "MIA AUC 0.486-0.505 at all budgets", "abstract only"],
            ["Proactive ITD: explainable AI + federated Laplace perturbation", "FAITH (futuretechsci)", "CERT 1,000 users + BETH", "to read", "to read", "to read", "input perturbation (Laplace), FL", "none found in abstract", "F1 0.88 CERT / 0.86 BETH", "abstract only"],
            ["SIEM-integrated prototype CERT + Balabit", "MDPI Electronics 2026", "CERT logon/device/http/email", "to read", "user/time-disjoint, identity-leakage mitigation stated", "to read", "none", "n/a", "PR-AUC 0.468 (device)", "abstract only"],
            ["PPFL for insider threat detection", "Springer 10.1007/978-3-032-30005-8_26", "to read", "to read", "to read", "to read", "to read", "to read", "to read", "TODO"],
            ["Privacy-aware FL ITD (ISFL-AE)", "IEEE 11352913", "to read", "to read", "to read", "to read", "to read", "to read", "to read", "TODO"],
            ["Le et al. (TIFS 2026)", "IEEE TIFS 2026", "to read", "to read", "to read", "to read", "to read", "to read", "to read", "TODO"]]
    return pd.DataFrame(rows, columns=cols)
