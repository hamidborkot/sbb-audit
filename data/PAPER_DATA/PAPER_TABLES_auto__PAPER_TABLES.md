# PAPER TABLES (auto; 5 games per cell -> counts and min-max, no significance claims; AUC mode = per_target)


## T1 SBB vs capacity-only menu
release      new  ap_ref     lo     hi  hi_frac  n_games  n_feasible  n_infeasible  gain_mean  gain_min  gain_max  n_positive
   r4.2       e4  0.7397 0.5918 0.6288     0.85        5           5             0     0.0453    0.0090    0.0718           5
   r4.2       e4  0.7397 0.5918 0.6658     0.90        5           3             2     0.0540    0.0208    0.0718           3
   r4.2 envelope  0.7397 0.5918 0.6288     0.85        5           5             0     0.0577    0.0381    0.0718           5
   r4.2 envelope  0.7397 0.5918 0.6658     0.90        5           3             2     0.0650    0.0536    0.0718           3
   r5.2       e4  0.7263 0.5811 0.6174     0.85        5           5             0     0.0198   -0.0118    0.0396           4
   r5.2       e4  0.7263 0.5811 0.6537     0.90        5           5             0     0.0204   -0.0087    0.0396           4
   r5.2 envelope  0.7263 0.5811 0.6174     0.85        5           5             0     0.0562    0.0212    0.0870           5
   r5.2 envelope  0.7263 0.5811 0.6537     0.90        5           5             0     0.0568    0.0212    0.0870           5
   lanl       e4  0.1076 0.0861 0.0915     0.85        5           5             0     0.0563    0.0187    0.1053           5
   lanl       e4  0.1076 0.0861 0.0968     0.90        5           4             1     0.0533    0.0187    0.1053           4
   lanl envelope  0.1076 0.0861 0.0915     0.85        5           5             0     0.0595    0.0302    0.1053           5
   lanl envelope  0.1076 0.0861 0.0968     0.90        5           5             0     0.0595    0.0302    0.1053           5

## T1b SBB vs ALL baselines incl. positive-window caps
release      new  ap_ref     lo     hi  hi_frac  n_games  n_feasible  n_infeasible  gain_mean  gain_min  gain_max  n_positive
   r4.2       e4  0.7397 0.5918 0.6288     0.85        5           5             0     0.0274   -0.0232    0.0649           4
   r4.2       e4  0.7397 0.5918 0.6658     0.90        5           3             2     0.0258   -0.0232    0.0694           2
   r4.2 envelope  0.7397 0.5918 0.6288     0.85        5           5             0     0.0398    0.0096    0.0649           5
   r4.2 envelope  0.7397 0.5918 0.6658     0.90        5           3             2     0.0368    0.0096    0.0694           3
   r5.2       e4  0.7263 0.5811 0.6174     0.85        5           5             0    -0.0718   -0.1165   -0.0351           0
   r5.2       e4  0.7263 0.5811 0.6537     0.90        5           5             0    -0.0664   -0.1153   -0.0337           0
   r5.2 envelope  0.7263 0.5811 0.6174     0.85        5           5             0    -0.0354   -0.0747    0.0134           1
   r5.2 envelope  0.7263 0.5811 0.6537     0.90        5           5             0    -0.0300   -0.0501    0.0149           1
   lanl       e4  0.1076 0.0861 0.0915     0.85        5           5             0     0.0292   -0.0730    0.0685           4
   lanl       e4  0.1076 0.0861 0.0968     0.90        5           4             1     0.0220   -0.0730    0.0718           3
   lanl envelope  0.1076 0.0861 0.0915     0.85        5           5             0     0.0323   -0.0615    0.0685           4
   lanl envelope  0.1076 0.0861 0.0968     0.90        5           5             0     0.0344   -0.0615    0.0718           4

