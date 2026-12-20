# DECISION GATE (auto-generated; descriptive, no p-values)
generated 2026-12-06 07:46

- Pooled vs per-target AUC: max |diff| = 0.0196 -> keep pooled version
- Fresh seeds, envelope vs capacity-only, interval [0.80,0.9]*AP_ref: lower 95% limit > 0 on 3 of 3 corpora : HEADLINE the fresh-seed numbers
    r4.2: gain 0.0753 [0.0655, 0.0916], positive in 3/3 feasible games, infeasible 2
    r5.2: gain 0.0605 [0.0416, 0.0757], positive in 5/5 feasible games, infeasible 0
    lanl: gain 0.0627 [0.0410, 0.0908], positive in 5/5 feasible games, infeasible 0
    vs ALL baselines (incl. cap1/2/4) r4.2: gain 0.0454 [0.0214, 0.0689]
    vs ALL baselines (incl. cap1/2/4) r5.2: gain -0.0237 [-0.0455, 0.0050]
    vs ALL baselines (incl. cap1/2/4) lanl: gain 0.0384 [-0.0113, 0.0731]
- Fresh vs old seeds sign disagreements: 4 of 36 rows -> report both, drop 'headline'
- Locked policy f=0.90 r4.2: SBB choice sbb_e4 vs baseline choice nbc_L4: dAUC 0.0525 [0.0268,0.0783]; achieved AP SBB 0.680 vs base 0.674; SBB meets target in 60% of games
- Locked policy f=0.90 r5.2: SBB choice sbb_s34 vs baseline choice nbc_L4: dAUC 0.0569 [0.0224,0.0806]; achieved AP SBB 0.687 vs base 0.683; SBB meets target in 100% of games
- Locked policy f=0.90 lanl: SBB choice sbb_s34 vs baseline choice nbc_L4_M200: dAUC 0.0587 [0.0419,0.0802]; achieved AP SBB 0.120 vs base 0.119; SBB meets target in 100% of games
- Control family rounds_matched (r4.2): SBB envelope gain 0.0875 [0.0772,0.1002] -> SBB leaks less than this control
- Control family distinct_floor (r4.2): SBB envelope gain 0.0972 [0.0685,0.1385] -> SBB leaks less than this control
- Control family count_share (r4.2): SBB envelope gain 0.1280 [0.1002,0.1603] -> SBB leaks less than this control
- Control family capacity (r4.2): SBB envelope gain 0.0753 [0.0655,0.0916] -> SBB leaks less than this control
- Control family rounds_matched (r5.2): SBB envelope gain 0.0535 [0.0408,0.0638] -> SBB leaks less than this control
- Control family distinct_floor (r5.2): SBB envelope gain 0.1624 [0.1476,0.1763] -> SBB leaks less than this control
- Control family count_share (r5.2): SBB envelope gain 0.1624 [0.1473,0.1764] -> SBB leaks less than this control
- Control family capacity (r5.2): SBB envelope gain 0.0605 [0.0416,0.0757] -> SBB leaks less than this control
- Control family rounds_matched (lanl): SBB envelope gain 0.0228 [-0.0086,0.0619] -> this control explains (or matches) the SBB effect
- Control family capacity (lanl): SBB envelope gain 0.0627 [0.0410,0.0908] -> SBB leaks less than this control
- K=24 (fresh seeds) r4.2 sbb_s34 vs nbc_L4 @K24 (AUC diff): diff 0.0765 [0.0553,0.0977] SBB still leaks less
- K=24 (fresh seeds) r4.2 sbb_e4 vs nbc_L4 @K24 (AUC diff): diff 0.0771 [0.0502,0.1039] SBB still leaks less
- K=24 (fresh seeds) r5.2 sbb_s34 vs nbc_L4 @K24 (AUC diff): diff 0.0236 [-0.0079,0.0603] advantage not established at K=24
- K=24 (fresh seeds) r5.2 sbb_e4 vs nbc_L4 @K24 (AUC diff): diff -0.0123 [-0.0418,0.0089] advantage not established at K=24
- K=24 (fresh seeds) lanl sbb_s34 vs nbc_L4 @K24 (AUC diff): diff 0.0261 [0.0166,0.0372] SBB still leaks less
- K=24 (fresh seeds) lanl sbb_e4 vs nbc_L4 @K24 (AUC diff): diff 0.0233 [0.0033,0.0363] SBB still leaks less
- Canary r4.2 hgb_r2reg: window-level slope 0.069/doubling, employee-level slope 0.086/doubling
- Canary r4.2 nb_r2reg: window-level slope 0.070/doubling, employee-level slope 0.085/doubling
- Canary r4.2 sbb_e4: window-level slope 0.056/doubling, employee-level slope 0.058/doubling
- Canary r4.2 sbb_s34: window-level slope 0.055/doubling, employee-level slope 0.060/doubling
  (window-level slope > 0 = concentration raises leakage with the per-query evidence held fixed; otherwise write 'concentration contributes' only through aggregation)