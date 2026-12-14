#!/usr/bin/env bash
# fashionmnist 789 stale_graze hung at 17:50 on 2026-12-10: a data-loader
# worker failed to start (WinError 1455, paging file exhausted by a concurrent
# smoke test). Killed at 20:35, nothing saved. Rerun once the queue has passed.
set -u
cd "$(dirname "$0")/.."
until grep -q "fixes_cov done" results/fixes_cov_queue.log; do sleep 60; done
echo "--- rerun of fashionmnist 789 stale_graze (hung cell)  $(date '+%m-%d %H:%M') ---" >> results/fixes_cov_queue.log
python -I -u simulation/run_fixes.py --dataset fashionmnist --seed 789 --attack stale_graze \
  --outdir results/fixes_cov > results/fixes_cov/log_fashionmnist_seed789_stale_graze.txt 2>&1
echo "----- rerun exit $?  $(date +%H:%M:%S)" >> results/fixes_cov_queue.log
python -I evaluation/score_reward_rules.py results/fixes_cov > results/fixes_cov/rule_scores.txt 2>&1
echo "=== fixes_cov complete (20 attack cells) ===" >> results/fixes_cov_queue.log
