"""E2/E6: employee-level shadow-game audit (LiRA-style), attack suite, mismatched
shadows, K-fairness.

Protocol (mirrors the final notebook; every model trains on a random subset of
employees, so in/out membership varies across models):

  K shadow models + T target models per game seed (employee unit; the weaker
  window unit trains on random WINDOW subsets instead).
  Per employee u:  s_m(u) = mean predicted log-odds of u's windows under model m.
  LiRA score for (u, target t):
      LLR = log N(s_t(u); mu_in(u), sd(u)) - log N(s_t(u); mu_out(u), sd(u))
      with in/out means fit on the independent shadows that included / excluded u
      and the per-employee shadow standard deviation (global fallback).
  Cohorts: pooled / insider / ordinary employee AUC over (u, t) pairs; negative
  control = same AUC under permuted in-labels; twins = matched-pair attack;
  AP_out = out-of-training detection AP per target model (the utility axis).

Games are cached as npz (window scores + employee scores + in-masks) so later
analyses (attack suite, mismatched shadows, mechanism frames, release policies)
reuse them without any refit.
"""
import time

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from .defenses import make_fitter


def _safe_auc(labels, scores):
    if len(np.unique(labels)) < 2:
        return float("nan")
    return float(roc_auc_score(labels, scores))


def _tpr_at_fpr(labels, scores, fpr):
    neg = np.asarray(scores)[np.asarray(labels) == 0]
    pos = np.asarray(scores)[np.asarray(labels) == 1]
    if len(neg) == 0 or len(pos) == 0:
        return float("nan")
    t = np.quantile(neg, 1 - fpr)
    return float((pos > t).mean())


# ------------------------------------------------------------------ games
def run_game(d, defense, seed, K, T, project=None, release=None, tag="",
             fit_fn=None, unit="employee"):
    """Train K+T models on random employee subsets (or window subsets for unit=window)."""
    X = np.asarray(d["X"], np.float32)
    y = np.asarray(d["y"]).astype(int)
    emp = np.asarray(d["emp"], np.int64)
    n, n_emp = len(y), len(d["is_ins"])
    rng = np.random.default_rng(seed * 7919 + 13)
    fit_fn = fit_fn or make_fitter(defense)
    if unit == "employee":
        u = np.arange(n_emp)
        subsets = [rng.choice(u, max(2, int(0.5 * n_emp)), replace=False)
                   for _ in range(K + T)]
        masks = [np.isin(emp, s) for s in subsets]
        in_row = [np.isin(emp, s) for s in subsets]
    else:  # window unit: random window subsets (the weaker audit contract)
        masks = []
        for _ in range(K + T):
            m = np.zeros(n, bool)
            m[rng.choice(n, int(0.5 * n), replace=False)] = True
            masks.append(m)
        in_row = masks
    models, scores = [], []
    for i, m in enumerate(masks):
        models.append(fit_fn(X, y, emp, m, seed * 101 + i))
        scores.append(np.asarray(models[-1].decision_function(X), float))
    scores = np.stack(scores)
    # employee-mean scores (nan-safe)
    order = np.argsort(emp, kind="stable")
    es_sorted = scores[:, order]
    uniq, starts = np.unique(emp[order], return_index=True)
    emp_mean = np.zeros((K + T, n_emp))
    for i in range(K + T):
        sums = np.add.reduceat(es_sorted[i], starts)
        cnt = np.diff(np.r_[starts, es_sorted.shape[1]])
        emp_mean[i, :] = sums / np.maximum(cnt, 1)
    in_mask = np.zeros((K + T, n_emp), bool)
    if unit == "employee":
        for i, s in enumerate(subsets):
            in_mask[i, s] = True
    else:
        in_row_mat = np.stack(in_row)
        for i in range(K + T):
            in_mask[i] = np.bincount(emp[in_row[i]], minlength=n_emp) > 0
    game = dict(defense=defense, seed=seed, K=K, T=T, unit=unit,
                win_scores=scores, emp_scores=emp_mean, emp_in=in_mask)
    if project is not None and release is not None:
        cache_game(project, release, defense, seed, game, tag)
    return game


