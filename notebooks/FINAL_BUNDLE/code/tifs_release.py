
"""tifs_release.py -- RELEASE-POLICY audit: what does the deployed detector actually reveal?
Standard membership-inference audits give the attacker the full score.  Deployed detectors usually release alerts (or coarse risk tiers).  This module
re-audits SAVED games (no retraining) under four release policies, with the attacker adapted to the policy:
  scores            : full score released (standard audit)
  clamp@a           : score capped at the benign (1-a) quantile  -> everything above the cap is indistinguishable
  alerts@a          : 1[score >= benign (1-a) quantile]          -> alert / no alert
  tiers@a1,a2,..    : number of benign-quantile thresholds exceeded -> coarse risk tiers
Thresholds are calibrated per model on its OUT-employee benign windows (a held-out calibration population); the attacker calibrates the same rule on each shadow's
OUT benign windows (policy-aware attacker).  Two attackers are run on the released values and the stronger is reported:
  A1 LiRA-Gaussian per window on the released values (window-specific shadow statistics), A2 pooled categorical LLR P(level|IN,class)/P(level|OUT,class).
Utility is measured at the policy's own alert operating point (recall at benign FPR a) and by AP on OUT employees using released values (ties allowed).
Window-level identity: under alerts-only release the window-level membership advantage equals P(alert|IN)-P(alert|OUT), i.e. the train-test gap in alert probability.
"""
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score, average_precision_score

def _members(g, y, emp):
    win = g["Ds"].shape[1] == len(y); Ds, Dt = g["Ds"].astype(bool), g["Dt"].astype(bool)
    return (Ds, Dt) if win else (Ds[:, emp], Dt[:, emp])

