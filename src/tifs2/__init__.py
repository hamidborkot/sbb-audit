"""tifs2 -- clean, frozen codebase for the TIFS paper (Repo Two).

Implements the experiment suite of the final notebook as a standalone package:
  E0  protocol hygiene (random vs employee-disjoint splits)
  E1  detection (employee-disjoint, out-of-fold) + model families + per-scenario recall
  E2  employee-level shadow-game audit (LiRA-style) + attack suite + twins/negctl
  E3  canary dose-response grid (U/L), Gate G1
  E4  mechanism regression (influence share I_u, ECI, max share) , Gate G2
  E5  defense frontier + Gate G3 (frontier-area test + meta-analysis)
  E7  zero-shot cross-release transfer
  E8  efficiency
  E9  label-contract literature audit
  F3  LANL mechanism-regression row (completion)
  F4  SBB-mismatched shadow attack (completion)
  DP  formal-DP negative baseline + support theory + consortium scaling
  POL release-policy audit
  GATE validation gate, paper tables, claims ledger, figures

Design notes
------------
The two boosted-tree families are implemented on ONE numpy GBDT engine so that the
share-bounded defense (SBB) is compared against capacity/regularization baselines of
the *same architecture*:
  nb_base     plain GBDT
  nb_r2reg    + L2 leaf regularization (calibrated R2REG base)
  nb_r2reg_capK  + per-employee gradient clipping (empirical defense, not DP)
  nbc_L4 / nbc_M200 / nbc_L4_M200  capacity-matched baselines
  sbb_sK      share-bounded boosting: per-employee leaf share <= K%
  sbb_eK      support-bounded boosting: leaf effective contributors >= K
  sbb_bag50   + employee bagging
hgb_base / hgb_r2reg use sklearn HistGradientBoosting (library reference family).
Every function is deterministic under (seed); every table writer is atomic.
"""

__version__ = "2.0.0"