def cache_game(project, release, defense, seed, game, tag=""):
    from .config import runs_dir
    gd = runs_dir(project, release, "e2") / "games"
    gd.mkdir(parents=True, exist_ok=True)
    p = gd / f"{defense}{tag}_s{seed}.npz"
    tmp = gd / f"{defense}{tag}_s{seed}.npz.tmp"
    with open(tmp, "wb") as f:          # file handle: numpy must not append .npz
        np.savez_compressed(f,
                            win_scores=game["win_scores"].astype(np.float32),
                            emp_scores=game["emp_scores"].astype(np.float32),
                            emp_in=game["emp_in"], K=game["K"], T=game["T"],
                            seed=game["seed"], unit=game["unit"])
    tmp.replace(p)


def load_game(project, release, defense, seed, tag=""):
    from .config import runs_dir
    p = runs_dir(project, release, "e2") / "games" / f"{defense}{tag}_s{seed}.npz"
    if not p.exists():
        raise FileNotFoundError(p)
    z = np.load(p, allow_pickle=False)
    return dict(defense=defense, seed=int(z["seed"]), K=int(z["K"]), T=int(z["T"]),
                unit=str(z["unit"]), win_scores=z["win_scores"].astype(float),
                emp_scores=z["emp_scores"].astype(float),
                emp_in=z["emp_in"].astype(bool))


def game_exists(project, release, defense, seed, tag=""):
    from .config import runs_dir
    return (runs_dir(project, release, "e2") / "games" /
            f"{defense}{tag}_s{seed}.npz").exists()


# ------------------------------------------------------------------ LiRA
def lira_stats(game):
    """Per-employee in/out shadow means, shadow sd, target block pieces."""
    K = game["K"]
    es, inm = game["emp_scores"], game["emp_in"]
    sh, sh_in = es[:K], inm[:K]
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", category=RuntimeWarning)
        mu_in = np.nanmean(np.where(sh_in, sh, np.nan), axis=0)
        mu_out = np.nanmean(np.where(~sh_in, sh, np.nan), axis=0)
        sd = np.nanstd(sh, axis=0)
    glob_sd = float(np.nanstd(sh)) or 1e-6
    mu_in = np.where(np.isnan(mu_in), np.nanmean(sh, axis=0), mu_in)
    mu_out = np.where(np.isnan(mu_out), np.nanmean(sh, axis=0), mu_out)
    sd = np.where(np.isnan(sd) | (sd < 1e-6), glob_sd, sd)
    tgt, tgt_in = es[K:], inm[K:]
    llr = (((tgt - mu_out) ** 2) - ((tgt - mu_in) ** 2)) / (2.0 * sd ** 2)
    return dict(mu_in=mu_in, mu_out=mu_out, sd=sd, tgt=tgt, tgt_in=tgt_in, llr=llr)


# ------------------------------------------------------------------ audit
def employee_audit(game, d):
    """Cohort metrics + per-employee shadow attack advantage (adv, for E4)."""
    st = lira_stats(game)
    llr, tgt_in = st["llr"], st["tgt_in"]
    is_ins = np.asarray(d["is_ins"])
    n_emp = llr.shape[1]
    cols_ins = np.flatnonzero(is_ins)
    cols_ord = np.flatnonzero(~is_ins)
    pooled = _safe_auc(tgt_in.ravel(), llr.ravel())
    insider = _safe_auc(tgt_in[:, cols_ins].ravel(), llr[:, cols_ins].ravel()) \
        if len(cols_ins) else float("nan")
    ordinary = _safe_auc(tgt_in[:, cols_ord].ravel(), llr[:, cols_ord].ravel())
    rng = np.random.default_rng(game["seed"] + 555)
    perm = tgt_in.copy()
    for i in range(perm.shape[0]):
        perm[i] = perm[i][rng.permutation(n_emp)]
    negctl = _safe_auc(perm.ravel(), llr.ravel())
    twins = _twins_auc(game, d, llr, tgt_in)
    y, emp = np.asarray(d["y"]).astype(int), np.asarray(d["emp"])
    K = game["K"]
    aps = []
    for ti in range(tgt_in.shape[0]):
        rows = ~np.isin(emp, np.flatnonzero(tgt_in[ti]))
        if y[rows].sum() > 0:
            aps.append(average_precision_score(y[rows],
                                               game["win_scores"][K + ti][rows]))
    ap_out = float(np.mean(aps)) if aps else float("nan")
    sh, sh_in = game["emp_scores"][:K], game["emp_in"][:K]
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", category=RuntimeWarning)
        adv_in = np.nanmean(np.where(sh_in, sh, np.nan), axis=0)
        adv_out = np.nanmean(np.where(~sh_in, sh, np.nan), axis=0)
    adv = adv_in - adv_out
    return dict(pooled_auc=pooled, insider_emp_auc=insider,
                ordinary_emp_auc=ordinary, negative_control_auc=negctl,
                twins_auc=twins, AP_out=ap_out,
                insider_emp_tpr1=_tpr_at_fpr(tgt_in[:, cols_ins].ravel(),
                                             llr[:, cols_ins].ravel(), 0.01)
                if len(cols_ins) else float("nan"),
                adv=adv)


