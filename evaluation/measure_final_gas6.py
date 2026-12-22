"""FairPoCERC20 with the rounding remainder paid to the last honest client (2026-12-22, review: tokens left in a settled round), per-round stakes, settle-every-staker and refund-after-deadline (2026-12-22, review: staked client left out of C; no timeout), escrowed round funding (fundRound before any stake; 2026-12-21, reviewer point 3), hash commitments (second review 2026-12-14) and the hardening (only staked clients can be scored; aggregator cannot stake):
semantics checks + gas with REAL staked clients in the sweep (the earlier script scored unstaked synthetic addresses,
which the hardened contract rejects), plus the per-client stake() cost.
Writes results/<arg, default gas_final3>/ (earlier gas folders untouched).
Needs a local node: ganache-cli --port 8546 --accounts 400 --gasLimit 30000000 --quiet"""
import csv, io, os, sys
import solcx
from web3 import Web3
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTDIR = os.path.join(HERE, "results", sys.argv[1] if len(sys.argv) > 1 else "gas_final8_remainder"); RPC = "http://127.0.0.1:8546"; SOLC = os.environ.get("SOLC", "0.8.20")  # SOLC=0.8.20 matches the contract pragma (2026-12-15)
SWEEP = [10, 25, 50, 100, 200]; SUPPLY = 10 ** 12; GWEI30 = 30e-9; USD_PER_ETH = 3000.0
w3 = Web3(Web3.HTTPProvider(RPC))
if not w3.is_connected(): sys.exit("no node on " + RPC)
ACCT = w3.eth.accounts[0]; w3.eth.default_account = ACCT
def build(path, cname):
    src = io.open(os.path.join(HERE, "blockchain", "contracts", path)).read().replace("pragma solidity 0.8.20;", "pragma solidity ^0.8.0;")
    out = solcx.compile_source(src, output_values=["abi", "bin"], solc_version=SOLC)
    k = [k for k in out if k.endswith(":" + cname)][0]; return out[k]["abi"], out[k]["bin"]
def deploy(abi, binary):
    tx = w3.eth.contract(abi=abi, bytecode=binary).constructor(SUPPLY).transact({"gas": 8_000_000})
    rc = w3.eth.wait_for_transaction_receipt(tx); return w3.eth.contract(address=rc.contractAddress, abi=abi), rc.gasUsed
def gas_of(fn, **kw):
    return w3.eth.wait_for_transaction_receipt(fn.transact(dict({"gas": 25_000_000}, **kw))).gasUsed
def synth(n): return [Web3.to_checksum_address("0x" + format(i + 0x1000, "040x")) for i in range(n)]
rows, checks = [], []
def H(k): return [Web3.keccak(text='u%d' % i) for i in range(k)]
VH = Web3.keccak(text='val'); MH = Web3.keccak(text='model')
abi, binary = build("FairPoCERC20.sol", "FairPoCERC20"); erc, g_deploy = deploy(abi, binary)
rows.append(("FairPoCERC20_final", "deploy", "", g_deploy))
b = w3.eth.accounts[1]
checks.append(("totalSupply == SUPPLY", erc.functions.totalSupply().call() == SUPPLY))
g = gas_of(erc.functions.transfer(b, 5000)); rows.append(("FairPoCERC20_final", "transfer", "", g))
checks.append(("transfer credits recipient", erc.functions.balanceOf(b).call() == 5000))
g = gas_of(erc.functions.approve(b, 1000)); rows.append(("FairPoCERC20_final", "approve", "", g))
w3.eth.wait_for_transaction_receipt(erc.functions.transferFrom(ACCT, b, 400).transact({"from": b, "gas": 500000}))
checks.append(("transferFrom moves value and decrements allowance",
               erc.functions.balanceOf(b).call() == 5400 and erc.functions.allowance(ACCT, b).call() == 600))
# --- semantics: warm-up and zero-update rule
c1, c2, c3 = w3.eth.accounts[2], w3.eth.accounts[3], w3.eth.accounts[4]
POOLS = {1: 3000, 2: 2000, 3: 1000}
def fund_and_stake(rnd):
    w3.eth.wait_for_transaction_receipt(erc.functions.fundRound(rnd, POOLS[rnd]).transact({"gas": 500000}))
    for c in (c1, c2, c3):
        if erc.functions.isBlacklisted(c).call(): continue
        if erc.functions.balanceOf(c).call() < 1000:
            w3.eth.wait_for_transaction_receipt(erc.functions.transfer(c, 5000).transact({"gas": 500000}))
        w3.eth.wait_for_transaction_receipt(erc.functions.stake(rnd).transact({"from": c, "gas": 500000}))
