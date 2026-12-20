# RESULTS_MAP.md — paper item → file map

This file maps every display item of the paper (employee-level membership-leakage
audits of insider-threat detectors and share-bounded boosting, SBB) to the exact
file in this repository that contains its numbers. It is generated from the
notebook's Cell-16 export (`results/PAPER_DATA`), whose
`SELECTION_REGISTER.csv` records which original file each item was taken from
(the final run reported: items found 59, missing 0).

**File-name convention.** Files in `results/csv/` are named
`ITEM__original-file.csv`: the part before the double underscore is the paper
item, the part after it is the original file name. The last block of
confirmatory analyses lives in `results/csv/final_v24/`. The one-file data book
`results/csv/PAPER_DATA_ALL_IN_ONE.md` contains every canonical table printed
in full. `results/csv/INVENTORY.csv` indexes every result file that existed at
export time (with sizes, row counts and SHA-256 prefixes).

## Main-paper display items

| Paper item | File(s) in results/csv/ |
|---|---|
| Fig. 1 — pooled vs insider AUC vs prevalence, with the ceiling curve | `FIG2_prevalence_sweep__prevalence_sweep.csv`, `TABLE_IV_pooled_vs_insider__table_pooled_vs_insider.csv`; rendered by `figures/fig3_prevalence_sweep.pdf` |
| Fig. 2 — canary concentration gap | `FIG3a_canary_by_k.csv`, `FIG3b_gap_t_interval.csv`, `FIG3_commonpool_r42__*.csv`, `FIG3_commonpool_r52__*.csv`, `FIG3_A5_canary__*.csv`, `FIG3_historical_G1__TABLE_G1_formal.csv`; rendered by `figures/fig4_canary.pdf` |
| Fig. 3 — (a) ΔR² bars; (b) mediator along the s-ladder | `FIG4_LOCO__A4_leave_one_corpus_out.csv`, `FIG4_mediator__mediator_all.csv`, `FIG4_nested_r2__e4_nested_r2.csv`, `FIG4_G2_final__TABLE_G2_FINAL.csv`; rendered by `figures/fig5_mechanism.pdf` |
| Fig. 4 — matched utility–leakage frontier (3 panels) | `FIG5_arm_summary__A3_arm_summary.csv`, `FIG5_exp2_long__exp2_long.csv`, `FIG5_fresh_long__fresh_long.csv`, `TABLE_IV_defense_ladder__*.csv`, `TABLE_IV_dev_means.csv`; rendered by `figures/fig6_frontier.pdf` |
| Table I — corpora dossier | built from the contract inventory (see `docs/DATA.md` and the EXPECT table in `docs/PROTOCOL.md`) |
| Table II — label-contract audit of CERT papers (E9) | `E9_literature__*.csv` |
| Table III — model families: pooled, insider, AP | `TABLE_IV_E1_model_families__e1_model_families.csv` |
| Table IV — (A) frontier gains with lo95; (B) matched-point excess reduction | `TABLE_V_signed_fresh_A1__A1_signed_frontier_fresh.csv`, `TABLE_V_locked_A1__A1_locked_policy.csv`, `TABLE_V_control_family_A3__A3_control_family_frontier.csv`, `TABLE_IV_dev_means.csv`, `final_v24/TABLE_IV_v24.csv` |
| Table V — K = 10 vs K = 24 shadows | `K24_A2_rise__*.csv`, `K24_A2_matched_frontier__*.csv`, `K24_fresh_long__*.csv`, `TABLE_VI_posthoc_k24__R42_POSTHOC_K24.csv` |
| Alg. 1 (audit) / Alg. 2 (SBB fit) | implemented in `src/tifs3_core.py` (audit games) and `src/tifs_ecb.py` (ShareBoundedBooster) |

## Confirmatory and frozen evidence

