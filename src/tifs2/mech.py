"""E4: mechanism regression. Per-employee leakage (attack advantage) predicted by
influence share I_u, max leaf share, ECI beyond loss / leverage / structure.

mechanism_frame: aggregates per employee from ONE cached game:
    adv      per-employee shadow attack advantage (mean in - mean out score)
    loss     self-loss: mean logistic loss of u's windows under models NOT trained
             on u (out-models)
    n_win, pos_win, log_n
    struct   mean leaf occupancy of u's windows (from the numpy booster when the
             defense is one; else window-count normalized fallback)
    I        influence share: u's squared |gradient|-mass contribution across
             leaves of the ensemble, normalized to sum 1
    maxshare u's max leaf share;  eci  effective contributors of u's dominant leaf

mech_regression: focus (I / maxshare / eci) with controls; delta R^2 with
employee-block bootstrap CI; partial Spearman. Gate G2: delta R^2 >= 0.05 with
CI excluding 0, subsets insiders and all.
"""
import numpy as np
import pandas as pd

from .defenses import make_fitter
from .gbdt import SBBGBDT


def mechanism_frame(game, d, seed=0):
    """Per-employee covariate frame from a cached game (fits nothing new)."""
    from .games import lira_stats
    y = np.asarray(d["y"]).astype(int)
    emp = np.asarray(d["emp"])
    n_emp = len(d["is_ins"])
    st = lira_stats(game)
    K = game["K"]
    sh, sh_in = game["emp_scores"][:K], game["emp_in"][:K]
    with np.errstate(invalid="ignore"):
        adv = np.nanmean(np.where(sh_in, sh, np.nan), axis=0) - \
            np.nanmean(np.where(~sh_in, sh, np.nan), axis=0)
    # self-loss under out-models (window level, aggregated per employee)
    ws = game["win_scores"][K:]
    p = 1.0 / (1.0 + np.exp(-np.clip(ws, -30, 30)))
    l = -(y * np.log(np.clip(p, 1e-9, 1)) + (1 - y) * np.log(np.clip(1 - p, 1e-9, 1)))
    loss_emp = np.zeros(n_emp)
    cnt = np.bincount(emp, minlength=n_emp)
    for ti in range(ws.shape[0]):
        loss_emp += np.bincount(emp, weights=l[ti], minlength=n_emp)
    loss_emp /= np.maximum(cnt, 1) * ws.shape[0]
    frame = pd.DataFrame(dict(emp=np.arange(n_emp), adv=adv, loss=loss_emp,
                              n_win=cnt, pos_win=np.bincount(emp, weights=y,
                                                             minlength=n_emp)))
    frame["log_n"] = np.log1p(frame.n_win)
    frame["is_insider"] = np.asarray(d["is_ins"])
    # structure + influence from one SBB-family refit on half the employees
    mask = (np.arange(n_emp) % 2 == 0)[emp]
    fit = make_fitter(game["defense"])
    m = fit(np.asarray(d["X"], np.float32), y, emp, mask, seed)
    if isinstance(m, SBBGBDT):
        prof = m.employee_leaf_shares(d["X"], y, emp, mask)
        frame["I"], frame["maxshare"], frame["eci"], frame["struct"] = \
            prof["I"], prof["maxshare"], prof["eci"], prof["struct"]
    else:  # sklearn family: structure proxy from window counts only
        frame["I"] = np.zeros(n_emp)
        frame["maxshare"] = np.zeros(n_emp)
        frame["eci"] = np.zeros(n_emp)
        frame["struct"] = cnt.astype(float)
    return frame


def _fit_lm(Z, t):
    """Least squares with intercept; returns R^2 (0 if degenerate)."""
    Z = np.asarray(Z, float)
    if Z.shape[0] <= Z.shape[1] + 1 or np.ptp(t) == 0:
        return 0.0
    A = np.c_[np.ones(len(Z)), Z]
    beta, *_ = np.linalg.lstsq(A, t, rcond=None)
    pred = A @ beta
    ss_res = float(((t - pred) ** 2).sum())
    ss_tot = float(((t - t.mean()) ** 2).sum()) or 1e-12
    return 1.0 - ss_res / ss_tot


def _block_bootstrap_delta(frame, focus, controls, B=200, seed=0):
    emp_ids = frame.emp.to_numpy()
    rng = np.random.default_rng(seed)
    deltas = []
    for _ in range(B):
        pick = rng.choice(emp_ids, len(emp_ids), replace=True)
        sub = frame.set_index("emp").loc[pick].reset_index()
        t = sub.adv.to_numpy(float)
        r0 = _fit_lm(sub[controls].to_numpy(float), t)
        r1 = _fit_lm(sub[controls + [focus]].to_numpy(float), t)
        deltas.append(r1 - r0)
    return np.asarray(deltas)


