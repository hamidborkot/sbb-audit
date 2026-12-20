"""Numpy GBDT engine with per-employee leaf-support constraints (the defense layer).

All boosted-tree defenses live on ONE engine so SBB is compared against
regularization / capacity baselines of the same architecture:

    plain GBDT                -> nb_base
    + L2 leaf reg (calibrated)-> nb_r2reg
    + per-employee gradient
      clipping capK           -> nb_r2reg_capK   (empirical defense, NOT DP)
    capacity baselines        -> nbc_L4 (max_leaves=4), nbc_M200 (min_leaf=200),
                                 nbc_L4_M200 (both)
    SBB s-variant             -> sbb_sK : every leaf keeps each employee's
                                  gradient-mass share <= K%
    SBB e-variant             -> sbb_eK : every leaf keeps effective
                                  contributors >= K,
                                  eff(leaf) = 1 / sum_u share_u^2 (inverse Herfindahl)
    employee bagging          -> sbb_bag50

Split acceptance rule: a split is valid only if BOTH children satisfy the active
constraint AND the min-leaf rule; leaves that cannot split further stay as they are.
`max_leaf_share_` / `min_leaf_eff_` are recomputed after every round for the
invariant assertion (must satisfy the bound; the notebook asserted the same).
"""
import numpy as np


def _bin_edges(X, n_bins):
    """Per-feature quantile bin edges (data-dependent, as in the DP module docstring)."""
    edges = []
    qs = np.linspace(0, 1, min(n_bins, 256) + 1)[1:-1]
    for j in range(X.shape[1]):
        e = np.unique(np.quantile(X[:, j], qs))
        edges.append(e)
    return edges


class _Node:
    __slots__ = ("feat", "bin", "left", "right", "value")

    def __init__(self):
        self.feat = -1
        self.bin = -1
        self.left = None
        self.right = None
        self.value = 0.0