## T2 SBB envelope vs control families
release control_family  hi_frac  n_games  n_feasible  gain_mean  gain_min  gain_max  n_positive  arms_inside_AP_window                                                                                                                                                                                                   arms_used
   r4.2       capacity     0.85        5           5     0.0577    0.0381    0.0718           5                      0                                                                                                                                                                        nb_r2reg,nbc_L4,nbc_M200,nbc_L4_M200
   r4.2       capacity     0.90        5           3     0.0650    0.0536    0.0718           3                      0                                                                                                                                                                        nb_r2reg,nbc_L4,nbc_M200,nbc_L4_M200
   r4.2 rounds_matched     0.85        5           5     0.0697    0.0550    0.0956           5                      1                                                                                                                                                                                    nbc_T50,nbc_T75,nbc_T100
   r4.2 rounds_matched     0.90        5           3     0.0787    0.0657    0.0956           3                      1                                                                                                                                                                                    nbc_T50,nbc_T75,nbc_T100
   r4.2 distinct_floor     0.85        5           5     0.0310   -0.0036    0.0744           4                      0                                                                                                                              ctb_d16,ctb_d18,ctb_d20,ctb_d22,ctb_d24,ctb_d32,ctb_d48,ctb_d64,ctb_d8,ctb_d96
   r4.2 distinct_floor     0.90        5           3     0.0524    0.0390    0.0744           3                      0                                                                                                                              ctb_d16,ctb_d18,ctb_d20,ctb_d22,ctb_d24,ctb_d32,ctb_d48,ctb_d64,ctb_d8,ctb_d96
   r4.2    count_share     0.85        5           5    -0.0337   -0.0833    0.0330           1                      1                                                                                                                                                             ctb_c07,ctb_c10,ctb_c12,ctb_c15,ctb_c25,ctb_c34
   r4.2    count_share     0.90        5           3    -0.0335   -0.0587   -0.0001           0                      1                                                                                                                                                             ctb_c07,ctb_c10,ctb_c12,ctb_c15,ctb_c25,ctb_c34
   r4.2   all_controls     0.85        5           5    -0.0346   -0.0833    0.0330           1                      2                ctb_c07,ctb_c10,ctb_c12,ctb_c15,ctb_c25,ctb_c34,ctb_d16,ctb_d18,ctb_d20,ctb_d22,ctb_d24,ctb_d32,ctb_d48,ctb_d64,ctb_d8,ctb_d96,nb_r2reg,nbc_L4,nbc_L4_M200,nbc_M200,nbc_T100,nbc_T50,nbc_T75
   r4.2   all_controls     0.90        5           3    -0.0335   -0.0587   -0.0001           0                      2                ctb_c07,ctb_c10,ctb_c12,ctb_c15,ctb_c25,ctb_c34,ctb_d16,ctb_d18,ctb_d20,ctb_d22,ctb_d24,ctb_d32,ctb_d48,ctb_d64,ctb_d8,ctb_d96,nb_r2reg,nbc_L4,nbc_L4_M200,nbc_M200,nbc_T100,nbc_T50,nbc_T75
   r5.2       capacity     0.85        5           5     0.0562    0.0212    0.0870           5                      0                                                                                                                                                                        nb_r2reg,nbc_L4,nbc_M200,nbc_L4_M200
   r5.2       capacity     0.90        5           5     0.0568    0.0212    0.0870           5                      0                                                                                                                                                                        nb_r2reg,nbc_L4,nbc_M200,nbc_L4_M200
   r5.2 rounds_matched     0.85        5           5     0.0490    0.0171    0.0661           5                      0                                                                                                                                                                                    nbc_T50,nbc_T75,nbc_T100
   r5.2 rounds_matched     0.90        5           5     0.0490    0.0171    0.0661           5                      0                                                                                                                                                                                    nbc_T50,nbc_T75,nbc_T100
   r5.2 distinct_floor     0.85        5           5     0.0013   -0.0275    0.0563           3                      0                                                                                                                       ctb_d16,ctb_d24,ctb_d32,ctb_d36,ctb_d4,ctb_d40,ctb_d44,ctb_d48,ctb_d64,ctb_d8,ctb_d96
   r5.2 distinct_floor     0.90        5           5     0.0131   -0.0275    0.0783           3                      0                                                                                                                       ctb_d16,ctb_d24,ctb_d32,ctb_d36,ctb_d4,ctb_d40,ctb_d44,ctb_d48,ctb_d64,ctb_d8,ctb_d96
   r5.2    count_share     0.85        5           5     0.0256   -0.0166    0.0454           4                      0                                                                                                                                                     ctb_c04,ctb_c05,ctb_c07,ctb_c10,ctb_c15,ctb_c25,ctb_c34
   r5.2    count_share     0.90        5           5     0.0396    0.0116    0.0728           5                      0                                                                                                                                                     ctb_c04,ctb_c05,ctb_c07,ctb_c10,ctb_c15,ctb_c25,ctb_c34
   r5.2   all_controls     0.85        5           5    -0.0130   -0.0275    0.0036           1                      0 ctb_c04,ctb_c05,ctb_c07,ctb_c10,ctb_c15,ctb_c25,ctb_c34,ctb_d16,ctb_d24,ctb_d32,ctb_d36,ctb_d4,ctb_d40,ctb_d44,ctb_d48,ctb_d64,ctb_d8,ctb_d96,nb_r2reg,nbc_L4,nbc_L4_M200,nbc_M200,nbc_T100,nbc_T50,nbc_T75
   r5.2   all_controls     0.90        5           5    -0.0049   -0.0275    0.0068           3                      0 ctb_c04,ctb_c05,ctb_c07,ctb_c10,ctb_c15,ctb_c25,ctb_c34,ctb_d16,ctb_d24,ctb_d32,ctb_d36,ctb_d4,ctb_d40,ctb_d44,ctb_d48,ctb_d64,ctb_d8,ctb_d96,nb_r2reg,nbc_L4,nbc_L4_M200,nbc_M200,nbc_T100,nbc_T50,nbc_T75
   lanl       capacity     0.85        5           5     0.0595    0.0302    0.1053           5                      0                                                                                                                                                                        nb_r2reg,nbc_L4,nbc_M200,nbc_L4_M200
   lanl       capacity     0.90        5           5     0.0595    0.0302    0.1053           5                      0                                                                                                                                                                        nb_r2reg,nbc_L4,nbc_M200,nbc_L4_M200
   lanl rounds_matched     0.85        5           5     0.0203   -0.0277    0.0826           4                      0                                                                                                                                                                                    nbc_T50,nbc_T75,nbc_T100
   lanl rounds_matched     0.90        5           5     0.0203   -0.0277    0.0826           4                      0                                                                                                                                                                                    nbc_T50,nbc_T75,nbc_T100
   lanl distinct_floor     0.85        5           5     0.0853    0.0452    0.1507           5                      0                                                                                                                                                                                     ctb_d32,ctb_d64,ctb_d96
   lanl distinct_floor     0.90        5           5     0.0852    0.0452    0.1507           5                      0                                                                                                                                                                                     ctb_d32,ctb_d64,ctb_d96
   lanl    count_share     0.85        5           5     0.1077    0.0716    0.1732           5                      0                                                                                                                                                                                     ctb_c05,ctb_c07,ctb_c10
   lanl    count_share     0.90        5           5     0.1077    0.0716    0.1732           5                      0                                                                                                                                                                                     ctb_c05,ctb_c07,ctb_c10
   lanl   all_controls     0.85        5           5     0.0203   -0.0277    0.0826           4                      0                                                                                               ctb_c05,ctb_c07,ctb_c10,ctb_d32,ctb_d64,ctb_d96,nb_r2reg,nbc_L4,nbc_L4_M200,nbc_M200,nbc_T100,nbc_T50,nbc_T75
   lanl   all_controls     0.90        5           5     0.0203   -0.0277    0.0826           4                      0                                                                                               ctb_c05,ctb_c07,ctb_c10,ctb_d32,ctb_d64,ctb_d96,nb_r2reg,nbc_L4,nbc_L4_M200,nbc_M200,nbc_T100,nbc_T50,nbc_T75

## T2b Reference-AP sensitivity (dev-frozen vs same-game)
release control_family  gain_mean_devref  n_positive_devref  n_feasible_devref  gain_mean_pergame  n_positive_pergame  n_feasible_pergame
   r4.2       capacity            0.0577                  5                  5             0.0606                   5                   5
   r4.2 rounds_matched            0.0697                  5                  5             0.0738                   5                   5
   r4.2 distinct_floor            0.0310                  4                  5             0.0267                   4                   5
   r4.2    count_share           -0.0337                  1                  5            -0.0170                   2                   5
   r4.2   all_controls           -0.0346                  1                  5            -0.0215                   2                   5
   r5.2       capacity            0.0562                  5                  5             0.0562                   5                   5
   r5.2 rounds_matched            0.0490                  5                  5             0.0490                   5                   5
   r5.2 distinct_floor            0.0013                  3                  5             0.0156                   3                   5
   r5.2    count_share            0.0256                  4                  5             0.0236                   4                   5
   r5.2   all_controls           -0.0130                  1                  5            -0.0045                   3                   5
   lanl       capacity            0.0595                  5                  5             0.0595                   5                   5
   lanl rounds_matched            0.0203                  4                  5             0.0203                   4                   5
   lanl distinct_floor            0.0853                  5                  5             0.0853                   5                   5
   lanl    count_share            0.1077                  5                  5             0.1077                   5                   5
   lanl   all_controls            0.0203                  4                  5             0.0203                   4                   5

