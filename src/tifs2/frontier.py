"""Frontier and meta-analysis: per-seed tables, G3 pointwise + the frontier-area
test (replaces the NaN-prone pointwise gate), Stouffer meta-analysis with Holm.

The frontier-area test (from the final notebook, fixed): for each game seed,
build the empirical utility-privacy frontier of the baselines and of the new
defenses; mean reduction of the best attainable insider AUC over the shared
utility range [ap_lo, ap_hi]. Uses every configuration, so no single point can
fall outside the hull and return NaN.
"""
import numpy as np
import pandas as pd
from scipy import stats


def per_seed_table(long_df):
    """Long (scope, metric, value) rows -> wide per-seed table."""
    if {"defense", "game_seed", "scope", "metric", "value"} <= set(long_df.columns):
        piv = long_df.pivot_table(index=["release", "defense", "game_seed"],
                                  columns=["scope", "metric"], values="value",
                                  dropna=False).reset_index()
        piv.columns = ["_".join([str(a) for a in c if str(a) != ""]).strip("_")
                       for c in piv.columns]
        return piv
    return long_df


def collect_per_seed(project, release):
    """Collect every per-seed CSV written under results/<release>/e2
    (main, confirmatory, K24 and any tagged run: e2*_per_seed.csv)."""
    from .config import runs_dir
    from .contract import read_csv_safe
    frames = []
    for p in sorted((runs_dir(project, release, "e2")).glob("e2*_per_seed.csv")):
        t = read_csv_safe(p)
        if len(t):
            frames.append(t)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def env_gain(points_base, points_new, ap_lo, ap_hi, ref=1.0, n=2000):
    """Mean reduction of the best attainable insider AUC over [ap_lo, ap_hi]:
    for utility floor x, f(x) = min AUC among points with AP >= x (ref if none)."""
    xs = np.linspace(ap_lo, ap_hi, n)

    def f(points):
        g = np.full(n, ref)
        for ap, au in points:
            g = np.where(xs <= ap, np.minimum(g, au), g)
        return g
    d = f(points_base) - f(points_new)
    return float(np.sum((d[1:] + d[:-1]) / 2 * np.diff(xs)) / (ap_hi - ap_lo))


def signflip_p(x):
    x = np.asarray(x, float)
    k = len(x)
    if k == 0:
        return 1.0
    sg = np.array(np.meshgrid(*[[-1, 1]] * k)).reshape(k, -1).T
    stat = (sg * x).mean(1)
    return float((stat >= x.mean() - 1e-12).mean())


def frontier_area_test(ps, new_defs, base_defs, seeds, label_new="new",
                        label_base="baselines"):
    """Frontier-area AUC-reduction test over game seeds, with t CI and sign-flip p."""
    out = []
    for name, nds in ((label_new, new_defs),):
        for bname, bdefs in ((label_base, base_defs),):
            q = ps[ps.game_seed.isin(seeds)]
            mb = q[q.defense.isin(bdefs)].groupby("defense").AP_out.mean()
            mn = q[q.defense.isin(nds)].groupby("defense").AP_out.mean()
            if len(mb) < 2 or len(mn) == 0:
                continue
            lo = float(min(mb.min(), mn.min()))
            hi = float(mb.max())
            for nd in nds:
                gains = []
                for s in seeds:
                    qs = q[q.game_seed == s]
                    pb = [(a, u) for a, u in zip(qs[qs.defense.isin(bdefs)].AP_out,
                                                 qs[qs.defense.isin(bdefs)]
                                                 .insider_emp_auc)]
                    pn = [(a, u) for a, u in zip(qs[qs.defense == nd].AP_out,
                                                  qs[qs.defense == nd]
                                                  .insider_emp_auc)]
                    if len(pb) >= 2 and len(pn):
                        gains.append(env_gain(pb, pb + pn, lo, hi))
                g = np.asarray(gains)
                if len(g) >= 3:
                    tcrit = stats.t.ppf(0.975, len(g) - 1)
                    out.append(dict(baseline=bname, new=nd, seeds=len(g),
                                    range_ap=f"{lo:.3f}-{hi:.3f}",
                                    mean_auc_reduction=float(g.mean()),
                                    lo95=float(g.mean() - tcrit * g.std(ddof=1)
                                               / np.sqrt(len(g))),
                                    p_signflip=signflip_p(g)))
    return pd.DataFrame(out)


def g3_pointwise(ps, new_defs, base_defs, min_gain=0.03, ap_tol=0.02):
    """Pointwise G3 (kept for reference; use the area test for claims): each new
    defense vs the best AP-matched baseline, paired over shared game seeds."""
    rows = []
    for nd in new_defs:
        gains, seeds_used = [], []
        for s in sorted(ps.game_seed.unique()):
            q = ps[ps.game_seed == s]
            a_n = q[q.defense == nd]
            if not len(a_n):
                continue
            a_n = a_n.iloc[0]
            cands = q[q.defense.isin(base_defs) &
                      (q.AP_out >= a_n.AP_out - ap_tol)]
            if not len(cands):
                continue
            best = cands.loc[cands.insider_emp_auc.idxmax()]
            gains.append(float(best.insider_emp_auc - a_n.insider_emp_auc))
            seeds_used.append(s)
        if len(gains) >= 3:
            g = np.asarray(gains)
            tcrit = stats.t.ppf(0.975, max(len(g) - 1, 1))
            rows.append(dict(new=nd, n=len(g), mean_gain=float(g.mean()),
                             lo95=float(g.mean() - tcrit * g.std(ddof=1)
                                        / np.sqrt(len(g))),
                             p_signflip=signflip_p(g)))
    return pd.DataFrame(rows)


def meta_stouffer(df, p_col="p", group=("new",)):
    """Stouffer combined z over corpora + Holm-adjusted p; one row per group."""
    rows = []
    for key, sub in df.groupby(list(group)):
        p = np.asarray(sub[p_col], float).clip(1e-4, 1 - 1e-4)
        z = stats.norm.isf(p)
        zc = float(z.sum() / np.sqrt(len(z)))
        p_comb = float(stats.norm.sf(zc))
        m = len(p)
        order = np.argsort(p)
        holm = np.minimum.accumulate((m - np.arange(m)) * p[order])
        holm = holm[np.argsort(order)]
        rows.append(dict(**dict(zip(group, [key] if len(group) == 1 else key)),
                         corpora=m, z_combined=zc, p_combined=p_comb,
                         p_holm=float(holm.min())))
    return pd.DataFrame(rows)
