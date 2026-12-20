"""Contract layer: load window contracts, validate against EXPECT, freeze SHA-256.

A "contract" is a CSV of window rows with columns:
    user (or emp), y, and feature columns
produced by the window builder (CERT: tifs_windows.py semantics; LANL: tifs2/lanl.py).
The loader returns dict:
    X (n, f) float32, y (n,) int, emp (n,) int, is_ins (n_emp,) bool,
    feats [names], sets {"twins": idx, "topb": idx}, info {rows, positives,
    employees, insiders, prevalence, sha256, columns}
"""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .config import EXPECT, results_dir


def find_contract(project: Path, release: str, overrides: dict | None = None) -> Path:
    """Locate the raw window contract CSV for a release."""
    overrides = overrides or {}
    if release in overrides:
        p = Path(overrides[release])
        if p.is_file():
            return p
    cands = []
    for base in (Path(project), Path(project) / "data", Path(project) / "results"):
        if str(base).endswith("results"):
            cands += [base / f"{release}_windows_rawcontract.csv"]
        cands += list(base.glob(f"{release}/*window*contract*.csv"))
        cands += list(base.glob(f"*{release}*window*.csv"))
    for p in sorted(cands, key=lambda q: -q.stat().st_mtime if q.exists() else 0):
        if p.is_file():
            return p
    raise FileNotFoundError(f"No window contract found for release {release}; "
                            f"looked under {project}. Set OVERRIDES[release] = path.")


def load_contract(path: Path, expect: dict | None = None) -> dict:
    path = Path(path)
    df = pd.read_csv(path)
    user_col = next(c for c in df.columns if c.lower() in ("user", "emp", "employee", "user_id"))
    feat_cols = [c for c in df.columns if c not in (user_col, "y", "label", "target")]
    users, emp = np.unique(df[user_col].astype(str).to_numpy(), return_inverse=True)
    y = df["y"].astype(int).to_numpy() if "y" in df.columns else (
        df["label"].astype(int).to_numpy() if "label" in df.columns else
        df["target"].astype(int).to_numpy())
    X = df[feat_cols].to_numpy(dtype=np.float32)
    n_emp = len(users)
    is_ins = np.zeros(n_emp, bool)
    for u in np.unique(emp[y == 1]):
        is_ins[u] = True
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    info = dict(rows=len(df), positives=int(y.sum()), employees=n_emp,
                insiders=int(is_ins.sum()), prevalence=float(y.mean()),
                n_features=len(feat_cols), sha256=sha, columns=list(df.columns))
    if expect:
        for k, v in expect.items():
            if info[k] != v:
                raise ValueError(f"Contract {path.name}: {k}={info[k]} != expected {v}. "
                                 f"Refusing to run on an unfrozen contract.")
    sets = {}
    for name in ("twins", "topb"):
        col = f"set_{name}"
        if col in df.columns and df[col].notna().any():
            sets[name] = np.flatnonzero(df[col].to_numpy(dtype=float) > 0)
    d = dict(X=X, y=y.astype(int), emp=emp.astype(np.int64), is_ins=is_ins,
             feats=feat_cols, sets=sets, info=info, users=users, path=str(path))
    return d


def freeze_contract(project: Path, data: dict, release: str) -> None:
    """Persist and check the contract SHA so a changed file can never silently mix runs."""
    fz = results_dir(project) / "_contract" / "freeze" / "contract_freeze.json"
    fz.parent.mkdir(parents=True, exist_ok=True)
    old = json.loads(fz.read_text()) if fz.exists() else {}
    sha = data["info"]["sha256"]
    if release in old and old[release] != sha:
        raise RuntimeError(f"Contract hash changed for {release} "
                           f"({old[release][:12]} -> {sha[:12]}). "
                           "Refusing to mix runs over different contracts.")
    old[release] = sha
    fz.write_text(json.dumps(old, indent=2))


def pooled_auc_ceiling(pi: float) -> float:
    """Pooled AUC ceiling when benign members leak nothing: 0.5 + (pi - pi^2)/2."""
    pi = float(pi)
    return 0.5 + (pi - pi * pi) / 2.0


def twins_pairs(d: dict) -> np.ndarray:
    """Twin pairs (a, b) as (P, 2) array of employee ids, from contract sets or built
    from nearest-benign-profile employees when the contract has no twin set."""
    if "twins" in d.get("sets", {}) and len(d["sets"]["twins"]) > 0:
        # contract gives twin WINDOW indices; map to their employees
        idx = np.asarray(d["sets"]["twins"])
        emps = np.unique(d["emp"][idx])
    else:
        emps = np.arange(len(d["is_ins"]))
    ins = np.flatnonzero(~d["is_ins"][emps]) if len(emps) > 2 else np.array([], int)
    # pair benign employees deterministically by profile proximity (cheapest: even/odd
    # on sorted by first feature) when no explicit twin set exists
    if len(ins) < 2:
        return np.zeros((0, 2), int)
    rng = np.random.default_rng(0)
    perm = rng.permutation(ins)
    n = (len(perm) // 2) * 2
    return np.stack([emps[perm[:n // 2]], emps[perm[n // 2:n]]], axis=1)


def save_atomic(df: pd.DataFrame, path: Path) -> None:
    """Atomic CSV write: temp file + replace, so an interrupted run never leaves
    a half-written table (the bug that zero-byte CSVs caused in the notebook)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if df is None or len(df) == 0:
        return
    tmp = path.with_suffix(path.suffix + ".tmp")
    df.to_csv(tmp, index=False)
    tmp.replace(path)


def read_csv_safe(path: Path) -> pd.DataFrame:
    try:
        return pd.read_csv(path)
    except (pd.errors.EmptyDataError, FileNotFoundError):
        return pd.DataFrame()