## T3 Per-configuration summary (binds = DIAG rejected >=1 split; no_effect_despite_binding = binds but AUC/AP within 0.02 of NB)
release       defense  n_games     AP    AUC  AUC_min  AUC_max  excess_removed  dAP_vs_ref binds  no_effect_despite_binding  inert
   r4.2       ctb_c07        5 0.5064 0.6475   0.6201   0.7136          0.5758     -0.2329  True                      False  False
   r4.2       ctb_c10        5 0.6279 0.6792   0.6391   0.7245          0.4849     -0.1114  True                      False  False
   r4.2       ctb_c12        5 0.6811 0.7272   0.7013   0.7717          0.3467     -0.0582  True                      False  False
   r4.2       ctb_c15        5 0.7226 0.8237   0.7656   0.8495          0.0694     -0.0167  True                      False  False
   r4.2       ctb_c25        5 0.7340 0.8503   0.8384   0.8678         -0.0074     -0.0053  True                       True  False
   r4.2       ctb_c34        5 0.7353 0.8512   0.8308   0.8620         -0.0098     -0.0040  True                       True  False
   r4.2       ctb_d16        5 0.7072 0.8137   0.7740   0.8623          0.0979     -0.0321  True                      False  False
   r4.2       ctb_d18        5 0.6419 0.7331   0.6343   0.7967          0.3296     -0.0974  True                      False  False
   r4.2       ctb_d20        5 0.5292 0.6322   0.5645   0.6933          0.6198     -0.2100  True                      False  False
   r4.2       ctb_d22        5 0.4174 0.6163   0.5906   0.6337          0.6655     -0.3219  True                      False  False
   r4.2       ctb_d24        5 0.3229 0.6297   0.6024   0.6707          0.6271     -0.4164  True                      False  False
   r4.2       ctb_d32        5 0.2285 0.6229   0.5967   0.6406          0.6467     -0.5107  True                      False  False
   r4.2        ctb_d4        5 0.7363 0.8506   0.8362   0.8662         -0.0081     -0.0030 False                      False   True
   r4.2       ctb_d48        5 0.1885 0.6101   0.5858   0.6361          0.6836     -0.5508  True                      False  False
   r4.2       ctb_d64        5 0.1564 0.5833   0.5476   0.6229          0.7604     -0.5829  True                      False  False
   r4.2        ctb_d8        5 0.7354 0.8554   0.8294   0.8754         -0.0219     -0.0039  True                       True  False
   r4.2       ctb_d96        5 0.0625 0.5494   0.5044   0.5806          0.8581     -0.6768  True                      False  False
   r4.2      nb_r2reg        5 0.7393 0.8478   0.8254   0.8758          0.0000      0.0000   NaN                      False  False
   r4.2 nb_r2reg_cap1        5 0.5190 0.6595   0.6295   0.6934          0.5415     -0.2203   NaN                      False  False
   r4.2 nb_r2reg_cap2        5 0.6154 0.7466   0.7171   0.7877          0.2910     -0.1238   NaN                      False  False
   r4.2 nb_r2reg_cap4        5 0.6853 0.8097   0.7631   0.8544          0.1094     -0.0540   NaN                      False  False
   r4.2        nbc_L4        5 0.6743 0.7884   0.7729   0.8046          0.1706     -0.0650   NaN                      False  False
   r4.2   nbc_L4_M200        5 0.6637 0.7938   0.7652   0.8120          0.1553     -0.0756   NaN                      False  False
   r4.2      nbc_M200        5 0.7281 0.8587   0.8450   0.8781         -0.0314     -0.0111   NaN                      False  False
   r4.2      nbc_T100        5 0.6925 0.8188   0.7830   0.8421          0.0835     -0.0468   NaN                      False  False
   r4.2       nbc_T50        5 0.5968 0.7885   0.7489   0.8149          0.1706     -0.1425   NaN                      False  False
   r4.2       nbc_T75        5 0.6586 0.8071   0.7739   0.8309          0.1170     -0.0807   NaN                      False  False
   r4.2        sbb_e4        5 0.6801 0.7417   0.6934   0.7956          0.3052     -0.0592   NaN                      False  False
   r4.2       sbb_s25        5 0.5368 0.7062   0.6768   0.7264          0.4071     -0.2024   NaN                      False  False
   r4.2       sbb_s34        5 0.6345 0.7330   0.7138   0.7518          0.3301     -0.1048   NaN                      False  False
   r5.2       ctb_c04        5 0.6422 0.7087   0.6846   0.7454          0.4118     -0.0916  True                      False  False
   r5.2       ctb_c05        5 0.6665 0.7482   0.7034   0.7748          0.3004     -0.0673  True                      False  False
   r5.2       ctb_c07        5 0.6947 0.7956   0.7827   0.8198          0.1666     -0.0390  True                      False  False
   r5.2       ctb_c10        5 0.7214 0.8416   0.8212   0.8556          0.0371     -0.0123  True                       True  False
   r5.2       ctb_c15        5 0.7292 0.8555   0.8369   0.8731         -0.0022     -0.0045  True                       True  False
   r5.2       ctb_c25        5 0.7349 0.8505   0.8304   0.8638          0.0119      0.0012  True                       True  False
   r5.2       ctb_c34        5 0.7332 0.8517   0.8421   0.8684          0.0086     -0.0005  True                       True  False
   r5.2       ctb_d16        5 0.7294 0.8598   0.8477   0.8777         -0.0141     -0.0044  True                       True  False
   r5.2       ctb_d24        5 0.7170 0.8431   0.7712   0.8667          0.0329     -0.0167  True                       True  False
   r5.2       ctb_d32        5 0.6965 0.7787   0.6835   0.8441          0.2142     -0.0373  True                      False  False
   r5.2       ctb_d36        5 0.6365 0.6552   0.5818   0.7045          0.5624     -0.0972  True                      False  False
   r5.2        ctb_d4        5 0.7339 0.8529   0.8327   0.8730          0.0051      0.0002  True                       True  False
   r5.2       ctb_d40        5 0.5209 0.5711   0.5320   0.6043          0.7996     -0.2128  True                      False  False
   r5.2       ctb_d44        5 0.3938 0.5414   0.5386   0.5468          0.8832     -0.3399  True                      False  False
   r5.2       ctb_d48        5 0.3384 0.5378   0.5105   0.5693          0.8936     -0.3953  True                      False  False
   r5.2       ctb_d64        5 0.2723 0.5443   0.5078   0.5627          0.8752     -0.4614  True                      False  False
   r5.2        ctb_d8        5 0.7346 0.8533   0.8322   0.8723          0.0042      0.0009  True                       True  False
   r5.2       ctb_d96        5 0.1157 0.5219   0.4877   0.5526          0.9382     -0.6181  True                      False  False
   r5.2      nb_r2reg        5 0.7337 0.8547   0.8361   0.8681          0.0000      0.0000   NaN                      False  False
   r5.2 nb_r2reg_cap1        5 0.6568 0.6531   0.6172   0.6781          0.5685     -0.0769   NaN                      False  False
   r5.2 nb_r2reg_cap2        5 0.7054 0.7417   0.7122   0.7621          0.3185     -0.0284   NaN                      False  False
   r5.2 nb_r2reg_cap4        5 0.7228 0.8011   0.7642   0.8364          0.1513     -0.0109   NaN                      False  False
   r5.2        nbc_L4        5 0.6833 0.7472   0.7267   0.7747          0.3031     -0.0504   NaN                      False  False
   r5.2   nbc_L4_M200        5 0.6649 0.7558   0.7296   0.7846          0.2790     -0.0689   NaN                      False  False
   r5.2      nbc_M200        5 0.7257 0.8567   0.8399   0.8911         -0.0056     -0.0080   NaN                      False  False
   r5.2      nbc_T100        5 0.7178 0.8032   0.7632   0.8329          0.1452     -0.0159   NaN                      False  False
   r5.2       nbc_T50        5 0.6897 0.7375   0.6757   0.7738          0.3305     -0.0440   NaN                      False  False
   r5.2       nbc_T75        5 0.7105 0.7730   0.7092   0.8123          0.2305     -0.0232   NaN                      False  False
   r5.2        sbb_e4        5 0.7138 0.7249   0.7072   0.7781          0.3660     -0.0199   NaN                      False  False
   r5.2       sbb_s25        5 0.6634 0.6519   0.6002   0.6889          0.5717     -0.0703   NaN                      False  False
   r5.2       sbb_s34        5 0.6872 0.6966   0.6587   0.7518          0.4457     -0.0465   NaN                      False  False
   lanl       ctb_c05        5 0.1148 0.9736   0.9614   0.9838          0.0080     -0.0048  True                       True  False
   lanl       ctb_c07        5 0.1217 0.9778   0.9727   0.9847         -0.0008      0.0020  True                       True  False
   lanl       ctb_c10        5 0.1200 0.9791   0.9664   0.9874         -0.0036      0.0003  True                       True  False
   lanl       ctb_d32        5 0.1243 0.9769   0.9663   0.9897          0.0011      0.0047  True                       True  False
   lanl       ctb_d64        5 0.1206 0.9720   0.9489   0.9819          0.0112      0.0009  True                       True  False
   lanl       ctb_d96        5 0.1207 0.9569   0.9239   0.9845          0.0429      0.0011  True                      False  False
   lanl      nb_r2reg        5 0.1196 0.9774   0.9610   0.9884          0.0000      0.0000   NaN                      False  False
   lanl nb_r2reg_cap1        5 0.0837 0.8477   0.8407   0.8536          0.2716     -0.0359   NaN                      False  False
   lanl nb_r2reg_cap2        5 0.1125 0.9562   0.9379   0.9702          0.0443     -0.0072   NaN                      False  False
   lanl nb_r2reg_cap4        5 0.1192 0.9752   0.9577   0.9888          0.0046     -0.0005   NaN                      False  False
   lanl        nbc_L4        5 0.1201 0.9231   0.8931   0.9425          0.1137      0.0005   NaN                      False  False
   lanl   nbc_L4_M200        5 0.1185 0.9241   0.8994   0.9412          0.1115     -0.0011   NaN                      False  False
   lanl      nbc_M200        5 0.1208 0.9795   0.9696   0.9874         -0.0044      0.0012   NaN                      False  False
   lanl      nbc_T100        5 0.1247 0.9462   0.9213   0.9659          0.0653      0.0051   NaN                      False  False
   lanl       nbc_T50        5 0.1171 0.8832   0.8703   0.9013          0.1974     -0.0025   NaN                      False  False
   lanl       nbc_T75        5 0.1203 0.9235   0.9056   0.9427          0.1129      0.0006   NaN                      False  False
   lanl        sbb_e4        5 0.1193 0.8660   0.7878   0.9137          0.2333     -0.0004   NaN                      False  False
   lanl       sbb_s25        5 0.0973 0.7390   0.6861   0.8434          0.4994     -0.0224   NaN                      False  False
   lanl       sbb_s34        5 0.1201 0.8694   0.8089   0.9022          0.2262      0.0004   NaN                      False  False

