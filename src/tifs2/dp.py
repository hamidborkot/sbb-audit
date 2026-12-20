"""DP negative baseline: data-oblivious-structure DP-GBDT (unit-level clipping +
Gaussian leaf noise, zCDP accounting), the support-requirement theory table, and
the consortium-scaling experiment.

Accounting (from the notebook's tifs_dp.py docstring): add/remove adjacency of ONE
unit (employee or window). Each tree releases the clipped per-unit leaf gradient
sum with L2 sensitivity C: rho_tree = C^2 / (2 sigma^2); T trees compose to
rho = T * rho_tree; (eps, delta) via eps = rho + 2 sqrt(rho ln(1/delta)).
NOT accounted (stated in the paper): quantile bin edges, the non-constant feature
set, and the non-private channel tuning.
"""
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score


def eps_to_rho(eps, delta=1e-4):
    L = np.log(1.0 / delta)
    return float((np.sqrt(eps + L) - np.sqrt(L)) ** 2)


def rho_to_eps(rho, delta=1e-4):
    L = np.log(1.0 / delta)
    return float(rho + 2.0 * np.sqrt(rho * L))


def required_support(eps, T=40, s=3.0, delta=1e-4):
    """Necessary distinct-insider support per leaf for SNR >= s at budget eps:
    n_s >= s * sqrt(T / (2 rho))."""
    rho = eps_to_rho(eps, delta)
    return float(s * np.sqrt(T / (2.0 * rho)))


class ObliviousDPGBDT:
    """Oblivious (data-independent structure) DP-GBDT.

    Tree structure (feature, threshold per level) is chosen from a fixed grid
    (data-independent): quantile edges from the public schema, features in a
    seeded random order. Only leaf VALUES are computed from data: per-unit
    (employee) clipped gradient sums + Gaussian noise.
    """

    def __init__(self, unit="employee", eps=8.0, delta=1e-4, C=3.0, lr=1.0, T=40,
                 depth=3, seed=0, n_bins=32):
        self.unit, self.eps, self.delta, self.C = unit, float(eps), delta, float(C)
        self.lr, self.T, self.depth, self.seed, self.n_bins = lr, int(T), int(depth), \
            int(seed), int(n_bins)

    def fit(self, X, y, emp):
        X = np.asarray(X, np.float32)
        y = np.asarray(y).astype(float)
        emp = np.asarray(emp, np.int64)
        n, n_emp = len(y), int(emp.max()) + 1
        rng = np.random.default_rng(self.seed)
        p = min(max(y.mean(), 1e-6), 1 - 1e-6)
        self._base = float(np.log(p / (1 - p)))
        F = np.full(n, self._base)
        rho = eps_to_rho(self.eps, self.delta)
        sigma = self.C * np.sqrt(self.T / (2.0 * rho))     # per-tree noise
        # oblivious structure: same feature+threshold grid every tree (data-
        # independent): features in a seeded random order, thresholds at fixed
        # quantiles of [0,1] mapped to per-feature min..max range
        feats = rng.choice(X.shape[1], min(self.depth, X.shape[1]), replace=False)
        rng.shuffle(feats)
        ranges = [(float(X[:, j].min()), float(X[:, j].max()) + 1e-9)
                  for j in range(X.shape[1])]
        qts = np.linspace(0.0, 1.0, self.n_bins + 1)[1:-1]
        self._plan = []
        for t in range(self.T):
            lvl = []
            for d in range(self.depth):
                fj = int(feats[d % len(feats)])
                q = qts[(t + d) % len(qts)] if len(qts) else 0.5
                lo, hi = ranges[fj]
                lvl.append((fj, float(lo + q * (hi - lo))))
            self._plan.append(lvl)
        n_leaves = 2 ** max(self.depth, 1)
        self._leafvals = [np.zeros(n_leaves) for _ in range(self.T)]
        for t, lvl in enumerate(self._plan):
            mu = 1.0 / (1.0 + np.exp(-np.clip(F, -30, 30)))
            g = mu - y
            leaf_id = np.zeros(n, np.int64)
            for d, (fj, thr) in enumerate(lvl):
                leaf_id = leaf_id * 2 + (X[:, fj] > thr).astype(np.int64)
            vals = self._leafvals[t]
            for lf in range(n_leaves):
                m = leaf_id == lf
                if not m.any():
                    continue
                if self.unit == "employee":
                    # per-employee clipped gradient sum, weighted by window share
                    ge = np.bincount(emp[m], weights=g[m], minlength=n_emp)
                    ge = np.clip(ge, -self.C, self.C)
                    gm = np.bincount(emp[m], minlength=n_emp).astype(float)
                    share = gm / max(gm.sum(), 1.0)
                    vals[lf] = float((ge * share).sum())
                else:
                    gw = np.clip(g, -self.C / np.sqrt(n), self.C / np.sqrt(n))
                    vals[lf] = float(gw[m].mean())
            vals += rng.normal(0, sigma, n_leaves)
            F += self.lr * vals[leaf_id]
        return self

    def decision_function(self, X):
        X = np.asarray(X, np.float32)
        out = np.full(X.shape[0], self._base, float)
        for t, lvl in enumerate(self._plan):
            leaf_id = np.zeros(X.shape[0], np.int64)
            for d, (fj, thr) in enumerate(lvl):
                leaf_id = leaf_id * 2 + (X[:, fj] > thr).astype(np.int64)
            out += self.lr * self._leafvals[t][leaf_id]
        return out


