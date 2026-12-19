# Protocol

## Unit of membership

The **employee** is the unit of membership. For a target model, employees are split at random into members (the detector trains on them) and non-members.

## Employee-level audit

* `K` shadow detectors and `T` target designs are drawn by balanced random assignment of employees to in/out. Target models are never reused as shadows.
* For window `i` with label-signed score `z_i = (2 y_i - 1) f(x_i)`, the likelihood-ratio score is
  `Lambda_i = ((z_i - mu_out)^2 - (z_i - mu_in)^2) / (2 sigma_{y_i}^2)`; the employee score is the mean of `Lambda_i` over the employee's windows.
* Three scopes are reported: **pooled** (all windows), **insider** (employee scores over insiders) and **ordinary** employees. Each AUC is computed within one target model and averaged over targets.
* A **negative control** with shuffled membership must stay near 0.5.

## Metrics

* Utility: average precision (AP) on held-out employees.
* Leakage: insider-employee AUC (positive accounts on LANL); lower is more private.
* Matched-utility gain (higher means SBB leaks less at the same utility): the mean over the AP interval `[0.80, 0.85] x AP_ref` of the difference between the lowest insider AUC reachable by the baseline family and by SBB. A game in which SBB has no point in the interval is *infeasible* and is counted, never filled.
* Excess leakage removed: `rho = 100 (u0 - u) / (u0 - 0.5)`.
* Side condition on CERT: no scenario's recall at 1% window-level FPR may fall by more than 0.15 relative to the reference.

## Detectors

| Name | Description |
|---|---|
| HGB | histogram gradient boosting; base (31 leaves, min leaf 20, lambda 1) and r2reg (8 leaves, min leaf 100, lambda 10); 200 rounds; learning rate 0.1 |
| NB | NumPy booster with the same two settings |
| SBB | NB-r2reg with a leaf constraint |
| LR, MLP, RF | scikit-learn models on log-scaled features |

SBB / NB-r2reg: 200 rounds, learning rate 0.1, at most 8 leaves, minimum leaf size 100, lambda 10, 255 quantile bins, positive-class weight `min(50, n_neg / n_pos)`.

SBB constraint, tested on both children of a split: share cap `max_u A_ul / A_l <= s` and/or effective-contributor floor `N_eff >= e`. A rejected split is banned for that leaf; after more than six rejections the leaf stops growing. The root is not tested.

## Control families

Capacity (fewer leaves, larger leaves), positive-window caps, rounds-matched models, window-count share, distinct-employee floor.

## Evidence blocks

| Block | Seeds | K | Role | Fixed before |
|---|---|---|---|---|
| Development | 1-8 | 10-12 | exploratory | fresh games |
| Fresh | 9-13 | 10 | matched utility | interval set after development |
| Frozen | 14-18 | 24 | confirmatory | rule hashed before running |
| Post-hoc | 14-18 | 24 | post hoc | after frozen results |
| Canary | 3-5 draws | 8 | controlled | pre-registered |
| Dial | 19-23 | 10 | mechanism test | pre-registered |
| r6.2 limits | 1-3 | 10-12 | case study | none |

Game sizes: HGB-family detectors use K=12, T=8; NB, SBB, controls and non-tree models use K=10, T=6; the frozen block uses K=24.

The frozen selection rule picks, per corpus and family, the constraint-binding member with the lowest mean AUC on seeds 9-13 whose mean AP reaches 0.85 of the development reference AP. The selection file (`configs/CONFIRM_FROZEN.json`) has SHA-256 prefix `c652915b`.
