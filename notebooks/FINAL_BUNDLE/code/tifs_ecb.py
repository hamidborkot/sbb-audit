
"""tifs_ecb.py -- Share-Bounded Boosting (SBB): leaf-level employee-contribution constraint for boosted trees, plus analysis helpers.

A split is accepted only if, in both children, the absolute-gradient mass sum_i |g_i| of every employee u satisfies
   max_u share_u <= max_share          (share_u = sum_{i in leaf, e(i)=u} |g_i| / sum_{i in leaf} |g_i|)
   and/or  effective contributors  N_eff = (sum_u m_u)^2 / sum_u m_u^2 >= min_eff.
N_eff >= k implies max share <= 1/sqrt(k)  (sum of squared shares >= max share squared).
Rejected splits are banned for that leaf and the next-best split is tried.  fit() asserts the invariant.
Name grammar for the fitter patch:  sbb[_s<pct>][_e<K>][_bag<pct>][_cap<K>][_wt<alpha*10>]   e.g. sbb_e4, sbb_s25, sbb_s25_cap4, sbb_bag50
Base hyper-parameters come from your calibrated R2REG dict at call time (C.HB_R2).
"""
import re
import numpy as np, pandas as pd
from scipy.special import expit
from scipy import stats

VERSION = "tifs_ecb_v1b"

def _cap_positive_windows(y, emp, k, rng):
    idx = np.arange(len(y)); pos = idx[y == 1]; neg = idx[y == 0]
    if len(pos) == 0: return neg
    pos = pos[rng.permutation(len(pos))]; pos = pos[np.argsort(emp[pos], kind="stable")]; e = emp[pos]
    first = np.r_[0, np.flatnonzero(np.diff(e)) + 1]; rank = np.arange(len(pos)) - np.repeat(first, np.diff(np.r_[first, len(pos)]))
    return np.sort(np.r_[neg, pos[rank < k]])