def support_theory_table(eps_grid=(1, 2, 4, 8, 16), T=40, s=3.0, delta=1e-4):
    rows = [dict(eps=e, rho=eps_to_rho(e, delta),
                 T40_s3=required_support(e, T=40, s=s, delta=delta),
                 T20_s3=required_support(e, T=20, s=s, delta=delta),
                 T10_s3=required_support(e, T=10, s=s, delta=delta))
            for e in eps_grid]
    return pd.DataFrame(rows)


def run_dp_gate(d, project, release, channels, verbose=True):
    """Gate 2A utility screen of the DP channels (employee-disjoint OOF AP)."""
    from .config import runs_dir
    from .contract import save_atomic
    from .detection import detection_oof
    out = runs_dir(project, release, "dp")

    def dp_fitter(eps, C_, lr_, T_, dep_):
        return lambda X, y, emp, mask, seed: ObliviousDPGBDT(
            unit=channels.get("unit", "employee"), eps=float(eps), C=C_, lr=lr_,
            T=T_, depth=dep_, seed=seed).fit(X[mask], y[mask], emp[mask])

    rows = []
    for eps in channels["eps"]:
        for C_ in channels["C"]:
            for lr_ in channels["lr"]:
                for T_ in channels["T"]:
                    for dep_ in channels["depth"]:
                        aps = []
                        for rep, s in detection_oof(
                                d["X"], d["y"], d["emp"], d["is_ins"],
                                dp_fitter(eps, C_, lr_, T_, dep_), 3, 1, 0):
                            ok = np.isfinite(s)
                            if ok.sum() and np.asarray(d["y"])[ok].sum() > 0:
                                aps.append(average_precision_score(
                                    np.asarray(d["y"])[ok], s[ok]))
                        rows.append(dict(eps=eps, C=C_, lr=lr_, T=T_, depth=dep_,
                                         AP=float(np.mean(aps)) if aps else np.nan))
    df = pd.DataFrame(rows)
    save_atomic(df, out / "dp_gate2a.csv")
    return df