def _twins_auc(game, d, llr, tgt_in):
    from .contract import twins_pairs
    pairs = twins_pairs(d)
    if len(pairs) == 0:
        return float("nan")
    pos = eq = 0
    for a, b in pairs:
        for ti in range(tgt_in.shape[0]):
            ia, ib = tgt_in[ti, a], tgt_in[ti, b]
            if ia == ib:
                continue
            sc_in, sc_out = (llr[ti, a], llr[ti, b]) if ia else (llr[ti, b], llr[ti, a])
            d_ = sc_in - sc_out
            pos += d_ > 0
            eq += d_ == 0
    n = (tgt_in.shape[0]) * len(pairs)
    if pos + eq == 0:
        return float("nan")
    return float((pos + 0.5 * eq) / (pos + eq))


# ------------------------------------------------------------- attack suite
def attack_table(game, d):
    """Loss / LiRA / RMIA attacks, employee and window scopes, from one game."""
    y = np.asarray(d["y"]).astype(int)
    emp = np.asarray(d["emp"])
    is_ins = np.asarray(d["is_ins"])
    K, n_emp = game["K"], game["emp_scores"].shape[1]
    st = lira_stats(game)
    llr, tgt_in = st["llr"], st["tgt_in"]
    ws = game["win_scores"][K:]
    p = 1.0 / (1.0 + np.exp(-np.clip(ws, -30, 30)))
    loss_win = -(y * np.log(np.clip(p, 1e-9, 1)) +
                (1 - y) * np.log(np.clip(1 - p, 1e-9, 1)))      # (T, n)
    sums = np.zeros((loss_win.shape[0], n_emp))
    for ti in range(loss_win.shape[0]):
        sums[ti] = np.bincount(emp, weights=loss_win[ti], minlength=n_emp) \
            / np.maximum(np.bincount(emp, minlength=n_emp), 1)
    sh = game["emp_scores"][:K]
    mu_all, sd_all = sh.mean(axis=0), sh.std(axis=0)
    sd_all = np.where(sd_all < 1e-6, 1e-6, sd_all)
    rmia = (st["tgt"] - mu_all) / sd_all
    mat = {"loss": sums, "LiRA": llr, "RMIA": rmia}
    winmat = {"loss": loss_win, "LiRA": None, "RMIA": None}
    rows = []
    for name, m in mat.items():
        s, l = m.ravel(), tgt_in.ravel()
        rows.append(dict(attack=name, scope="employee", auc=_safe_auc(l, s),
                         tpr1=_tpr_at_fpr(l, s, 0.01)))
        m_ins = m[:, is_ins]
        s, l = m_ins.ravel(), tgt_in[:, is_ins].ravel()
        rows.append(dict(attack=name, scope="insider_employee",
                         auc=_safe_auc(l, s), tpr1=_tpr_at_fpr(l, s, 0.01)))
        # window scope: per-window statistic vs window-membership labels
        if name == "loss":
            s, l = loss_win.ravel(), None
        else:
            s = m[:, emp].ravel()      # employee statistic broadcast to windows
        l = tgt_in[:, emp].ravel()
        rows.append(dict(attack=name, scope="window", auc=_safe_auc(l, s),
                         tpr1=_tpr_at_fpr(l, s, 0.01)))
    return pd.DataFrame(rows)