class ShareBoundedBooster:
    def __init__(self, rounds=200, lr=0.1, max_leaves=8, min_leaf=100, lam=10.0, n_bins=255, pos_cap=50.0, colsample=1.0, cap_k=None, wt_alpha=None,
                 max_share=None, min_eff=None, emp_bag=None, retry=6, seed=0, track=False):
        self.rounds, self.lr, self.max_leaves, self.min_leaf, self.lam, self.n_bins = rounds, lr, max_leaves, min_leaf, lam, n_bins
        self.pos_cap, self.colsample, self.cap_k, self.wt_alpha = pos_cap, colsample, cap_k, wt_alpha
        self.max_share, self.min_eff, self.emp_bag, self.retry, self.seed, self.track = max_share, min_eff, emp_bag, retry, seed, track

    def _bin(self, X):
        return np.stack([np.searchsorted(e, X[:, j], side="right") for j, e in enumerate(self.edges_)], 1).astype(np.uint8)

    def _route(self, splits, Xb):
        node = np.zeros(len(Xb), np.int16)
        for L, f, b, R in splits: node[(node == L) & (Xb[:, f] > b)] = R
        return node

    def _grow(self, Xt, g, h, cols, rows_a, ei, U):
        Xa, ga, ha, ea = (Xt, g, h, ei) if rows_a is None else (Xt[rows_a], g[rows_a], h[rows_a], ei[rows_a])
        du, nb, lam, minleaf = Xa.shape[1], self.n_bins, self.lam, self.min_leaf; n = len(ga); off = (np.arange(du) * nb)[None, :]; absg = np.abs(ga)
        constrained = self.max_share is not None or self.min_eff is not None
        def hist(rows):
            flat = (Xa[rows].astype(np.intp) + off).ravel()
            return (np.bincount(flat, np.repeat(ga[rows], du), du * nb).reshape(du, nb), np.bincount(flat, np.repeat(ha[rows], du), du * nb).reshape(du, nb),
                    np.bincount(flat, None, du * nb).reshape(du, nb))
        def best(G, H, C, banned):
            Gt, Ht, Ct = G[0].sum(), H[0].sum(), C[0].sum()
            GL, HL, CL = np.cumsum(G, 1)[:, :-1], np.cumsum(H, 1)[:, :-1], np.cumsum(C, 1)[:, :-1]
            ok = (CL >= minleaf) & ((Ct - CL) >= minleaf)
            gain = np.where(ok, GL * GL / (HL + lam) + (Gt - GL) ** 2 / (Ht - HL + lam) - Gt * Gt / (Ht + lam), -np.inf)
            for (f, b) in banned: gain[f, b] = -np.inf
            j = int(np.argmax(gain)); f, b = divmod(j, nb - 1); return float(gain[f, b]), f, b
        def share_ok(rows):
            m = np.bincount(ea[rows], weights=absg[rows], minlength=U); tot = m.sum()
            if tot <= 0: return True, 0.0
            s = float(m.max() / tot); neff = float(tot * tot / (m * m).sum())
            return ((self.max_share is None or s <= self.max_share + 1e-12) and (self.min_eff is None or neff >= self.min_eff - 1e-9)), s
        rows0 = np.arange(n); G, H, C = hist(rows0); leaves = {0: dict(rows=rows0, G=G, H=H, C=C, banned=set(), tries=0, best=best(G, H, C, set()))}; splits = []; worst = 0.0
        while len(leaves) < self.max_leaves:
            L = max(leaves, key=lambda k: leaves[k]["best"][0]); info = leaves[L]; gain, f, b = info["best"]
            if not np.isfinite(gain) or gain <= 1e-9: break
            rows = info["rows"]; left = Xa[rows, f] <= b; rl, rr = rows[left], rows[~left]
            if constrained:
                okl, sl = share_ok(rl); okr, sr = share_ok(rr)
                if not (okl and okr):
                    info["banned"].add((f, b)); info["tries"] += 1
                    info["best"] = (-np.inf, 0, 0) if info["tries"] > self.retry else best(info["G"], info["H"], info["C"], info["banned"]); continue
                worst = max(worst, sl, sr)
            R = len(leaves)
            if len(rl) <= len(rr): Gl, Hl, Cl = hist(rl); Gr, Hr, Cr = info["G"] - Gl, info["H"] - Hl, info["C"] - Cl
            else: Gr, Hr, Cr = hist(rr); Gl, Hl, Cl = info["G"] - Gr, info["H"] - Hr, info["C"] - Cr
            leaves[L] = dict(rows=rl, G=Gl, H=Hl, C=Cl, banned=set(), tries=0, best=best(Gl, Hl, Cl, set()))
            leaves[R] = dict(rows=rr, G=Gr, H=Hr, C=Cr, banned=set(), tries=0, best=best(Gr, Hr, Cr, set()))
            splits.append((L, int(cols[f]), int(b), R))
        nl = len(leaves)
        return splits, np.array([leaves[k]["G"][0].sum() for k in range(nl)]), np.array([leaves[k]["H"][0].sum() for k in range(nl)]), worst

    def fit(self, X, y, emp):
        rng = np.random.default_rng(self.seed); X = np.asarray(X, np.float32); y = np.asarray(y).astype(np.int8); emp = np.asarray(emp)
        if self.cap_k is not None: keep = _cap_positive_windows(y, emp, self.cap_k, rng); X, y, emp = X[keep], y[keep], emp[keep]
        n, d = X.shape; ue, ei = np.unique(emp, return_inverse=True); U = len(ue); self.ue_, self.ei_ = ue, ei
        pos = int(y.sum()); neg = n - pos; w = np.where(y == 1, min(self.pos_cap, neg / max(pos, 1)), 1.0)
        if self.wt_alpha and pos:
            m = y == 1; npos_u = np.bincount(ei, weights=m.astype(float), minlength=U); fac = np.ones(n); fac[m] = npos_u[ei[m]] ** (-self.wt_alpha); fac[m] *= m.sum() / fac[m].sum(); w = w * fac
        samp = X if n <= 200000 else X[rng.choice(n, 200000, replace=False)]; qs = np.linspace(0, 1, self.n_bins + 1)[1:-1]
        self.edges_ = [np.unique(np.quantile(samp[:, j], qs)) for j in range(d)]; Xb = self._bin(X)
        self.F0_ = float(np.log(max(w[y == 1].sum(), 1e-9) / max(w[y == 0].sum(), 1e-9))) if pos else -8.0; F = np.full(n, self.F0_)
        self.trees_, self.max_leaf_share_ = [], 0.0; self.tr_ = dict(node=[], g=[], h=[]) if self.track else None; du = max(1, int(round(self.colsample * d)))
        for t in range(self.rounds):
            p = expit(F); g = w * (p - y); h = w * p * (1 - p); rows_a = None
            if self.emp_bag is not None and self.emp_bag < 1.0:
                on = rng.random(U) < self.emp_bag
                if not on.any(): on[rng.integers(U)] = True
                act = on[ei]; rows_a = np.flatnonzero(act); g = np.where(act, g, 0.0); h = np.where(act, h, 0.0)
            cols = np.arange(d) if du >= d else np.sort(rng.choice(d, du, replace=False)); Xt = Xb if du >= d else np.ascontiguousarray(Xb[:, cols])
            splits, Gl, Hl, worst = self._grow(Xt, g, h, cols, rows_a, ei, U); node = self._route(splits, Xb); F = F + (-self.lr * Gl / (Hl + self.lam))[node]
            self.max_leaf_share_ = max(self.max_leaf_share_, worst); self.trees_.append((splits, -self.lr * Gl / (Hl + self.lam)))
            if self.track: self.tr_["node"].append(node.astype(np.int8)); self.tr_["g"].append(g.astype(np.float32)); self.tr_["h"].append(h.astype(np.float32))
        if self.max_share is not None and self.max_leaf_share_ > self.max_share + 1e-9: raise RuntimeError(f"share constraint violated: {self.max_leaf_share_:.4f} > {self.max_share}")
        return self

    def decision_function(self, X):
        Xb = self._bin(np.asarray(X, np.float32)); F = np.full(len(Xb), self.F0_)
        for splits, v in self.trees_: F = F + v[self._route(splits, Xb)]
        return F

    def predict_proba(self, X):
        p = expit(self.decision_function(X)); return np.column_stack([1 - p, p])

    def influence(self, n_emp):
        if not self.track: raise RuntimeError("fit with track=True")
        U, ei = len(self.ue_), self.ei_; L = self.max_leaves; n = len(ei)
        I = np.zeros(U); ms = np.zeros(U); ecisum = np.zeros(U); mass = np.zeros(U); struct = np.zeros(U); cnt_u = np.bincount(ei, minlength=U).astype(float)
        for node, g, h in zip(self.tr_["node"], self.tr_["g"], self.tr_["h"]):
            key = ei * L + node.astype(np.int64)
            Gu = np.bincount(key, g.astype(np.float64), U * L).reshape(U, L); Hl = np.bincount(key, h.astype(np.float64), U * L).reshape(U, L).sum(0)
            absG = np.abs(Gu); tot = absG.sum(0); I += (absG / (Hl + self.lam)).sum(1)
            share = np.divide(absG, tot, out=np.zeros_like(absG), where=tot > 0); ms = np.maximum(ms, share.max(1))
            eci = np.divide((Gu ** 2).sum(0), tot ** 2, out=np.zeros(L), where=tot > 0); ecisum += (absG * eci[None, :]).sum(1); mass += absG.sum(1)
            leaf_n = np.bincount(node.astype(np.int64), minlength=L).astype(float) / n; ucount = np.bincount(key, minlength=U * L).reshape(U, L); struct += (ucount * leaf_n[None, :]).sum(1) / np.maximum(cnt_u, 1)
        out = {k: np.full(n_emp, np.nan) for k in ("I", "maxshare", "eci", "struct")}
        out["I"][self.ue_] = I; out["maxshare"][self.ue_] = ms; out["eci"][self.ue_] = np.divide(ecisum, mass, out=np.zeros(U), where=mass > 0); out["struct"][self.ue_] = struct / len(self.tr_["node"])
        return out

