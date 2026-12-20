"""Release-policy audit: how do deployment-level release choices change what an
attacker learns? policies: raw scores, hard alerts at FPR levels, score clamps,
tiered scores. Insider-employee membership AUC + utility AP per policy."""
import numpy as np
import pandas as pd

from .games import lira_stats, _safe_auc
from sklearn.metrics import average_precision_score


def release_table(game, d, levels=(0.001, 0.01, 0.02)):
    """One row per (policy): insider-employee membership AUC and utility AP.

    policies:
      scores          raw log-odds released
      alerts@p        binary alert: 1 if score above the pooled p-FPR threshold
                      (computed on OUT benign windows of the same model)
      clamp@p         scores clamped at the (1-p) quantile of OUT scores
      tiers           discretized into 10 equal-width tiers of OUT scores
    """
    y = np.asarray(d["y"]).astype(int)
    emp = np.asarray(d["emp"])
    is_ins = np.asarray(d["is_ins"])
    K = game["K"]
    st = lira_stats(game)
    llr, tgt_in = st["llr"], st["tgt_in"]
    ws = game["win_scores"][K:]
    cols_ins = np.flatnonzero(is_ins)
    rows = []

    def auc_policy(transform):
        s = transform(ws)
        # employee-mean score per (target, employee) then LLR-style membership test
        sums = np.stack([np.bincount(emp, weights=s[ti], minlength=len(is_ins))
                         for ti in range(s.shape[0])])
        cnt = np.maximum(np.bincount(emp, minlength=len(is_ins)), 1)
        es = sums / cnt
        sc = es / (np.abs(es).mean() + 1e-9)
        l = tgt_in[:, cols_ins].ravel()
        v = sc[:, cols_ins].ravel()
        return _safe_auc(l, v)

    def ap_policy(transform):
        aps = []
        for ti in range(ws.shape[0]):
            out_emps = np.flatnonzero(~tgt_in[ti])
            rows_m = np.isin(emp, out_emps)
            if y[rows_m].sum() > 0:
                aps.append(average_precision_score(y[rows_m],
                                                   transform(ws)[ti][rows_m]))
        return float(np.mean(aps)) if aps else float("nan")

    for p in levels:
        thr = np.quantile(np.concatenate([ws[ti][~np.isin(emp, np.flatnonzero(tgt_in[ti]))]
                                         for ti in range(ws.shape[0])]), 1 - p)
        q = np.quantile(np.concatenate([ws[ti][~np.isin(emp, np.flatnonzero(tgt_in[ti]))]
                                        for ti in range(ws.shape[0])]), 1 - p)
        rows.append(dict(policy=f"alerts@{p:g}",
                         insider_emp_auc=auc_policy(lambda w: (w > thr).astype(float)),
                         AP_out=ap_policy(lambda w: (w > thr).astype(float))))
        rows.append(dict(policy=f"clamp@{p:g}",
                         insider_emp_auc=auc_policy(lambda w: np.minimum(w, q)),
                         AP_out=ap_policy(lambda w: np.minimum(w, q))))
    # raw scores and tiers
    rows.insert(0, dict(policy="scores", insider_emp_auc=auc_policy(lambda w: w),
                        AP_out=ap_policy(lambda w: w)))
    out_all = np.concatenate([ws[ti][~np.isin(emp, np.flatnonzero(tgt_in[ti]))]
                              for ti in range(ws.shape[0])])
    edges = np.quantile(out_all, np.linspace(0, 1, 11)[1:-1])
    rows.append(dict(policy="tiers@0.1",
                     insider_emp_auc=auc_policy(
                         lambda w: np.searchsorted(edges, w).astype(float)),
                     AP_out=ap_policy(
                         lambda w: np.searchsorted(edges, w).astype(float))))
    return pd.DataFrame(rows)


def run_release_policy(d, project, release, defenses, seeds, levels=(0.001, 0.01, 0.02)):
    from .config import runs_dir
    from .contract import save_atomic
    from .games import load_game
    rows = []
    for dn in defenses:
        for sd in seeds:
            try:
                g = load_game(project, release, dn, sd)
            except FileNotFoundError:
                continue
            t = release_table(g, d, levels)
            t.insert(0, "seed", sd)
            t.insert(0, "defense", dn)
            t.insert(0, "release", release)
            rows.append(t)
    df = pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()
    save_atomic(df, runs_dir(project, release, "policy") / "release_policy.csv")
    if len(df):
        agg = df.groupby(["release", "defense", "policy"])[
            ["insider_emp_auc", "AP_out"]].mean().reset_index()
        save_atomic(agg, runs_dir(project, release, "policy") /
                    "release_policy_summary.csv")
    return df
