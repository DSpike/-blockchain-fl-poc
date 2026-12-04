# Partition seeding bug (found and fixed 2026-12-04)

## What was wrong

`dirichlet_partition()` in `data/cifar10_loader.py` takes `seed=42` as a
default. All four `build_client_loaders()` called it positionally and never
passed a seed, so **every run used the identical Dirichlet split regardless of
`cfg["seed"]`**. `torch.manual_seed` and `np.random.seed` were set from the
run seed, so a "seed sweep" varied model initialisation and batch order only.

Symptom in the submitted results: `fedavg_fair_std` is exactly 0.0 across
seeds, and identical to `cosinefilter` to 16 digits. Under uniform rewards
GT-Fairness reduces to J(1/gt), a pure function of the partition, so with one
partition it cannot vary.

## Fix

`partition_seed` threaded through all four loaders and both adversarial
runners, defaulting to 42, and in the runners to `cfg.get("partition_seed",
cfg["seed"])`. Since `SEED = 42` everywhere, **default behaviour is
bit-identical to the submitted results**; `--seed 2` now re-draws the split.

Files: `data/{cifar10,cifar100,fashionmnist,svhn}_loader.py`,
`simulation/{run_comparison,run_adversarial,run_coalition_attack}.py`.

Verified offline against cached CIFAR-10: no-seed call == `seed=42`; client
sizes differ at `seed=2`; all four loaders expose the keyword.

## Why this matters more than a bug fix

The fairness ceiling moves a lot with the partition. CIFAR-10, alpha=0.1,
n=10, gamma=0.5:

| seed | J(1/gt) = FedAVG GT-Fairness ceiling | headroom |
|---|---|---|
| 42 | 0.904421 | 0.095579 |
| 1  | 0.790816 | 0.209184 |
| 2  | 0.941916 | 0.058084 |
| 3  | 0.825178 | 0.174822 |
| 4  | 0.791629 | 0.208371 |

Seed 42 reproduces the 0.904 in the paper, confirming the fix preserves the
submitted split. Headroom varies 0.058 to 0.209, a factor of 3.6, so the
submitted single-partition result sits at one arbitrary point on the headroom
axis, and it is not an extreme one.

Consequences for the next run queue:

1. Tables I and II get real error bars, FedAVG included.
2. A seed sweep sweeps headroom for free. That is the operating-envelope
   evidence the SVHN and CIFAR-100 runs in `scale50_findings.md` were
   pointing at, obtained without a new dataset.
3. Table III (single seed) becomes multi-seed at the same cost.

Run a sweep with `partition_seed` in the config, or `--seed N` for
`run_adversarial.py` and `run_coalition_attack.py`.

## Provenance

The as-submitted state is tagged `icbc-as-built` (commit 496a305), so the
8-page ICBC build and its numbers stay reproducible.
