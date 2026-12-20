
"""tifs_final.py -- plan-completion add-ons that read ONLY files on disk (saved membership games + contract CSVs). Independent of the internals of tifs2/tifs3 core.
  find_game / load_game        : locate a saved game npz (keys Ds, Dt, dec_s, dec_t [, infl_*])
  prop1_table                  : cohort decomposition of pooled TPR-FPR at the pooled 1% threshold (Proposition 1 check)
  mismatched_audit             : adaptive attacker whose shadows were trained WITHOUT the defense (E6)
  shadow_ablation              : attack strength vs number of shadows K' <= K (E6/E10)
  hat_leverage / leverage_covariate : model-free leverage x residual^2 covariate per employee (E4; the competitor predictor in the literature)
  nested_r2 / mech_regression  : nested-R2 table and DeltaR2 of the focus variable with employee-block bootstrap (E4)
"""
import json
from pathlib import Path
import numpy as np, pandas as pd
from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score

def find_game(project, release, defense, seed, unit="employee", tag=""):
    res = Path(project) / "results"; name = f"{defense}_{unit}_s{seed}{tag}.npz"
    for root in ("tifs3_runs", "tifs2_runs"):
        p = res / root / release / "lira" / "games" / name
        if p.exists(): return p
    hits = sorted(res.glob(f"*/{release}/lira/games/{name}"))
    if hits: return hits[0]
    raise FileNotFoundError(f"game file {name} not found under {res}/<run>/{release}/lira/games/")

def load_game(project, release, defense, seed, unit="employee", tag=""):
    z = np.load(find_game(project, release, defense, seed, unit, tag), allow_pickle=False); g = {k: z[k] for k in z.files}
    for k in ("Ds", "Dt", "dec_s", "dec_t"):
        if k not in g: raise KeyError(f"game is missing '{k}'; found {sorted(g)}")
    return g

def _members(g, y, emp):
    win = g["Ds"].shape[1] == len(y); return (g["Ds"], g["Dt"]) if win else (g["Ds"][:, emp], g["Dt"][:, emp])

def llr_scores(g, y, emp):
    sgn = (2 * y.astype(np.float32) - 1)[None, :]; st_s, st_t = g["dec_s"] * sgn, g["dec_t"] * sgn
    Din, M = _members(g, y, emp); Dout = ~Din.astype(bool); Din = Din.astype(bool); K = st_s.shape[0]
    mu_in = (st_s * Din).sum(0) / np.maximum(Din.sum(0), 1); mu_out = (st_s * Dout).sum(0) / np.maximum(Dout.sum(0), 1)
    res = np.where(Din, st_s - mu_in, st_s - mu_out); half = max(K // 2, 2)
    sd = np.array([max(float(res[:, y == c].std()) * np.sqrt(half / (half - 1)), 1e-3) if (y == c).any() else 1.0 for c in (0, 1)])[y]
    return ((st_t - mu_out) ** 2 - (st_t - mu_in) ** 2) / (2 * sd ** 2), M.astype(bool)

def employee_mean(llr, emp, n_emp):
    cnt = np.maximum(np.bincount(emp, minlength=n_emp), 1).astype(float)
    return np.stack([np.bincount(emp, weights=llr[t], minlength=n_emp) / cnt for t in range(llr.shape[0])])

def _auc(s, m): return float(roc_auc_score(m, s)) if 0 < m.sum() < len(m) else np.nan
def _tpr(s, m, fpr=0.01):
    o = s[~m]; return float((s[m] > np.quantile(o, 1 - fpr)).mean()) if m.any() and len(o) else np.nan

def _boot_auc(s, m, e, B, seed):
    rng = np.random.default_rng(seed); ue = np.unique(e); order = np.argsort(e, kind="stable"); st = np.searchsorted(e[order], ue); en = np.r_[st[1:], len(e)]; v = []
    for _ in range(B):
        pick = rng.integers(0, len(ue), len(ue)); ix = order[np.concatenate([np.arange(st[p], en[p]) for p in pick])]; a = _auc(s[ix], m[ix])
        if np.isfinite(a): v.append(a)
    return (float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))) if len(v) > 20 else (np.nan, np.nan)

