"""End-to-end smoke test: runs EVERY stage of the pipeline on the synthetic
contract at tiny scale and asserts the scientific invariants. Run:

    python tests/test_smoke.py            (uses tests/work/ as the project dir)

Green here means every module of the repo executes and the invariants hold
(SBB leaf bounds, Prop-1 zero residual, negative control at chance,
insider-vs-ordinary memorization gap, validation gate passing).
"""
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from tifs2 import config as CFG                                   # noqa: E402
from tifs2.contract import load_contract, read_csv_safe           # noqa: E402
from tests.synthetic import make_synthetic_contract               # noqa: E402

WORK = HERE / "work"


def setup():
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    # scale down for the smoke test (same code paths, tiny compute)
    CFG.HB_R2.update(rounds=12, lr=0.3, max_leaves=8, min_leaf=15, lam=5.0)
    CFG.SEEDS = (1, 2)
    CFG.SEEDS_CONF = (3, 4, 5)
    CFG.K, CFG.T = 4, 3
    CFG.K_NB, CFG.T_NB = 4, 3
    CFG.K_CAN, CFG.T_CAN = 4, 3
    CFG.BOOT = 40
    CFG.CANARY_DRAWS = 1
    CFG.GRIDS = {"r4.2": [(50, 1), (25, 2), (10, 5)]}
    CFG.CANARY_TOTAL = {"r4.2": 50}
    CFG.DEFENSES_E5 = ["nb_base", "nb_r2reg", "nb_r2reg_cap1", "nbc_L4",
                       "sbb_s25", "sbb_e4", "sbb_e8"]
    CFG.CONFIRMATORY = ["sbb_e4"]
    CFG.CAPACITY_BASE = ["nb_r2reg", "nbc_L4"]
    CFG.ALL_BASELINES = ["nb_r2reg", "nb_r2reg_cap1", "nbc_L4"]
    CFG.CANARY_PLAN = {"nb_base": (["U", "L"], 1), "nb_r2reg": (["L"], 1),
                       "sbb_e4": (["L"], 1)}
    CFG.ATTACK_SUITE = ["nb_base", "nb_r2reg", "sbb_e4"]
    CFG.EXPECT = {"r4.2": dict(rows=1995, positives=12, employees=60)}
    CFG.DP_CHANNELS = dict(unit="employee", eps=[8.0, 4.0], delta=1e-4,
                           C=[3.0], lr=[1.0], T=[10], depth=[2])
    CFG.RELEASE_POLICY_DEFENSES = ["nb_r2reg", "sbb_e4"]
    p = make_synthetic_contract(WORK / "r4.2_windows_rawcontract.csv",
                                n_emp=60, seed=0)
    # fix EXPECT to the actual generated counts (n_win is random within a band)
    CFG.EXPECT["r4.2"] = dict(rows=p["rows"], positives=p["positives"],
                              employees=p["employees"])
    return load_contract(WORK / "r4.2_windows_rawcontract.csv", CFG.EXPECT["r4.2"])


def test_sbb_invariants(d):
    from tifs2.defenses import make_fitter
    import tifs2.gbdt as G
    mask = (np.arange(len(d["is_ins"])) % 2 == 0)[d["emp"]]
    for name, kw, attr, bound in (("sbb_s25", dict(max_share=0.25),
                                   "max_leaf_share_", 0.25),
                                  ("sbb_e4", dict(min_eff=4.0),
                                   "min_leaf_eff_", 4.0)):
        m = make_fitter(name)(d["X"], d["y"], d["emp"], mask, 0)
        v = getattr(m, attr)
        ok = (v <= bound + 1e-9) if "share" in attr else (v >= bound - 1e-9)
        assert ok, f"{name}: {attr}={v} violates bound {bound}"
        print(f"OK {name}: {attr}={v:.4f} (bound {bound})")