fund_and_stake(1)
checks.append(("roundsSettled == 0 before first settlement", erc.functions.roundsSettled().call() == 0))
# shares: c1 9000/10000, c2 1000/10000 = 0.1 < 0.3/3 = 0.1? use 600 -> 0.06 < 0.1 (below threshold); c3 = 0
g1 = gas_of(erc.functions.submitAndSettle([c1, c2, c3], [9400, 600, 0], H(3), VH, MH, 1))
rows.append(("FairPoCERC20_final", "submitAndSettle_warmup", 3, g1))
ev = erc.events.ScoreSubmitted().get_logs(from_block=0)
checks.append(("commitment: each update hash is in the ScoreSubmitted event", [e["args"]["updateHash"] for e in ev] == list(H(3))))
rc = erc.events.RoundCommitted().get_logs(from_block=0)
checks.append(("commitment: validation-set and model hashes logged", len(rc) == 1 and rc[0]["args"]["valSetHash"] == VH and rc[0]["args"]["modelHash"] == MH))
checks.append(("warm-up: low scorer NOT slashed in first settlement", not erc.functions.isBlacklisted(c2).call()))
checks.append(("zero-update rule: zero score slashed in first settlement", erc.functions.isBlacklisted(c3).call()))
checks.append(("high scorer not slashed", not erc.functions.isBlacklisted(c1).call()))
checks.append(("roundsSettled == 1", erc.functions.roundsSettled().call() == 1))
fund_and_stake(2)
gas_of(erc.functions.submitAndSettle([c1, c2], [9400, 600], H(2), VH, MH, 2))
checks.append(("after warm-up: low scorer slashed", erc.functions.isBlacklisted(c2).call()))
def reverts(fn, **kw):
    try:
        fn.call(dict({"gas": 5_000_000}, **kw)); return False
    except Exception:
        return True
if "settled" in [f.get("name") for f in abi]:
    checks.append(("settle-once: re-settling round 2 reverts", reverts(erc.functions.submitAndSettle([c1], [9400], H(1), VH, MH, 2))))
    checks.append(("open rounds: staking for settled round 1 reverts", reverts(erc.functions.stake(1), **{"from": c1})))
    checks.append(("currentRound advanced to 3", erc.functions.currentRound().call() == 3))
c4 = w3.eth.accounts[5]
fund_and_stake(3)
checks.append(("hardening: scoring an unstaked address reverts", reverts(erc.functions.submitAndSettle([c1, c4], [9000, 1000], H(2), VH, MH, 3))))
checks.append(("hardening: scoring a client twice reverts", reverts(erc.functions.submitAndSettle([c1, c1], [5000, 5000], H(2), VH, MH, 3))))
checks.append(("hardening: scoring a blacklisted client reverts", reverts(erc.functions.submitAndSettle([c1, c3], [9000, 1000], H(2), VH, MH, 3))))
checks.append(("hash length mismatch reverts", reverts(erc.functions.submitAndSettle([c1], [9400], H(2), VH, MH, 3))))
checks.append(("hardening: aggregator cannot stake", reverts(erc.functions.stake(3), **{"from": ACCT})))
gas_of(erc.functions.submitAndSettle([c1], [9400], H(1), VH, MH, 3))
# --- escrowed funding (reviewer point 3)
checks.append(("funding: staking for an unfunded round reverts", reverts(erc.functions.stake(50), **{"from": c1})))
checks.append(("funding: settling an unfunded round reverts", reverts(erc.functions.submitAndSettle([c1], [9400], H(1), VH, MH, 50))))
checks.append(("funding: only the aggregator can fund", reverts(erc.functions.fundRound(50, 10), **{"from": c1})))
checks.append(("funding: empty pool reverts", reverts(erc.functions.fundRound(50, 0))))
w3.eth.wait_for_transaction_receipt(erc.functions.fundRound(50, 700).transact({"gas": 500000}))
checks.append(("funding: pool escrowed in the contract", erc.functions.roundPool(50).call() == 700))
checks.append(("funding: a funded pool cannot be reset or lowered", reverts(erc.functions.fundRound(50, 1))))
checks.append(("funding: funding a settled round reverts", reverts(erc.functions.fundRound(2, 10))))
c5 = w3.eth.accounts[6]
w3.eth.wait_for_transaction_receipt(erc.functions.transfer(c5, 5000).transact({"gas": 500000}))
w3.eth.wait_for_transaction_receipt(erc.functions.stake(50).transact({"from": c5, "gas": 500000}))
before = erc.functions.balanceOf(c5).call()
w3.eth.wait_for_transaction_receipt(erc.functions.submitAndSettle([c5], [9400], H(1), VH, MH, 50).transact({"gas": 2_000_000}))
checks.append(("funding: sole honest client receives stake back plus the full escrowed pool",
               erc.functions.balanceOf(c5).call() - before == 1000 + 700))
