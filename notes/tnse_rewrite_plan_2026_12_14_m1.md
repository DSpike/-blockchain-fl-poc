# M1 live baselines (simulated TNSE review), queued 2026-12-14 21:02
Methods added to simulation/run_comparison.py (additive branches; attack queue unaffected, compile-checked):
  ours_final_max_clip = FairPoC-max live (max-normalised GradNorm, otherwise identical to ours_final_clip)
  shapfed_live = ShapFed paper Eq. 6 rule as in evaluation/baseline_shapfed.py (variant paper), aggregates with its weights
  flare_live = FLARE c=0.001 as in replay_final.flare_payments; FLARE gives no aggregation rule -> uniform over C'
run_scale.py: new optional --dump (per-round payments W, acc, gt) for L1 / rank metrics.
Queue: scripts/run_m1_live.sh 0|1 2, each waits for attack worker k 'done' line, then 12 jobs each (24 total),
output results/confirm_m1_live/ (gt copied from confirm_final_clip). Smoke test 3 rounds FM 9191 OK (117 s/round with
attack queue running). Score with the confirm_final kappa (same mean_gt_fairness); FairPoC = results/confirm_final_clip.