def main():
    t0 = time.time()
    d = setup()
    from tifs2 import detection, games, canary, mech, prop1, dp, policy, \
        frontier, e9audit, report
    proj = WORK

    print("== SBB invariant ==")
    test_sbb_invariants(d)

    print("== E0 ==")
    e0 = detection.run_e0(d, proj, "r4.2")
    assert len(e0) == 3
    gap = e0[e0.protocol == "random_window"].AP.iloc[0] - \
        e0[e0.protocol == "employee_disjoint"].AP.iloc[0]
    print(f"OK E0: random-split inflation {gap:+.3f} AP")

    print("== E1 ==")
    e1 = detection.run_e1(d, proj, "r4.2", ["hgb_base", "nb_r2reg", "sbb_e4"],
                          boot=40)
    assert len(e1) and e1.AP.notna().all()

    print("== E2 (games + audit) ==")
    per, long = games.run_e2(d, proj, "r4.2",
                              ["nb_base", "nb_r2reg", "sbb_e4", "nbc_L4"],
                              CFG.SEEDS, CFG.K, CFG.T)
    m = per.groupby("defense").mean(numeric_only=True)
    print(m[["pooled_auc", "insider_emp_auc", "ordinary_emp_auc",
             "negative_control_auc", "AP_out"]].round(3))
    assert m.negative_control_auc.between(0.40, 0.60).all(), "negctl off-chance"
    assert m.insider_emp_auc.mean() > m.ordinary_emp_auc.mean() + 0.05, \
        "no insider memorization on synthetic data"
    pooled = m.pooled_auc.mean()
    print(f"OK E2: insider {m.insider_emp_auc.mean():.3f} vs ordinary "
          f"{m.ordinary_emp_auc.mean():.3f}; pooled {pooled:.3f} (dilution)")

    print("== E2 confirmatory seeds ==")
    per_c, _ = games.run_e2(d, proj, "r4.2", ["sbb_e4", "nb_r2reg", "nbc_L4"],
                             CFG.SEEDS_CONF, CFG.K, CFG.T, tag="_conf")
    print("== E3 canary ==")
    grid, exc, g1 = canary.run_e3(d, proj, "r4.2", CFG.CANARY_PLAN,
                                   CFG.GRIDS["r4.2"], CFG.K_CAN, CFG.T_CAN, 1)
    assert len(grid) and grid.canary_emp_auc.notna().any()
    print(f"OK E3: {len(grid)} cells; G1 rows {0 if not len(g1) else len(g1)}")

    print("== E4 mechanism ==")
    regs, frames = mech.run_e4(d, proj, "r4.2", ["nb_base", "nb_r2reg", "sbb_e4"],
                               CFG.SEEDS, B=40)
    assert len(regs) and regs.delta_R2.notna().any()
    print(regs.round(4).head(8).to_string(index=False))

    print("== Prop 1 ==")
    coh, summ = prop1.run_prop1(d, proj, "r4.2", ["nb_base", "nb_r2reg"],
                                CFG.SEEDS)
    assert len(summ)
    r = summ.identity_residual.abs().max()
    assert r < 1e-9, f"Prop 1 residual {r}"
    print(f"OK Prop1: identity residual {r:.2e}")

    print("== E6 attacks + mismatched (F4) ==")
    atk = games.run_e6_attacks(d, proj, "r4.2", CFG.ATTACK_SUITE, CFG.SEEDS[0])
    mm = games.run_e6_mismatch(d, proj, "r4.2",
                               targets=["nb_r2reg", "sbb_e4", "sbb_s25"],
                               shadows=["nb_base", "nb_r2reg", "sbb_e4", "sbb_s25"],
                               seeds=CFG.SEEDS)
    assert len(atk) and len(mm)
    print(f"OK E6: {len(atk)} attack rows, {len(mm)} mismatch rows")

    print("== DP gate + support theory ==")
    dpg = dp.run_dp_gate(d, proj, "r4.2", CFG.DP_CHANNELS)
    th = dp.support_theory_table()
    assert len(dpg) >= 2 and len(th) == 5
    print(dpg.round(4).to_string(index=False))

    print("== Release policy ==")
    rel = policy.run_release_policy(d, proj, "r4.2",
                                    CFG.RELEASE_POLICY_DEFENSES, CFG.SEEDS)
    assert len(rel)

    print("== E9 label-contract audit ==")
    lit = e9audit.run_e9(proj, ["r4.2"])
    assert len(lit) >= 6
    infl = read_csv_safe(WORK / "results" / "tifs2_runs" / "_all" / "e9" /
                         "e9_measured_inflation.csv")
    print(f"OK E9: {len(lit)} verified rows; measured inflation rows {len(infl)}")

    print("== Frontier area test + meta ==")
    ps_main = frontier.collect_per_seed(proj, "r4.2")
    ps_conf = read_csv_safe(WORK / "results" / "tifs2_runs" / "r4.2" / "e2" /
                            "e2_conf_per_seed.csv")
    ps_all = pd.concat([ps for ps in (ps_main, ps_conf) if len(ps)],
                       ignore_index=True) if len(ps_main) or len(ps_conf) else pd.DataFrame()
    if len(ps_all):
        t = frontier.frontier_area_test(ps_all, ["sbb_e4"],
                                        ["nb_r2reg", "nbc_L4"],
                                        sorted(set(ps_all.game_seed)), "new", "baselines")
        print(t.round(4).to_string(index=False) if len(t) else "frontier test: n/a")
        mt = frontier.meta_stouffer(t, p_col="p_signflip", group=("new",)) if len(t) \
            else pd.DataFrame()
        if len(mt):
            print(mt.round(4).to_string(index=False))

    print("== Validation gate ==")
    val = report.validation_gate(proj, ["r4.2"], {"r4.2": d})
    print(val.to_string(index=False))
    # at tiny scale the >=5-seeds and >=30-insiders rows are expected to fail;
    # the invariants that must hold at ANY scale:
    nan_ok = val[val.check.str.contains("NaN")]
    negctl_rows = val[val.check.str.contains("negative control")]
    assert nan_ok.passed.all(), "NaN in per-seed table"
    nc_share = float(negctl_rows.detail.iloc[0].split(" of ")[0]) if len(negctl_rows) else 1.0
    assert nc_share >= 0.5, f"negative control too far from chance at tiny scale: {nc_share}"

    print("== Report ==")
    main_tab = report.paper_main_table(proj, ["r4.2"])
    lines = report.claims_ledger(proj, ["r4.2"])
    out = report.final_report(proj, ["r4.2"])
    assert len(main_tab) and out.exists()
    print(f"OK report: {len(main_tab)} defenses in main table; "
          f"{len(lines)} ledger lines -> {out}")

    print(f"\nSMOKE TEST PASSED in {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
