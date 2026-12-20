"""run_experiments.py -- one CLI for the whole paper experiment suite.

Run order (each stage is resumable; finished (release, defense, seed) combos are
skipped, so an interrupted run continues where it stopped):

  python run_experiments.py stage=e0   release=r4.2
  python run_experiments.py stage=e1
  python run_experiments.py stage=e2            # LiRA games (E2/E5 defenses)
  python run_experiments.py stage=e2_confirm     # confirmatory seeds 4-8
  python run_experiments.py stage=e3            # canary dose-response + G1
  python run_experiments.py stage=e4             # mechanism regression + G2
  python run_experiments.py stage=prop1
  python run_experiments.py stage=e6            # attack suite + mismatched (F4)
  python run_experiments.py stage=f3            # LANL mechanism regression row
  python run_experiments.py stage=dp             # DP gate + support theory
  python run_experiments.py stage=consortium
  python run_experiments.py stage=policy
  python run_experiments.py stage=e9             # label-contract audit (F1)
  python run_experiments.py stage=frontier       # frontier-area test + meta
  python run_experiments.py stage=gate           # validation gate
  python run_experiments.py stage=report         # tables + claims ledger + report
  python run_experiments.py stage=all

Paths: contracts are found under PROJECT (or set OVERRIDES via a JSON file
--overrides overrides.json mapping release -> csv path).
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT))

from tifs2 import config as CFG                       # noqa: E402
from tifs2.contract import (find_contract, load_contract, freeze_contract,   # noqa
                            save_atomic)
from tifs2 import (detection, games, canary, mech, prop1, dp, policy,        # noqa
                   frontier, e9audit, report)


def load_data(releases, overrides):
    DATA = {}
    for r in releases:
        try:
            DATA[r] = load_contract(find_contract(PROJECT, r, overrides),
                                    CFG.EXPECT.get(r))
            freeze_contract(PROJECT, DATA[r], r)
            i = DATA[r]["info"]
            print(f"[{r}] {i['rows']:,} windows | {i['positives']} positives | "
                  f"{i['employees']} employees | {i['insiders']} insiders | "
                  f"prevalence {i['prevalence']:.5f}", flush=True)
        except FileNotFoundError as e:
            print(f"[{r}] contract not found, skipped: {e}", flush=True)
        except ValueError as e:
            print(f"[{r}] CONTRACT SHAPE MISMATCH - wrong CSV placed for this "
                  f"release, refusing to run: {e}", flush=True)
    return DATA


def require_data(DATA):
    """Fail fast with actionable guidance when no contract was loaded."""
    if DATA:
        return
    print(
        "\nNO WINDOW CONTRACTS WERE FOUND - nothing to run.\n"
        "Place the CSVs the final notebook wrote (official_fed_windows_rawcontract.csv)\n"
        "inside this repo as (exact names, folder 'results' next to run_experiments.py):\n"
        "    results/r4.2_windows_rawcontract.csv\n"
        "    results/r5.2_windows_rawcontract.csv\n"
        "    results/r6.2_windows_rawcontract.csv    (descriptive-only corpus)\n"
        "    results/lanl_windows_rawcontract.csv    (optional; or build with tifs2/lanl.py)\n"
        "or pass --overrides overrides.json with a JSON mapping like:\n"
        '    {"r4.2": "C:/path/to/official_fed_windows_rawcontract.csv"}\n'
        "Expected shapes (frozen): r4.2 66166/366/1000, r5.2 138125/694/2000,\n"
        "r6.2 279248/25/4000 (rows/positives/employees).", flush=True)
    sys.exit(1)


def stage_e0(DATA):
    for r, d in DATA.items():
        detection.run_e0(d, PROJECT, r)


def stage_e1(DATA):
    for r, d in DATA.items():
        detection.run_e1(d, PROJECT, r, CFG.DEFENSES_E1)


def stage_e2(DATA, seeds=None, defenses=None, confirm=False):
    seeds = seeds or (CFG.SEEDS_CONF if confirm else CFG.SEEDS)
    tag = "_conf" if confirm else ""
    for r, d in DATA.items():
        defs = defenses or (CFG.DEFENSES_E5 if not confirm else CFG.CONFIRMATORY +
                            CFG.CAPACITY_BASE)
        per, _ = games.run_e2(d, PROJECT, r, defs, seeds,
                              CFG.K, CFG.T, tag=tag)


def stage_e3(DATA):
    for r, d in DATA.items():
        if r not in CFG.GRIDS:
            continue
        canary.run_e3(d, PROJECT, r, CFG.CANARY_PLAN, CFG.GRIDS[r],
                      CFG.K_CAN, CFG.T_CAN, CFG.CANARY_DRAWS)


def stage_e4(DATA, seeds=None):
    for r, d in DATA.items():
        mech.run_e4(d, PROJECT, r, ["nb_base", "nb_r2reg", "sbb_e4"],
                    seeds or CFG.SEEDS)


def stage_prop1(DATA):
    for r, d in DATA.items():
        prop1.run_prop1(d, PROJECT, r, CFG.DEFENSES_E2, CFG.SEEDS)


def stage_e6(DATA):
    for r, d in DATA.items():
        games.run_e6_attacks(d, PROJECT, r, CFG.ATTACK_SUITE, CFG.SEEDS[0])
        # F4: SBB-vs-SBB mismatch pairs (targets vs shadow defenses)
        games.run_e6_mismatch(d, PROJECT, r,
                              targets=["nb_r2reg", "sbb_e4", "sbb_e6", "sbb_s25"],
                              shadows=["nb_base", "nb_r2reg", "sbb_e4", "sbb_e6",
                                       "sbb_s25"],
                              seeds=CFG.SEEDS)


def stage_f3(DATA):
    """The LANL mechanism-regression row: E4 frames + regression on LANL games."""
    if "lanl" not in DATA:
        print("lanl contract not loaded; build it with tifs2/lanl.py first",
              flush=True)
        return
    mech.run_e4(DATA["lanl"], PROJECT, "lanl", ["nb_r2reg", "sbb_e4"], CFG.SEEDS)


def stage_dp(DATA):
    for r, d in DATA.items():
        dp.run_dp_gate(d, PROJECT, r, CFG.DP_CHANNELS)
    th = dp.support_theory_table()
    save_atomic(th, CFG.runs_dir(PROJECT, "_all", "dp") /
                "support_requirement_theory.csv")
    print(th.round(2).to_string(index=False), flush=True)


def stage_consortium(DATA):
    cert = {r: d for r, d in DATA.items() if r in ("r4.2", "r5.2", "r6.2")}
    if len(cert) >= 2:
        dp.run_consortium(cert, PROJECT, seeds=(1, 2, 3), n_grid=(10, 20, 40, 80),
                          eps_grid=(1, 2, 4, 8, 16))


def stage_policy(DATA):
    for r, d in DATA.items():
        seeds = CFG.SEEDS62 if r == "r6.2" else CFG.SEEDS
        policy.run_release_policy(d, PROJECT, r, CFG.RELEASE_POLICY_DEFENSES, seeds)


def stage_e9(DATA):
    e9audit.run_e9(PROJECT, list(DATA.keys()))


def stage_frontier(DATA):
    from tifs2.frontier import collect_per_seed, frontier_area_test, meta_stouffer
    rows = []
    for r in DATA:
        ps = collect_per_seed(PROJECT, r)
        if not len(ps):
            continue
        for bname, bdefs in (("capacity_only", CFG.CAPACITY_BASE),
                             ("all_baselines", CFG.ALL_BASELINES)):
            t = frontier_area_test(ps, CFG.CONFIRMATORY, bdefs, CFG.SEEDS_CONF,
                                   "new", bname)
            if len(t):
                t.insert(0, "release", r)
                rows.append(t)
    res = pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()
    if len(res):
        save_atomic(res, CFG.runs_dir(PROJECT, "_all", "frontier") /
                    "frontier_area_test.csv")
        print(res.round(4).to_string(index=False), flush=True)
        mt = meta_stouffer(res, p_col="p_signflip", group=("new",))
        if len(mt):
            save_atomic(mt, CFG.runs_dir(PROJECT, "_all", "frontier") /
                        "meta_stouffer.csv")
            print(mt.round(4).to_string(index=False), flush=True)


def stage_gate(DATA):
    val = report.validation_gate(PROJECT, list(DATA.keys()), DATA)
    if len(val):
        print(val.to_string(index=False), flush=True)
        print("ALL CHECKS PASSED" if val.passed.all()
              else "SOME CHECKS FAILED - read the detail column", flush=True)


def stage_report(DATA):
    report.paper_main_table(PROJECT, list(DATA.keys()))
    lines = report.claims_ledger(PROJECT, list(DATA.keys()))
    print("\n".join(lines), flush=True)
    out = report.final_report(PROJECT, list(DATA.keys()))
    print("report written:", out, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", help="e0|e1|e2|e2_confirm|e3|e4|prop1|e6|f3|dp|"
                    "consortium|policy|e9|frontier|gate|report|all")
    ap.add_argument("--release", default=None, help="restrict to one release")
    ap.add_argument("--overrides", default=None, help="JSON: release -> csv path")
    args = ap.parse_args()
    if args.overrides:
        op = Path(args.overrides)
        if not op.is_file():
            print(f"overrides file not found: {op}", flush=True)
            sys.exit(1)
        overrides = json.loads(op.read_text())
    else:
        overrides = {}
    t0 = time.time()
    releases = CFG.RELEASES + (["r6.2"] if args.stage in ("consortium",) else [])
    releases = CFG.RELEASES_ALL if args.stage in ("all", "f3", "policy") else releases
    if args.release:
        releases = [args.release]
    DATA = load_data(releases, overrides)
    require_data(DATA)
    stages = dict(e0=stage_e0, e1=stage_e1, e2=stage_e2, e3=stage_e3, e4=stage_e4,
                 prop1=stage_prop1, e6=stage_e6, f3=stage_f3, dp=stage_dp,
                 consortium=stage_consortium, policy=stage_policy, e9=stage_e9,
                 frontier=stage_frontier, gate=stage_gate, report=stage_report)
    args.stage = args.stage.removeprefix("stage=")   # accept both 'e0' and 'stage=e0'
    if args.stage == "e2_confirm":
        stage_e2(DATA, confirm=True)
    elif args.stage == "all":
        for name in ("e0", "e1", "e2", "e2_confirm", "e3", "e4", "prop1", "e6",
                     "dp", "policy", "e9", "frontier", "gate", "report"):
            print(f"\n=== STAGE {name} ===", flush=True)
            stages[name](DATA)
    else:
        stages[args.stage](DATA)
    print(f"done in {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