## T4 K=24 vs K=10
release  defense  n  AUC_K10  AUC_K24   rise  AP_K10  AP_K24  dAP_across_K
   r4.2 nb_r2reg  5   0.8478   0.8701 0.0223  0.7393  0.7569        0.0176
   r4.2    nbcL4  5   0.7884   0.8112 0.0227  0.6743  0.6952        0.0209
   r4.2   sbb_e4  5   0.7417   0.7451 0.0034  0.6801  0.6886        0.0085
   r4.2  sbb_s34  5   0.7330   0.7452 0.0122  0.6345  0.6400        0.0055
   r5.2 nb_r2reg  5   0.8547   0.8782 0.0234  0.7337  0.7310       -0.0028
   r5.2    nbcL4  5   0.7472   0.7543 0.0070  0.6833  0.6855        0.0022
   r5.2   sbb_e4  5   0.7249   0.7675 0.0426  0.7138  0.7082       -0.0056
   r5.2  sbb_s34  5   0.6966   0.7338 0.0372  0.6872  0.6947        0.0075
   lanl nb_r2reg  5   0.9774   0.9860 0.0086  0.1196  0.1056       -0.0141
   lanl    nbcL4  5   0.9231   0.9426 0.0195  0.1201  0.1158       -0.0043
   lanl   sbb_e4  5   0.8660   0.9127 0.0466  0.1193  0.1120       -0.0073
   lanl  sbb_s34  5   0.8694   0.9111 0.0417  0.1201  0.1072       -0.0129

## T4b K=24 utility-matched frontier
release      new  ap_ref   ref_mode     lo     hi  hi_frac  n_games  n_feasible  n_infeasible  gain_mean  gain_min  gain_max  n_positive
   r4.2       e4  0.7569 dev_frozen 0.6055 0.6434     0.85        5           5             0     0.0661    0.0299    0.1126           5
   r4.2       e4  0.7569 dev_frozen 0.6055 0.6812     0.90        5           3             2     0.0472    0.0335    0.0541           3
   r4.2 envelope  0.7569 dev_frozen 0.6055 0.6434     0.85        5           5             0     0.0800    0.0405    0.1126           5
   r4.2 envelope  0.7569 dev_frozen 0.6055 0.6812     0.90        5           3             2     0.0676    0.0541    0.0873           3
   r5.2       e4  0.7310 dev_frozen 0.5848 0.6213     0.85        5           5             0    -0.0133   -0.0675    0.0110           2
   r5.2       e4  0.7310 dev_frozen 0.5848 0.6579     0.90        5           5             0    -0.0133   -0.0675    0.0110           2
   r5.2 envelope  0.7310 dev_frozen 0.5848 0.6213     0.85        5           5             0     0.0206   -0.0356    0.0921           4
   r5.2 envelope  0.7310 dev_frozen 0.5848 0.6579     0.90        5           5             0     0.0206   -0.0356    0.0921           4
   lanl       e4  0.1056 dev_frozen 0.0845 0.0897     0.85        5           5             0     0.0299   -0.0132    0.0551           4
   lanl       e4  0.1056 dev_frozen 0.0845 0.0950     0.90        5           5             0     0.0299   -0.0132    0.0551           4
   lanl envelope  0.1056 dev_frozen 0.0845 0.0897     0.85        5           5             0     0.0384    0.0224    0.0618           5
   lanl envelope  0.1056 dev_frozen 0.0845 0.0950     0.90        5           5             0     0.0384    0.0224    0.0618           5