def mismatch_auc(game_target, game_shadows, d):
    """Attack a defended target with shadow statistics from another defense's game
    (mismatched-shadow robustness; F4 SBB-vs-SBB pairs included)."""
    K = game_shadows["K"]
    es_s, inm_s = game_shadows["emp_scores"], game_shadows["emp_in"]
    sh, sh_in = es_s[:K], inm_s[:K]
    with np.errstate(invalid="ignore"):
        mu_in = np.nanmean(np.where(sh_in, sh, np.nan), axis=0)
        mu_out = np.nanmean(np.where(~sh_in, sh, np.nan), axis=0)
        sd = np.nanstd(sh, axis=0)
    sd = np.where(np.isnan(sd) | (sd < 1e-6), 1e-6, sd)
    mu_in = np.where(np.isnan(mu_in), mu_out, mu_in)
    mu_out = np.where(np.isnan(mu_out), mu_in, mu_out)
    Kt = game_target["K"]
    es_t, inm_t = game_target["emp_scores"][Kt:], game_target["emp_in"][Kt:]
    llr = (((es_t - mu_out) ** 2) - ((es_t - mu_in) ** 2)) / (2.0 * sd ** 2)
    cols = np.flatnonzero(np.asarray(d["is_ins"]))
    s, l = llr[:, cols].ravel(), inm_t[:, cols].ravel()
    return _safe_auc(l, s)


# ------------------------------------------------------------------ runners
SCOPE_KEYS = {"pooled": "pooled_auc", "insider_employee": "insider_emp_auc",
              "ordinary_employee": "ordinary_emp_auc",
              "negative_control": "negative_control_auc", "twins": "twins_auc"}


def run_e2(d, project, release, defenses, seeds, K, T, unit="employee", tag="",
           verbose=True):
    """Run/cached LiRA games for defenses; write per-seed + long tables."""
    from .config import runs_dir
    from .contract import save_atomic
    out = runs_dir(project, release, "e2")
    per, long = [], []
    for dn in defenses:
        for sd in seeds:
            if game_exists(project, release, dn, sd, tag):
                g = load_game(project, release, dn, sd, tag)
            else:
                t0 = time.time()
                g = run_game(d, dn, sd, K, T, project, release, tag, unit=unit)
                if verbose:
                    print(f"[{release}] {dn} s{sd} game fit {time.time()-t0:.0f}s",
                          flush=True)
            m = employee_audit(g, d)
            m.pop("adv", None)
            per.append(dict(release=release, defense=dn, game_seed=sd, **m))
            for scope, key in SCOPE_KEYS.items():
                long.append(dict(release=release, defense=dn, game_seed=sd,
                                 scope=scope, metric="auc", value=m[key]))
            long.append(dict(release=release, defense=dn, game_seed=sd,
                             scope="utility", metric="ap_out", value=m["AP_out"]))
            if verbose:
                print(f"[{release}] {dn:14s} s{sd} pooled={m['pooled_auc']:.3f} "
                      f"insEmp={m['insider_emp_auc']:.3f} "
                      f"ordEmp={m['ordinary_emp_auc']:.3f} "
                      f"negctl={m['negative_control_auc']:.3f} "
                      f"AP_out={m['AP_out']:.3f}", flush=True)
    per_df, long_df = pd.DataFrame(per), pd.DataFrame(long)
    suffix = f"e2{tag}_long.csv" if unit == "employee" else f"e2{tag}_window_long.csv"
    save_atomic(long_df, out / suffix)
    save_atomic(per_df, out / suffix.replace("long", "per_seed"))
    return per_df, long_df


def run_e6_attacks(d, project, release, defenses, seed):
    """Attack suite (loss/LiRA/RMIA) from a cached game."""
    from .config import runs_dir
    from .contract import save_atomic
    rows = []
    for dn in defenses:
        try:
            g = load_game(project, release, dn, seed)
        except FileNotFoundError:
            continue
        for _, r in attack_table(g, d).iterrows():
            rows.append(dict(release=release, defense=dn, seed=seed, **r))
    df = pd.DataFrame(rows)
    save_atomic(df, runs_dir(project, release, "e6") / "e6_attacks.csv")
    return df


def run_e6_mismatch(d, project, release, targets, shadows, seeds, tag=""):
    """Mismatched-shadow attack incl. the F4 SBB-vs-SBB pairs; diagonal = matched."""
    from .config import runs_dir
    from .contract import save_atomic
    rows = []
    for tgt in targets:
        for shd in shadows:
            for sd in seeds:
                try:
                    gT = load_game(project, release, tgt, sd, tag)
                    gS = load_game(project, release, shd, sd, tag)
                except FileNotFoundError:
                    continue
                rows.append(dict(release=release, target=tgt, shadows=shd, seed=sd,
                                 insider_emp_auc=mismatch_auc(gT, gS, d)))
    df = pd.DataFrame(rows)
    save_atomic(df, runs_dir(project, release, "e6") / "e6_mismatched.csv")
    return df
