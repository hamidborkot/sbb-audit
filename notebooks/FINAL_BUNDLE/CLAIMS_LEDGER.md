# CLAIMS LEDGER (computed). ALL-POSITIVE = every planned game feasible and positive; MOSTLY-POSITIVE = >=4 positive; MIXED; NEGATIVE = no feasible game positive. Descriptive; 5 games per cell; AUC mode = per_target

- C1 SBB envelope vs capacity-only menu (fresh seeds):
    lanl: mean gain +0.059 (min +0.030, max +0.105); positive in 5 of 5 feasible games (5 planned); AP_ref 0.108, interval [0.086,0.091] -> ALL-POSITIVE
    r4.2: mean gain +0.058 (min +0.038, max +0.072); positive in 5 of 5 feasible games (5 planned); AP_ref 0.740, interval [0.592,0.629] -> ALL-POSITIVE
    r5.2: mean gain +0.056 (min +0.021, max +0.087); positive in 5 of 5 feasible games (5 planned); AP_ref 0.726, interval [0.581,0.617] -> ALL-POSITIVE
- C2 SBB envelope vs ALL baselines incl. positive-window caps:
    lanl: mean gain +0.032 (min -0.061, max +0.068); positive in 4 of 5 feasible games (5 planned); AP_ref 0.108, interval [0.086,0.091] -> MOSTLY-POSITIVE
    r4.2: mean gain +0.040 (min +0.010, max +0.065); positive in 5 of 5 feasible games (5 planned); AP_ref 0.740, interval [0.592,0.629] -> ALL-POSITIVE
    r5.2: mean gain -0.035 (min -0.075, max +0.013); positive in 1 of 5 feasible games (5 planned); AP_ref 0.726, interval [0.581,0.617] -> MIXED
- C3 vs rounds-matched control:
    lanl: mean gain +0.020 (min -0.028, max +0.083); positive in 4 of 5 feasible games (5 planned); AP_ref 0.108, interval [0.086,0.091] -> MOSTLY-POSITIVE (no family member inside the AP window: compared at higher utility)
    r4.2: mean gain +0.070 (min +0.055, max +0.096); positive in 5 of 5 feasible games (5 planned); AP_ref 0.740, interval [0.592,0.629] -> ALL-POSITIVE
    r5.2: mean gain +0.049 (min +0.017, max +0.066); positive in 5 of 5 feasible games (5 planned); AP_ref 0.726, interval [0.581,0.617] -> ALL-POSITIVE (no family member inside the AP window: compared at higher utility)
- C4 vs distinct-employee floor (binding arms only):
    lanl: mean gain +0.085 (min +0.045, max +0.151); positive in 5 of 5 feasible games (5 planned); AP_ref 0.108, interval [0.086,0.091] -> ALL-POSITIVE (no family member inside the AP window: compared at higher utility)
    r4.2: mean gain +0.031 (min -0.004, max +0.074); positive in 4 of 5 feasible games (5 planned); AP_ref 0.740, interval [0.592,0.629] -> MOSTLY-POSITIVE (no family member inside the AP window: compared at higher utility)
    r5.2: mean gain +0.001 (min -0.028, max +0.056); positive in 3 of 5 feasible games (5 planned); AP_ref 0.726, interval [0.581,0.617] -> MIXED (no family member inside the AP window: compared at higher utility)
- C5 vs window-count share (binding arms only):
    lanl: mean gain +0.108 (min +0.072, max +0.173); positive in 5 of 5 feasible games (5 planned); AP_ref 0.108, interval [0.086,0.091] -> ALL-POSITIVE (no family member inside the AP window: compared at higher utility)
    r4.2: mean gain -0.034 (min -0.083, max +0.033); positive in 1 of 5 feasible games (5 planned); AP_ref 0.740, interval [0.592,0.629] -> MIXED
    r5.2: mean gain +0.026 (min -0.017, max +0.045); positive in 4 of 5 feasible games (5 planned); AP_ref 0.726, interval [0.581,0.617] -> MOSTLY-POSITIVE (no family member inside the AP window: compared at higher utility)
- Controls that BIND but leave exposure unchanged (AUC/AP within 0.02 of NB): r4.2/ctb_c25; r4.2/ctb_c34; r4.2/ctb_d8; r5.2/ctb_c10; r5.2/ctb_c15; r5.2/ctb_c25; r5.2/ctb_c34; r5.2/ctb_d16; r5.2/ctb_d24; r5.2/ctb_d4; r5.2/ctb_d8; lanl/ctb_c05; lanl/ctb_c07; lanl/ctb_c10; lanl/ctb_d32; lanl/ctb_d64
- Controls that NEVER bound (no rejected split): r4.2/ctb_d4
- C6 K=24 audit vs 2-point baseline (NB-r2reg, nbc_L4); a SEPARATE audit - see dAP_across_K in T4:
    lanl: mean gain +0.038 (min +0.022, max +0.062); positive in 5 of 5 feasible games (5 planned); AP_ref 0.106, interval [0.085,0.090] -> ALL-POSITIVE
    r4.2: mean gain +0.080 (min +0.041, max +0.113); positive in 5 of 5 feasible games (5 planned); AP_ref 0.757, interval [0.606,0.643] -> ALL-POSITIVE
    r5.2: mean gain +0.021 (min -0.036, max +0.092); positive in 4 of 5 feasible games (5 planned); AP_ref 0.731, interval [0.585,0.621] -> MOSTLY-POSITIVE
