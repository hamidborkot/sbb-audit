#!/usr/bin/env python3
"""
collect_paper_data.py -- run this ON YOUR PC, inside your project folder
(the folder that contains results/ and tifs_*.py), to finish the repository:

    cd "C:/Users/HamidTulla/Downloads/New folder/sentnail ego"
    python path/to/sbb-audit/src/collect_paper_data.py --repo path/to/sbb-audit

It copies, from your results/ tree, the 59 canonical paper files (the same
selection rule as Cell 16 of the notebook), plus PAPER_DATA_ALL_IN_ONE.md,
INVENTORY.csv, SELECTION_REGISTER.csv, your original tifs_*.py modules and the
paper figures, into the sbb-audit repo. Nothing is modified in your project.
"""
import argparse, re, shutil, time
from pathlib import Path

ITEMS = [
 ("TABLE_IV_pooled_vs_insider", [("pooledvsinsider",)]), ("TABLE_IV_defense_ladder", [("defenseladder",)]),
 ("TABLE_IV_E1_model_families", [("e1modelfamilies",), ("e1detection",)]),
 ("TABLE_III_ownership_RA", [("raownership",)]), ("AUC_units_RB", [("^rbunits",), ("rbaucunits",)]),
 ("FIG2_prevalence_sweep", [("prevalencesweep",)]), ("FIG2_prop1_cohorts", [("prop1cohorts",)]),
 ("THEORY_prop1_check", [("prop1checksummary",), ("m6prop1checktable",)]), ("THEORY_F2_bound", [("tablef2realboundcheck",), ("f2sbbboundcheck",)]),
 ("MIXTURE_RG", [("rgmixture",)]), ("LOWFPR_RC", [("rcsamecohort",), ("samecohortlowfpr",)]),
 ("ROOT_ONLY_RH", [("rhrootonly",)]), ("BINDING_DIAG", [("diagbinding",)]),
 ("FIG3_commonpool_r42", [("e3commonpoolallr42",)]), ("FIG3_commonpool_r52", [("e3commonpoolr52",)]),
 ("FIG3_A5_canary", [("a5canary",)]), ("FIG3_historical_G1", [("tableg1formal",)]),
 ("FIG4_G2_final", [("tableg2final",)]), ("FIG4_LOCO", [("a4leaveonecorpusout",), ("leaveonecorpus",)]),
 ("FIG4_mediator", [("mediatorall",), ("mediatordoseresponse",)]), ("FIG4_nested_r2", [("e4nestedr2",)]),
 ("FIG5_fresh_long", [("^freshlong",)]), ("FIG5_exp2_long", [("^exp2long",)]), ("FIG5_arm_summary", [("a3armsummary",)]),
 ("TABLE_V_signed_fresh_A1", [("a1signedfrontierfresh",)]), ("TABLE_V_control_family_A3", [("a3controlfamilyfrontier",)]),
 ("TABLE_V_ref_sensitivity_A12", [("^a12",)]), ("TABLE_V_auc_mode_A10", [("a10aucmode",)]), ("TABLE_V_locked_A1", [("a1lockedpolicy",)]),
 ("TABLE_VI_frozen_json", [("^confirmfrozen",)]), ("TABLE_VI_confirm_results", [("^confirmresults",)]),
 ("TABLE_VI_confirm_long", [("^confirmlong",)]), ("TABLE_VI_posthoc_long", [("r42posthoclong",)]),
 ("TABLE_VI_posthoc_frontier", [("r42posthocfrontier",)]), ("TABLE_VI_posthoc_k24", [("r42posthock24",)]),
 ("K24_A2_rise", [("a2k24rise",)]), ("K24_A2_matched_frontier", [("a2k24matchedfrontier",)]), ("K24_fresh_long", [("^k24fresh",)]),
 ("R62_feasible_results", [("r62feasibleresults",)]), ("R62_feasible_long", [("r62feasiblelong",)]), ("R62_reading", [("r62reading",)]),
 ("R62_audit", [("r62audittable",)]), ("R62_transfer", [("r62transfermultiseedsummary",), ("r62transfersummary",)]),
 ("R62_canary_excess", [("r62canaryexcess",)]),
 ("DECOUPLING", [("decouplingrobust",), ("dialrobust",), ("dialresults",), ("^dialratio",)]), ("DIAL_prereg", [("dialprereg",)]),
 ("ADAPTIVE_attacker", [("f4sbbadaptivesummary",), ("f4sbbadaptivematrix",)]), ("COST", [("m5attackcost",), ("tablecost",)]),
 ("E0_split_inflation", [("e0protocolhygiene",)]), ("DP_baseline", [("consortiumsummary",)]),
 ("SIDE_CONDITION", [("tablesideconditionfinal",)]), ("RELEASE_POLICY", [("releasepolicy",)]), ("ATTACK_SUITE", [("attacksuite",)]),
 ("E9_literature", [("e9cellchecklist",), ("e9labelcontract",)]), ("CLAIMS_LEDGER", [("claimsledger",)]), ("PAPER_TABLES_auto", [("^papertables",)]),
 ("PREREG_cell11", [("cell11prereg",)]), ("PROTOCOL_frozen", [("^protocolfrozen",)]),
]

