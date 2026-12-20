
"""tifs_dp.py -- data-oblivious-structure DP-GBDT with unit-level (employee or window) clipping and Gaussian leaf noise.
Privacy accounting: add/remove adjacency of ONE unit. Each tree releases the clipped per-unit leaf vector sum
(G, 4H) with L2 sensitivity C -> rho_tree = C^2/(2 sigma^2); T trees compose to rho = T*rho_tree (zCDP);
(eps, delta) via eps = rho + 2*sqrt(rho*ln(1/delta)) (conservative standard conversion).
NOT accounted (state in the paper): quantile bin edges and the set of non-constant features are computed from the
training data; the channel list, C, lr, T, depth were tuned non-privately; pos_w and init_logit are fixed constants.
"""
import numpy as np
from scipy.special import expit

def eps_to_rho(eps, delta):
    L = np.log(1.0 / delta); return float((np.sqrt(eps + L) - np.sqrt(L)) ** 2)

class ObliviousDPGBDT:
    def __init__(self, unit="employee", eps=8.0, delta=None, T=40, depth=3, lr=1.0, C=5.0, lam=1.0, n_bins=16,
                 pos_w=20.0, init_logit=-5.3, vmax=3.0, channels=None, seed=0):
        assert unit in ("employee", "window")
        self.unit, self.eps, self.T, self.depth, self.lr, self.C, self.lam = unit, float(eps), T, depth, lr, C, lam
        self.n_bins, self.pos_w, self.init_logit, self.vmax, self.channels, self.seed = n_bins, pos_w, init_logit, vmax, channels, seed
        self.delta = delta if delta is not None else (1e-4 if unit == "employee" else 1e-5)

    def _bin(self, S):
        return np.stack([np.searchsorted(e, S[:, j], side="right") for j, e in enumerate(self.edges_)], 1).astype(np.uint8)

    def _leaf(self, Xb, feats, thr):
        leaf = np.zeros(len(Xb), np.int64)
        for l, (f, t) in enumerate(zip(feats, thr)): leaf |= (Xb[:, f] >= t).astype(np.int64) << l
        return leaf

    def fit(self, X, y, emp):
        rng = np.random.default_rng(self.seed); n, d = X.shape
        self.cols_ = np.arange(d) if self.channels is None else np.asarray(self.channels, int)
        S = X[:, self.cols_]; samp = S if n <= 50000 else S[rng.choice(n, 50000, replace=False)]
        qs = np.linspace(0, 1, self.n_bins + 1)[1:-1]
        self.edges_ = [np.unique(np.quantile(samp[:, j], qs)) for j in range(S.shape[1])]
        usable = [j for j, e in enumerate(self.edges_) if len(e) > 0]; assert usable, "no non-constant channels"
        Xb = self._bin(S)
        u = np.unique(emp, return_inverse=True)[1] if self.unit == "employee" else np.arange(n); U = int(u.max()) + 1
        L = 2 ** self.depth; private = np.isfinite(self.eps)
        if private:
            self.rho_ = eps_to_rho(self.eps, self.delta); self.sigma_ = self.C * np.sqrt(self.T / (2 * self.rho_))
        else:
            self.rho_, self.sigma_ = np.inf, 0.0
        w = np.where(y == 1, self.pos_w, 1.0); s = np.full(n, self.init_logit); self.trees_ = []; self.max_norm_ = 0.0
        for _ in range(self.T):
            feats = rng.choice(usable, self.depth); thr = [int(rng.integers(1, len(self.edges_[f]) + 1)) for f in feats]
            leaf = self._leaf(Xb, feats, thr); p = expit(s)
            g, h = w * (p - y), w * p * (1 - p); key = u * L + leaf
            V = np.concatenate([np.bincount(key, g, U * L).reshape(U, L), 4 * np.bincount(key, h, U * L).reshape(U, L)], 1)
            if private:
                nr = np.linalg.norm(V, axis=1); V = V * np.minimum(1.0, self.C / np.maximum(nr, 1e-12))[:, None]
                self.max_norm_ = max(self.max_norm_, float(np.linalg.norm(V, axis=1).max()))
                assert self.max_norm_ <= self.C + 1e-6, "clipping invariant violated"
            Ssum = V.sum(0)
            if private: Ssum = Ssum + rng.normal(0.0, self.sigma_, 2 * L)
            G, H = Ssum[:L], np.maximum(Ssum[L:] / 4.0, 0.0)
            v = np.clip(-self.lr * G / (H + self.lam), -self.vmax, self.vmax)
            s = s + v[leaf]; self.trees_.append((feats, thr, v))
        return self

    def decision_function(self, X):
        Xb = self._bin(X[:, self.cols_]); s = np.full(len(X), self.init_logit)
        for feats, thr, v in self.trees_: s = s + v[self._leaf(Xb, feats, thr)]
        return s