# ---------------------------------------------------------------- Proposition 1
COHORTS = ("ordinary_benign", "insider_benign", "insider_positive")
def prop1_table(g, y, emp, is_ins, fpr=0.01):
    """TPR_pool - FPR_pool at the pooled threshold equals sum_c (w_c^IN TPR_c - w_c^OUT FPR_c) exactly; with common weights it is Prop. 1 (balanced designs)."""
    llr, M = llr_scores(g, y, emp); coh = np.where(y == 1, 2, np.where(is_ins[emp], 1, 0)); acc = {c: np.zeros(4) for c in range(3)}  # n_in, n_out, hit_in, hit_out
    for t in range(llr.shape[0]):
        tau = np.quantile(llr[t][~M[t]], 1 - fpr); hit = llr[t] > tau
        for c in range(3):
            i, o = M[t] & (coh == c), (~M[t]) & (coh == c); acc[c] += [i.sum(), o.sum(), hit[i].sum(), hit[o].sum()]
    n_in, n_out = sum(a[0] for a in acc.values()), sum(a[1] for a in acc.values()); rows = []
    for c in range(3):
        a = acc[c]; w_in, w_out = a[0] / n_in, a[1] / n_out; tpr, fp = a[2] / max(a[0], 1), a[3] / max(a[1], 1)
        rows.append(dict(cohort=COHORTS[c], share_windows=(w_in + w_out) / 2, TPR=tpr, FPR=fp, contribution_exact=w_in * tpr - w_out * fp, contribution_common_weights=(w_in + w_out) / 2 * (tpr - fp)))
    df = pd.DataFrame(rows); pooled = sum(a[2] for a in acc.values()) / n_in - sum(a[3] for a in acc.values()) / n_out
    summ = dict(pooled_excess_TPR_minus_FPR=float(pooled), sum_exact=float(df.contribution_exact.sum()), sum_common=float(df.contribution_common_weights.sum()),
                identity_residual=float(abs(pooled - df.contribution_exact.sum())), common_weight_residual=float(abs(pooled - df.contribution_common_weights.sum())))
    return df, summ

# ---------------------------------------------------------------- adaptive attacks
def _employee_scope(g, llr, y, emp, is_ins, B, seed):
    n_emp = len(is_ins); S = employee_mean(llr, emp, n_emp); es = np.flatnonzero(is_ins); IN = g["Dt"].astype(bool)
    s, m, e = S[:, es].ravel(), IN[:, es].ravel(), np.tile(es, S.shape[0]); lo, hi = _boot_auc(s, m, e, B, seed) if B else (np.nan, np.nan)
    return dict(insider_emp_auc=_auc(s, m), ci_lo=lo, ci_hi=hi, insider_emp_tpr1=_tpr(s, m), n_insiders=int(len(es)))

def mismatched_audit(g_shadow, g_target, y, emp, is_ins, B=200, seed=0):
    """Shadows from one training regime (e.g. undefended), targets from another (defended)."""
    g = dict(Ds=g_shadow["Ds"], dec_s=g_shadow["dec_s"], Dt=g_target["Dt"], dec_t=g_target["dec_t"]); llr, M = llr_scores(g, y, emp)
    out = _employee_scope(g, llr, y, emp, is_ins, B, seed); pos = np.flatnonzero(y == 1); out["insider_window_auc"] = _auc(llr[:, pos].ravel(), M[:, pos].ravel()); return out

