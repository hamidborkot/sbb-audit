# FINAL LEDGER v24 - every number below comes from a CSV in C:\Users\HamidTulla\Downloads\New folder\sentnail ego\results\final_v24

## Files written by Codes 2-7
- AUC_GAME_BOOTSTRAP.csv (23667 bytes)
- CANARY_GAPS_v24.csv (803 bytes)
- CONFIRM2_long.csv (250916 bytes)
- CONFIRM2_PER_GAME.csv (18243 bytes)
- CONFIRM2_RESULTS.csv (3343 bytes)
- FROZEN_GAIN_INTERVALS.csv (1781 bytes)
- HYBRID_long.csv (34369 bytes)
- HYBRID_RESULTS.csv (421 bytes)
- LANL_UTILITY_detection.csv (140 bytes)
- LANL_UTILITY_e1modelfamilies.csv (280 bytes)
- R62_TRANSFER_ALL_SOURCES.csv (1062 bytes)
- SIDE_CONDITION_COPY.csv (357 bytes)
- TABLE_IV_v24.csv (16921 bytes)
- CONFIRM2_FROZEN.json (1476 bytes)

## second confirmatory block
release    role    sbb   family     control  n_games  n_feasible  mean_gain  min_gain  max_gain  n_positive   lo95   hi95
   r4.2 PRIMARY  sbbe4 capacity       nbcL4        5           5      0.038    -0.024     0.080           4  0.004  0.071
   r4.2 PRIMARY  sbbe4   poscap nbr2regcap4        5           5      0.068     0.010     0.100           5  0.037  0.091
   r4.2 PRIMARY  sbbe4   rounds      nbcT75        5           5      0.057     0.001     0.115           5  0.025  0.089
   r4.2 PRIMARY  sbbe4    count      ctbc12        5           5      0.018    -0.097     0.133           2 -0.046  0.078
   r4.2 PRIMARY  sbbe4 distinct      ctbd18        5           5      0.007    -0.112     0.135           2 -0.070  0.083
   r4.2  STRESS sbbs25 capacity       nbcL4        5           0        NaN       NaN       NaN           0    NaN    NaN
   r4.2  STRESS sbbs25   poscap nbr2regcap4        5           0        NaN       NaN       NaN           0    NaN    NaN
   r4.2  STRESS sbbs25   rounds      nbcT75        5           0        NaN       NaN       NaN           0    NaN    NaN
   r4.2  STRESS sbbs25    count      ctbc12        5           0        NaN       NaN       NaN           0    NaN    NaN
   r4.2  STRESS sbbs25 distinct      ctbd18        5           0        NaN       NaN       NaN           0    NaN    NaN
   r5.2 PRIMARY sbbs34 capacity       nbcL4        5           5      0.053    -0.017     0.088           4  0.016  0.082
   r5.2 PRIMARY sbbs34   poscap nbr2regcap1        5           5      0.044     0.009     0.116           5  0.011  0.086
   r5.2 PRIMARY sbbs34   rounds      nbcT50        5           5      0.055     0.017     0.089           5  0.033  0.076
   r5.2 PRIMARY sbbs34    count      ctbc04        5           5      0.067    -0.016     0.167           4  0.015  0.121
   r5.2 PRIMARY sbbs34 distinct      ctbd36        5           5      0.062     0.041     0.102           5  0.043  0.085
   r5.2  STRESS sbbs25 capacity       nbcL4        5           5      0.079     0.024     0.124           5  0.049  0.106
   r5.2  STRESS sbbs25   poscap nbr2regcap1        5           5      0.070     0.019     0.113           5  0.041  0.097
   r5.2  STRESS sbbs25   rounds      nbcT50        5           5      0.080     0.035     0.131           5  0.052  0.108
   r5.2  STRESS sbbs25    count      ctbc04        5           5      0.093     0.025     0.171           5  0.050  0.139
   r5.2  STRESS sbbs25 distinct      ctbd36        5           5      0.087     0.023     0.144           5  0.051  0.119
   lanl PRIMARY sbbs34 capacity   nbcL4M200        5           5      0.035     0.007     0.067           5  0.017  0.053
   lanl PRIMARY sbbs34   rounds      nbcT50        5           5     -0.019    -0.037     0.001           1 -0.029 -0.008
   lanl PRIMARY sbbs34 distinct      ctbd96        5           5      0.041     0.030     0.062           5  0.033  0.052
   lanl  STRESS sbbs25 capacity   nbcL4M200        5           3      0.155     0.058     0.222           3  0.058  0.222
   lanl  STRESS sbbs25   rounds      nbcT50        5           3      0.109     0.015     0.172           3  0.015  0.172
   lanl  STRESS sbbs25 distinct      ctbd96        5           3      0.169     0.081     0.251           3  0.081  0.251

## canary gaps with more draws
corpus  defense  n_draws   gap  lo95  hi95  min_draw
  r5.2 nb_r2reg        3 0.214 0.087 0.341     0.180
  r5.2   nbc_L4        3 0.198 0.124 0.272     0.169
  r5.2  sbb_s34        3 0.136 0.056 0.217     0.108
  r4.2  ctb_c12        5 0.191 0.103 0.279     0.077
  r4.2 nb_r2reg        5 0.350 0.293 0.408     0.281
  r4.2   nbc_L4        5 0.294 0.216 0.371     0.202
  r4.2   sbb_e4        5 0.278 0.206 0.349     0.177
  r4.2  sbb_s34        5 0.277 0.175 0.380     0.135

## SBB + caps hybrids
release     hybrid  n_games    AP   AUC  feasible_vs_menu  gain_vs_all_controls  pos_vs_all_controls  feasible_vs_sbb  gain_vs_sbb_alone  pos_vs_sbb_alone
   r4.2 sbbs25cap4        5 0.518 0.687                 0                   NaN                    0                0                NaN                 0
   r5.2 sbbs25cap4        5 0.668 0.654                 5                  0.00                    2                5              0.030                 4
   lanl sbbs25cap4        5 0.118 0.816                 5                  0.08                    5                5              0.043                 4

## NOT TO WRITE
- p-values, Stouffer, Holm, 'causal', 'the cause', 'beats every baseline', DP guarantee for SBB
- any defense claim on r6.2; any interval for r6.2 (5 insiders)
- 'first'; 'real' for CERT (the CERT releases are simulator-generated)
- fresh-block results as confirmatory; s25 as a deployable CERT setting (it fails the side condition)