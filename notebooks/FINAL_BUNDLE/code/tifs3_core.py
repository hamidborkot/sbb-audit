
"""tifs3_core.py -- self-contained library (numpy / pandas / scikit-learn / scipy only).
v3 changes vs tifs2: 255-bin booster + automatic calibration against HGB, gradient-only clipping (ECGB), leaf-level employee clipping (ECL),
HGB-based CAP / weighting baselines, averaging-null canary test, canary AP excludes canary employees, paired-seed G3 test."""
import hashlib, json, os, pickle, re, time
from pathlib import Path
import numpy as np, pandas as pd
from scipy.special import expit
from scipy.stats import spearmanr, norm
from sklearn.ensemble import HistGradientBoostingClassifier, IsolationForest
from sklearn.metrics import average_precision_score, roc_auc_score
import warnings; warnings.filterwarnings("ignore")

VERSION = "tifs3_v1"
def log(*a): print(*a, flush=True)
def atomic_json(path, obj):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True); tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, default=str), encoding="utf-8"); os.replace(tmp, path)
def atomic_csv(path, frame):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True); tmp = path.with_name(path.name + ".tmp"); frame.to_csv(tmp, index=False); os.replace(tmp, path)
def runs_dir(project, release, block):
    p = Path(project) / "results" / "tifs3_runs" / release / block; p.mkdir(parents=True, exist_ok=True); return p

# ------------------------------------------------------------------ contract
def _n(c): return re.sub(r"[^a-z0-9]", "", str(c).lower())
USER_NAMES = ("user", "userkey", "employee", "employeeid", "userid")
LABEL_NAMES = ("yoff", "label", "officiallabel", "ylabel", "y", "target")
NON_FEATURE = set(USER_NAMES) | set(LABEL_NAMES) | {"daystart", "startidx", "windowid", "sessionid", "timestamp", "date", "time", "starttime", "endtime", "day", "week", "rowid", "index", "split", "scenario", "unnamed0"}
FORBIDDEN_EXACT = {"O", "C", "E", "A", "N"}
FORBIDDEN_NORM = {"pbidrift", "pbialert", "aifscore", "aifalert", "rolechanges", "deptchanges"}

def find_contract(project, release, overrides=None):
    project = Path(project)
    if overrides and release in overrides: return Path(overrides[release])
    if release.lower() == "lanl": cands = [project / "results" / "lanl" / "lanl_userday_windows_rawcontract.csv"]
    else: cands = [project / "results" / release / "official_fed_windows_rawcontract.csv", project / "results" / release / "official_fed_windows_raw_contract.csv"]
    for c in cands:
        if c.is_file(): return c
    hits = list((project / "results").glob(f"{release}/*rawcontract*.csv"))
    if len(hits) == 1: return hits[0]
    raise FileNotFoundError(f"No contract CSV for {release}. Tried {[str(c) for c in cands]}. Pass overrides={{'{release}': r'...csv'}}.")

def load_contract(csv_path, expect=None):
    df = pd.read_csv(csv_path)
    ucol = next((c for k in USER_NAMES for c in df.columns if _n(c) == k), None); ycol = next((c for k in LABEL_NAMES for c in df.columns if _n(c) == k), None)
    if not (ucol and ycol): raise RuntimeError(f"need user and label columns; found {list(df.columns)[:12]}")
    feats = [c for c in df.columns if _n(c) not in NON_FEATURE and c not in (ucol, ycol) and pd.api.types.is_numeric_dtype(df[c])]
    dropped = [c for c in feats if c in FORBIDDEN_EXACT or _n(c) in FORBIDDEN_NORM]; feats = [c for c in feats if c not in dropped]
    X = df[feats].to_numpy(np.float32); y = pd.to_numeric(df[ycol], errors="raise").to_numpy(np.int8)
    if not np.isfinite(X).all(): raise RuntimeError("non-finite features")
    if not set(np.unique(y)) <= {0, 1}: raise RuntimeError("labels are not binary")
    names = df[ucol].astype(str).str.strip().str.upper(); codes, uniq = pd.factorize(names, sort=True); emp = codes.astype(np.int64)
    n_emp = int(emp.max() + 1); is_ins = np.zeros(n_emp, bool); is_ins[np.unique(emp[y == 1])] = True
    info = dict(csv=str(csv_path), rows=int(len(df)), positives=int(y.sum()), prevalence=float(y.mean()), employees=n_emp, insider_employees=int(is_ins.sum()),
                n_features=len(feats), features=feats, dropped=dropped, sha256=hashlib.sha256(X.tobytes() + emp.tobytes() + y.tobytes()).hexdigest())
    for k, v in (expect or {}).items():
        if info[k] != v: raise RuntimeError(f"contract mismatch {k}: got {info[k]}, expected {v}")
    return dict(X=X, y=y, emp=emp, is_ins=is_ins, feats=feats, info=info, names=np.asarray(uniq), sets=None)

def pooled_auc_ceiling(pi): return 0.5 + pi - 0.5 * pi ** 2
def emp_folds(is_ins, k, seed):
    rng = np.random.default_rng(seed); fold = np.zeros(len(is_ins), int)
    for grp in (np.flatnonzero(is_ins), np.flatnonzero(~is_ins)):
        grp = rng.permutation(grp); fold[grp] = np.arange(len(grp)) % k
    return fold