def mech_regression(frame, focus, controls=("log_n", "pos_win", "loss", "struct"),
                    B=200, seed=0):
    """delta R^2 of `focus` beyond controls, bootstrap CI, partial Spearman."""
    sub = frame.dropna(subset=["adv", focus] + list(controls))
    t = sub.adv.to_numpy(float)
    r0 = _fit_lm(sub[list(controls)].to_numpy(float), t)
    r1 = _fit_lm(sub[list(controls) + [focus]].to_numpy(float), t)
    delta = r1 - r0
    deltas = _block_bootstrap_delta(sub, focus, list(controls), B, seed)
    lo, hi = np.quantile(deltas, [0.025, 0.975]) if len(deltas) else (np.nan, np.nan)
    # partial Spearman: rank-correlate focus residuals vs adv residuals
    from scipy.stats import spearmanr
    A = np.c_[np.ones(len(sub)), sub[list(controls)].to_numpy(float)]
    beta, *_ = np.linalg.lstsq(A, t, rcond=None)
    resid_t = t - A @ beta
    Af = np.c_[np.ones(len(sub)), sub[list(controls)].to_numpy(float)]
    bf, *_ = np.linalg.lstsq(Af, sub[focus].to_numpy(float), rcond=None)
    resid_f = sub[focus].to_numpy(float) - Af @ bf
    ps = spearmanr(resid_f, resid_t).statistic if len(sub) > 3 else np.nan
    return dict(R2_controls=r0, R2_full=r1, delta_R2=float(delta),
                delta_lo=float(lo), delta_hi=float(hi),
                partial_spearman=float(ps) if not np.isnan(ps) else float("nan"),
                n=len(sub))


def nested_r2(frame, blocks):
    """Cumulative R^2 by nested blocks of covariates (structure first, then loss,
    leverage, influence, max share) -- the 'influence beyond all confounders' table."""
    sub = frame.dropna(subset=["adv"] + [c for b in blocks.values() for c in b])
    t = sub.adv.to_numpy(float)
    cum, r_prev = [], 0.0
    used = []
    for name, cols in blocks.items():
        used += list(cols)
        r = _fit_lm(sub[used].to_numpy(float), t)
        cum.append(dict(block=name, cumulative_R2=r, increment=r - r_prev,
                       n=len(sub)))
        r_prev = r
    return pd.DataFrame(cum)


def leverage_covariate(frame, game, d):
    """leverage x residual^2 per employee: leaf-occupancy leverage from the game's
    out-model losses. lev_u = mean 1/leaf_size of u's windows (numpy booster) x
    squared out-model residual; sklearn defenses fall back to 1/sqrt(n_win)."""
    y = np.asarray(d["y"]).astype(int)
    emp = np.asarray(d["emp"])
    n_emp = len(d["is_ins"])
    mask = (np.arange(n_emp) % 2 == 0)[emp]
    fit = make_fitter(game["defense"])
    m = fit(np.asarray(d["X"], np.float32), y, emp, mask, 0)
    if isinstance(m, SBBGBDT):
        prof = m.employee_leaf_shares(d["X"], y, emp, mask)
        lev = 1.0 / np.maximum(prof["struct"], 1.0)
    else:
        cnt = np.bincount(emp, minlength=n_emp)
        lev = 1.0 / np.sqrt(np.maximum(cnt, 1))
    K = game["K"]
    ws = game["win_scores"][K:]
    p = 1.0 / (1.0 + np.exp(-np.clip(ws, -30, 30)))
    resid2 = (p - y) ** 2
    r2 = np.zeros(n_emp)
    cnt = np.bincount(emp, minlength=n_emp)
    for ti in range(ws.shape[0]):
        r2 += np.bincount(emp, weights=resid2[ti], minlength=n_emp)
    r2 /= np.maximum(cnt, 1) * ws.shape[0]
    frame = frame.copy()
    frame["lev"] = lev * r2
    return frame


def run_e4(d, project, release, defenses, seeds, B=200, verbose=True):
    """E4 over cached games: per-employee frames + regression table (Gate G2)."""
    from .config import runs_dir
    from .contract import save_atomic
    from .games import load_game
    out = runs_dir(project, release, "e4")
    regs, frames = [], {}
    for dn in defenses:
        fr = []
        for sd in seeds:
            try:
                g = load_game(project, release, dn, sd)
            except FileNotFoundError:
                continue
            f = mechanism_frame(g, d, sd)
            f = leverage_covariate(f, g, d)
            fr.append(f)
        if not fr:
            continue
        df = pd.concat(fr).groupby("emp", as_index=False).mean(numeric_only=True)
        df["is_insider"] = np.asarray(d["is_ins"])[df.emp.to_numpy()]
        save_atomic(df, out / f"e4_frame_{dn}.csv")
        frames[dn] = df
        for subset, sub in (("insiders", df[df.is_insider]),
                            ("ordinary", df[~df.is_insider]), ("all", df)):
            for focus in ("I", "maxshare", "eci"):
                if len(sub) > 30:
                    regs.append(dict(release=release, defense=dn, subset=subset,
                                     **mech_regression(sub, focus,
                                                       ("log_n", "pos_win", "loss",
                                                        "struct", "lev"), B, sd)))
        if verbose:
            ins = df[df.is_insider]
            print(f"[{release}] {dn}: insider mean I={ins.I.mean():.4f} "
                  f"maxshare={ins.maxshare.mean():.4f} adv={ins.adv.mean():.4f}",
                  flush=True)
    regs = pd.DataFrame(regs)
    save_atomic(regs, out / "e4_regression.csv")
    return regs, frames