def shadow_ablation(g, y, emp, is_ins, Ks=(4, 8, 12), B=200, seed=0):
    rows = []
    for k in Ks:
        if k > g["dec_s"].shape[0]: continue
        g2 = dict(g, Ds=g["Ds"][:k], dec_s=g["dec_s"][:k]); llr, M = llr_scores(g2, y, emp); rows.append(dict(shadows=k, **_employee_scope(g2, llr, y, emp, is_ins, B, seed)))
    return pd.DataFrame(rows)

# ---------------------------------------------------------------- E4 covariates and regression
def hat_leverage(X, lam=1.0):
    Z = np.sign(X) * np.log1p(np.abs(X)); Z = (Z - Z.mean(0)) / (Z.std(0) + 1e-9); A = Z.T @ Z + lam * np.eye(Z.shape[1]); Ai = np.linalg.inv(A)
    return np.einsum("ij,jk,ik->i", Z, Ai, Z)

def leverage_covariate(g, X, y, emp, n_emp):
    """lev_u = mean over IN target models and windows of hat_ii * (p_i - y_i)^2 (hat from a ridge fit on all windows; residual from the target model)."""
    h = hat_leverage(X); IN = g["Dt"].astype(bool); r2 = (expit(g["dec_t"].astype(np.float64)) - y[None, :]) ** 2; inw = IN[:, emp]; num = np.zeros(n_emp); den = np.zeros(n_emp)
    for t in range(IN.shape[0]):
        w = inw[t].astype(float); num += np.bincount(emp, weights=h * r2[t] * w, minlength=n_emp); den += np.bincount(emp, weights=w, minlength=n_emp)
    return num / np.maximum(den, 1)

def _z(a): a = np.asarray(a, float); s = a.std(); return (a - a.mean()) / (s if s > 0 else 1.0)
def _r2(Y, Z):
    A = np.column_stack([np.ones(len(Y)), Z]) if Z.size else np.ones((len(Y), 1)); beta = np.linalg.lstsq(A, Y, rcond=None)[0]; res = Y - A @ beta
    return 1 - res.var() / max(Y.var(), 1e-12), res

def prep(df):
    d = df.copy(); d["pos_win"] = np.log1p(d["pos_win"]);
    for c in ("I", "lev"):
        if c in d: d[c] = np.log1p(d[c].clip(lower=0))
    return d.replace([np.inf, -np.inf], np.nan).dropna()

def nested_r2(df, blocks):
    """blocks: ordered dict name -> list of columns added cumulatively. Returns cumulative R2 and the increment of each block."""
    d = prep(df); Y = _z(d["adv"]); cols = []; rows = []; prev = 0.0
    for name, add in blocks.items():
        cols += list(add); r2, _ = _r2(Y, np.column_stack([_z(d[c]) for c in cols])); rows.append(dict(block=name, cumulative_R2=r2, increment=r2 - prev, n=len(d))); prev = r2
    return pd.DataFrame(rows)

def mech_regression(df, focus, controls, B=200, seed=0):
    d = prep(df); Y = _z(d["adv"]); Zc = np.column_stack([_z(d[c]) for c in controls]); f = _z(d[focus])
    def stats(ix):
        r0, ry = _r2(Y[ix], Zc[ix]); r1, _ = _r2(Y[ix], np.column_stack([Zc[ix], f[ix]])); _, rf = _r2(f[ix], Zc[ix]); return r1 - r0, spearmanr(ry, rf)[0], r0, r1
    pt = stats(np.arange(len(d))); rng = np.random.default_rng(seed); bs = np.array([stats(rng.integers(0, len(d), len(d)))[:2] for _ in range(B)])
    return dict(n=int(len(d)), focus=focus, controls="+".join(controls), R2_controls=pt[2], R2_full=pt[3], delta_R2=pt[0], delta_lo=float(np.percentile(bs[:, 0], 2.5)), delta_hi=float(np.percentile(bs[:, 0], 97.5)),
                partial_spearman=pt[1], ps_lo=float(np.nanpercentile(bs[:, 1], 2.5)), ps_hi=float(np.nanpercentile(bs[:, 1], 97.5)))
