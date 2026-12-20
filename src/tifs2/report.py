"""Report layer: validation gate, paper tables, claims ledger, figures, final report.

The validation gate is the notebook's fixed version: it SKIPS releases without
per-seed rows instead of crashing (the KeyError bug), and reads every number
from CSVs, never from memory.
"""
import numpy as np
import pandas as pd

from .config import KEEP_ORDER
from .contract import read_csv_safe, pooled_auc_ceiling


def validation_gate(project, releases, data=None):
    from .config import runs_dir
    checks = []

    def add(name, ok, detail):
        checks.append(dict(check=name, passed=bool(ok), detail=detail))

    for r in releases:
        L = read_csv_safe(runs_dir(project, r, "e2") / "e2_long.csv")
        if not len(L):
            add(f"{r}: games found", False, "no long csv rows for this release")
            continue
        nc = L[L.scope.astype(str).str.contains("negative_control", na=False) &
                (L.metric == "auc")].value
        if len(nc):
            add(f"{r}: negative control at chance",
                nc.between(0.46, 0.54).mean() > 0.97,
                f"{nc.between(0.46, 0.54).mean():.3f} of {len(nc)} games in 0.46-0.54")
        ps = read_csv_safe(runs_dir(project, r, "e2") / "e2_per_seed.csv")
        if len(ps) and {"defense", "game_seed", "AP_out", "insider_emp_auc"} <= set(ps.columns):
            n_s = ps.groupby("defense").game_seed.nunique()
            for dn in ("nb_r2reg", "sbb_e4", "nbc_L4"):
                if dn in n_s.index:
                    add(f"{r}: {dn} seeds >= 5", n_s[dn] >= 5, f"{int(n_s[dn])} seeds")
            add(f"{r}: no NaN in per-seed table",
                not ps[["AP_out", "insider_emp_auc"]].isna().any().any(),
                "ok" if not ps[["AP_out", "insider_emp_auc"]].isna().any().any()
                else "NaN present")
        elif len(ps):
            add(f"{r}: per-seed table columns", False,
                f"missing columns: {sorted(set(['AP_out', 'insider_emp_auc', 'defense', 'game_seed']) - set(ps.columns))}")
        if data is not None and r in data:
            ins = int(np.asarray(data[r]["is_ins"]).sum())
            add(f"{r}: >=30 insiders for employee-level CIs", ins >= 30,
                f"{ins} insiders" + (" (descriptive only)" if ins < 30 else ""))
    val = pd.DataFrame(checks)
    if len(val):
        from .config import runs_dir
        from .contract import save_atomic
        save_atomic(val, runs_dir(project, "_all", "gate") / "validation_gate.csv")
    return val


def paper_main_table(project, releases):
    """The paper-facing main table: per defense: AP_out (privacy axis), insider
    AUC, seeds; merged with detection AP, canary excess, release policies."""
    from .config import runs_dir
    main = []
    for r in releases:
        ps = read_csv_safe(runs_dir(project, r, "e2") / "e2_per_seed.csv")
        if not len(ps):
            continue
        g = ps.groupby("defense").agg(
            AP_out=("AP_out", "mean"), AP_sd=("AP_out", "std"),
            insider_AUC=("insider_emp_auc", "mean"),
            AUC_sd=("insider_emp_auc", "std"),
            pooled_auc=("pooled_auc", "mean"),
            negctl=("negative_control_auc", "mean"),
            seeds=("game_seed", "nunique")).reset_index()
        g.insert(0, "release", r)
        main.append(g)
    if not main:
        return pd.DataFrame()
    out = pd.concat(main, ignore_index=True)
    e1 = pd.concat([read_csv_safe(runs_dir(project, r, "e1") / "e1_detection.csv")
                    for r in releases], ignore_index=True)
    if len(e1):
        cols = [c for c in ("AP", "recall_at_0.01_FPR", "AUC") if c in e1.columns]
        t = e1.groupby(["release", "defense"])[cols].mean().reset_index()\
            .rename(columns={"AP": "detect_AP",
                            "recall_at_0.01_FPR": "detect_R1"})
        out = out.merge(t, on=["release", "defense"], how="left")
    out["order"] = out.defense.map({d: i for i, d in enumerate(KEEP_ORDER)})
    out = out.sort_values(["release", "order"]).drop(columns="order")
    from .config import runs_dir
    from .contract import save_atomic
    save_atomic(out.round(6), runs_dir(project, "_all", "report") /
                "PAPER_TABLE_main.csv")
    return out