| Item | File(s) |
|---|---|
| Frozen selection (reference, SBB member, control families, seeds 14–18) | `configs/CONFIRM_FROZEN.json` (copy: `results/csv/TABLE_VI_frozen_json__CONFIRM_FROZEN.json`) |
| Pre-declared protocol | `configs/PROTOCOL_FROZEN.json` |
| Pre-registrations | `configs/CELL11_PREREG.json`, `configs/DIAL_PREREG.json` |
| Frozen-block games and results | `TABLE_VI_confirm_long__confirm_long.csv`, `TABLE_VI_confirm_results__CONFIRM_RESULTS.csv`, `TABLE_VI_frozen.csv`, `TABLE_VI_selfcheck.csv` |
| Per-game gains (Fig. 6 of the data book) | `FIG6_per_game_gain_frozen.csv` |
| Second confirmatory block (seeds 24–28, K = 24) | `final_v24/CONFIRM2_long.csv`, `final_v24/CONFIRM2_PER_GAME.csv`, `final_v24/CONFIRM2_RESULTS.csv`, `final_v24/FROZEN_GAIN_INTERVALS.csv` |
| Table IV reconciliation against the manuscript | `final_v24/TABLE_IV_v24.csv`, `final_v24/DISCREPANCIES.csv` (0 rows differ by more than 0.002) |
| Final number ledger | `final_v24/FINAL_LEDGER_v24.md` |
| Canary gaps with extra draws | `final_v24/CANARY_GAPS_v24.csv` |
| SBB + positive-window-cap hybrids | `final_v24/HYBRID_long.csv`, `final_v24/HYBRID_RESULTS.csv` |

## Theory, robustness and supplement items

| Item | File(s) |
|---|---|
| Prop. 1 verification (theory vs measurement) | `THEORY_prop1_check__*.csv`, `FIG2_prop1_cohorts__prop1_cohorts.csv`, `M6_prop1_check_*` |
| SBB one-step influence bound (Lemma 1 / Prop. 2) | `THEORY_F2_bound__TABLE_F2_real_bound_check.csv` |
| Cohort split of pooled excess | `FIG2_prop1_cohorts__prop1_cohorts.csv` |
| Audit-unit ownership / AUC units | `TABLE_III_ownership_RA__RA_ownership.csv`, `AUC_units_RB__RB_units.csv` |
| Mixture identity / low-FPR attack / root-only / binding | `MIXTURE_RG__*.csv`, `LOWFPR_RC__*.csv`, `ROOT_ONLY_RH__*.csv`, `BINDING_DIAG__*.csv` |
| Adaptive attacker and attack suite | `ADAPTIVE_attacker__F4_sbb_adaptive_summary.csv`, `ATTACK_SUITE__attack_suite.csv` |
| Attacker / defender cost | `COST__M5_attack_cost.csv` |
| E0 protocol hygiene (random-split inflation) | `E0_split_inflation__e0_protocol_hygiene.csv` |
| Side condition (per-scenario recall) | `SIDE_CONDITION__TABLE_side_condition_FINAL.csv` |
| Release-policy audit | `RELEASE_POLICY__release_policy.csv` |
| Decoupling dial (count caps vs gradient mass) | `DECOUPLING__DECOUPLING_ROBUST.csv`, `DIAL_prereg__DIAL_PREREG.json` |
| DP / consortium baseline (support theory) | `DP_baseline__consortium_summary.csv` |
| r6.2 boundary corpus (descriptive; 5 insiders) | `R62_feasible_results__*.csv`, `R62_feasible_long__*.csv`, `R62_audit__*.csv`, `R62_transfer__*.csv`, `R62_canary_excess__*.csv`, `R62_reading__*.txt`, `R62_section_ledger__*.md`, `final_v24/r62_controls_long.csv` |
| Bookkeeping | `CLAIMS_LEDGER__*.md`, `PAPER_TABLES_auto__*.csv`, `SELECTION_REGISTER.csv`, `INVENTORY.csv`, `PAPER_DATA_ALL_IN_ONE.md` |

## Figure file naming

The figure files keep the internal names produced by the last notebook cell;
the paper numbering is offset:

| Paper figure | File in figures/ |
|---|---|
| Fig. 1 | `fig3_prevalence_sweep.pdf` / `.png` |
| Fig. 2 | `fig4_canary.pdf` / `.png` |
| Fig. 3 | `fig5_mechanism.pdf` / `.png` |
| Fig. 4 | `fig6_frontier.pdf` / `.png` |

## Recovered vs to-be-collected

`PAPER_DATA_MANIFEST.csv` marks every item as RECOVERED_FROM_NOTEBOOK (table
extracted from the notebook's saved outputs and shipped here) or
ON_YOUR_PC_run_collect_paper_data.py (copied from your results/ folder by
`src/collect_paper_data.py`).

## Not in this repository

Raw CERT r4.2/r5.2/r6.2 and LANL data are not redistributed (see `docs/DATA.md`).
Superseded result versions (final_v2 … final_v22), the retired STAP / tempa /
CIPHER / PP-DP material, and the ~1,700 non-canonical intermediate files are
deliberately excluded; `INVENTORY.csv` records what existed at export time.
