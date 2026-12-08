"""Deploy FairPoCERC20, check EIP-20 conformance, and measure gas.

Also re-measures the original FairPoC.sol in the same session so the two are
compared on the same node. Writes results/gas_erc20/.

Needs a local node:
    ganache-cli --port 8545 --accounts 20 --gasLimit 30000000 --quiet
"""
import csv, io, os, sys
import solcx
from web3 import Web3

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTDIR = os.path.join(HERE, "results", "gas_erc20")
RPC = "http://127.0.0.1:8546"
SOLC = "0.8.19"
SWEEP = [10, 25, 50, 100, 200]
SUPPLY = 10 ** 12
GWEI30 = 30e-9
USD_PER_ETH = 3000.0

w3 = Web3(Web3.HTTPProvider(RPC))
if not w3.is_connected():
    sys.exit("no node on " + RPC)
ACCT = w3.eth.accounts[0]
w3.eth.default_account = ACCT


def build(path, cname):
    src = io.open(os.path.join(HERE, "blockchain", "contracts", path)).read()
    src = src.replace("pragma solidity 0.8.20;", "pragma solidity ^0.8.0;")
    out = solcx.compile_source(src, output_values=["abi", "bin"],
                               solc_version=SOLC)
    key = [k for k in out if k.endswith(":" + cname)][0]
    return out[key]["abi"], out[key]["bin"]


def deploy(abi, binary):
    c = w3.eth.contract(abi=abi, bytecode=binary)
    tx = c.constructor(SUPPLY).transact({"gas": 8_000_000})
    rc = w3.eth.wait_for_transaction_receipt(tx)
    return w3.eth.contract(address=rc.contractAddress, abi=abi), rc.gasUsed


def gas_of(fn, **kw):
    tx = fn.transact(dict({"gas": 25_000_000}, **kw))
    return w3.eth.wait_for_transaction_receipt(tx).gasUsed


def synth(n):
    return [Web3.to_checksum_address("0x" + format(i + 0x1000, "040x"))
            for i in range(n)]


rows = []
checks = []

# ---------------------------------------------------------- ERC-20 version
abi, binary = build("FairPoCERC20.sol", "FairPoCERC20")
erc, g_deploy = deploy(abi, binary)
rows.append(("FairPoCERC20", "deploy", "", g_deploy))

# --- EIP-20 conformance
b = w3.eth.accounts[1]
checks.append(("totalSupply == SUPPLY", erc.functions.totalSupply().call() == SUPPLY))
checks.append(("name/symbol/decimals",
               erc.functions.symbol().call() == "FPC"
               and erc.functions.decimals().call() == 18))
g_tr = gas_of(erc.functions.transfer(b, 5000))
rows.append(("FairPoCERC20", "transfer", "", g_tr))
checks.append(("transfer credits recipient", erc.functions.balanceOf(b).call() == 5000))
g_ap = gas_of(erc.functions.approve(b, 1000))
rows.append(("FairPoCERC20", "approve", "", g_ap))
checks.append(("allowance set", erc.functions.allowance(ACCT, b).call() == 1000))
tx = erc.functions.transferFrom(ACCT, b, 400).transact({"from": b, "gas": 500000})
w3.eth.wait_for_transaction_receipt(tx)
checks.append(("transferFrom moves value", erc.functions.balanceOf(b).call() == 5400))
checks.append(("allowance decremented", erc.functions.allowance(ACCT, b).call() == 600))
ev = erc.events.Transfer.get_logs(from_block=0)
checks.append(("Transfer events emitted", len(ev) >= 3))

# --- supply invariant and slashing semantics through one settlement
c1, c2 = w3.eth.accounts[2], w3.eth.accounts[3]
for c in (c1, c2):
    w3.eth.wait_for_transaction_receipt(
        erc.functions.transfer(c, 5000).transact({"gas": 500000}))
    w3.eth.wait_for_transaction_receipt(
        erc.functions.stake(1).transact({"from": c, "gas": 500000}))
g_stake = gas_of(erc.functions.stake(1), **{"from": w3.eth.accounts[4]}) \
    if erc.functions.balanceOf(w3.eth.accounts[4]).call() >= 1000 else None
# c1 scores well, c2 is below 30% of equal share (threshold = 3000/2 = 1500)
g_settle2 = gas_of(erc.functions.submitAndSettle([c1, c2], [9000, 1000], 2000, 1))
rows.append(("FairPoCERC20", "submitAndSettle", 2, g_settle2))
checks.append(("low scorer slashed", erc.functions.isBlacklisted(c2).call()))
checks.append(("high scorer not slashed", not erc.functions.isBlacklisted(c1).call()))
checks.append(("slash recorded", erc.functions.slashedTotal(c2).call() == 1000))
holders = [ACCT, b, c1, c2, erc.address] + list(w3.eth.accounts[4:8])
total = sum(erc.functions.balanceOf(h).call() for h in holders)
checks.append(("supply invariant after settlement, sum=%d" % total, total == SUPPLY))

def round_args(n):
    # identical to evaluation/measure_fairpoc_gas.py: threshold is 3000/n and
    # about 10% of clients fall below it, so both the slash path and the
    # reward path are exercised as they are in a real round.
    thr = 3000 // n
    cl = synth(n)
    sc = [max(1, thr // 3) if i % 10 == 0 else thr * 4 for i in range(n)]
    return cl, sc


for n in SWEEP:
    cl, sc = round_args(n)
    rows.append(("FairPoCERC20", "submitAndSettle", n,
                 gas_of(erc.functions.submitAndSettle(cl, sc, 1000, 100 + n))))

# ---------------------------------------------------------- original
abi0, bin0 = build("FairPoC.sol", "FairPoC")
orig, g0 = deploy(abi0, bin0)
rows.append(("FairPoC", "deploy", "", g0))
for n in SWEEP:
    cl, sc = round_args(n)
    rows.append(("FairPoC", "submitAndSettle", n,
                 gas_of(orig.functions.submitAndSettle(cl, sc, 1000, 100 + n))))

# ---------------------------------------------------------- report
print()
print("EIP-20 and semantics conformance")
ok = True
for name, passed in checks:
    print("  %-46s %s" % (name, "PASS" if passed else "FAIL"))
    ok = ok and passed

os.makedirs(OUTDIR, exist_ok=True)
path = os.path.join(OUTDIR, "gas_erc20.csv")
with open(path, "w", newline="") as f:
    wtr = csv.writer(f)
    wtr.writerow(["contract", "function", "n", "gas", "eth_30gwei", "usd_3k"])
    for c, fn, n, g in rows:
        wtr.writerow([c, fn, n, g, "%.6f" % (g * GWEI30),
                      "%.2f" % (g * GWEI30 * USD_PER_ETH)])
print()
print("gas")
for c, fn, n, g in rows:
    print("  %-14s %-16s n=%-5s %9d" % (c, fn, n if n != "" else "-", g))
print()
print("written: " + path)
if not ok:
    sys.exit("CONFORMANCE FAILED")
