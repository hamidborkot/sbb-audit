"""E3: canary dose-response grid (kinds U and L), excess-over-averaging null, Gate G1.

Canary cell (m employees x k windows), total windows m*k held fixed per release:
  U : label flip only -- a random benign window of the chosen employee has y
      flipped to 1 (distribution stays benign; tests pure label memorization).
  L : label flip + 2-sigma signature on three channels -- the window is also
      shifted 2 std up on three random features, mimicking an insider-like
      signature (tests memorization of realistic rare evidence).
  Dose-response: fewer employees carrying the same total canary windows =
  more concentrated evidence -> higher canary membership AUC. G1 = the gap
  between most and least concentrated cell.
"""
import numpy as np
import pandas as pd

from .defenses import make_fitter
from .games import run_game, game_exists, load_game, _safe_auc, _tpr_at_fpr


def inject_canaries(d, m, k, kind, draw, rng, n_total):
    """Return (X, y, emp, canary_employee_ids) with m*k canary windows planted."""
    X = np.array(d["X"], dtype=np.float32, copy=True)
    y = np.asarray(d["y"]).astype(int).copy()
    emp = np.asarray(d["emp"]).copy()
    n_emp = len(d["is_ins"])
    benign = np.flatnonzero(y == 0)
    # draw m employees, each contributing k of their OWN benign windows (canaries
    # live inside real employees: the membership unit stays the employee)
    per_emp_counts = np.bincount(emp[benign], minlength=n_emp)
    cand = np.flatnonzero(per_emp_counts >= max(1, k))
    if len(cand) < m:
        m = len(cand)
    chosen = rng.choice(cand, m, replace=False)
    idx = []
    for e in chosen:
        rows = benign[emp[benign] == e]
        idx.append(rng.choice(rows, k, replace=False))
    idx = np.concatenate(idx)
    if kind == "L":
        # 2-sigma signature on three channels of the chosen windows
        mu, sd = X.mean(axis=0), X.std(axis=0) + 1e-9
        chans = rng.choice(X.shape[1], min(3, X.shape[1]), replace=False)
        X[np.ix_(idx, chans)] += 2.0 * sd[chans]
    y[idx] = 1
    return X, y, emp, chosen


def canary_cell(d, defense, m, k, kind, draw, K, T, project=None, release=None):
    """One grid cell: plant canaries, run a game, report canary-employee AUC
    and utility AP on natural insiders only (canary employees excluded)."""
    rng = np.random.default_rng(1000 * draw + 37 * m + k)
    X, y, emp, chosen = inject_canaries(d, m, k, kind, draw, rng, None)
    d_can = dict(X=X, y=y, emp=emp, is_ins=np.asarray(d["is_ins"]),
                 sets=d.get("sets", {}), info=d["info"])
    fit = make_fitter(defense)
    g = run_game(d_can, defense, 7000 + draw, K, T, project=None, release=None,
                 fit_fn=fit)
    from .games import lira_stats
    st = lira_stats(g)
    llr, tgt_in = st["llr"], st["tgt_in"]
    sel = np.ones(llr.shape[1], bool)
    sel[chosen] = False
    # canary-employee membership AUC
    s, l = llr[:, chosen].ravel(), tgt_in[:, chosen].ravel()
    canary_auc = _safe_auc(l, s)
    # utility confound check: AP_out on natural positives only (excl canary emps)
    from sklearn.metrics import average_precision_score
    aps = []
    for ti in range(tgt_in.shape[0]):
        out_emps = np.flatnonzero(~tgt_in[ti] & sel)
        rows = np.isin(emp, out_emps)
        if y[rows].sum() > 0:
            aps.append(average_precision_score(y[rows], g["win_scores"][g["K"] + ti][rows]))
    ap_nat = float(np.mean(aps)) if aps else float("nan")
    return dict(defense=defense, kind=kind, m=m, k=k, draw=draw,
                canary_emp_auc=canary_auc,
                canary_emp_tpr1=_tpr_at_fpr(l, s, 0.01),
                AP_out_natural_excl_canary_emps=ap_nat)


def excess_table(rows, boot=200):
    """Excess over the averaging null per cell. The averaging null for
    (defense, kind) is the canary AUC of the LEAST concentrated cell
    (max employees x 1 window, same total): what an evidence-averaging defense
    with no concentration memorization would score. excess(cell) = AUC(cell) -
    null; CI from the draws of that cell."""
    df = pd.DataFrame([{a: b for a, b in r.items() if not str(a).startswith("_")}
                       for r in rows])
    if not len(df):
        return df
    out = []
    for (dn, kind), sub_all in df.groupby(["defense", "kind"]):
        least = sub_all.loc[sub_all.m.idxmax()]
        null = float(sub_all[sub_all.m == sub_all.m.max()].canary_emp_auc.mean())
        for k, sub in sub_all.groupby("k"):
            obs = float(sub.canary_emp_auc.mean())
            excess = obs - null
            diffs = sub.canary_emp_auc - null
            sd = float(diffs.std(ddof=1)) if len(sub) > 1 else 0.0
            se = sd / np.sqrt(max(len(sub), 1))
            out.append(dict(defense=dn, kind=kind, k=int(k), m=int(sub.m.iloc[0]),
                            observed=obs, null=null, excess=float(excess),
                            lo=float(excess - 1.96 * se),
                            hi=float(excess + 1.96 * se), n=len(sub)))
    return pd.DataFrame(out)


def g1_verdict(exc):
    """G1: at the most concentrated cell, mean excess >= 0.05 with CI lower
    bound > 0 (unsaturated cells only: observed < 0.99)."""
    if not len(exc):
        return pd.DataFrame()
    unsat = exc[exc.observed < 0.99]
    if not len(unsat):
        return pd.DataFrame()
    top = unsat.loc[unsat.groupby(["defense", "kind"]).k.idxmin()]
    top = top.copy()
    top["passes"] = (top.excess >= 0.05) & (top.lo > 0)
    return top[["defense", "kind", "k", "m", "observed", "null", "excess",
                "lo", "hi", "passes"]]


def run_e3(d, project, release, plan, grid, K, T, draws, boot=200, verbose=True):
    from .config import runs_dir, CANARY_TOTAL
    from .contract import save_atomic
    out = runs_dir(project, release, "e3")
    rows = []
    for dn, (kinds, ndraw) in plan.items():
        for kind in kinds:
            for draw in range(ndraw):
                for (m, k) in grid:
                    row = canary_cell(d, dn, m, k, kind, draw, K, T,
                                      project, release)
                    rows.append(row)
                    if verbose:
                        print(f"[{release}] {dn:10s} {kind} m={m:4d} k={k:2d} "
                              f"draw{draw} empAUC={row['canary_emp_auc']:.3f} "
                              f"AP_out_nat={row['AP_out_natural_excl_canary_emps']:.3f}",
                              flush=True)
                    save_atomic(pd.DataFrame(rows), out / "e3_grid.csv")
    df = pd.DataFrame(rows)
    exc = excess_table(rows, boot)
    save_atomic(exc, out / "e3_excess.csv")
    v = g1_verdict(exc)
    save_atomic(v, out / "e3_g1.csv")
    return df, exc, v
