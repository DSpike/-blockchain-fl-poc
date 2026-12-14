# n = 50 on several partitions: accuracy and fairness per method (planned 2026-12-10)

Purpose. The journal version needs the 50-client comparison on more than one
partition. results/scale50 holds one partition (CIFAR-10, partition seed 42;
its seeds 123 and 456 vary only the model initialisation, because the
partition seed was not forwarded at the time).

Runner: simulation/run_scale.py, now with --dataset (default cifar10, so the
earlier command lines are unchanged). run_comparison forwards the run seed as
the partition seed, so --seed S draws partition S. Queue:
scripts/run_scale50_partitions.sh, output results/scale50_partitions/.

Partitions (alpha_D = 0.1, n = 50), from the seeds already used elsewhere,
excluding any with a client under 10 samples:
  CIFAR-10      42 (reused from results/scale50), 123, 789, 1011, 3033
                excluded 456 (min 4 samples), 2024 (min 3)
  FashionMNIST  42, 123, 456, 1011, 2024      excluded 789 (min 1)
Headroom J-based: C10 0.657, 0.972, 0.693, 0.968, 0.291;
FM 0.345, 0.545, 0.971, 0.416, 0.423.

Methods. Pass 1: ours (FairPoC), valscore (PoCL), fedavg. Pass 2:
cosinefilter (BLADE-FL). One training seed per partition (seed = partition
seed), 50 rounds, config unchanged. Each method is a separate invocation so an
interrupted run costs one cell.

Reported per partition: final accuracy and round-averaged GT-Fairness per
method, captured fraction against that partition's own ceiling.

Expectation recorded before the runs: PoCL above FairPoC on fairness on most
partitions (as on partition 42: 39.7% against 4.2% captured); FairPoC at or
above PoCL and FedAVG on accuracy on CIFAR-10; no accuracy separation on
FashionMNIST. This is a measurement, not a pass/fail test.
Partitions with headroom above 0.95 are reported separately: there the
ceiling is set by one or two near-empty clients.

Later stage, not queued yet: one signal-logging run per partition
(run_fixes.py with a client-count option) to score the filter-exclusion
correction at n = 50 offline.

Cost from results/scale50: about 1.2 to 1.4 h per method-run on CIFAR-10.
