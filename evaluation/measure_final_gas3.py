"""FairPoCERC20 with hash commitments (second review 2026-12-14) and the hardening (only staked clients can be scored; aggregator cannot stake):
semantics checks + gas with REAL staked clients in the sweep (the earlier script scored unstaked synthetic addresses,
which the hardened contract rejects), plus the per-client stake() cost.
Writes results/<arg, default gas_final3>/ (earlier gas folders untouched).
Needs a local node: ganache-cli --port 8546 --accounts 400 --gasLimit 30000000 --quiet"""
import csv, io, os, sys
import solcx
from web3 import Web3
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTDIR = os.path.join(HERE, "results", sys.argv[1] if len(sys.argv) > 1 else "gas_final4"); RPC = "http://127.0.0.1:8546"; SOLC = os.environ.get("SOLC", "0.8.19")  # SOLC=0.8.20 matches the contract pragma (2026-12-15)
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
def fund_and_stake(rnd):
    for c in (c1, c2, c3):
        if erc.functions.isBlacklisted(c).call(): continue
        if erc.functions.balanceOf(c).call() < 1000:
            w3.eth.wait_for_transaction_receipt(erc.functions.transfer(c, 5000).transact({"gas": 500000}))
        w3.eth.wait_for_transaction_receipt(erc.functions.stake(rnd).transact({"from": c, "gas": 500000}))
fund_and_stake(1)
checks.append(("roundsSettled == 0 before first settlement", erc.functions.roundsSettled().call() == 0))
# shares: c1 9000/10000, c2 1000/10000 = 0.1 < 0.3/3 = 0.1? use 600 -> 0.06 < 0.1 (below threshold); c3 = 0
g1 = gas_of(erc.functions.submitAndSettle([c1, c2, c3], [9400, 600, 0], H(3), VH, MH, 3000, 1))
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
gas_of(erc.functions.submitAndSettle([c1, c2], [9400, 600], H(2), VH, MH, 2000, 2))
checks.append(("after warm-up: low scorer slashed", erc.functions.isBlacklisted(c2).call()))
def reverts(fn, **kw):
    try:
        fn.call(dict({"gas": 5_000_000}, **kw)); return False
    except Exception:
        return True
if "settled" in [f.get("name") for f in abi]:
    checks.append(("settle-once: re-settling round 2 reverts", reverts(erc.functions.submitAndSettle([c1], [9400], H(1), VH, MH, 0, 2))))
    checks.append(("open rounds: staking for settled round 1 reverts", reverts(erc.functions.stake(1), **{"from": c1})))
    checks.append(("currentRound advanced to 3", erc.functions.currentRound().call() == 3))
c4 = w3.eth.accounts[5]
fund_and_stake(3)
checks.append(("hardening: scoring an unstaked address reverts", reverts(erc.functions.submitAndSettle([c1, c4], [9000, 1000], H(2), VH, MH, 0, 3))))
checks.append(("hardening: scoring a client twice reverts", reverts(erc.functions.submitAndSettle([c1, c1], [5000, 5000], H(2), VH, MH, 0, 3))))
checks.append(("hardening: scoring a blacklisted client reverts", reverts(erc.functions.submitAndSettle([c1, c3], [9000, 1000], H(2), VH, MH, 0, 3))))
checks.append(("hash length mismatch reverts", reverts(erc.functions.submitAndSettle([c1], [9400], H(2), VH, MH, 0, 3))))
checks.append(("hardening: aggregator cannot stake", reverts(erc.functions.stake(3), **{"from": ACCT})))
gas_of(erc.functions.submitAndSettle([c1], [9400], H(1), VH, MH, 0, 3))
holders = [ACCT, b, c1, c2, c3, erc.address] + list(w3.eth.accounts[5:8])
total = sum(erc.functions.balanceOf(h).call() for h in holders)
checks.append(("supply invariant after settlements, sum=%d" % total, total == SUPPLY))
# --- gas sweep after warm-up, same arguments as measure_erc20_gas.py (about 10% below threshold)
ACC = w3.eth.accounts; nxt = 10; stake_gas = []
for n in SWEEP:
    cl = ACC[nxt:nxt + n]; nxt += n; rnd = 100 + n
    for c in cl:
        w3.eth.wait_for_transaction_receipt(erc.functions.transfer(c, 5000).transact({"gas": 500000}))
        stake_gas.append(gas_of(erc.functions.stake(rnd), **{"from": c}))
    thr = 3000 // n; sc = [max(1, thr // 3) if i % 10 == 0 else thr * 4 for i in range(n)]
    rows.append(("FairPoCERC20_final", "submitAndSettle", n, gas_of(erc.functions.submitAndSettle(cl, sc, H(n), VH, MH, 1000, rnd))))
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
