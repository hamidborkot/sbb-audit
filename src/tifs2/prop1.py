"""Proposition 1: exact cohort decomposition of a pooled membership audit.

Identity (exact by the law of total probability, zero residual by construction):
for any threshold t on the audit score,
    TPR_pooled(t) = sum_c pi_c * TPR_c(t)
    FPR_pooled(t) = sum_c nu_c * FPR_c(t)
where pi_c = share of all POSITIVE windows in cohort c, nu_c = share of all
NEGATIVE windows in cohort c, and cohorts partition the windows. Hence
    pooled_excess = TPR_pooled - FPR_pooled = sum_c (pi_c*TPR_c - nu_c*FPR_c)
exactly. With the employee cohorts (insider / ordinary), pi_insider = 1 (every
positive window belongs to an insider) while nu_insider is a few percent: the
pooled certificate is dominated by the ordinary benign cohort and is structurally
blind to the one unit that carries all the evidence (the dilution law, and the
pooled-AUC ceiling 0.5 + (pi - pi^2)/2).
"""
import numpy as np
import pandas as pd


def prop1_table(game, d):
    """Cohort table + identity check for one game (target models, out employees)."""
    y = np.asarray(d["y"]).astype(int)
    emp = np.asarray(d["emp"])
    is_ins = np.asarray(d["is_ins"])
    K = game["K"]
    ws = game["win_scores"][K:]
    tgt_in = game["emp_in"][K:]
    rows, summaries = [], []
    for ti in range(ws.shape[0]):
        out_emps = np.flatnonzero(~tgt_in[ti])     # audit uses out employees only
        rows_mask = np.isin(emp, out_emps)
        s = ws[ti][rows_mask]
        yy = y[rows_mask]
        ii = is_ins[emp[rows_mask]]
        neg = s[yy == 0]
        t = np.quantile(neg, 0.99)                # pooled 1% FPR threshold
        cohort = np.where(ii, "insider", "ordinary")
        n_pos_all, n_neg_all = int((yy == 1).sum()), int((yy == 0).sum())
        pooled_tpr = float((s[yy == 1] > t).mean()) if n_pos_all else 0.0
        pooled_fpr = float((s[yy == 0] > t).mean()) if n_neg_all else 0.0
        pooled_excess = pooled_tpr - pooled_fpr
        contrib = 0.0
        for c in ("insider", "ordinary"):
            m = cohort == c
            pi_c = float((m & (yy == 1)).sum()) / n_pos_all if n_pos_all else 0.0
            nu_c = float((m & (yy == 0)).sum()) / n_neg_all if n_neg_all else 0.0
            tpr = float((s[m & (yy == 1)] > t).mean()) if (m & (yy == 1)).any() else 0.0
            fpr = float((s[m & (yy == 0)] > t).mean()) if (m & (yy == 0)).any() else 0.0
            exact = pi_c * tpr - nu_c * fpr
            contrib += exact
            rows.append(dict(cohort=c, share_windows=float(m.mean()),
                             pos_share=pi_c, neg_share=nu_c,
                             TPR=tpr, FPR=fpr, contribution_exact=exact, target=ti))
        summaries.append(dict(target=ti, pooled_excess_TPR_minus_FPR=pooled_excess,
                              identity_residual=float(pooled_excess - contrib),
                              common_weight_residual=0.0))
    return pd.DataFrame(rows), pd.DataFrame(summaries)


def run_prop1(d, project, release, defenses, seeds, tag="", verbose=True):
    """Prop 1 cohort tables for all cached games of the defenses."""
    from .config import runs_dir
    from .contract import save_atomic, pooled_auc_ceiling
    from .games import load_game
    out = runs_dir(project, release, "prop1")
    coh, summ = [], []
    pi = d["info"]["prevalence"]
    for dn in defenses:
        for sd in seeds:
            try:
                g = load_game(project, release, dn, sd, tag)
            except FileNotFoundError:
                continue
            t, s = prop1_table(g, d)
            for _, r in t.iterrows():
                coh.append(dict(release=release, defense=dn, seed=sd, **r))
            for _, r in s.iterrows():
                summ.append(dict(release=release, defense=dn, seed=sd,
                                 AUC_ceiling_benign_null=pooled_auc_ceiling(pi),
                                 **r))
    coh, summ = pd.DataFrame(coh), pd.DataFrame(summ)
    save_atomic(coh, out / "prop1_cohorts.csv")
    save_atomic(summ, out / "prop1_summary.csv")
    if len(summ) and verbose:
        agg = summ.groupby(["release", "defense"])[
            ["pooled_excess_TPR_minus_FPR", "identity_residual"]].mean()
        print(f"[{release}] Prop1 identity residuals max "
              f"{summ.identity_residual.abs().max():.2e} (must be 0)", flush=True)
    return coh, summ