class SBBGBDT:
    def __init__(self, rounds=200, lr=0.1, max_leaves=8, min_leaf=100, lam=10.0,
                 n_bins=64, depth=3, max_share=None, min_eff=None, emp_cap=None,
                 bag_frac=1.0, seed=0, feat_subset=8, record_shares=False):
        self.rounds, self.lr, self.max_leaves = int(rounds), float(lr), int(max_leaves)
        self.min_leaf, self.lam, self.n_bins = int(min_leaf), float(lam), int(n_bins)
        self.depth, self.max_share, self.min_eff = int(depth), max_share, min_eff
        self.emp_cap, self.bag_frac, self.seed = emp_cap, float(bag_frac), int(seed)
        self.feat_subset = int(feat_subset)
        self.record_shares = bool(record_shares)
        self.max_leaf_share_ = 0.0
        self.min_leaf_eff_ = np.inf
        self._base = 0.0
        self._trees = []            # (root, edges, fidx)
        self._leaf_mass = {}         # (tree_i, leaf_path_id) -> (emp_idx, mass)

    # ---------------------------------------------------------------- helpers
    def _leaf_iter(self, root, Xb, idx):
        """Yield (node, row_indices) for every leaf under `root`."""
        if root.left is None:
            yield root, idx
        else:
            lm = Xb[idx, root.feat] <= root.bin
            yield from self._leaf_iter(root.left, Xb, idx[lm])
            yield from self._leaf_iter(root.right, Xb, idx[~lm])

    def _assign_bins(self, X, edges, fidx):
        out = np.empty((X.shape[0], len(fidx)), np.int32)
        for k, j in enumerate(fidx):
            e = edges[k]
            out[:, k] = np.searchsorted(e, X[:, j], side="right") if len(e) else 0
        return out

    def _constraint_ok(self, mass_by_emp, total):
        """mass_by_emp: |g| mass per employee on one candidate side (vector)."""
        sh = mass_by_emp[mass_by_emp > 0]
        if len(sh) == 0:
            return False
        if self.max_share is not None:
            if len(sh) < 2 or sh.max() / total > self.max_share + 1e-12:
                return False
        if self.min_eff is not None:
            eff = 1.0 / float(np.sum((sh / total) ** 2))
            if eff < self.min_eff - 1e-9:
                return False
        return True

    # ------------------------------------------------------------------- fit
    def fit(self, X, y, emp, train_mask=None):
        X = np.asarray(X, np.float32)
        y = np.asarray(y).astype(np.float64)
        emp = np.asarray(emp, np.int64)
        n = len(y)
        n_emp = int(emp.max()) + 1
        rng = np.random.default_rng(self.seed)
        if train_mask is None:
            train_mask = np.ones(n, bool)
        else:
            train_mask = np.asarray(train_mask, bool)
        p = float(y[train_mask].mean()) if train_mask.any() else 0.5
        p = min(max(p, 1e-6), 1 - 1e-6)
        self._base = float(np.log(p / (1 - p)))
        F = np.full(n, self._base)
        self._trees, self._leaf_mass = [], {}
        self.max_leaf_share_, self.min_leaf_eff_ = 0.0, np.inf
        all_f = np.arange(X.shape[1])
        emp_norm_mean = None
        for rnd in range(self.rounds):
            mu = 1.0 / (1.0 + np.exp(-np.clip(F, -30, 30)))
            g = mu - y
            h = mu * (1.0 - mu)                     # logistic hessian
            g_tr = g
            if self.emp_cap is not None:
                mass = np.bincount(emp[train_mask],
                                   weights=np.abs(g)[train_mask], minlength=n_emp)
                norm = np.sqrt(mass)
                if emp_norm_mean is None:
                    emp_norm_mean = float(norm[norm > 0].mean()) or 1.0
                capn = self.emp_cap * emp_norm_mean
                scale = np.ones(n_emp)
                over = norm > capn
                scale[over] = capn / np.maximum(norm[over], 1e-12)
                g_tr = g * scale[emp]
            bag = train_mask
            if self.bag_frac < 1.0:
                chosen = rng.choice(np.flatnonzero(train_mask),
                                    max(1, int(self.bag_frac * train_mask.sum())),
                                    replace=False)
                bag = np.zeros(n, bool)
                bag[chosen] = True
            pred, edges, fidx = self._grow(X, g_tr, h, emp, bag, n_emp, rng, rnd)
            F += self.lr * pred
        return self

    def _grow(self, X, g, h, emp, mask, n_emp, rng, rnd):
        idx_all = np.flatnonzero(mask)
        n_feat = X.shape[1]
        k = min(self.feat_subset, n_feat)
        fidx = rng.choice(n_feat, k, replace=False) if k < n_feat else np.arange(n_feat)
        Xsub = X[np.ix_(idx_all, fidx)]
        edges = _bin_edges(Xsub, self.n_bins)
        Xb_all = self._assign_bins(X, edges, fidx)
        root = _Node()
        max_nodes = max(1, self.max_leaves - 1)
        frontier = [(root, idx_all)]
        grown = 0
        for _depth in range(self.depth):
            nxt = []
            for node, idx in frontier:
                if grown >= max_nodes or len(idx) < 2 * self.min_leaf:
                    continue
                best = None
                g_abs = np.abs(g[idx])
                g_sgn = g[idx]
                emp_idx = emp[idx]
                for kcol in range(len(fidx)):
                    bins = Xb_all[idx, kcol]
                    nb = len(edges[kcol]) + 1
                    if nb < 2:
                        continue
                    # signed sums and counts per bin
                    gsum_bin = np.bincount(bins, weights=g_sgn, minlength=nb)
                    cnt_bin = np.bincount(bins, minlength=nb)
                    cg = np.cumsum(gsum_bin)
                    cc = np.cumsum(cnt_bin)
                    # employee |g| mass per bin
                    key = (bins.astype(np.int64) * n_emp + emp_idx)
                    emp_bin = np.bincount(key, weights=g_abs, minlength=nb * n_emp)
                    emp_bin = emp_bin.reshape(nb, n_emp)
                    cum_emp = np.cumsum(emp_bin, axis=0)  # mass by employee for bins<=b
                    tot = g_abs.sum()
                    for b in range(nb - 1):
                        nl, nr = int(cc[b]), int(len(idx) - cc[b])
                        if nl < self.min_leaf or nr < self.min_leaf:
                            continue
                        gl, gr = float(cg[b]), float(cg[-1] - cg[b])
                        quality = gl * gl / (nl + self.lam) + gr * gr / (nr + self.lam)
                        if best is not None and quality <= best[0]:
                            # constraint check is expensive; only check improving splits
                            continue
                        ml = cum_emp[b]
                        mr = emp_bin[b + 1:].sum(axis=0)
                        tot_l, tot_r = float(ml.sum()), float(mr.sum())
                        if not (self._constraint_ok(ml, max(tot_l, 1e-12)) and
                                self._constraint_ok(mr, max(tot_r, 1e-12))):
                            continue
                        best = (quality, kcol, b)
                if best is None:
                    continue
                _, kcol, b = best
                node.feat, node.bin = kcol, int(b)
                node.left, node.right = _Node(), _Node()
                lm = Xb_all[idx, kcol] <= b
                nxt += [(node.left, idx[lm]), (node.right, idx[~lm])]
                grown += 1
            frontier = nxt
            if not frontier:
                break
        # leaf values: Newton step  value = -G / (H + lam)  (descent direction)
        pred = np.zeros(len(g))
        leaf_id = 0
        for node, idxl in self._leaf_iter(root, Xb_all, np.arange(len(g))):
            sub = idxl if idxl is not None else np.array([], int)
            tr = sub[mask[sub]] if len(sub) else sub   # training rows only
            n_in = int(len(tr))
            gsum = float(g[tr].sum()) if n_in else 0.0
            hsum = float(h[tr].sum()) if n_in else 0.0
            denom = hsum + self.lam
            # degenerate leaf (pure negatives, hessian ~ 0, lam = 0): stay at 0
            node.value = 0.0 if denom < 1e-6 else -gsum / denom
            node.value = float(np.clip(node.value, -8.0, 8.0))
            pred[sub] = node.value
            if n_in > 0:
                gm = np.bincount(emp[tr], weights=np.abs(g[tr]),
                                 minlength=n_emp)
                tot = float(np.abs(g[tr]).sum())
                if tot > 0:
                    sh = gm[gm > 0] / tot
                    self.max_leaf_share_ = max(self.max_leaf_share_, float(sh.max()))
                    self.min_leaf_eff_ = min(self.min_leaf_eff_,
                                             1.0 / float(np.sum(sh ** 2)))
                    if self.record_shares:
                        ei = np.flatnonzero(gm > 0)
                        self._leaf_mass[(len(self._trees), leaf_id)] = (ei, gm[ei] / tot)
            leaf_id += 1
        self._trees.append((root, edges, fidx))
        return pred, edges, fidx

    # ---------------------------------------------------------------- predict
    def decision_function(self, X):
        X = np.asarray(X, np.float32)
        out = np.full(X.shape[0], self._base, np.float64)
        for root, edges, fidx in self._trees:
            Xb = self._assign_bins(X, edges, fidx)
            for node, idx in self._leaf_iter(root, Xb, np.arange(X.shape[0])):
                if len(idx):
                    out[idx] += self.lr * node.value
        return out

    def leaf_ids(self, X):
        """(rounds, n) matrix of global leaf ids (tree-major) for influence analysis."""
        X = np.asarray(X, np.float32)
        out = np.zeros((len(self._trees), X.shape[0]), np.int64)
        for t, (root, edges, fidx) in enumerate(self._trees):
            Xb = self._assign_bins(X, edges, fidx)
            for lid, (node, idx) in enumerate(self._leaf_iter(root, Xb,
                                                              np.arange(X.shape[0]))):
                out[t, idx] = lid
        return out

    def employee_leaf_shares(self, X, y, emp, mask):
        """Per-employee leaf-concentration profile on masked rows.

        Returns dict of arrays (n_emp,): I (influence share), maxshare, eci, struct.
        I_u  = sum over (tree, leaf) of (u's |g| mass in leaf)^2 / leaf |g| mass,
               normalized to sum 1 (BoostIn-style squared self-contribution).
        maxshare_u = max leaf share of u.  eci_u = effective contributors of u's
        dominant leaf. struct_u = mean leaf occupancy of u's windows.
        """
        X = np.asarray(X, np.float32)
        y = np.asarray(y).astype(float)
        emp = np.asarray(emp, np.int64)
        idx = np.flatnonzero(np.asarray(mask, bool))
        n_emp = int(emp.max()) + 1
        I = np.zeros(n_emp)
        maxsh = np.zeros(n_emp)
        eci = np.zeros(n_emp)
        emp_win = emp[idx]
        mu = 1.0 / (1.0 + np.exp(-np.clip(self.decision_function(X[idx]), -30, 30)))
        g = np.abs(mu - y[idx])
        L = self.leaf_ids(X[idx])
        row_leaf_size = np.zeros(len(idx))
        for t, (root, edges, fidx) in enumerate(self._trees):
            lids = L[t]
            for lid in np.unique(lids):
                sel = lids == lid
                rows = idx[sel]
                row_leaf_size[sel] = len(rows)
                gm = np.bincount(emp[rows], weights=g[sel], minlength=n_emp)
                tot = float(g[sel].sum())
                if tot <= 0:
                    continue
                nz = np.flatnonzero(gm > 0)
                ms = gm[nz] / tot
                I[nz] += (gm[nz] ** 2) / tot
                maxsh[nz] = np.maximum(maxsh[nz], ms)
                eci[nz] = np.maximum(eci[nz], 1.0 / float(np.sum(ms ** 2)))
        if I.sum() > 0:
            I /= I.sum()
        counts = np.bincount(emp_win, minlength=n_emp)
        sums = np.bincount(emp_win, weights=row_leaf_size, minlength=n_emp)
        with np.errstate(invalid="ignore", divide="ignore"):
            struct = np.where(counts > 0, sums / np.maximum(counts, 1), 0.0)
        return dict(I=I, maxshare=maxsh, eci=eci, struct=struct)