- C7 Canary r4.2, COMMON pool (verified fixed eligibility): window-level slope NB 0.067/doubling vs e4/s34 0.055-0.056; employee-level NB 0.082 vs 0.062-0.063; draws 5
- C7 Canary r4.2, OLD pool (eligibility shrank with k): window-level slope NB 0.070/doubling vs e4/s34 0.055-0.056; employee-level NB 0.085 vs 0.058-0.060; draws 3
- C8 Root-only rounds: 64%-84% (sbb_e4/s34 fits). A root-only round can still add a constant update.
- C9 Held-out corpus, predictor 'i': removes 57.1%-70.2% of controls-only MSE (descriptive; 3 corpora)
- C9 Held-out corpus, predictor 'maxshare': removes 59.7%-71.7% of controls-only MSE (descriptive; 3 corpora)

## CONFIRMATORY (frozen before seeds 14-18; one analysis)
- r4.2 SBB(sbb_s34) vs capacity(nbc_L4): gain +0.031 (2 of 2 feasible positive of 5 planned); paired dAUC(family-SBB) +0.080, dAP(SBB-family) -0.037
- r4.2 SBB(sbb_s34) vs poscap(nb_r2reg_cap4): gain +0.070 (2 of 2 feasible positive of 5 planned); paired dAUC(family-SBB) +0.112, dAP(SBB-family) -0.061
- r4.2 SBB(sbb_s34) vs rounds(nbc_T75): gain +0.049 (2 of 2 feasible positive of 5 planned); paired dAUC(family-SBB) +0.088, dAP(SBB-family) -0.046
- r4.2 SBB(sbb_s34) vs count(ctb_c12): gain -0.024 (0 of 2 feasible positive of 5 planned); paired dAUC(family-SBB) +0.063, dAP(SBB-family) -0.059
- r4.2 SBB(sbb_s34) vs distinct(ctb_d18): gain -0.011 (1 of 2 feasible positive of 5 planned); paired dAUC(family-SBB) +0.017, dAP(SBB-family) -0.025
- r5.2 SBB(sbb_s25) vs capacity(nbc_L4): gain +0.089 (5 of 5 feasible positive of 5 planned); paired dAUC(family-SBB) +0.089, dAP(SBB-family) -0.004
- r5.2 SBB(sbb_s25) vs poscap(nb_r2reg_cap1): gain +0.035 (4 of 5 feasible positive of 5 planned); paired dAUC(family-SBB) +0.035, dAP(SBB-family) +0.010
- r5.2 SBB(sbb_s25) vs rounds(nbc_T50): gain +0.079 (5 of 5 feasible positive of 5 planned); paired dAUC(family-SBB) +0.079, dAP(SBB-family) -0.018
- r5.2 SBB(sbb_s25) vs count(ctb_c04): gain +0.062 (5 of 5 feasible positive of 5 planned); paired dAUC(family-SBB) +0.057, dAP(SBB-family) +0.041
- r5.2 SBB(sbb_s25) vs distinct(ctb_d36): gain +0.123 (5 of 5 feasible positive of 5 planned); paired dAUC(family-SBB) +0.034, dAP(SBB-family) +0.054
- lanl SBB(sbb_s25) vs capacity(nbc_L4): gain +0.234 (5 of 5 feasible positive of 5 planned); paired dAUC(family-SBB) +0.234, dAP(SBB-family) -0.007
- lanl SBB(sbb_s25) vs poscap(nb_r2reg_cap2): gain +0.263 (5 of 5 feasible positive of 5 planned); paired dAUC(family-SBB) +0.263, dAP(SBB-family) +0.001
- lanl SBB(sbb_s25) vs rounds(nbc_T50): gain +0.191 (5 of 5 feasible positive of 5 planned); paired dAUC(family-SBB) +0.191, dAP(SBB-family) -0.005
- lanl SBB(sbb_s25) vs count(ctb_c05): gain +0.263 (5 of 5 feasible positive of 5 planned); paired dAUC(family-SBB) +0.264, dAP(SBB-family) +0.000
- lanl SBB(sbb_s25) vs distinct(ctb_d96): gain +0.254 (5 of 5 feasible positive of 5 planned); paired dAUC(family-SBB) +0.255, dAP(SBB-family) +0.003

## Never write
- 'beats every baseline' / 'best deployable defense'
- p-values, Stouffer, Holm, 'confirmatory' for anything except the frozen block above
- 'gradient share is THE cause'
- 'adding shadows caused the K=24 change'
- any defense claim on r6.2 (5 insiders)