# --- per-round stakes, settle every staker, refund after deadline (2026-12-22)
c4 = w3.eth.accounts[5]
for c in (c1, c4, c5):
    w3.eth.wait_for_transaction_receipt(erc.functions.transfer(c, 5000).transact({"gas": 500000}))
w3.eth.wait_for_transaction_receipt(erc.functions.fundRound(60, 900).transact({"gas": 500000}))
w3.eth.wait_for_transaction_receipt(erc.functions.fundRound(61, 400).transact({"gas": 500000}))
w3.eth.wait_for_transaction_receipt(erc.functions.stake(60).transact({"from": c5, "gas": 500000}))
w3.eth.wait_for_transaction_receipt(erc.functions.stake(60).transact({"from": c1, "gas": 500000}))
checks.append(("per-round: a second stake for the same round reverts", reverts(erc.functions.stake(60), **{"from": c5})))
checks.append(("per-round: staking for another round while a stake is outstanding reverts", reverts(erc.functions.stake(61), **{"from": c5})))
checks.append(("per-round: staker count recorded", erc.functions.stakerCount(60).call() == 2))
checks.append(("settle-all: omitting a staked client reverts", reverts(erc.functions.submitAndSettle([c5], [9400], H(1), VH, MH, 60))))
w3.eth.wait_for_transaction_receipt(erc.functions.stake(61).transact({"from": c4, "gas": 500000}))
checks.append(("per-round: a stake for round 60 cannot be scored in round 61", reverts(erc.functions.submitAndSettle([c5], [9400], H(1), VH, MH, 61))))
w3.eth.wait_for_transaction_receipt(erc.functions.submitAndSettle([c4], [9400], H(1), VH, MH, 61).transact({"gas": 2_000_000}))
checks.append(("refund: reclaiming a stake before the deadline reverts", reverts(erc.functions.reclaimStake(60), **{"from": c5})))
checks.append(("refund: reclaiming the pool before the deadline reverts", reverts(erc.functions.reclaimPool(60))))
w3.provider.make_request("evm_mine", [{"blocks": 7201}])
checks.append(("deadline: settling an expired round reverts", reverts(erc.functions.submitAndSettle([c5, c1], [5000, 5000], H(2), VH, MH, 60))))
checks.append(("deadline: staking for an expired round reverts", reverts(erc.functions.stake(60), **{"from": c4})))
checks.append(("refund: only the aggregator reclaims the pool", reverts(erc.functions.reclaimPool(60), **{"from": c1})))
checks.append(("refund: a client without a stake for the round cannot reclaim", reverts(erc.functions.reclaimStake(60), **{"from": c4})))
before = erc.functions.balanceOf(c5).call()
g_rs = gas_of(erc.functions.reclaimStake(60), **{"from": c5}); rows.append(("FairPoCERC20_final", "reclaimStake", "", g_rs))
checks.append(("refund: client recovers its full stake after the deadline", erc.functions.balanceOf(c5).call() - before == 1000))
checks.append(("refund: a stake cannot be reclaimed twice", reverts(erc.functions.reclaimStake(60), **{"from": c5})))
w3.eth.wait_for_transaction_receipt(erc.functions.reclaimStake(60).transact({"from": c1, "gas": 500000}))
before = erc.functions.balanceOf(ACCT).call()
g_rp = gas_of(erc.functions.reclaimPool(60)); rows.append(("FairPoCERC20_final", "reclaimPool", "", g_rp))
checks.append(("refund: task owner recovers the full pool after the deadline", erc.functions.balanceOf(ACCT).call() - before == 900))
checks.append(("refund: the pool cannot be reclaimed twice", reverts(erc.functions.reclaimPool(60))))
checks.append(("refund: an expired round cannot be funded again", reverts(erc.functions.fundRound(60, 900))))
w3.eth.wait_for_transaction_receipt(erc.functions.fundRound(62, 500).transact({"gas": 500000}))
checks.append(("refund: a client can stake again after reclaiming", not reverts(erc.functions.stake(62), **{"from": c5})))
w3.eth.wait_for_transaction_receipt(erc.functions.stake(62).transact({"from": c5, "gas": 500000}))
w3.eth.wait_for_transaction_receipt(erc.functions.submitAndSettle([c5], [9400], H(1), VH, MH, 62).transact({"gas": 2_000_000}))
# --- no tokens left in a settled round (2026-12-22): remainder rule and the all-slashed case
d1, d2, d3 = w3.eth.accounts[7], w3.eth.accounts[8], w3.eth.accounts[9]
for c in (d1, d2, d3):
    w3.eth.wait_for_transaction_receipt(erc.functions.transfer(c, 5000).transact({"gas": 500000}))