## T5a Canary OLD pool
  defense  emp_slope  win_slope  win_slope_draw_min  win_slope_draw_max  emp_AUC_k1  emp_AUC_k20  win_AUC_k20  n_draws
hgb_r2reg     0.0859     0.0689              0.0539              0.0792      0.5337       0.8768       0.8451        3
 nb_r2reg     0.0847     0.0696              0.0488              0.0832      0.5418       0.8665       0.8372        3
   sbb_e4     0.0576     0.0559              0.0401              0.0662      0.5318       0.7788       0.7873        3
  sbb_s34     0.0599     0.0548              0.0351              0.0665      0.5157       0.7631       0.7575        3

## T5b Canary COMMON pool
 defense  emp_slope  win_slope  win_slope_draw_min  win_slope_draw_max  emp_AUC_k1  emp_AUC_k20  win_AUC_k20  n_draws
nb_r2reg     0.0816     0.0673              0.0467              0.0810      0.5324       0.8829       0.8759        5
  sbb_e4     0.0629     0.0558              0.0431              0.0670      0.5138       0.7915       0.8093        5
 sbb_s34     0.0625     0.0546              0.0385              0.0773      0.5064       0.7838       0.7870        5

## T6 Binding diagnostics
release      arm  n_trees  root_only_frac  mean_leaves  rejected_splits  max_leaf_share binds  secs
   r4.2   sbb_e4      200           0.755        2.505              NaN          0.4346   NaN   4.0
   r4.2  sbb_s34      200           0.705        3.025              NaN          0.3398   NaN   4.0
   r4.2  sbb_s25      200           0.765        2.475              NaN          0.2499   NaN   4.0
   r4.2  nbc_T50       50           0.000        8.000              NaN          0.0000   NaN   1.2
   r4.2  nbc_T75       75           0.000        8.000              NaN          0.0000   NaN   1.8
   r4.2 nbc_T100      100           0.000        8.000              NaN          0.0000   NaN   2.6
   r4.2   ctb_d4      200           0.000        8.000              0.0             NaN False   5.2
   r4.2   ctb_d8      200           0.000        8.000            162.0             NaN  True   5.2
   r4.2  ctb_d16      200           0.000        7.930           1083.0             NaN  True   5.3
   r4.2  ctb_d18      200           0.000        7.980           1386.0             NaN  True   5.4
   r4.2  ctb_d20      200           0.000        7.870           2164.0             NaN  True   5.5
   r4.2  ctb_d22      200           0.680        2.960           1803.0             NaN  True   4.1
   r4.2  ctb_d24      200           0.815        1.805           1629.0             NaN  True   3.8
   r4.2  ctb_d32      200           0.835        1.645           1829.0             NaN  True   3.8
   r4.2  ctb_d36      200           0.840        1.565           1797.0             NaN  True   3.8
   r4.2  ctb_d40      200           0.830        1.585           1830.0             NaN  True   3.8
   r4.2  ctb_d44      200           0.835        1.585           1863.0             NaN  True   3.8
   r4.2  ctb_d48      200           0.835        1.515           1787.0             NaN  True   3.9
   r4.2  ctb_d64      200           0.880        1.270           1661.0             NaN  True   3.8
   r4.2  ctb_d96      200           0.930        1.070           1420.0             NaN  True   3.6
   r4.2  ctb_c34      200           0.000        8.000            178.0             NaN  True   5.2
   r4.2  ctb_c25      200           0.000        7.990            638.0             NaN  True   5.2
   r4.2  ctb_c15      200           0.000        7.945           2704.0             NaN  True   5.5
   r4.2  ctb_c12      200           0.700        2.870           2376.0             NaN  True   4.1
   r4.2  ctb_c10      200           0.775        2.205           2466.0             NaN  True   4.0
   r4.2  ctb_c07      200           0.750        2.135           2307.0             NaN  True   4.0
   r4.2  ctb_c05      200           0.840        1.510           1895.0             NaN  True   3.9
   r4.2  ctb_c04      200           0.825        1.450           1854.0             NaN  True   3.9
   r5.2   sbb_e4      200           0.640        3.520              NaN          0.4629   NaN   8.7
   r5.2  sbb_s34      200           0.840        1.755              NaN          0.3389   NaN   8.2
   r5.2  sbb_s25      200           0.840        1.710              NaN          0.2397   NaN   8.1
   r5.2  nbc_T50       50           0.000        8.000              NaN          0.0000   NaN   2.5
   r5.2  nbc_T75       75           0.000        8.000              NaN          0.0000   NaN   3.8
   r5.2 nbc_T100      100           0.000        8.000              NaN          0.0000   NaN   5.0
   r5.2   ctb_d4      200           0.000        8.000              8.0             NaN  True  10.1
   r5.2   ctb_d8      200           0.000        8.000             40.0             NaN  True  10.1
   r5.2  ctb_d16      200           0.000        8.000            985.0             NaN  True  10.3
   r5.2  ctb_d18      200           0.000        8.000           1188.0             NaN  True  10.3
   r5.2  ctb_d20      200           0.000        8.000           1268.0             NaN  True  10.0
   r5.2  ctb_d22      200           0.000        8.000           1505.0             NaN  True   9.7
   r5.2  ctb_d24      200           0.000        8.000           2270.0             NaN  True  10.0
   r5.2  ctb_d32      200           0.000        7.640           3738.0             NaN  True   9.9
   r5.2  ctb_d36      200           0.130        6.810           3870.0             NaN  True   9.9
   r5.2  ctb_d40      200           0.520        4.065           2882.0             NaN  True   8.7
   r5.2  ctb_d44      200           0.800        1.965           2090.0             NaN  True   7.7
   r5.2  ctb_d48      200           0.905        1.170           1659.0             NaN  True   7.4
   r5.2  ctb_d64      200           0.900        1.165           1659.0             NaN  True   7.5
   r5.2  ctb_d96      200           0.905        1.125           1584.0             NaN  True   7.3
   r5.2  ctb_c34      200           0.000        8.000             73.0             NaN  True   9.6
   r5.2  ctb_c25      200           0.000        8.000            238.0             NaN  True   9.7
   r5.2  ctb_c15      200           0.000        8.000            653.0             NaN  True   9.7
   r5.2  ctb_c12      200           0.000        7.995           1140.0             NaN  True   9.7
   r5.2  ctb_c10      200           0.000        7.780           2407.0             NaN  True   9.9
   r5.2  ctb_c07      200           0.000        7.150           5017.0             NaN  True  10.4
   r5.2  ctb_c05      200           0.390        4.230           3893.0             NaN  True   9.0
   r5.2  ctb_c04      200           0.405        3.725           4228.0             NaN  True   9.1
   lanl   sbb_e4      200           0.740        2.615              NaN          0.4818   NaN  11.8
   lanl  sbb_s34      200           0.675        3.095              NaN          0.3398   NaN  12.1
   lanl  sbb_s25      200           0.740        2.220              NaN          0.2500   NaN  12.0
   lanl  nbc_T50       50           0.000        8.000              NaN          0.0000   NaN   3.8
   lanl  nbc_T75       75           0.000        8.000              NaN          0.0000   NaN   5.6
   lanl nbc_T100      100           0.000        8.000              NaN          0.0000   NaN   7.4
   lanl   ctb_d4      200           0.000        8.000              0.0             NaN False  14.6
   lanl   ctb_d8      200           0.000        8.000              0.0             NaN False  14.6
   lanl  ctb_d16      200           0.000        8.000             38.0             NaN  True  14.7
   lanl  ctb_d18      200           0.000        8.000             43.0             NaN  True  14.5
   lanl  ctb_d20      200           0.000        8.000             44.0             NaN  True  14.5
   lanl  ctb_d22      200           0.000        8.000             85.0             NaN  True  14.2
   lanl  ctb_d24      200           0.000        8.000             78.0             NaN  True  14.2
   lanl  ctb_d32      200           0.000        8.000            418.0             NaN  True  14.6
   lanl  ctb_d36      200           0.000        8.000            983.0             NaN  True  14.7
   lanl  ctb_d40      200           0.000        8.000           1139.0             NaN  True  14.7
   lanl  ctb_d44      200           0.385        5.305           1080.0             NaN  True  12.9
   lanl  ctb_d48      200           0.595        3.835           1046.0             NaN  True  11.9
   lanl  ctb_d64      200           0.670        3.310           1200.0             NaN  True  11.7
   lanl  ctb_d96      200           0.745        2.785           1365.0             NaN  True  11.4
   lanl  ctb_c34      200           0.000        8.000              0.0             NaN False  14.4
   lanl  ctb_c25      200           0.000        8.000              1.0             NaN  True  14.3
   lanl  ctb_c15      200           0.000        8.000             79.0             NaN  True  14.4
   lanl  ctb_c12      200           0.000        8.000            136.0             NaN  True  14.1
   lanl  ctb_c10      200           0.000        8.000            186.0             NaN  True  14.3
   lanl  ctb_c07      200           0.000        8.000            501.0             NaN  True  14.2
   lanl  ctb_c05      200           0.670        3.215           1513.0             NaN  True  11.9
   lanl  ctb_c04      200           0.680        3.000           1590.0             NaN  True  11.8

