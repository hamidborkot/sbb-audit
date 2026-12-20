# Frozen protocol (reconstructed from the notebook CONFIG cells)

- Seeds: development 1-8, fresh 9-13, confirmatory (frozen) 14-18, second
  confirmatory block 24-28. Never reused across blocks.
- Shadow/target models: K = 10 shadows per target in the main audit; K = 24 in
  the sensitivity block (A2/K24, CONFIRM2).
- Audit games (per release): pooled, insider-employee meanLLR, ordinary
  employees meanLLR, benign twins, negative-control pooled, top-anomalous
  benign, insider positive windows, attack LIRA / RMIA / loss variants,
  utility AP-out. `src/tifs2/games.py` implements the same set.
- Defenses compared: baseline (HGB / NB), L2-regularised (r2reg), positive-
  window caps (cap1/2/4), capacity, SBB (share-bounded boosting, e2/e4/s20-s34
  variants), DP-GBDT (Gate 2A eps screen), consortium DP baseline.
- Success criteria (pre-declared): canary concentration gap >= 0.10 with
  lo95 > 0; SBB matched-pair gain lo95 > 0 at matched utility; negative
  controls within [0.45, 0.55] AUC; Holm correction over the declared family
  of 9 tests.
- Frozen selection: reference model, SBB member, control families and seeds
  were frozen in `CONFIRM_FROZEN.json` before the confirmatory block (the
  file itself is copied by `src/collect_paper_data.py` from your PC).
- DP accounting: add/remove adjacency of one employee (or one window), unit
  clipping + Gaussian leaf noise, as implemented in `src/tifs_dp.py`.