# ------------------------------------------------------------------ fitter patch
_PAT = re.compile(r"^sbb((?:_(?:s\d+|e\d+|bag\d+|cap\d+|wt\d+))*)$")
def parse_name(name):
    m = _PAT.match(name)
    if not m: raise ValueError(f"bad SBB name {name!r}; grammar sbb[_s<pct>][_e<K>][_bag<pct>][_cap<K>][_wt<alpha*10>]")
    o = {}
    for tok in [t for t in m.group(1).split("_") if t]:
        kind, val = re.match(r"([a-z]+)(\d+)", tok).groups(); val = int(val)
        if kind == "s": o["max_share"] = val / 100.0
        elif kind == "e": o["min_eff"] = float(val)
        elif kind == "bag": o["emp_bag"] = val / 100.0
        elif kind == "cap": o["cap_k"] = val
        elif kind == "wt": o["wt_alpha"] = val / 10.0
    return o

def patch_make_fitter(orig, base_getter):
    """Return a make_fitter that also understands SBB names; everything else is delegated to the original."""
    def make_fitter(name, *a, **k):
        if not str(name).startswith("sbb"): return orig(name, *a, **k)
        track = bool(k.get("track", a[0] if a else False)); opts = parse_name(name)
        def fit(X, y, emp, mask, seed):
            idx = np.flatnonzero(mask); kw = {kk: vv for kk, vv in dict(base_getter()).items() if kk in ("rounds", "lr", "max_leaves", "min_leaf", "lam", "n_bins", "pos_cap", "colsample")}
            kw.update(opts); return ShareBoundedBooster(seed=seed, track=track, **kw).fit(X[idx], y[idx], emp[idx])
        return fit
    return make_fitter