## T7 Ownership
release  windows  insiders  insider_owned_windows     pi      q  ceiling_pi  ceiling_q
   r4.2    66166        70                   3083 0.0055 0.0466      0.5055     0.5455
   r5.2   138125        99                   5429 0.0050 0.0393      0.5050     0.5385
   lanl   221766        87                   2185 0.0007 0.0099      0.5007     0.5098
   r6.2   279248         5                    276 0.0001 0.0010      0.5001     0.5010

## T8 Leave-one-corpus-out
held_out  n   dMSE  rel_gain mechanism
    r4.2 70 0.0506    0.5714         i
    r5.2 99 0.0521    0.7022         i
    lanl 87 0.0651    0.6102         i
    r4.2 70 0.0580    0.6556  maxshare
    r5.2 99 0.0532    0.7172  maxshare
    lanl 87 0.0637    0.5974  maxshare

## T9 Locked policy
release     baselines      new  frac  ap_ref    tau      B_choice N_choice  n  dAUC_mean  dAUC_min  dAUC_max  n_positive   B_AP   N_AP  B_meets_tau  N_meets_tau
   r4.2 capacity_only       e4  0.90  0.7397 0.6658        nbc_L4   sbb_e4  5     0.0468    0.0090    0.0795           5 0.6743 0.6801          0.4          0.6
   r4.2 capacity_only       e4  0.85  0.7397 0.6288        nbc_L4   sbb_e4  5     0.0468    0.0090    0.0795           5 0.6743 0.6801          1.0          1.0
   r4.2 capacity_only       e4  0.80  0.7397 0.5918        nbc_L4   sbb_e4  5     0.0468    0.0090    0.0795           5 0.6743 0.6801          1.0          1.0
   r4.2 all_baselines       e4  0.90  0.7397 0.6658        nbc_L4   sbb_e4  5     0.0468    0.0090    0.0795           5 0.6743 0.6801          0.4          0.6
   r4.2 all_baselines       e4  0.85  0.7397 0.6288        nbc_L4   sbb_e4  5     0.0468    0.0090    0.0795           5 0.6743 0.6801          1.0          1.0
   r4.2 all_baselines       e4  0.80  0.7397 0.5918 nb_r2reg_cap2   sbb_e4  5     0.0049   -0.0232    0.0376           2 0.6154 0.6801          0.4          1.0
   r4.2 capacity_only envelope  0.90  0.7397 0.6658        nbc_L4   sbb_e4  5     0.0468    0.0090    0.0795           5 0.6743 0.6801          0.4          0.6
   r4.2 capacity_only envelope  0.85  0.7397 0.6288        nbc_L4   sbb_e4  5     0.0468    0.0090    0.0795           5 0.6743 0.6801          1.0          1.0
   r4.2 capacity_only envelope  0.80  0.7397 0.5918        nbc_L4   sbb_e4  5     0.0468    0.0090    0.0795           5 0.6743 0.6801          1.0          1.0
   r4.2 all_baselines envelope  0.90  0.7397 0.6658        nbc_L4   sbb_e4  5     0.0468    0.0090    0.0795           5 0.6743 0.6801          0.4          0.6
   r4.2 all_baselines envelope  0.85  0.7397 0.6288        nbc_L4   sbb_e4  5     0.0468    0.0090    0.0795           5 0.6743 0.6801          1.0          1.0
   r4.2 all_baselines envelope  0.80  0.7397 0.5918 nb_r2reg_cap2   sbb_e4  5     0.0049   -0.0232    0.0376           2 0.6154 0.6801          0.4          1.0
   r5.2 capacity_only       e4  0.90  0.7263 0.6537        nbc_L4   sbb_e4  5     0.0223   -0.0033    0.0414           4 0.6833 0.7138          0.8          1.0
   r5.2 capacity_only       e4  0.85  0.7263 0.6174        nbc_L4   sbb_e4  5     0.0223   -0.0033    0.0414           4 0.6833 0.7138          1.0          1.0
   r5.2 capacity_only       e4  0.80  0.7263 0.5811        nbc_L4   sbb_e4  5     0.0223   -0.0033    0.0414           4 0.6833 0.7138          1.0          1.0
   r5.2 all_baselines       e4  0.90  0.7263 0.6537 nb_r2reg_cap1   sbb_e4  5    -0.0718   -0.1165   -0.0351           0 0.6568 0.7138          0.4          1.0
   r5.2 all_baselines       e4  0.85  0.7263 0.6174 nb_r2reg_cap1   sbb_e4  5    -0.0718   -0.1165   -0.0351           0 0.6568 0.7138          1.0          1.0
   r5.2 all_baselines       e4  0.80  0.7263 0.5811 nb_r2reg_cap1   sbb_e4  5    -0.0718   -0.1165   -0.0351           0 0.6568 0.7138          1.0          1.0
   r5.2 capacity_only envelope  0.90  0.7263 0.6537        nbc_L4  sbb_s34  5     0.0506   -0.0196    0.0888           4 0.6833 0.6872          0.8          1.0
   r5.2 capacity_only envelope  0.85  0.7263 0.6174        nbc_L4  sbb_s34  5     0.0506   -0.0196    0.0888           4 0.6833 0.6872          1.0          1.0
   r5.2 capacity_only envelope  0.80  0.7263 0.5811        nbc_L4  sbb_s34  5     0.0506   -0.0196    0.0888           4 0.6833 0.6872          1.0          1.0
   r5.2 all_baselines envelope  0.90  0.7263 0.6537 nb_r2reg_cap1  sbb_s34  5    -0.0436   -0.1154    0.0134           1 0.6568 0.6872          0.4          1.0
   r5.2 all_baselines envelope  0.85  0.7263 0.6174 nb_r2reg_cap1  sbb_s34  5    -0.0436   -0.1154    0.0134           1 0.6568 0.6872          1.0          1.0
   r5.2 all_baselines envelope  0.80  0.7263 0.5811 nb_r2reg_cap1  sbb_s34  5    -0.0436   -0.1154    0.0134           1 0.6568 0.6872          1.0          1.0
   lanl capacity_only       e4  0.90  0.1076 0.0968   nbc_L4_M200   sbb_e4  5     0.0581    0.0203    0.1116           5 0.1185 0.1193          1.0          0.8
   lanl capacity_only       e4  0.85  0.1076 0.0915   nbc_L4_M200   sbb_e4  5     0.0581    0.0203    0.1116           5 0.1185 0.1193          1.0          1.0
   lanl capacity_only       e4  0.80  0.1076 0.0861   nbc_L4_M200   sbb_e4  5     0.0581    0.0203    0.1116           5 0.1185 0.1193          1.0          1.0
   lanl all_baselines       e4  0.90  0.1076 0.0968   nbc_L4_M200   sbb_e4  5     0.0581    0.0203    0.1116           5 0.1185 0.1193          1.0          0.8
   lanl all_baselines       e4  0.85  0.1076 0.0915   nbc_L4_M200   sbb_e4  5     0.0581    0.0203    0.1116           5 0.1185 0.1193          1.0          1.0
   lanl all_baselines       e4  0.80  0.1076 0.0861   nbc_L4_M200   sbb_e4  5     0.0581    0.0203    0.1116           5 0.1185 0.1193          1.0          1.0
   lanl capacity_only envelope  0.90  0.1076 0.0968   nbc_L4_M200  sbb_s34  5     0.0547    0.0319    0.0905           5 0.1185 0.1201          1.0          1.0
   lanl capacity_only envelope  0.85  0.1076 0.0915   nbc_L4_M200  sbb_s34  5     0.0547    0.0319    0.0905           5 0.1185 0.1201          1.0          1.0
   lanl capacity_only envelope  0.80  0.1076 0.0861   nbc_L4_M200  sbb_s34  5     0.0547    0.0319    0.0905           5 0.1185 0.1201          1.0          1.0
   lanl all_baselines envelope  0.90  0.1076 0.0968   nbc_L4_M200  sbb_s34  5     0.0547    0.0319    0.0905           5 0.1185 0.1201          1.0          1.0
   lanl all_baselines envelope  0.85  0.1076 0.0915   nbc_L4_M200  sbb_s34  5     0.0547    0.0319    0.0905           5 0.1185 0.1201          1.0          1.0
   lanl all_baselines envelope  0.80  0.1076 0.0861   nbc_L4_M200  sbb_s34  5     0.0547    0.0319    0.0905           5 0.1185 0.1201          1.0          1.0