def canon(s): return re.sub(r"[^a-z0-9]", "", str(s).lower())
def match(c, tup):
    return all((c.startswith(t[1:]) if t.startswith("^") else (t in c)) for t in tup)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", default=".", help="your project folder (contains results/)")
    ap.add_argument("--repo", required=True, help="the sbb-audit repo folder")
    a = ap.parse_args()
    PROJ = Path(a.project).resolve()
    REPO = Path(a.repo).resolve()
    ROOT = PROJ / "results"
    if not ROOT.is_dir():
        raise SystemExit(f"no results/ folder under {PROJ}")
    DST = REPO / "results" / "csv" / "canonical"
    MOD = REPO / "src" / "original_modules"
    FIG = REPO / "figures"
    for d in (DST, MOD, FIG): d.mkdir(parents=True, exist_ok=True)

    # index every result file (newest wins), skipping superseded folders
    files = []
    for p in ROOT.rglob("*"):
        if not p.is_file(): continue
        rel = str(p.relative_to(ROOT)).replace("\\", "/")
        if "FINAL_BUNDLE" in rel or "REPROPACKAGE" in rel: continue
        special = {"PAPER_DATA_ALL_IN_ONE.md", "INVENTORY.csv", "SELECTION_REGISTER.csv"}
        if "PAPER_DATA" in rel and p.name not in special: continue
        m = re.search(r"final_?v(\d+)", rel.lower())
        if m and int(m.group(1)) <= 17: continue
        files.append((p, rel, p.stat().st_mtime))
    print(f"indexed {len(files)} files under {ROOT}")

    picked, missing = [], []
    for item, pats in ITEMS:
        cands = [(p, rel, mt) for p, rel, mt in files if any(match(canon(p.name), tup) for tup in pats)]
        if not cands:
            missing.append(item); continue
        p, rel, mt = max(cands, key=lambda x: x[2])
        dst = DST / f"{item}__{p.name}"
        shutil.copy2(p, dst)
        picked.append((item, rel))

    # data book + registry
    for name, dst in [("PAPER_DATA_ALL_IN_ONE.md", REPO / "results/csv/PAPER_DATA_ALL_IN_ONE.md"),
                      ("INVENTORY.csv", REPO / "results/csv/INVENTORY.csv"),
                      ("SELECTION_REGISTER.csv", REPO / "results/csv/SELECTION_REGISTER.csv")]:
        cands = [f for f in files if f[0].name == name]
        if cands:
            shutil.copy2(max(cands, key=lambda x: x[2])[0], dst)
            picked.append((name, "results root"))

    # original modules
    for p in sorted(PROJ.glob("tifs*.py")) + sorted(PROJ.glob("rare_event_harness.py")):
        shutil.copy2(p, MOD / p.name); picked.append((p.name, "project root"))

    # figures
    for out in (PROJ / "output", PROJ / "results" / "output"):
        if out.is_dir():
            for p in out.glob("fig*.*"):
                shutil.copy2(p, FIG / p.name); picked.append((p.name, "output/"))

    print(f"\ncopied {len(picked)} files into {REPO}")
    if missing:
        print("items still missing (no file matched):")
        for mitem in missing: print("  -", mitem)
    print("\nNOW UPLOAD (GitHub -> Add file -> Upload files):")
    print("  notebooks/the_final.ipynb, src/ (all files), results/csv/ (all files),")
    print("  results/recovered_from_notebook/ (optional backup), docs/, figures/,")
    print("  PAPER_DATA_MANIFEST.csv, README.md, requirements.txt, .gitignore")

if __name__ == "__main__":
    main()