# ------------------------------------------------------------------ analysis helpers
def low_fpr_table(g, y, emp, is_ins, llr_scores, employee_mean, fprs=(0.01, 0.001)):
    """Employee-level attack with the threshold calibrated on OUT ordinary employees; TPR measured on IN insiders. resolved = >=10 expected false positives."""
    n_emp = len(is_ins); llr, M = llr_scores(g, y, emp); S = employee_mean(llr, emp, n_emp); IN = g["Dt"].astype(bool); ordn = ~is_ins; rows = []
    for fpr in fprs:
        tp, fo, nout = [], [], []
        for t in range(S.shape[0]):
            neg = S[t][(~IN[t]) & ordn]; thr = np.quantile(neg, 1 - fpr); tp.append(float((S[t][IN[t] & is_ins] > thr).mean())); fo.append(float((S[t][IN[t] & ordn] > thr).mean())); nout.append(len(neg))
        rows.append(dict(target_fpr=fpr, tpr_insiders_IN=float(np.mean(tp)), rate_ordinary_IN=float(np.mean(fo)), n_out_ordinary=float(np.mean(nout)), resolved=bool(np.mean(nout) * fpr >= 10)))
    return pd.DataFrame(rows)

def per_seed(long, release=None):
    need = {"defense", "game_seed", "scope", "metric", "value"}
    if not need <= set(long.columns): raise KeyError(f"long table lacks {sorted(need - set(long.columns))}; has {list(long.columns)}")
    d = long if release is None or "release" not in long else long[long.release == release]
    ap = d[(d.scope == "utility_AP_out_employees") & (d.metric == "mean")].set_index(["defense", "game_seed"])["value"].rename("AP_out")
    au = d[(d.scope == "insider_employees_meanLLR") & (d.metric == "auc")].set_index(["defense", "game_seed"])["value"].rename("insider_emp_auc")
    if ap.empty or au.empty: raise KeyError(f"scopes found: {sorted(d.scope.unique())}")
    return pd.concat([ap, au], axis=1).reset_index()

def g3_paired(ps, new_defs, baseline_defs, tol_ap=0.02, min_gain=0.03):
    mean = ps.groupby("defense")[["AP_out", "insider_emp_auc"]].mean(); rows = []
    for nd in new_defs:
        if nd not in mean.index: continue
        cand = [b for b in baseline_defs if b in mean.index and abs(mean.loc[b, "AP_out"] - mean.loc[nd, "AP_out"]) <= tol_ap]
        if not cand: rows.append(dict(defense=nd, AP_out=mean.loc[nd, "AP_out"], insider_emp_auc=mean.loc[nd, "insider_emp_auc"], matched_baseline=None, gain=np.nan, gain_lo95=np.nan, passes=False)); continue
        b = min(cand, key=lambda x: mean.loc[x, "insider_emp_auc"]); a = ps[ps.defense == nd].set_index("game_seed")["insider_emp_auc"]; c = ps[ps.defense == b].set_index("game_seed")["insider_emp_auc"]
        diff = (c - a).dropna(); n = len(diff); gain = float(diff.mean()); sd = float(diff.std(ddof=1)) if n > 1 else np.nan
        lo = gain - stats.t.ppf(0.975, n - 1) * sd / np.sqrt(n) if n > 1 else np.nan
        rows.append(dict(defense=nd, AP_out=mean.loc[nd, "AP_out"], insider_emp_auc=mean.loc[nd, "insider_emp_auc"], matched_baseline=b, base_AP_out=mean.loc[b, "AP_out"],
                         base_insider_emp_auc=mean.loc[b, "insider_emp_auc"], gain=gain, gain_lo95=float(lo), seeds=n, passes=bool(gain >= min_gain and lo > 0)))
    return pd.DataFrame(rows)

def pareto_flags(ps):
    m = ps.groupby("defense")[["AP_out", "insider_emp_auc"]].mean().reset_index(); flags = []
    for i, r in m.iterrows():
        dom = ((m.AP_out >= r.AP_out - 1e-12) & (m.insider_emp_auc <= r.insider_emp_auc + 1e-12) & ((m.AP_out > r.AP_out + 1e-12) | (m.insider_emp_auc < r.insider_emp_auc - 1e-12))).any(); flags.append(not dom)
    m["on_pareto_front"] = flags; return m.sort_values("insider_emp_auc")