## T10 AUC-estimand sensitivity
  auc_mode release control_family  ap_ref   ref_mode     lo     hi  hi_frac  n_games  n_feasible  n_infeasible  gain_mean  gain_min  gain_max  n_positive
    logged    r4.2       capacity  0.7397 dev_frozen 0.5918 0.6288     0.85        5           5             0     0.0695    0.0534    0.0916           5
    logged    r4.2 rounds_matched  0.7397 dev_frozen 0.5918 0.6288     0.85        5           5             0     0.0788    0.0663    0.1018           5
    logged    r4.2 distinct_floor  0.7397 dev_frozen 0.5918 0.6288     0.85        5           5             0     0.0222   -0.0068    0.0609           4
    logged    r4.2    count_share  0.7397 dev_frozen 0.5918 0.6288     0.85        5           5             0    -0.0310   -0.0800    0.0233           1
    logged    r4.2   all_controls  0.7397 dev_frozen 0.5918 0.6288     0.85        5           5             0    -0.0330   -0.0800    0.0233           1
    logged    r5.2       capacity  0.7263 dev_frozen 0.5811 0.6174     0.85        5           5             0     0.0598    0.0229    0.0799           5
    logged    r5.2 rounds_matched  0.7263 dev_frozen 0.5811 0.6174     0.85        5           5             0     0.0535    0.0296    0.0671           5
    logged    r5.2 distinct_floor  0.7263 dev_frozen 0.5811 0.6174     0.85        5           5             0    -0.0046   -0.0461    0.0617           1
    logged    r5.2    count_share  0.7263 dev_frozen 0.5811 0.6174     0.85        5           5             0     0.0285   -0.0199    0.0589           4
    logged    r5.2   all_controls  0.7263 dev_frozen 0.5811 0.6174     0.85        5           5             0    -0.0183   -0.0461    0.0080           1
    logged    lanl       capacity  0.1076 dev_frozen 0.0861 0.0915     0.85        5           5             0     0.0627    0.0314    0.1155           5
    logged    lanl rounds_matched  0.1076 dev_frozen 0.0861 0.0915     0.85        5           5             0     0.0229   -0.0280    0.0933           3
    logged    lanl distinct_floor  0.1076 dev_frozen 0.0861 0.0915     0.85        5           5             0     0.0893    0.0543    0.1505           5
    logged    lanl    count_share  0.1076 dev_frozen 0.0861 0.0915     0.85        5           5             0     0.1113    0.0749    0.1827           5
    logged    lanl   all_controls  0.1076 dev_frozen 0.0861 0.0915     0.85        5           5             0     0.0229   -0.0280    0.0933           3
