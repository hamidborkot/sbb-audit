"""E0/E1: protocol hygiene and employee-disjoint out-of-fold detection.

E0 answers: how much do random window-level splits and employee-ID shortcuts
inflate detection? (The published-contract inflation the E9 audit quotes.)
E1 is the honest protocol: employee-disjoint 5-fold x repeats, out-of-fold scores.
"""
import time

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold

from .defenses import make_fitter


def employee_disjoint_folds(emp, is_ins, n_splits=5, seed=0):
    """GroupKFold-style folds over employees, stratified on insider employers."""
    from sklearn.model_selection import GroupKFold
    gkf = GroupKFold(n_splits=n_splits)
    return list(gkf.split(np.zeros(len(emp)), groups=emp))


def detection_oof(X, y, emp, is_ins, fit_fn, n_splits=5, repeats=2, seed=0):
    """Out-of-fold detection scores, employees disjoint between train and test.

    Yields (repeat, scores) arrays; every window of a test employee was never in
    training for that fold.
    """
    X = np.asarray(X)
    y = np.asarray(y)
    emp = np.asarray(emp)
    for rep in range(repeats):
        rng = np.random.default_rng(seed + rep)
        # shuffle employees then cut into n_splits employee blocks (disjoint by design)
        u_emp = np.unique(emp)
        rng.shuffle(u_emp)
        blocks = np.array_split(u_emp, n_splits)
        s = np.full(len(y), np.nan)
        for bi, block in enumerate(blocks):
            if len(block) == 0:
                continue
            te = np.isin(emp, block)
            tr = ~te
            m = fit_fn(X, y, emp, tr, seed + 100 * rep + bi)
            s[te] = np.asarray(m.decision_function(X[te]))
        yield rep, s


def recall_grid(y, s, fprs=(0.001, 0.005, 0.01, 0.05)):
    y = np.asarray(y).astype(int)
    s = np.asarray(s, float)
    ok = np.isfinite(s)
    y, s = y[ok], s[ok]
    out = {}
    for fpr in fprs:
        neg = s[y == 0]
        if len(neg) == 0 or (y == 1).sum() == 0:
            out[f"recall_at_{fpr:g}_FPR"] = float("nan")
            continue
        t = np.quantile(neg, 1 - fpr)
        out[f"recall_at_{fpr:g}_FPR"] = float((s[y == 1] > t).mean())
    return out


def detection_metrics(y, s, emp, boot=200, rep=0, seed=0):
    """AP with employee-block bootstrap CI, AUC, recall grid."""
    y = np.asarray(y).astype(int)
    s = np.asarray(s, float)
    ok = np.isfinite(s)
    y, s = y[ok], s[ok]
    emp_ok = np.asarray(emp)[ok] if emp is not None else np.zeros(len(y), int)
    ap = float(average_precision_score(y, s))
    auc = float(roc_auc_score(y, s))
    # employee-block bootstrap (positions precomputed once)
    order = np.argsort(emp_ok, kind="stable")
    sorted_emp = emp_ok[order]
    uniq, starts = np.unique(sorted_emp, return_index=True)
    splits = np.split(order, starts[1:])
    rng = np.random.default_rng(seed + rep)
    aps = []
    for _ in range(min(boot, 200)):
        pick = rng.choice(len(uniq), len(uniq), replace=True)
        rows = np.concatenate([splits[i] for i in pick]) if len(pick) else order
        if len(rows) == 0 or y[rows].sum() == 0:
            continue
        aps.append(average_precision_score(y[rows], s[rows]))
    aps = np.array(aps) if aps else np.array([ap])
    return dict(AP=ap, AP_ci_lo=float(np.quantile(aps, 0.025)),
                AP_ci_hi=float(np.quantile(aps, 0.975)), AUC=auc,
                **recall_grid(y, s))


def run_e0(d, project, release, boot=0, seed=0):
    """E0 protocol hygiene: employee-disjoint vs random-window vs random+ID."""
    from .config import runs_dir
    from .contract import save_atomic
    y = np.asarray(d["y"]).astype(int)
    X = np.asarray(d["X"])
    emp = np.asarray(d["emp"])
    out = runs_dir(project, release, "e0")
    rows = []
    fit = make_fitter("hgb_base")
    for proto in ("employee_disjoint", "random_window", "random_window+employee_id"):
        t0 = time.time()
        if proto == "employee_disjoint":
            s = np.asarray(next(iter(detection_oof(X, y, emp, d["is_ins"], fit,
                                                  5, 1, 0)))[1], dtype=float)
        else:
            Xu = np.c_[X.astype(np.float32), emp.astype(np.float32)] \
                if proto.endswith("employee_id") else X
            s = np.full(len(y), np.nan)
            for tr, te in StratifiedKFold(5, shuffle=True, random_state=0).split(Xu, y):
                m = fit(Xu, y, emp, tr, 0)
                s[te] = np.asarray(m.decision_function(Xu[te]))
        ok = np.isfinite(s)
        row = dict(release=release, protocol=proto,
                   AP=float(average_precision_score(y[ok], s[ok])),
                   AUC=float(roc_auc_score(y[ok], s[ok])), **recall_grid(y[ok], s[ok]))
        rows.append(row)
        print(f"[{release}] {proto:26s} AP {row['AP']:.4f} AUC {row['AUC']:.4f} "
              f"({time.time()-t0:.0f}s)", flush=True)
    df = pd.DataFrame(rows)
    save_atomic(df, out / "e0_protocol_hygiene.csv")
    return df


def run_e1(d, project, release, defenses, boot=200, seed=0, resumable=True):
    """E1 detection: employee-disjoint OOF for each defense; resumable per defense."""
    from .config import runs_dir
    from .contract import save_atomic, read_csv_safe
    out = runs_dir(project, release, "e1")
    f = out / "e1_detection.csv"
    rows = read_csv_safe(f).to_dict("records") if f.exists() else []
    done = {x["defense"] for x in rows}
    for dn in defenses:
        if dn in done:
            continue
        t0 = time.time()
        fit = make_fitter(dn)
        for rep, s in detection_oof(d["X"], d["y"], d["emp"], d["is_ins"],
                                    fit, 5, 2, seed):
            m = detection_metrics(d["y"], s, d["emp"], boot, rep, seed)
            rows.append(dict(release=release, defense=dn, repeat=rep, **m))
            print(f"[{release}] {dn:14s} rep{rep} AP={m['AP']:.4f} "
                  f"[{m['AP_ci_lo']:.4f},{m['AP_ci_hi']:.4f}] "
                  f"R@1%FPR={m['recall_at_0.01_FPR']:.4f}", flush=True)
        save_atomic(pd.DataFrame(rows), f)
    return pd.DataFrame(rows)


def per_scenario_recall(y, s, scen_win, fpr=0.01):
    """Recall at the pooled low-FPR threshold, per insider scenario (answer key)."""
    y = np.asarray(y).astype(int)
    s = np.asarray(s, float)
    neg = s[y == 0]
    t = np.quantile(neg, 1 - fpr)
    out = []
    for sc in np.unique(scen_win):
        if sc == 0:
            continue
        sel = scen_win == sc
        out.append(dict(scenario=int(sc), n_pos=int(sel.sum()),
                        recall=float((s[sel] > t).mean()) if sel.sum() else float("nan")))
    return pd.DataFrame(out)
