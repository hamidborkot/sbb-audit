"""Frozen configuration: releases, expected contracts, seeds, grids, defense registry.

Everything the paper quotes is set here once. Mirrors the final notebook's CONFIG cells.
"""
from pathlib import Path

# ------------------------------------------------------------------ contracts
# Expected window-contract shapes from the final notebook (do not edit without
# re-freezing): rows = windows, positives = positive windows, employees = distinct
# employees. SHA-256 freezes are written on first run to results/_contract/freeze.
EXPECT = {
    "r4.2": dict(rows=66166, positives=366, employees=1000),
    "r5.2": dict(rows=138125, positives=694, employees=2000),
    "r6.2": dict(rows=279248, positives=25, employees=4000),
    "lanl": None,  # LANL contract is built by tifs2/lanl.py; not pre-frozen
}

RELEASES = ["r4.2", "r5.2"]          # main corpora
RELEASES_ALL = ["r4.2", "r5.2", "r6.2", "lanl"]

# ------------------------------------------------------------------ seeds
SEEDS = (1, 2, 3)                     # exploratory game seeds
SEEDS_CONF = (4, 5, 6, 7, 8)          # confirmatory game seeds
SEEDS62 = (1, 2)                       # r6.2 (5 insiders: descriptive only)
K, T = 12, 8                           # HGB shadow count / target models
K_NB, T_NB = 10, 6                     # numpy-booster shadow/target counts
BOOT = 200                             # employee-block bootstrap draws
K_CAN, T_CAN = 8, 6                    # canary games
CANARY_DRAWS = 3
CANARY_TOTAL = {"r4.2": 250, "r5.2": 500, "lanl": 300}
GRIDS = {
    "r4.2": [(250, 1), (125, 2), (50, 5), (25, 10), (10, 25)],
    "r5.2": [(500, 1), (250, 2), (100, 5), (50, 10), (25, 20)],
    "lanl": [(500, 1), (100, 5), (50, 10), (25, 20)],
}

# ------------------------------------------------------------------ defenses
# Calibrated R2REG base (booster calibration of the final notebook):
HB_R2 = dict(rounds=200, lr=0.1, max_leaves=8, min_leaf=100, lam=10.0, n_bins=255)

DEFENSES_E1 = ["hgb_base", "hgb_r2reg", "rf_base", "lr_base", "mlp_base", "nb_r2reg", "sbb_e4"]
DEFENSES_E2 = ["hgb_base", "hgb_r2reg", "nb_base", "nb_r2reg"]
DEFENSES_E5 = ["nb_base", "nb_r2reg", "nb_r2reg_cap1", "nb_r2reg_cap2", "nb_r2reg_cap4",
               "nbc_L4", "nbc_M200", "nbc_L4_M200",
               "sbb_s50", "sbb_s34", "sbb_s25", "sbb_e2", "sbb_e3", "sbb_e4", "sbb_e6",
               "sbb_e8", "sbb_e12"]
CONFIRMATORY = ["sbb_e4", "sbb_e6", "sbb_e8"]
CAPACITY_BASE = ["nb_r2reg", "nbc_L4", "nbc_M200", "nbc_L4_M200"]
ALL_BASELINES = ["nb_r2reg", "nb_r2reg_cap1", "nb_r2reg_cap2", "nb_r2reg_cap4",
                 "nbc_L4", "nbc_M200", "nbc_L4_M200"]
CANARY_PLAN = {"nb_base": (["U", "L"], CANARY_DRAWS),
                "nb_r2reg": (["L"], CANARY_DRAWS),
                "sbb_e4": (["L"], CANARY_DRAWS)}
ATTACK_SUITE = ["nb_base", "nb_r2reg", "sbb_e4", "sbb_e8", "hgb_base", "hgb_r2reg"]

# DP channels pre-declared in the final notebook's Gate 2A (eps, delta = 1e-4):
DP_CHANNELS = dict(unit="employee", eps=[8.0, 4.0], delta=1e-4,
                   C=[3.0, 5.0], lr=[0.5, 1.0], T=[40, 10], depth=[3, 2])
PREVALENCE_GRID = [0.05, 0.01, 0.001, 0.0001]

# Release-policy audit
POLICY_LEVELS = (0.001, 0.01, 0.02)
RELEASE_POLICY_DEFENSES = ["hgb_base", "hgb_r2reg", "nb_base", "nb_r2reg",
                            "sbb_e4", "sbb_e8", "nbc_L4"]

# paper-facing main table order
KEEP_ORDER = ["nb_base", "nb_r2reg", "nb_r2reg_cap1", "nb_r2reg_cap2", "nb_r2reg_cap4",
              "nbc_L4", "nbc_L4_M200", "nbc_M200", "sbb_e4", "sbb_e6", "sbb_e8",
              "sbb_e12", "sbb_s34", "sbb_s25", "hgb_base", "hgb_r2reg"]


def results_dir(project: Path) -> Path:
    rd = Path(project) / "results" / "tifs2_runs"
    rd.mkdir(parents=True, exist_ok=True)
    return rd


def runs_dir(project: Path, release: str, stage: str) -> Path:
    d = results_dir(project) / release / stage
    d.mkdir(parents=True, exist_ok=True)
    return d


def project_root() -> Path:
    """The project root is the folder that contains the tifs2 package."""
    return Path(__file__).resolve().parent.parent