per_target    r4.2       capacity  0.7397 dev_frozen 0.5918 0.6288     0.85        5           5             0     0.0577    0.0381    0.0718           5
per_target    r4.2 rounds_matched  0.7397 dev_frozen 0.5918 0.6288     0.85        5           5             0     0.0697    0.0550    0.0956           5
per_target    r4.2 distinct_floor  0.7397 dev_frozen 0.5918 0.6288     0.85        5           5             0     0.0310   -0.0036    0.0744           4
per_target    r4.2    count_share  0.7397 dev_frozen 0.5918 0.6288     0.85        5           5             0    -0.0337   -0.0833    0.0330           1
per_target    r4.2   all_controls  0.7397 dev_frozen 0.5918 0.6288     0.85        5           5             0    -0.0346   -0.0833    0.0330           1
per_target    r5.2       capacity  0.7263 dev_frozen 0.5811 0.6174     0.85        5           5             0     0.0562    0.0212    0.0870           5
per_target    r5.2 rounds_matched  0.7263 dev_frozen 0.5811 0.6174     0.85        5           5             0     0.0490    0.0171    0.0661           5
per_target    r5.2 distinct_floor  0.7263 dev_frozen 0.5811 0.6174     0.85        5           5             0     0.0013   -0.0275    0.0563           3
per_target    r5.2    count_share  0.7263 dev_frozen 0.5811 0.6174     0.85        5           5             0     0.0256   -0.0166    0.0454           4
per_target    r5.2   all_controls  0.7263 dev_frozen 0.5811 0.6174     0.85        5           5             0    -0.0130   -0.0275    0.0036           1
per_target    lanl       capacity  0.1076 dev_frozen 0.0861 0.0915     0.85        5           5             0     0.0595    0.0302    0.1053           5
per_target    lanl rounds_matched  0.1076 dev_frozen 0.0861 0.0915     0.85        5           5             0     0.0203   -0.0277    0.0826           4
per_target    lanl distinct_floor  0.1076 dev_frozen 0.0861 0.0915     0.85        5           5             0     0.0853    0.0452    0.1507           5
per_target    lanl    count_share  0.1076 dev_frozen 0.0861 0.0915     0.85        5           5             0     0.1077    0.0716    0.1732           5
per_target    lanl   all_controls  0.1076 dev_frozen 0.0861 0.0915     0.85        5           5             0     0.0203   -0.0277    0.0826           4

## T11 CONFIRMATORY
release   family family_choice sbb_choice  ap_ref   ref_mode     lo     hi  hi_frac  n_games  n_feasible  n_infeasible  gain_mean  gain_min  gain_max  n_positive  paired_dAUC_mean(family-SBB)  paired_dAP_mean(SBB-family)  n_games_AUC_favours_SBB
   r4.2 capacity        nbc_L4    sbb_s34  0.7397 dev_frozen 0.5918 0.6288     0.85        5           2             3     0.0307    0.0105    0.0510           2                        0.0804                      -0.0372                        5
   r4.2   poscap nb_r2reg_cap4    sbb_s34  0.7397 dev_frozen 0.5918 0.6288     0.85        5           2             3     0.0704    0.0330    0.1077           2                        0.1118                      -0.0613                        5
   r4.2   rounds       nbc_T75    sbb_s34  0.7397 dev_frozen 0.5918 0.6288     0.85        5           2             3     0.0487    0.0269    0.0705           2                        0.0876                      -0.0459                        5
   r4.2    count       ctb_c12    sbb_s34  0.7397 dev_frozen 0.5918 0.6288     0.85        5           2             3    -0.0243   -0.0476   -0.0010           0                        0.0627                      -0.0591                        3
   r4.2 distinct       ctb_d18    sbb_s34  0.7397 dev_frozen 0.5918 0.6288     0.85        5           2             3    -0.0106   -0.0576    0.0363           1                        0.0168                      -0.0255                        2
   r5.2 capacity        nbc_L4    sbb_s25  0.7263 dev_frozen 0.5811 0.6174     0.85        5           5             0     0.0886    0.0689    0.1293           5                        0.0886                      -0.0035                        5
   r5.2   poscap nb_r2reg_cap1    sbb_s25  0.7263 dev_frozen 0.5811 0.6174     0.85        5           5             0     0.0353   -0.0052    0.0696           4                        0.0353                       0.0103                        4
   r5.2   rounds       nbc_T50    sbb_s25  0.7263 dev_frozen 0.5811 0.6174     0.85        5           5             0     0.0786    0.0555    0.1012           5                        0.0786                      -0.0179                        5
   r5.2    count       ctb_c04    sbb_s25  0.7263 dev_frozen 0.5811 0.6174     0.85        5           5             0     0.0616    0.0265    0.1199           5                        0.0570                       0.0411                        5
   r5.2 distinct       ctb_d36    sbb_s25  0.7263 dev_frozen 0.5811 0.6174     0.85        5           5             0     0.1228    0.0045    0.2364           5                        0.0338                       0.0537                        4
   lanl capacity        nbc_L4    sbb_s25  0.1076 dev_frozen 0.0861 0.0915     0.85        5           5             0     0.2339    0.1531    0.3173           5                        0.2339                      -0.0073                        5
   lanl   poscap nb_r2reg_cap2    sbb_s25  0.1076 dev_frozen 0.0861 0.0915     0.85        5           5             0     0.2627    0.1851    0.3399           5                        0.2627                       0.0011                        5
   lanl   rounds       nbc_T50    sbb_s25  0.1076 dev_frozen 0.0861 0.0915     0.85        5           5             0     0.1914    0.1219    0.2559           5                        0.1914                      -0.0049                        5
   lanl    count       ctb_c05    sbb_s25  0.1076 dev_frozen 0.0861 0.0915     0.85        5           5             0     0.2629    0.1761    0.3314           5                        0.2640                       0.0002                        5
   lanl distinct       ctb_d96    sbb_s25  0.1076 dev_frozen 0.0861 0.0915     0.85        5           5             0     0.2539    0.1311    0.3314           5                        0.2554                       0.0029                        5