def _llr(dec_s, dec_t, Din, Mt, y):
    sgn = (2 * y.astype(np.float32) - 1)[None, :]; st_s, st_t = dec_s * sgn, dec_t * sgn; Dout = ~Din; K = st_s.shape[0]
    mu_in = (st_s * Din).sum(0) / np.maximum(Din.sum(0), 1); mu_out = (st_s * Dout).sum(0) / np.maximum(Dout.sum(0), 1); res = np.where(Din, st_s - mu_in, st_s - mu_out); half = max(K // 2, 2)
    sd = np.array([max(float(res[:, y == c].std()) * np.sqrt(half / (half - 1)), 1e-3) if (y == c).any() else 1.0 for c in (0, 1)])[y]
    return ((st_t - mu_out) ** 2 - (st_t - mu_in) ** 2) / (2 * sd ** 2)

def thresholds(dec, y, in_mask, alphas):
    """per-model thresholds: benign OUT-window quantiles. dec (M,N); in_mask (M,N) True where the window's employee is IN training."""
    out = np.zeros((dec.shape[0], len(alphas)))
    for m in range(dec.shape[0]):
        pool = dec[m][(~in_mask[m]) & (y == 0)]; out[m] = np.quantile(pool, [1 - a for a in alphas])
    return out

def release(dec, thr, policy):
    """dec (M,N), thr (M,len(alphas)) sorted by decreasing alpha (loosest threshold first)."""
    if policy == "scores": return dec.copy()
    if policy == "clamp": return np.minimum(dec, thr[:, [0]])
    if policy == "alerts": return (dec >= thr[:, [0]]).astype(np.float32)
    if policy == "tiers": return (dec[:, :, None] >= thr[:, None, :]).sum(2).astype(np.float32)
    raise ValueError(policy)

def _pooled_llr(rs, rt, Din_s, y, eps=1.0):
    """A2: class-conditional pooled histograms of released levels from shadows -> per-window LLR for targets."""
    lv = np.unique(np.concatenate([np.unique(rs), np.unique(rt)])) if len(np.unique(rs)) < 12 else None
    if lv is None: return None
    out = np.zeros(rt.shape, np.float64)
    for c in (0, 1):
        sel = y == c
        if not sel.any(): continue
        for lvl in lv:
            pin = ((rs[:, sel] == lvl) & Din_s[:, sel]).sum() + eps; pout = ((rs[:, sel] == lvl) & ~Din_s[:, sel]).sum() + eps
            nin, nout = (Din_s[:, sel]).sum() + eps * len(lv), (~Din_s[:, sel]).sum() + eps * len(lv)
            llr = np.log(pin / nin) - np.log(pout / nout); out[:, sel] += np.where(rt[:, sel] == lvl, llr, 0.0)
    return out

def _emp_mean(llr, emp, n_emp):
    cnt = np.maximum(np.bincount(emp, minlength=n_emp), 1).astype(float); return np.stack([np.bincount(emp, weights=llr[t], minlength=n_emp) / cnt for t in range(llr.shape[0])])

def _auc(s, m): return float(roc_auc_score(m, s)) if 0 < m.sum() < len(m) else np.nan

def audit_release(g, y, emp, is_ins, policy="scores", alphas=(0.01,), ordinary_cal=True):
    """Returns dict with insider-employee AUC of the two attackers, pooled AUC, AP_out and recall at the policy's strictest alert level."""
    n_emp = len(is_ins); Ds, Dt = _members(g, y, emp); dec_s, dec_t = g["dec_s"].astype(np.float64), g["dec_t"].astype(np.float64); alphas = tuple(sorted(alphas, reverse=True))
    thr_s, thr_t = thresholds(dec_s, y, Ds, alphas), thresholds(dec_t, y, Dt, alphas); rs, rt = release(dec_s, thr_s, policy), release(dec_t, thr_t, policy)
    a1 = _llr(rs, rt, Ds, Dt, y); a2 = _pooled_llr(rs, rt, Ds, y); es = np.flatnonzero(is_ins); IN = g["Dt"].astype(bool) if g["Dt"].shape[1] == n_emp else None
    res = {}
    for name, L in (("lira_gauss", a1), ("pooled_cat", a2)):
        if L is None: res[name] = np.nan; continue
        S = _emp_mean(L, emp, n_emp); res[name] = _auc(S[:, es].ravel(), IN[:, es].ravel()) if IN is not None else np.nan
    pos = np.flatnonzero(y == 1)
    res["insider_emp_auc"] = float(np.nanmax([res["lira_gauss"], res["pooled_cat"]])); res["insider_window_auc_lira"] = _auc(a1[:, pos].ravel(), Dt[:, pos].ravel())
    res["pooled_auc"] = _auc(a1.ravel(), Dt.ravel())
    ap = [average_precision_score(y[~Dt[t]], rt[t][~Dt[t]]) for t in range(rt.shape[0]) if y[~Dt[t]].sum() > 0]; res["AP_out"] = float(np.mean(ap)) if ap else np.nan
    a = alphas[-1] if policy != "scores" else 0.01; thr_a = thresholds(dec_t, y, Dt, (a,))[:, 0]
    rec = [float((dec_t[t][(~Dt[t]) & (y == 1)] >= thr_a[t]).mean()) for t in range(dec_t.shape[0]) if ((~Dt[t]) & (y == 1)).any()]; res["recall_at_alert_level"] = float(np.mean(rec)); res["alert_fpr"] = a
    # window-level identity: P(alert|IN) - P(alert|OUT) for insider positive windows at the policy's loosest alert level
    a0 = alphas[0]; thr0 = thresholds(dec_t, y, Dt, (a0,))[:, 0]; pin = np.mean([float((dec_t[t][Dt[t] & (y == 1)] >= thr0[t]).mean()) for t in range(dec_t.shape[0]) if (Dt[t] & (y == 1)).any()])
    pout = np.mean([float((dec_t[t][(~Dt[t]) & (y == 1)] >= thr0[t]).mean()) for t in range(dec_t.shape[0]) if ((~Dt[t]) & (y == 1)).any()]); res["window_alert_gap_IN_minus_OUT"] = float(pin - pout)
    return res

POLICIES = [("scores", (0.01,)), ("clamp", (0.02,)), ("clamp", (0.01,)), ("clamp", (0.001,)), ("alerts", (0.01,)), ("alerts", (0.001,)), ("tiers", (0.01, 0.001))]

def policy_label(policy, alphas): return policy if policy == "scores" else f"{policy}@" + ",".join(f"{a:g}" for a in sorted(alphas, reverse=True))

def release_table(g, y, emp, is_ins, policies=POLICIES):
    rows = []
    for pol, al in policies: rows.append(dict(policy=policy_label(pol, al), **audit_release(g, y, emp, is_ins, pol, al)))
    return pd.DataFrame(rows)
