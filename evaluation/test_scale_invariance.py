"""Check that the slash rule no longer depends on the aggregator normalising.

Submits the same relative scores at three different scales and verifies that
the same client is slashed each time, then re-measures gas.
"""
import io, os, sys, csv
import solcx
from web3 import Web3

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(HERE)
RPC = "http://127.0.0.1:8545"
w3 = Web3(Web3.HTTPProvider(RPC))
if not w3.is_connected():
    sys.exit("no node on " + RPC)
w3.eth.default_account = w3.eth.accounts[0]
SUPPLY = 10 ** 12

src = io.open("blockchain/contracts/FairPoCERC20.sol").read().replace(
    "pragma solidity 0.8.20;", "pragma solidity ^0.8.0;")
out = solcx.compile_source(src, output_values=["abi", "bin"],
                           solc_version="0.8.19")
k = [x for x in out if x.endswith(":FairPoCERC20")][0]
ABI, BIN = out[k]["abi"], out[k]["bin"]


def fresh():
    c = w3.eth.contract(abi=ABI, bytecode=BIN)
    rc = w3.eth.wait_for_transaction_receipt(
        c.constructor(SUPPLY).transact({"gas": 8_000_000}))
    return w3.eth.contract(address=rc.contractAddress, abi=ABI), rc.gasUsed


def synth(n):
    return [Web3.to_checksum_address("0x" + format(i + 0x2000, "040x"))
            for i in range(n)]


# relative shares: client 0 is far below 30% of an equal share, rest are equal
BASE = [100] + [1100] * 9           # sums to 10000, client 0 holds 1%
print("scale invariance of the slash rule")
print("  base scores sum to %d; client 0 holds %.1f%% of an equal share"
      % (sum(BASE), 100.0 * BASE[0] / (sum(BASE) / 10.0)))
results = []
for mult in (1, 10, 137):
    erc, _ = fresh()
    cl = synth(10)
    sc = [v * mult for v in BASE]
    w3.eth.wait_for_transaction_receipt(
        erc.functions.submitAndSettle(cl, sc, 0, 1).transact({"gas": 25_000_000}))
    slashed = [i for i in range(10) if erc.functions.isBlacklisted(cl[i]).call()]
    results.append((mult, sum(sc), slashed))
    print("  scores x%-4d (sum %7d) -> slashed %s" % (mult, sum(sc), slashed))

ok = all(r[2] == results[0][2] for r in results) and results[0][2] == [0]
print("  RESULT: %s" % ("PASS, identical outcome at every scale" if ok
                        else "FAIL"))

# gas, same round composition as the published measurement
print()
print("gas after the change")
erc, g_deploy = fresh()
rows = [("deploy", "", g_deploy)]
for n in (10, 25, 50, 100, 200):
    thr = 3000 // n
    cl = synth(n)
    sc = [max(1, thr // 3) if i % 10 == 0 else thr * 4 for i in range(n)]
    g = w3.eth.wait_for_transaction_receipt(
        erc.functions.submitAndSettle(cl, sc, 1000, 100 + n).transact(
            {"gas": 25_000_000})).gasUsed
    rows.append(("submitAndSettle", n, g))
    print("  submitAndSettle n=%-4d %9d gas" % (n, g))
print("  deploy %d gas" % g_deploy)

os.makedirs("results/gas_erc20", exist_ok=True)
with open("results/gas_erc20/gas_scale_invariant.csv", "w", newline="") as f:
    wtr = csv.writer(f)
    wtr.writerow(["contract", "function", "n", "gas", "eth_30gwei", "usd_3k"])
    for fn, n, g in rows:
        wtr.writerow(["FairPoCERC20_SI", fn, n, g, "%.6f" % (g * 30e-9),
                      "%.2f" % (g * 30e-9 * 3000)])
print()
print("written: results/gas_erc20/gas_scale_invariant.csv")
if not ok:
    sys.exit("SCALE INVARIANCE FAILED")