def claims_ledger(project, releases, out_dir=None):
    """Every line states what the data support; numbers are read from CSVs."""
    from .config import runs_dir
    main = read_csv_safe(runs_dir(project, "_all", "report") / "PAPER_TABLE_main.csv")
    lines = ["# Claims ledger (auto-generated; every number read from a CSV)"]
    if len(main):
        for r in releases:
            m = main[main.release == r].set_index("defense")
            for a, b in (("nb_r2reg", "sbb_e4"),):
                if a in m.index and b in m.index:
                    lines.append(
                        f"- {r}: {a} insider AUC {m.loc[a, 'insider_AUC']:.3f} at "
                        f"AP_out {m.loc[a, 'AP_out']:.3f}; {b} "
                        f"{m.loc[b, 'insider_AUC']:.3f} at {m.loc[b, 'AP_out']:.3f}")
            for cand in ("sbb_e8", "nbc_L4"):
                if cand in m.index:
                    lines.append(f"  {r}: {cand} {m.loc[cand, 'insider_AUC']:.3f} at "
                                f"AP_out {m.loc[cand, 'AP_out']:.3f}")
        # dilution claim from prop1 / prevalence
        for r in releases:
            s = read_csv_safe(runs_dir(project, r, "prop1") / "prop1_summary.csv")
            if len(s):
                pi = s.AUC_ceiling_benign_null.iloc[0]
                lines.append(f"- {r}: pooled-AUC ceiling at prevalence "
                             f"{(pi - 0.5) * 2:.5f}: {pi:.5f} (dilution law)")
    out_dir = out_dir or runs_dir(project, "_all", "report")
    (out_dir / "CLAIMS_LEDGER.md").write_text("\n".join(lines), encoding="utf-8")
    return lines


def final_report(project, releases):
    """One markdown file: every table that exists, rounded, in run order."""
    from .config import runs_dir
    parts = [f"# tifs2 final report (auto-generated from CSVs only)"]
    order = [("E0 protocol hygiene", "e0_protocol_hygiene.csv", "e0"),
             ("E1 detection", "e1_detection.csv", "e1"),
             ("E2 per-seed audit", "e2_per_seed.csv", "e2"),
             ("E3 canary grid", "e3_grid.csv", "e3"),
             ("E3 excess + G1", "e3_g1.csv", "e3"),
             ("E4 mechanism regression", "e4_regression.csv", "e4"),
             ("Prop 1 cohorts", "prop1_summary.csv", "prop1"),
             ("E6 attacks", "e6_attacks.csv", "e6"),
             ("E6 mismatched shadows", "e6_mismatched.csv", "e6"),
             ("Release policies", "release_policy_summary.csv", "policy"),
             ("DP gate 2A", "dp_gate2a.csv", "dp"),
             ("Validation gate", "validation_gate.csv", "gate"),
             ("Paper main table", "PAPER_TABLE_main.csv", "report")]
    for title, fn, sub in order:
        for r in ["_all"] + list(releases):
            p = runs_dir(project, r, sub) / fn
            t = read_csv_safe(p)
            if len(t):
                parts += [f"\n## {title} ({r})", "```",
                          t.round(4).to_string(index=False), "```"]
                break
    out = runs_dir(project, "_all", "report") / "FINAL_REPORT.md"
    out.write_text("\n".join(parts), encoding="utf-8")
    return out
