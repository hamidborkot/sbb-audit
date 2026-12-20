"""Synthetic contract fixture: replicates the CERT window-contract structure
(employees x windows, rare positives concentrated on few insider employees,
near-identical twin benign employees) at a tiny scale for the smoke test."""
import numpy as np
import pandas as pd


def make_synthetic_contract(path, n_emp=60, seed=0, prevalence_target=0.005):
    rng = np.random.default_rng(seed)
    feat_names = [f"f{i}" for i in range(8)]
    rows = []
    # benign employees: base profile + noise; a few twin pairs share profiles
    profiles = rng.normal(0, 1, (n_emp, 8))
    for pair in range(6):
        a, b = 2 * pair, 2 * pair + 1
        profiles[b] = profiles[a] + rng.normal(0, 0.02, 8)
    n_win = rng.integers(25, 45, n_emp)
    is_ins = np.zeros(n_emp, bool)
    is_ins[:6] = True          # 6 insider employees
    y = np.zeros(n_win.sum(), int)
    X = np.zeros((n_win.sum(), 8))
    emp = np.repeat(np.arange(n_emp), n_win)
    pos_per_insider = 2        # rare positives concentrated on the insiders
    ptr = 0
    for e in range(n_emp):
        k = n_win[e]
        X[ptr:ptr + k] = profiles[e] + rng.normal(0, 0.35, (k, 8))
        if is_ins[e]:
            pos_idx = rng.choice(k, pos_per_insider, replace=False)
            # insider positive windows: 2-sigma signature on three channels
            X[ptr + pos_idx, :3] += 2.0
            y[ptr + pos_idx] = 1
        ptr += k
    df = pd.DataFrame(X.astype(np.float32), columns=feat_names)
    df.insert(0, "y", y)
    df.insert(0, "user", [f"E{e:04d}" for e in emp])
    # twin window set marker (benign twin employees 0..11)
    df["set_twins"] = 0
    df.loc[df.user.isin([f"E{e:04d}" for e in range(12)]), "set_twins"] = 1
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return dict(rows=len(df), positives=int(y.sum()), employees=n_emp,
                insiders=int(is_ins.sum()), prevalence=float(y.mean()),
                is_ins=is_ins)


if __name__ == "__main__":
    import sys
    info = make_synthetic_contract(
        __import__("pathlib").Path(sys.argv[1] if len(sys.argv) > 1
                                    else "synthetic_r4.2.csv"))
    print(info)