def run_round(rnd, pool, cl, sc):
    base = erc.functions.balanceOf(erc.address).call()
    w3.eth.wait_for_transaction_receipt(erc.functions.fundRound(rnd, pool).transact({"gas": 500000}))
    for c in cl:
        w3.eth.wait_for_transaction_receipt(erc.functions.stake(rnd).transact({"from": c, "gas": 500000}))
    bal = [erc.functions.balanceOf(c).call() for c in cl]
    w3.eth.wait_for_transaction_receipt(erc.functions.submitAndSettle(cl, sc, H(len(cl)), VH, MH, rnd).transact({"gas": 2_000_000}))
    return base, [erc.functions.balanceOf(c).call() - x for c, x in zip(cl, bal)]
base, got = run_round(70, 1000, [d1, d2, d3], [3333, 3333, 3334])
checks.append(("remainder: an indivisible pool is paid out in full, got=%s" % got, sum(got) == 3 * 1000 + 1000))
checks.append(("remainder: the contract keeps no tokens from a settled round", erc.functions.balanceOf(erc.address).call() == base))
checks.append(("remainder: shares stay proportional up to rounding", max(got) - min(got) <= 2))
checks.append(("all-zero scores revert", reverts(erc.functions.submitAndSettle([d1], [0], H(1), VH, MH, 71))))
base, got = run_round(71, 1000, [d1, d2, d3], [1, 1, 9998])
checks.append(("slash-everyone attempt: the top scorer is never slashed", not erc.functions.isBlacklisted(d3).call() and got[2] > 1000))
checks.append(("slash-everyone attempt: pool and confiscated stakes leave the contract", erc.functions.balanceOf(erc.address).call() == base and sum(got) == 3 * 1000 + 1000))
holders = [ACCT, b, c1, c2, c3, erc.address] + list(w3.eth.accounts[5:10])
total = sum(erc.functions.balanceOf(h).call() for h in holders)
checks.append(("supply invariant after settlements, sum=%d" % total, total == SUPPLY))
# --- gas sweep after warm-up, same arguments as measure_erc20_gas.py (about 10% below threshold)
ACC = w3.eth.accounts; nxt = 10; stake_gas = []; fund_gas = []
for n in SWEEP:
    cl = ACC[nxt:nxt + n]; nxt += n; rnd = 100 + n
    fund_gas.append(gas_of(erc.functions.fundRound(rnd, 1000)))
    for c in cl:
        w3.eth.wait_for_transaction_receipt(erc.functions.transfer(c, 5000).transact({"gas": 500000}))
        stake_gas.append(gas_of(erc.functions.stake(rnd), **{"from": c}))
    thr = 3000 // n; sc = [max(1, thr // 3) if i % 10 == 0 else thr * 4 for i in range(n)]
    rows.append(("FairPoCERC20_final", "submitAndSettle", n, gas_of(erc.functions.submitAndSettle(cl, sc, H(n), VH, MH, rnd))))
rows.append(("FairPoCERC20_final", "fundRound", "", sorted(fund_gas)[len(fund_gas) // 2]))
rows.append(("FairPoCERC20_final", "stake_per_client_median", "", sorted(stake_gas)[len(stake_gas) // 2]))
rows.append(("FairPoCERC20_final", "stake_per_client_max", "", max(stake_gas)))
print("Semantics and EIP-20 checks"); ok = True
for name, passed in checks:
    print("  %-58s %s" % (name, "PASS" if passed else "FAIL")); ok = ok and passed
os.makedirs(OUTDIR, exist_ok=True)
with open(os.path.join(OUTDIR, "gas_final.csv"), "w", newline="") as f:
    wtr = csv.writer(f); wtr.writerow(["contract", "function", "n", "gas", "eth_30gwei", "usd_3k"])
    for c, fn, n, g in rows: wtr.writerow([c, fn, n, g, "%.6f" % (g * GWEI30), "%.2f" % (g * GWEI30 * USD_PER_ETH)])
for r in rows: print("  %-26s %-24s %4s %10d" % r)
sys.exit(0 if ok else 1)