def run_consortium(data_by_release, project, seeds=(1, 2, 3),
                   n_grid=(10, 20, 40, 80, 130), eps_grid=(1, 2, 4, 8, 16),
                   verbose=True):
    """Consortium scaling: pool releases; does employee-level DP become usable as
    more insiders are pooled? Retention is measured against the SAME oblivious
    architecture without noise (isolates the noise cost from the architecture gap).
    """
    from .config import runs_dir
    from .contract import save_atomic
    out = runs_dir(project, "_all", "consortium")
    Xs, ys, es, ins_l, off = [], [], [], [], 0
    for r, d in data_by_release.items():
        Xs.append(np.asarray(d["X"], np.float32))
        ys.append(np.asarray(d["y"]).astype(int))
        es.append(np.asarray(d["emp"]) + off)
        ins_l.append(np.asarray(d["is_ins"]).astype(bool))
        off += len(d["is_ins"])
    X, y, emp, insp = np.vstack(Xs), np.concatenate(ys), np.concatenate(es), \
        np.concatenate(ins_l)
    rows = []

    def fit_dp(mask, eps, seed, C=3.0, lr=1.0, T=40, dep=3):
        return ObliviousDPGBDT(unit="employee", eps=eps, C=C, lr=lr, T=T,
                               depth=dep, seed=seed).fit(X[mask], y[mask], emp[mask])

    def recall_at(y_, s_, fpr=0.01):
        neg = s_[y_ == 0]
        return float((s_[y_ == 1] > np.quantile(neg, 1 - fpr)).mean()) \
            if (y_ == 1).any() and len(neg) else float("nan")

    for seed in seeds:
        rng = np.random.default_rng(1000 + seed)
        ins_e, ben_e = np.flatnonzero(insp), np.flatnonzero(~insp)
        te_e = np.r_[rng.choice(ins_e, int(0.25 * len(ins_e)), replace=False),
                     rng.choice(ben_e, int(0.25 * len(ben_e)), replace=False)]
        test = np.isin(emp, te_e)
        tr_ins, tr_ben = np.setdiff1d(ins_e, te_e), np.setdiff1d(ben_e, te_e)
        for n_ins in n_grid:
            if n_ins > len(tr_ins):
                continue
            keep_e = np.r_[rng.choice(tr_ins, n_ins, replace=False), tr_ben]
            trm = np.isin(emp, keep_e)
            for method, eps in [("odt_nonprivate", np.inf)] + \
                    [(f"dp_eps{e}", e) for e in eps_grid]:
                m = fit_dp(trm, eps if eps != np.inf else 1e6, seed)
                s = np.asarray(m.decision_function(X[test]))
                rows.append(dict(seed=seed, n_insiders=n_ins, method=method,
                                 eps=(None if eps == np.inf else eps),
                                 AP=float(average_precision_score(y[test], s)),
                                 R1=recall_at(y[test], s)))
                if verbose:
                    print(f"seed {seed} N={n_ins:3d} {method} AP "
                          f"{rows[-1]['AP']:.4f}", flush=True)
    df = pd.DataFrame(rows)
    save_atomic(df, out / "consortium_scaling.csv")
    if len(df):
        g = df.groupby(["n_insiders", "method"]).AP.agg(["mean", "std"]).reset_index()
        ob = g[g.method == "odt_nonprivate"].set_index("n_insiders")["mean"]
        g["retention_vs_odt"] = g.apply(
            lambda r_: r_["mean"] / ob.get(r_.n_insiders, np.nan), axis=1)
        save_atomic(g, out / "consortium_summary.csv")
        thr = []
        for e in eps_grid:
            sub = g[g.method == f"dp_eps{e}"].sort_values("n_insiders")
            ok = sub[sub.retention_vs_odt >= 0.8]
            thr.append(dict(eps=e,
                            min_insiders_for_80pct_odt=int(ok.n_insiders.iloc[0])
                            if len(ok) else f">{int(sub.n_insiders.max())}",
                            best_retention=round(float(sub.retention_vs_odt.max()), 3),
                            predicted_support_s3_T40=round(required_support(e), 1)))
        save_atomic(pd.DataFrame(thr), out / "consortium_threshold.csv")
    return df