def feasible_grid(d, total, ks=(1, 2, 5, 10, 20)):
    """Canary cells (m employees x k windows, m*k ~= total) for which enough ordinary employees have >= k+3 windows."""
    cnt = np.bincount(d["emp"], minlength=len(d["is_ins"])); ok = (~d["is_ins"])
    return [(total // k, k) for k in ks if total // k >= 5 and int((ok & (cnt >= k + 3)).sum()) >= total // k]

def cap_positive_windows(idx, y, emp, k, rng):
    """EMPIRICAL (label-dependent) cap: keep <= k positive windows per employee. Not differential privacy."""
    pos = idx[y[idx] == 1]; neg = idx[y[idx] == 0]
    if len(pos) == 0: return np.sort(neg)
    pos = pos[rng.permutation(len(pos))]; pos = pos[np.argsort(emp[pos], kind="stable")]
    e = emp[pos]; first = np.r_[0, np.flatnonzero(np.diff(e)) + 1]
    rank = np.arange(len(pos)) - np.repeat(first, np.diff(np.r_[first, len(pos)]))
    return np.sort(np.r_[neg, pos[rank < k]])

def employee_weights(idx, y, emp, alpha, w):
    """Positive windows weighted by n_pos(employee)^-alpha, renormalised so the total positive weight is unchanged."""
    m = y[idx] == 1
    if alpha and m.any():
        e = emp[idx]; npos = np.bincount(e[m], minlength=int(emp.max()) + 1).astype(float); fac = npos[e[m]] ** (-alpha); fac *= m.sum() / fac.sum(); w = w.copy(); w[m] *= fac
    return w

# ------------------------------------------------------------------ HistBooster
class HistBooster:
    """Newton boosting on 255-bin histograms (logistic loss, class-weighted, leaf-wise trees). Per-employee instrumentation + defenses:
    cap_k (CAP_K), wt_alpha (employee weighting), clip_q (ECGB: per-round employee gradient-mass clipping; ONLY gradients are scaled, Hessians are not,
    as in DP-GBDT gradient clipping), leaf_clip_c (ECL: each employee's gradient sum in each leaf is clipped to c 'window-equivalents')."""
    def __init__(self, rounds=200, lr=0.1, max_leaves=8, min_leaf=100, lam=10.0, n_bins=255, pos_cap=50.0, colsample=1.0,
                 clip_q=None, leaf_clip_c=None, cap_k=None, wt_alpha=None, seed=0, track=False):
        assert n_bins <= 255 and max_leaves <= 127
        self.rounds, self.lr, self.max_leaves, self.min_leaf, self.lam, self.n_bins = rounds, lr, max_leaves, min_leaf, lam, n_bins
        self.pos_cap, self.colsample, self.clip_q, self.leaf_clip_c, self.cap_k, self.wt_alpha, self.seed, self.track = pos_cap, colsample, clip_q, leaf_clip_c, cap_k, wt_alpha, seed, track

    def _bin(self, X):
        return np.stack([np.searchsorted(e, X[:, j], side="right") for j, e in enumerate(self.edges_)], 1).astype(np.uint8)

    def _grow(self, Xt, g, h, cols):
        du, nb, lam, minleaf = Xt.shape[1], self.n_bins, self.lam, self.min_leaf; n = len(g); off = (np.arange(du) * nb)[None, :]
        node = np.zeros(n, np.int16)
        def hist(rows):
            flat = (Xt[rows].astype(np.intp) + off).ravel()
            G = np.bincount(flat, np.repeat(g[rows], du), du * nb).reshape(du, nb); H = np.bincount(flat, np.repeat(h[rows], du), du * nb).reshape(du, nb)
            return G, H, np.bincount(flat, None, du * nb).reshape(du, nb)
        def best(G, H, C):
            Gt, Ht, Ct = G[0].sum(), H[0].sum(), C[0].sum()
            GL, HL, CL = np.cumsum(G, 1)[:, :-1], np.cumsum(H, 1)[:, :-1], np.cumsum(C, 1)[:, :-1]
            ok = (CL >= minleaf) & ((Ct - CL) >= minleaf)
            gain = GL * GL / (HL + lam) + (Gt - GL) ** 2 / (Ht - HL + lam) - Gt * Gt / (Ht + lam)
            gain = np.where(ok, gain, -np.inf); j = int(np.argmax(gain)); f, b = divmod(j, nb - 1)
            return float(gain[f, b]), f, b
        rows0 = np.arange(n); G, H, C = hist(rows0); leaves = {0: dict(rows=rows0, G=G, H=H, C=C, best=best(G, H, C))}; splits = []
        while len(leaves) < self.max_leaves:
            L = max(leaves, key=lambda k: leaves[k]["best"][0]); info = leaves[L]; gain, f, b = info["best"]
            if not np.isfinite(gain) or gain <= 1e-9: break
            rows = info["rows"]; left = Xt[rows, f] <= b; rl, rr = rows[left], rows[~left]; R = len(leaves); node[rr] = R
            if len(rl) <= len(rr): Gl, Hl, Cl = hist(rl); Gr, Hr, Cr = info["G"] - Gl, info["H"] - Hl, info["C"] - Cl
            else: Gr, Hr, Cr = hist(rr); Gl, Hl, Cl = info["G"] - Gr, info["H"] - Hr, info["C"] - Cr
            leaves[L] = dict(rows=rl, G=Gl, H=Hl, C=Cl, best=best(Gl, Hl, Cl)); leaves[R] = dict(rows=rr, G=Gr, H=Hr, C=Cr, best=best(Gr, Hr, Cr))
            splits.append((L, int(cols[f]), int(b), R))
        nl = len(leaves); Hleaf = np.array([leaves[k]["H"][0].sum() for k in range(nl)])
        return splits, node, nl, Hleaf

    def fit(self, X, y, emp):
        rng = np.random.default_rng(self.seed); X = np.asarray(X, np.float32); y = np.asarray(y).astype(np.int8); emp = np.asarray(emp)
        if self.cap_k is not None:
            keep = cap_positive_windows(np.arange(len(y)), y, emp, self.cap_k, rng); X, y, emp = X[keep], y[keep], emp[keep]
        n, d = X.shape; ue, ei = np.unique(emp, return_inverse=True); U = len(ue); self.ue_ = ue; self.ei_ = ei
        pos = int(y.sum()); neg = n - pos; w = np.where(y == 1, min(self.pos_cap, neg / max(pos, 1)), 1.0)
        if self.wt_alpha and pos: w = employee_weights(np.arange(n), y, ei, self.wt_alpha, w)
        samp = X if n <= 200000 else X[rng.choice(n, 200000, replace=False)]; qs = np.linspace(0, 1, self.n_bins + 1)[1:-1]
        self.edges_ = [np.unique(np.quantile(samp[:, j], qs)) for j in range(d)]; Xb = self._bin(X)
        F0 = float(np.log(max(w[y == 1].sum(), 1e-9) / max(w[y == 0].sum(), 1e-9))) if pos else -8.0; self.F0_ = F0; F = np.full(n, F0)
        self.C_ = self.Cl_ = None
        if self.clip_q is not None and pos:
            g0 = w * (expit(F) - y); m0 = np.bincount(ei, np.abs(g0), U); pe = np.bincount(ei, (y == 1).astype(float), U) > 0; self.C_ = float(np.quantile(m0[pe], self.clip_q))
        if self.leaf_clip_c is not None and pos: self.Cl_ = float(self.leaf_clip_c * w[y == 1].max() * (1 - expit(F0)))
        self.trees_, self.max_mass_post_, self.max_leaf_post_ = [], 0.0, 0.0; self.tr_ = dict(node=[], g=[], h=[]) if self.track else None
        du = max(1, int(round(self.colsample * d)))
        for t in range(self.rounds):
            p = expit(F); g = w * (p - y); h = w * p * (1 - p)
            if self.C_ is not None:
                mass = np.bincount(ei, np.abs(g), U); s = np.minimum(1.0, self.C_ / np.maximum(mass, 1e-12)); g = g * s[ei]
                self.max_mass_post_ = max(self.max_mass_post_, float(np.bincount(ei, np.abs(g), U).max()))
                if self.max_mass_post_ > self.C_ * (1 + 1e-6): raise RuntimeError("ECGB clipping invariant violated")
            cols = np.arange(d) if du >= d else np.sort(rng.choice(d, du, replace=False)); Xt = Xb if du >= d else np.ascontiguousarray(Xb[:, cols])
            splits, node, nl, Hl = self._grow(Xt, g, h, cols)
            if self.Cl_ is not None:
                key = ei * nl + node; Gu = np.bincount(key, g, U * nl).reshape(U, nl); ratio = np.where(np.abs(Gu) > self.Cl_, self.Cl_ / np.maximum(np.abs(Gu), 1e-12), 1.0)
                g = g * ratio[ei, node]; self.max_leaf_post_ = max(self.max_leaf_post_, float(np.abs(np.bincount(ei * nl + node, g, U * nl)).max()))
                if self.max_leaf_post_ > self.Cl_ * (1 + 1e-6): raise RuntimeError("ECL clipping invariant violated")
            Gl = np.bincount(node, g, nl); v = -self.lr * Gl / (Hl + self.lam); F = F + v[node]; self.trees_.append((splits, v))
            if self.track: self.tr_["node"].append(node.astype(np.int8)); self.tr_["g"].append(g.astype(np.float32)); self.tr_["h"].append(h.astype(np.float32))
        return self

    def decision_function(self, X):
        Xb = self._bin(np.asarray(X, np.float32)); F = np.full(len(Xb), self.F0_)
        for splits, v in self.trees_:
            node = np.zeros(len(Xb), np.int16)
            for L, f, b, R in splits: node[(node == L) & (Xb[:, f] > b)] = R
            F = F + v[node]
        return F

    def influence(self, n_emp):
        """Per-employee influence from the tracked run (NaN outside the training set): I_u = sum_{t,leaf} |G_u,leaf,t|/(H_leaf,t+lam) (a BoostIn-style leaf share);
        maxshare_u; eci_u (mass-weighted employee-concentration index of occupied leaves); struct_u (mean leaf-size fraction)."""
        if not self.track: raise RuntimeError("fit with track=True")
        U, ei = len(self.ue_), self.ei_; L = self.max_leaves; n = len(ei)
        I = np.zeros(U); ms = np.zeros(U); ecisum = np.zeros(U); mass = np.zeros(U); struct = np.zeros(U); cnt_u = np.bincount(ei, minlength=U).astype(float)
        for node, g, h in zip(self.tr_["node"], self.tr_["g"], self.tr_["h"]):
            key = ei * L + node.astype(np.int64)
            Gu = np.bincount(key, g.astype(np.float64), U * L).reshape(U, L); Hl = np.bincount(key, h.astype(np.float64), U * L).reshape(U, L).sum(0)
            absG = np.abs(Gu); tot = absG.sum(0); I += (absG / (Hl + self.lam)).sum(1)
            share = np.divide(absG, tot, out=np.zeros_like(absG), where=tot > 0); ms = np.maximum(ms, share.max(1))
            eci = np.divide((Gu ** 2).sum(0), tot ** 2, out=np.zeros(L), where=tot > 0); ecisum += (absG * eci[None, :]).sum(1); mass += absG.sum(1)
            leaf_n = np.bincount(node.astype(np.int64), minlength=L).astype(float) / n; ucount = np.bincount(key, minlength=U * L).reshape(U, L); struct += (ucount * leaf_n[None, :]).sum(1) / np.maximum(cnt_u, 1)
        out = {k: np.full(n_emp, np.nan) for k in ("I", "maxshare", "eci", "struct")}
        out["I"][self.ue_] = I; out["maxshare"][self.ue_] = ms; out["eci"][self.ue_] = np.divide(ecisum, mass, out=np.zeros(U), where=mass > 0); out["struct"][self.ue_] = struct / len(self.tr_["node"])
        return out

# ------------------------------------------------------------------ fitters
HB_BASE = dict(rounds=200, lr=0.1, max_leaves=31, min_leaf=20, lam=1.0, n_bins=255)
HB_R2 = dict(rounds=200, lr=0.1, max_leaves=8, min_leaf=100, lam=10.0, n_bins=255)
HGB_BASE = dict(max_iter=300, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=20, l2_regularization=1.0, early_stopping=False)
HGB_R2 = dict(max_iter=300, learning_rate=0.05, max_leaf_nodes=8, min_samples_leaf=100, l2_regularization=10.0, early_stopping=False)

def make_fitter(name, track=False):
    """hgb_{base|r2reg}[_cap<K>|_wt<alpha*10>]   nb_{base|r2reg}[_cap<K>|_wt<alpha*10>|_ecgb<q*100>|_ecl<c>]"""
    m = re.fullmatch(r"(hgb|nb)_(base|r2reg)(?:_(cap|wt|ecgb|ecl)(\d+))?", name)
    if not m: raise ValueError(f"unknown defense {name}")
    fam, kind, mod, val = m.group(1), m.group(2), m.group(3), (int(m.group(4)) if m.group(4) else None)
    if fam == "hgb":
        if mod in ("ecgb", "ecl"): raise ValueError("ecgb/ecl need the nb_ family")
        def fit(X, y, emp, mask, seed):
            cfg = dict(HGB_BASE if kind == "base" else HGB_R2); idx = np.flatnonzero(mask)
            if mod == "cap": idx = cap_positive_windows(idx, y, emp, val, np.random.default_rng(seed))
            yt = y[idx]; npos = max(int(yt.sum()), 1); w = np.where(yt == 1, min(50.0, (len(yt) - npos) / npos), 1.0)
            if mod == "wt": w = employee_weights(idx, y, emp, val / 10.0, w)
            return HistGradientBoostingClassifier(random_state=seed, **cfg).fit(X[idx], yt, sample_weight=w)
        return fit
    def fit(X, y, emp, mask, seed):
        kw = dict(HB_BASE if kind == "base" else HB_R2)
        if mod == "cap": kw["cap_k"] = val
        if mod == "wt": kw["wt_alpha"] = val / 10.0
        if mod == "ecgb": kw["clip_q"] = val / 100.0
        if mod == "ecl": kw["leaf_clip_c"] = float(val)
        idx = np.flatnonzero(mask); return HistBooster(seed=seed, track=track, **kw).fit(X[idx], y[idx], emp[idx])
    return fit

class _Dec:
    def __init__(self, m): self.m = m
    def decision_function(self, X):
        if hasattr(self.m, "decision_function"): return np.asarray(self.m.decision_function(X), np.float64)
        p = np.clip(self.m.predict_proba(X)[:, 1], 1e-6, 1 - 1e-6); return np.log(p / (1 - p))

def calibrate_booster(d, tol=0.03, seed=0, variants=((100, 0.1), (200, 0.1), (300, 0.05))):
    """Real-data calibration: pick the cheapest (rounds, lr) whose held-out AP is within `tol` of HGB (one employee-disjoint fold)."""
    fold = emp_folds(d["is_ins"], 5, seed); te = fold[d["emp"]] == 0; tr = ~te; X, y, emp = d["X"], d["y"], d["emp"]
    ref = _Dec(make_fitter("hgb_base")(X, y, emp, tr, seed)).decision_function(X[te]); ap_ref = ap_fn(ref, y[te].astype(bool)); rows = []; chosen = None
    for rounds, lr in variants:
        t0 = time.time(); kw = dict(HB_BASE); kw.update(rounds=rounds, lr=lr); idx = np.flatnonzero(tr)
        s = HistBooster(seed=seed, **kw).fit(X[idx], y[idx], emp[idx]).decision_function(X[te]); ap = ap_fn(s, y[te].astype(bool))
        rows.append(dict(rounds=rounds, lr=lr, AP=ap, AP_hgb=ap_ref, secs=time.time() - t0)); log(f"calibration rounds={rounds} lr={lr}: AP={ap:.4f} (HGB {ap_ref:.4f}) {rows[-1]['secs']:.0f}s")
        if chosen is None and ap >= ap_ref - tol: chosen = (rounds, lr)
    ok = chosen is not None
    if not ok: b = max(rows, key=lambda r: r["AP"]); chosen = (b["rounds"], b["lr"]); log("WARNING: no booster variant reached HGB-0.03; using the best one. NB-family results are lower-utility.")
    for dd in (HB_BASE, HB_R2): dd.update(rounds=chosen[0], lr=chosen[1], n_bins=255)
    return dict(chosen=chosen, reached_tolerance=ok, table=pd.DataFrame(rows))

# ------------------------------------------------------------------ LiRA games
def balanced_design(n_cols, K, rng):
    r = np.argsort(np.argsort(rng.random((K, n_cols), dtype=np.float32), axis=0), axis=0); return r < (K // 2)

def run_game(X, y_train, emp, fitter, seed, K, T, unit="employee", n_emp=None, cache=None, token="", infl=False, fitter_t=None):
    if cache is not None and Path(cache).exists():
        z = np.load(cache, allow_pickle=False)
        if str(z["token"]) == token: return {k: z[k] for k in z.files}
    rng = np.random.default_rng(seed); n_emp = int(emp.max() + 1) if n_emp is None else n_emp; ncol = n_emp if unit == "employee" else len(y_train); t0 = time.time()
    Ds, Dt = balanced_design(ncol, K, rng), balanced_design(ncol, T, rng); rows = (lambda D, k: D[k][emp]) if unit == "employee" else (lambda D, k: D[k])
    dec_s = np.stack([fitter(X, y_train, emp, rows(Ds, k), seed * 1000 + k).decision_function(X) for k in range(K)]).astype(np.float32)
    dec_t, I_t = [], {k: [] for k in ("I", "maxshare", "eci", "struct")}
    for k in range(T):
        m = (fitter_t or fitter)(X, y_train, emp, rows(Dt, k), seed * 1000 + 500 + k); dec_t.append(m.decision_function(X))
        if infl and hasattr(m, "influence"):
            o = m.influence(n_emp)
            for kk in I_t: I_t[kk].append(o[kk])
    g = dict(Ds=Ds, Dt=Dt, dec_s=dec_s, dec_t=np.stack(dec_t).astype(np.float32), seed=np.array(seed), token=np.array(token), secs=np.array(time.time() - t0))
    if infl and I_t["I"]:
        for kk in I_t: g["infl_" + kk] = np.stack(I_t[kk]).astype(np.float32)
    if cache is not None:
        cache = Path(cache); cache.parent.mkdir(parents=True, exist_ok=True); tmp = cache.with_name(cache.stem + ".tmp.npz"); np.savez_compressed(tmp, **g); os.replace(tmp, cache)
    return g

def _members(g, y, emp):
    win = g["Ds"].shape[1] == len(y); return (g["Ds"], g["Dt"]) if win else (g["Ds"][:, emp], g["Dt"][:, emp])

def llr_scores(g, y, emp):
    sgn = (2 * y.astype(np.float32) - 1)[None, :]; st_s, st_t = g["dec_s"] * sgn, g["dec_t"] * sgn
    Din, M = _members(g, y, emp); Dout = ~Din; K = st_s.shape[0]
    mu_in = (st_s * Din).sum(0) / np.maximum(Din.sum(0), 1); mu_out = (st_s * Dout).sum(0) / np.maximum(Dout.sum(0), 1)
    res = np.where(Din, st_s - mu_in, st_s - mu_out); half = max(K // 2, 2)
    sd = np.array([max(float(res[:, y == c].std()) * np.sqrt(half / (half - 1)), 1e-3) if (y == c).any() else 1.0 for c in (0, 1)])[y]
    return ((st_t - mu_out) ** 2 - (st_t - mu_in) ** 2) / (2 * sd ** 2), M

def auc(s, m): return float(roc_auc_score(m, s)) if 0 < m.sum() < len(m) else np.nan
def ap_fn(s, m): return float(average_precision_score(m, s)) if 0 < m.sum() < len(m) else np.nan
def tpr_at_fpr(s, m, fpr=0.01):
    out = s[~m]; return float((s[m] > np.quantile(out, 1 - fpr)).mean()) if m.any() and len(out) else np.nan

def _blocks(e):
    ue = np.unique(e); order = np.argsort(e, kind="stable"); st = np.searchsorted(e[order], ue); return ue, order, st, np.r_[st[1:], len(e)]
def boot_ci(s, m, e, fn, B=200, seed=0):
    if not B or B < 20: return (np.nan, np.nan)
    rng = np.random.default_rng(seed); ue, order, st, en = _blocks(e); vals = []
    for _ in range(B):
        pick = rng.integers(0, len(ue), len(ue)); ix = order[np.concatenate([np.arange(st[p], en[p]) for p in pick])]; v = fn(s[ix], m[ix])
        if np.isfinite(v): vals.append(v)
    return (float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))) if len(vals) > 20 else (np.nan, np.nan)

def scope_sets(X, y, emp, is_ins, seed=0):
    iso = IsolationForest(n_estimators=200, random_state=seed, n_jobs=-1).fit(X[y == 0]); sc = -iso.score_samples(X)
    pos = np.flatnonzero(y == 1); pool = np.flatnonzero((y == 0) & ~is_ins[emp]); order = np.argsort(sc[pool]); ps = sc[pool][order]; used = np.zeros(len(pool), bool); tw = []
    if len(pos) == 0 or len(pool) < len(pos): return dict(twins=np.array([], int), smd=np.nan, topb=np.array([], int))
    for i in pos[np.argsort(sc[pos])]:
        j = np.searchsorted(ps, sc[i]); best, bd = None, np.inf
        for c in range(max(0, j - 50), min(len(ps), j + 50)):
            if not used[c] and abs(ps[c] - sc[i]) < bd: best, bd = c, abs(ps[c] - sc[i])
        if best is None: raise RuntimeError("twin pool exhausted")
        used[best] = True; tw.append(pool[order[best]])
    tw = np.array(tw); sdv = np.sqrt((sc[pos].var() + sc[tw].var()) / 2)
    return dict(twins=tw, smd=float(abs(sc[pos].mean() - sc[tw].mean()) / max(sdv, 1e-12)), topb=pool[order[-len(pos):]])

def employee_scores(llr, emp, n_emp):
    cnt = np.maximum(np.bincount(emp, minlength=n_emp), 1).astype(np.float64)
    return np.stack([np.bincount(emp, weights=llr[t], minlength=n_emp) / cnt for t in range(llr.shape[0])])

def audit_game(g, y, emp, is_ins, sets, B=200, seed=0):
    llr, M = llr_scores(g, y, emp); T = llr.shape[0]; n_emp = len(is_ins); out = {}; win = g["Ds"].shape[1] == len(y)
    def win_scope(name, rows, ci):
        if len(rows) == 0: return
        s, m = llr[:, rows].ravel(), M[:, rows].ravel(); out[name] = dict(auc=auc(s, m), tpr1=tpr_at_fpr(s, m), n=int(len(s)))
        if ci and B: out[name]["auc_ci_lo"], out[name]["auc_ci_hi"] = boot_ci(s, m, np.tile(emp[rows], T), auc, B, seed)
    win_scope("pooled_all_windows", np.arange(len(y)), False); win_scope("insider_positive_windows", np.flatnonzero(y == 1), True)
    win_scope("benign_twins", sets["twins"], True); win_scope("top_anomalous_benign", sets["topb"], True)
    rng = np.random.default_rng(seed + 7)
    if win: out["negative_control_pooled"] = dict(auc=auc(llr.ravel(), M[:, rng.permutation(len(y))].ravel())); return out
    S = employee_scores(llr, emp, n_emp)
    for name, sel in (("insider_employees_meanLLR", is_ins), ("ordinary_employees_meanLLR", ~is_ins)):
        es = np.flatnonzero(sel)
        if len(es) == 0: continue
        s = S[:, es].ravel(); m = g["Dt"][:, es].ravel(); e = np.tile(es, T); out[name] = dict(auc=auc(s, m), tpr1=tpr_at_fpr(s, m), n=int(len(s)))
        if B: out[name]["auc_ci_lo"], out[name]["auc_ci_hi"] = boot_ci(s, m, e, auc, B, seed)
    out["negative_control_pooled"] = dict(auc=auc(llr.ravel(), g["Dt"][:, rng.permutation(n_emp)][:, emp].ravel()))
    ap = [ap_fn(g["dec_t"][t][~M[t]], y[~M[t]].astype(bool)) for t in range(T)]; out["utility_AP_out_employees"] = dict(mean=float(np.nanmean(ap)), sd=float(np.nanstd(ap)))
    return out

def flat(a, name, seed, extra=None): return [dict(defense=name, game_seed=seed, scope=sc, metric=k, value=v, **(extra or {})) for sc, d in a.items() for k, v in d.items()]

# ------------------------------------------------------------------ E1
def detection_oof(X, y, emp, is_ins, fitter, k=5, repeats=2, seed=0):
    outs = []
    for r in range(repeats):
        fold = emp_folds(is_ins, k, seed + r); s = np.zeros(len(y))
        for f in range(k):
            te = fold[emp] == f; s[te] = _Dec(fitter(X, y, emp, ~te, seed * 100 + r * 10 + f)).decision_function(X[te])
        outs.append(s)
    return outs
def detection_metrics(y, s, emp, B=200, seed=0):
    thr = np.quantile(s[y == 0], 0.99); yb = y.astype(bool); d = dict(AP=ap_fn(s, yb), AUC=auc(s, yb), recall_at_1pct_FPR=float((s[yb] > thr).mean()))
    if B: d["AP_ci_lo"], d["AP_ci_hi"] = boot_ci(s, yb, emp, ap_fn, B, seed)
    return d

# ------------------------------------------------------------------ E3 canary + averaging null
def signature_channels(X, y, k=3):
    if y.sum() == 0: return np.arange(min(k, X.shape[1])), X.std(0)
    b = X[y == 0]; sd = b.std(0) + 1e-9; z = np.abs(X[y == 1].mean(0) - b.mean(0)) / sd; return np.argsort(-z)[:k], sd

def make_canary(X, y, emp, is_ins, m, k, kind, seed, shift_sd=2.0):
    rng = np.random.default_rng(seed); cnt = np.bincount(emp, minlength=len(is_ins)); cand = np.flatnonzero((~is_ins) & (cnt >= k + 3))
    if len(cand) < m: raise RuntimeError(f"only {len(cand)} eligible ordinary employees for m={m}, k={k}")
    pick = rng.choice(cand, m, replace=False); yc = y.copy(); X2 = X.copy(); idx = []; ch, sd = signature_channels(X, y)
    for e in pick:
        ben = np.flatnonzero((emp == e) & (y == 0)); sel = rng.choice(ben, k, replace=False); yc[sel] = 1; idx.append(sel)
    idx = np.concatenate(idx)
    if kind == "L": X2[np.ix_(idx, ch)] += (shift_sd * sd[ch]).astype(np.float32)
    return X2, yc, idx, pick

def canary_cell(d, defense, m, k, kind, draw, K, T, B, cache_dir, seed=0):
    X, y, emp, is_ins = d["X"], d["y"], d["emp"], d["is_ins"]; n_emp = len(is_ins); s0 = seed * 100 + draw
    X2, yc, idx, pick = make_canary(X, y, emp, is_ins, m, k, kind, s0)
    tok = hashlib.sha256(json.dumps([defense, d["info"]["sha256"], m, k, kind, draw, K, T, seed, VERSION, HB_BASE, HB_R2]).encode()).hexdigest()[:16]
    g = run_game(X2, yc, emp, make_fitter(defense), s0, K, T, "employee", n_emp, Path(cache_dir) / f"{defense}_{kind}_m{m}_k{k}_d{draw}.npz", tok)
    llr, M = llr_scores(g, yc, emp); s, mm = llr[:, idx].ravel(), M[:, idx].ravel()
    row = dict(defense=defense, kind=kind, m=m, k=k, draw=draw, canary_win_auc=auc(s, mm), canary_win_tpr1=tpr_at_fpr(s, mm))
    S = employee_scores(llr, emp, n_emp); se = S[:, pick].ravel(); me = g["Dt"][:, pick].ravel(); ee = np.tile(pick, S.shape[0])
    row["canary_emp_auc"] = auc(se, me); row["canary_emp_tpr1"] = tpr_at_fpr(se, me)
    row["canary_emp_ci_lo"], row["canary_emp_ci_hi"] = boot_ci(se, me, ee, auc, B, seed)
    Mt = g["Dt"][:, emp]; excl = np.isin(emp, pick); ap = [ap_fn(g["dec_t"][t][~Mt[t] & ~excl], y[~Mt[t] & ~excl].astype(bool)) for t in range(len(Mt))]
    row["AP_out_natural_excl_canary_emps"] = float(np.nanmean(ap)); row["_se"], row["_me"], row["_ee"] = se, me, ee
    return row

def _boot_auc(row, B, seed):
    rng = np.random.default_rng(seed); ue, order, st, en = _blocks(row["_ee"]); out = []
    for _ in range(B):
        pick = rng.integers(0, len(ue), len(ue)); ix = order[np.concatenate([np.arange(st[p], en[p]) for p in pick])]; out.append(auc(row["_se"][ix], row["_me"][ix]))
    return np.array(out)

def excess_table(rows, B=200):
    """Observed employee-level canary AUC vs the independent-window averaging null AUC_k = Phi(sqrt(k) * Phi^-1(AUC_1)). excess > 0: concentration amplifies leakage."""
    out = []
    for dn, kind, draw in sorted({(r["defense"], r["kind"], r["draw"]) for r in rows}):
        cells = {r["k"]: r for r in rows if (r["defense"], r["kind"], r["draw"]) == (dn, kind, draw)}
        if 1 not in cells: continue
        a1 = cells[1]["canary_emp_auc"]; b1 = _boot_auc(cells[1], B, 1) if B >= 20 else None
        nul = lambda a, k: norm.cdf(np.sqrt(k) * norm.ppf(np.clip(a, 1e-4, 1 - 1e-4)))
        for k, row in sorted(cells.items()):
            if k == 1: continue
            lo = hi = np.nan
            if b1 is not None: ex = _boot_auc(row, B, k) - nul(b1, k); lo, hi = float(np.percentile(ex, 2.5)), float(np.percentile(ex, 97.5))
            out.append(dict(defense=dn, kind=kind, draw=draw, k=k, observed=row["canary_emp_auc"], null=float(nul(a1, k)), excess=float(row["canary_emp_auc"] - nul(a1, k)), lo=lo, hi=hi))
    return pd.DataFrame(out)

def g1_verdict(exc, min_excess=0.05):
    """Unsaturated cells only (observed < 0.995, k >= 5). Pass = mean excess >= min_excess and mean CI lower bound > 0."""
    e = exc[(exc.observed < 0.995) & (exc.k >= 5)]
    if len(e) == 0: return pd.DataFrame()
    g = e.groupby(["defense", "kind"]).agg(cells=("excess", "size"), mean_excess=("excess", "mean"), mean_lo=("lo", "mean"), mean_hi=("hi", "mean")).reset_index()
    g["passes"] = (g.mean_excess >= min_excess) & (g.mean_lo > 0); return g

# ------------------------------------------------------------------ E4 mechanism
def mechanism_frame(g, y, emp, is_ins):
    if "infl_I" not in g: raise RuntimeError("game was run without infl=True")
    llr, M = llr_scores(g, y, emp); n_emp = len(is_ins); S = employee_scores(llr, emp, n_emp); IN = g["Dt"].astype(bool); T = IN.shape[0]
    adv = np.array([(S[IN[:, u], u].mean() if IN[:, u].any() else np.nan) - (S[~IN[:, u], u].mean() if (~IN[:, u]).any() else np.nan) for u in range(n_emp)])
    sgn = (2 * y.astype(np.float32) - 1)[None, :]; loss = np.logaddexp(0, -sgn * g["dec_t"]); cnt = np.maximum(np.bincount(emp, minlength=n_emp), 1)
    loss_e = np.stack([np.bincount(emp, weights=loss[t], minlength=n_emp) / cnt for t in range(T)])
    def avg_in(A): A = np.where(IN, A, np.nan); return np.nanmean(A, axis=0)
    df = pd.DataFrame(dict(emp=np.arange(n_emp), adv=adv, is_insider=is_ins, n_win=cnt, pos_win=np.bincount(emp, weights=y, minlength=n_emp), loss=avg_in(loss_e),
                           I=avg_in(g["infl_I"]), maxshare=avg_in(g["infl_maxshare"]), eci=avg_in(g["infl_eci"]), struct=avg_in(g["infl_struct"])))
    df["log_n"] = np.log(df.n_win); return df.replace([np.inf, -np.inf], np.nan).dropna()

def _z(a): a = np.asarray(a, float); s = a.std(); return (a - a.mean()) / (s if s > 0 else 1.0)
def _r2(Y, Z):
    A = np.column_stack([np.ones(len(Y)), Z]) if Z.size else np.ones((len(Y), 1)); beta = np.linalg.lstsq(A, Y, rcond=None)[0]; res = Y - A @ beta
    return 1 - res.var() / max(Y.var(), 1e-12), res

def mech_regression(df, focus="I", controls=("log_n", "pos_win", "loss", "struct"), B=200, seed=0):
    d = df.copy(); d["pos_win"] = np.log1p(d.pos_win); d["I"] = np.log1p(d.I.clip(lower=0))
    Y = _z(d.adv.to_numpy()); Zc = np.column_stack([_z(d[c]) for c in controls]) if controls else np.zeros((len(d), 0)); f = _z(d[focus].to_numpy())
    def stats(ix):
        r0, res_y = _r2(Y[ix], Zc[ix]); r1, _ = _r2(Y[ix], np.column_stack([Zc[ix], f[ix]])) if Zc.size else _r2(Y[ix], f[ix][:, None])
        _, res_f = _r2(f[ix], Zc[ix]); return r1 - r0, spearmanr(res_y, res_f)[0], r0, r1
    pt = stats(np.arange(len(d))); rng = np.random.default_rng(seed); bs = np.array([stats(rng.integers(0, len(d), len(d)))[:2] for _ in range(B)])
    return dict(n=int(len(d)), focus=focus, R2_controls=pt[2], R2_full=pt[3], delta_R2=pt[0], delta_R2_lo=float(np.percentile(bs[:, 0], 2.5)), delta_R2_hi=float(np.percentile(bs[:, 0], 97.5)),
                partial_spearman=pt[1], ps_lo=float(np.nanpercentile(bs[:, 1], 2.5)), ps_hi=float(np.nanpercentile(bs[:, 1], 97.5)))

# ------------------------------------------------------------------ E6 attacks
def _agg(row, emp, n_emp, how, order, starts):
    if how == "mean": return np.bincount(emp, weights=row, minlength=n_emp) / np.maximum(np.bincount(emp, minlength=n_emp), 1)
    return np.maximum.reduceat(row[order], starts)

def attack_table(g, y, emp, is_ins, seed=0, a=0.3, gamma=2.0, n_ref=2000):
    sgn = (2 * y.astype(np.float32) - 1)[None, :]; st_s, st_t = g["dec_s"] * sgn, g["dec_t"] * sgn; Din, M = _members(g, y, emp); Dout = ~Din
    T = st_t.shape[0]; n_emp = len(is_ins); rng = np.random.default_rng(seed); llr, _ = llr_scores(g, y, emp)
    p_out = (expit(st_s) * Dout).sum(0) / np.maximum(Dout.sum(0), 1); p_x = (1 + a) / 2 * p_out + (1 - a) / 2
    ref = rng.choice(len(y), min(n_ref, len(y)), replace=False); rm = np.empty_like(st_t)
    for t in range(T): r = expit(st_t[t]) / p_x; rz = np.sort(r[ref]); rm[t] = np.searchsorted(rz, r / gamma, side="right") / len(rz)
    order = np.argsort(emp, kind="stable"); starts = np.searchsorted(emp[order], np.arange(n_emp)); pos = np.flatnonzero(y == 1); es = np.flatnonzero(is_ins); out = {}
    for kind, S in (("loss", st_t), ("lira", llr), ("rmia", rm)):
        out[f"attack_{kind}_insider_windows"] = dict(auc=auc(S[:, pos].ravel(), M[:, pos].ravel()), tpr1=tpr_at_fpr(S[:, pos].ravel(), M[:, pos].ravel()))
        for how in ("mean", "max"):
            s = np.concatenate([_agg(S[t], emp, n_emp, how, order, starts)[es] for t in range(T)]); m = np.concatenate([g["Dt"][t][es] for t in range(T)])
            out[f"attack_{kind}_{how}_insider_emp"] = dict(auc=auc(s, m), tpr1=tpr_at_fpr(s, m))
    return out

# ------------------------------------------------------------------ E5 frontier
def load_game(project, release, defense, unit, seed, tag=""):
    z = np.load(runs_dir(project, release, "lira") / "games" / f"{defense}_{unit}_s{seed}{tag}.npz", allow_pickle=False); return {k: z[k] for k in z.files}

def lira_defense(d, defense, project, release, seeds=(1,), K=12, T=8, B=200, unit="employee", infl=False, tag=""):
    X, y, emp, is_ins = d["X"], d["y"], d["emp"], d["is_ins"]
    if d["sets"] is None: d["sets"] = scope_sets(X, y, emp, is_ins, 0)
    out = runs_dir(project, release, "lira") / "games"; rows = []
    for sd in seeds:
        tok = hashlib.sha256(json.dumps([defense, d["info"]["sha256"], K, T, sd, unit, infl, VERSION, HB_BASE, HB_R2]).encode()).hexdigest()[:16]
        g = run_game(X, y, emp, make_fitter(defense), sd, K, T, unit, len(is_ins), out / f"{defense}_{unit}_s{sd}{tag}.npz", tok, infl, make_fitter(defense, track=True) if infl else None)
        a = audit_game(g, y, emp, is_ins, d["sets"], B, sd); rows += flat(a, defense, sd, dict(release=release, unit=unit))
        log(f"[{release}|{unit}] {defense:20s} s{sd} fit={float(g['secs']):.0f}s pooled={a['pooled_all_windows']['auc']:.3f} insEmp={a.get('insider_employees_meanLLR', {}).get('auc', np.nan):.3f} "
            f"ordEmp={a.get('ordinary_employees_meanLLR', {}).get('auc', np.nan):.3f} negctl={a['negative_control_pooled']['auc']:.3f} AP_out={a.get('utility_AP_out_employees', {}).get('mean', np.nan):.3f}")
    return pd.DataFrame(rows)

def summarize(long): return long.groupby(["release", "unit", "defense", "scope", "metric"])["value"].agg(["mean", "std", "count"]).reset_index()

def frontier_table(summ):
    def v(dn, sc, m, col="mean"):
        r = summ[(summ.defense == dn) & (summ.scope == sc) & (summ.metric == m)][col]; return float(r.iloc[0]) if len(r) else np.nan
    return pd.DataFrame([dict(defense=dn, AP_out=v(dn, "utility_AP_out_employees", "mean"), insider_emp_auc=v(dn, "insider_employees_meanLLR", "auc"), insider_emp_auc_sd=v(dn, "insider_employees_meanLLR", "auc", "std"),
                              ordinary_emp_auc=v(dn, "ordinary_employees_meanLLR", "auc"), pooled_auc=v(dn, "pooled_all_windows", "auc"), insider_win_auc=v(dn, "insider_positive_windows", "auc"),
                              negctl=v(dn, "negative_control_pooled", "auc")) for dn in summ.defense.unique()])

def g3_check(front, long, ecgb_prefixes=("nb_r2reg_ecgb", "nb_r2reg_ecl"), baseline_prefixes=("nb_r2reg", "nb_r2reg_cap", "nb_r2reg_wt"), tol_ap=0.02, min_gain=0.03):
    """For each ECGB/ECL config: baselines with seed-mean AP_out within tol_ap; take the one with the lowest insider-employee AUC; paired per-seed gain = baseline AUC - defense AUC."""
    def per_seed(dn): 
        s = long[(long.defense == dn) & (long.scope == "insider_employees_meanLLR") & (long.metric == "auc")].set_index("game_seed")["value"]; return s
    isE = front.defense.apply(lambda s: s.startswith(ecgb_prefixes)); isB = front.defense.apply(lambda s: s.startswith(baseline_prefixes) and not s.startswith(ecgb_prefixes))
    rows = []
    for _, e in front[isE].iterrows():
        cand = front[isB & ((front.AP_out - e.AP_out).abs() <= tol_ap)]
        if len(cand) == 0: rows.append(dict(defense=e.defense, AP_out=e.AP_out, insider_emp_auc=e.insider_emp_auc, matched_baseline=None, gain=np.nan, passes=False)); continue
        b = cand.loc[cand.insider_emp_auc.idxmin()]; diff = (per_seed(b.defense) - per_seed(e.defense)).dropna(); gm = float(diff.mean()); gs = float(diff.std()) if len(diff) > 1 else np.nan
        lo = gm - 1.96 * gs / np.sqrt(len(diff)) if len(diff) > 1 else np.nan
        rows.append(dict(defense=e.defense, AP_out=e.AP_out, insider_emp_auc=e.insider_emp_auc, matched_baseline=b.defense, base_AP_out=b.AP_out, base_insider_emp_auc=b.insider_emp_auc,
                         gain=gm, gain_sd=gs, gain_lo95=lo, seeds=len(diff), passes=bool(gm >= min_gain and np.isfinite(lo) and lo > 0)))
    return pd.DataFrame(rows)

# ------------------------------------------------------------------ E7 / E8
def transfer(src, dst, defenses=("hgb_r2reg",), seed=0):
    common = [f for f in src["feats"] if f in dst["feats"]]; assert common, "no shared features"
    Xs = src["X"][:, [src["feats"].index(f) for f in common]]; Xd = dst["X"][:, [dst["feats"].index(f) for f in common]]; rows = []
    for dn in defenses:
        m = make_fitter(dn)(Xs, src["y"], src["emp"], np.ones(len(src["y"]), bool), seed); s = _Dec(m).decision_function(Xd); yd = dst["y"]; thr = np.quantile(s[yd == 0], 0.99)
        rows.append(dict(defense=dn, shared_features=len(common), dst_positives=int(yd.sum()), AP=ap_fn(s, yd.astype(bool)), AUC=auc(s, yd.astype(bool)), recall_at_1pct_FPR=float((s[yd == 1] > thr).mean())))
    return pd.DataFrame(rows)

def efficiency(d, defense, n_infer=100000, seed=0):
    X, y, emp = d["X"], d["y"], d["emp"]; t0 = time.time(); m = make_fitter(defense)(X, y, emp, np.ones(len(y), bool), seed); tr = time.time() - t0
    Xi = X[np.random.default_rng(seed).integers(0, len(X), n_infer)]; t0 = time.time(); _Dec(m).decision_function(Xi); inf = (time.time() - t0) / n_infer * 1e6
    return dict(defense=defense, train_s=tr, infer_us_per_window=inf, model_MB=len(pickle.dumps(m)) / 1e6)
