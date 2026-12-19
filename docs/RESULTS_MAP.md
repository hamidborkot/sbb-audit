# Results map

Where each paper item comes from. File names are those written by the notebook; update this table if you rename a file.

| Paper item | Content | CSV / file |
|---|---|---|
| Corpora table | windows, positives, employees, pi, q, label ceiling | `RA_ownership.csv` |
| Main results table (development games) | AP, pooled AUC, insider AUC, rho per configuration | `table_pooled_vs_insider.csv`, `TABLE_defense_ladder_FINAL.csv` |
| Pooled-audit figure, panel (a) | prevalence sweep on r5.2 | `prevalence_sweep.csv` |
| Pooled-audit figure, panel (b) | four corpora, HGB-base | `table_pooled_vs_insider.csv` |
| Pooled-audit figure, panel (c) | r6.2 limit families, per game | `R62_FEASIBLE_RESULTS.csv`, `r62_audit_table_v2.csv` |
| Canary figure, panels (a), (b) | canary-employee AUC against k | common-pool canary CSVs (r4.2, r5.2) |
| Canary figure, panel (c) | gap with 95% interval | `G1_COMMON_POOL.csv` |
| Mechanism figure, panel (a) | held-out error reduction | `A4_leave_one_corpus_out.csv` |
| Mechanism figure, panel (b) | leaf share vs attack-score contrast | `mediator_all.csv` |
| Frontier figure | utility-leakage trade-off, fresh block | `A3_arm_summary.csv` |
| Fresh-block comparison table | mean signed gain per control family | `A3_control_family_frontier.csv` |
| Frozen confirmation table | gain per family, frozen block | `CONFIRM_RESULTS.csv`, `configs/CONFIRM_FROZEN.json` |
| Stronger attackers | K = 10 vs K = 24 | `A2_k24_rise.csv`, `A2_k24_matched_frontier.csv` |

Place CSVs in `results/csv/` and figures in `figures/`.
