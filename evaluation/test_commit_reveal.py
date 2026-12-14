"""Deploy FairPoCCommitReveal, test the phase rules, and measure gas.

Every client here is a real account that stakes, commits and reveals, so the
sweep stops at the number of unlocked accounts on the node. FairPoCERC20 is
settled with the same accounts and scores in the same session, so the
difference is the cost of commit-reveal. Writes results/gas_commit_reveal/.

Needs a local node:
    ganache-cli --port 8546 --accounts 20 --gasLimit 30000000 --quiet
"""
import csv, io, os, sys
import solcx
from web3 import Web3

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTDIR = os.path.join(HERE, "results", "gas_commit_reveal")
RPC = "http://127.0.0.1:8546"
SOLC = "0.8.19"
SUPPLY = 10 ** 12

w3 = Web3(Web3.HTTPProvider(RPC))
if not w3.is_connected():
    sys.exit("no node on " + RPC)
AGG = w3.eth.accounts[0]
CLIENTS = list(w3.eth.accounts[1:])
w3.eth.default_account = AGG
SWEEP = [n for n in (4, 8, 16) if n <= len(CLIENTS)]


def build(path, cname):
    src = io.open(os.path.join(HERE, "blockchain", "contracts", path),
                  encoding="utf-8").read()
    src = src.replace("pragma solidity 0.8.20;", "pragma solidity ^0.8.0;")
    out = solcx.compile_source(src, output_values=["abi", "bin"],
                               solc_version=SOLC)
    key = [k for k in out if k.endswith(":" + cname)][0]
    return out[key]["abi"], out[key]["bin"]


def deploy(abi, binary):
    c = w3.eth.contract(abi=abi, bytecode=binary)
    rc = w3.eth.wait_for_transaction_receipt(
        c.constructor(SUPPLY).transact({"gas": 8_000_000}))
    return w3.eth.contract(address=rc.contractAddress, abi=abi), rc.gasUsed


def send(fn, frm=AGG):
    rc = w3.eth.wait_for_transaction_receipt(
        fn.transact({"from": frm, "gas": 6_000_000}))
    if rc.status != 1:
        raise RuntimeError("transaction reverted")
    return rc.gasUsed


def reverts(fn, frm=AGG):
    try:
        fn.call({"from": frm})
    except Exception:
        return True
    return False


def commitment(client, rnd, h, salt):
    return Web3.keccak(w3.codec.encode(
        ["address", "uint256", "bytes32", "bytes32"], [client, rnd, h, salt]))


def upd(i, rnd):
    return Web3.keccak(text="update-%d-%d" % (i, rnd))


def salt(i, rnd):
    return Web3.keccak(text="salt-%d-%d" % (i, rnd))


def scores(n):
    # one client in ten below the slash line, as in measure_erc20_gas.py
    thr = 3000 // n
    return [max(1, thr // 3) if i % 10 == 0 else thr * 4 for i in range(n)]


rows, checks = [], []
abi, binary = build("FairPoCCommitReveal.sol", "FairPoCCommitReveal")
cr, g = deploy(abi, binary)
rows.append(("FairPoCCommitReveal", "deploy", "", g))
abi0, bin0 = build("FairPoCERC20.sol", "FairPoCERC20")
erc, g = deploy(abi0, bin0)
rows.append(("FairPoCERC20", "deploy", "", g))
for k in (cr, erc):
    for c in CLIENTS:
        send(k.functions.transfer(c, 10 ** 6))

# ------------------------------------------------------------ phase rules
R = 1
a, b, c, d = CLIENTS[:4]
for x in (a, b, c):
    send(cr.functions.stake(R), x)
ca = commitment(a, R, upd(0, R), salt(0, R))
checks.append(("unstaked client cannot commit",
               reverts(cr.functions.commitUpdate(R, ca), d)))
checks.append(("reveal before the phase opens reverts",
               reverts(cr.functions.revealUpdate(R, upd(0, R), salt(0, R)), a)))
send(cr.functions.commitUpdate(R, ca), a)
checks.append(("second commitment in a round reverts",
               reverts(cr.functions.commitUpdate(R, ca), a)))
# b copies a's commitment byte for byte
send(cr.functions.commitUpdate(R, ca), b)
send(cr.functions.commitUpdate(R, commitment(c, R, upd(2, R), salt(2, R))), c)
checks.append(("settlement before the reveal phase reverts",
               reverts(cr.functions.submitAndSettle([a], [5000], 0, R))))
checks.append(("only the aggregator opens the reveal phase",
               reverts(cr.functions.openReveal(R), a)))
send(cr.functions.openReveal(R))
checks.append(("commit after the phase closes reverts",
               reverts(cr.functions.commitUpdate(
                   R, commitment(d, R, upd(3, R), salt(3, R))), d)))
checks.append(("wrong salt reverts",
               reverts(cr.functions.revealUpdate(R, upd(0, R), salt(9, R)), a)))
checks.append(("wrong update hash reverts",
               reverts(cr.functions.revealUpdate(R, upd(9, R), salt(0, R)), a)))
send(cr.functions.revealUpdate(R, upd(0, R), salt(0, R)), a)
checks.append(("copied commitment cannot be opened by the copier",
               reverts(cr.functions.revealUpdate(R, upd(0, R), salt(0, R)), b)))
checks.append(("second reveal reverts",
               reverts(cr.functions.revealUpdate(R, upd(0, R), salt(0, R)), a)))
checks.append(("revealed hash stored on chain",
               cr.functions.revealedHash(R, a).call() == upd(0, R)))
checks.append(("settlement listing a non-revealer reverts",
               reverts(cr.functions.submitAndSettle([a, c], [5000, 5000], 0, R))))
send(cr.functions.revealUpdate(R, upd(2, R), salt(2, R)), c)
send(cr.functions.submitAndSettle([a, c], [5000, 5000], 2000, R))
checks.append(("settlement pays revealed clients",
               cr.functions.balanceOf(a).call() == 10 ** 6 + 1000))
checks.append(("non-revealer earns nothing and keeps its stake locked",
               cr.functions.balanceOf(b).call() == 10 ** 6 - 1000
               and cr.functions.stakes(b).call() == 1000))
total = sum(cr.functions.balanceOf(h).call()
            for h in [AGG, cr.address] + CLIENTS)
checks.append(("supply invariant, sum=%d" % total, total == SUPPLY))

# ------------------------------------------------------------------- gas
g_stake = g_commit = g_reveal = None
for n in SWEEP:
    rnd = 100 + n
    cl = [x for x in CLIENTS if not cr.functions.blacklisted(x).call()
          and not erc.functions.blacklisted(x).call()][:n]
    if len(cl) < n:
        print("skip n=%d: only %d clients not blacklisted" % (n, len(cl)))
        continue
    sc = scores(n)
    gs, gc, gr = [], [], []
    for i, x in enumerate(cl):
        if cr.functions.stakes(x).call() == 0:
            gs.append(send(cr.functions.stake(rnd), x))
        gc.append(send(cr.functions.commitUpdate(
            rnd, commitment(x, rnd, upd(i, rnd), salt(i, rnd))), x))
        if erc.functions.stakes(x).call() == 0:
            send(erc.functions.stake(rnd), x)
    g_open = send(cr.functions.openReveal(rnd))
    for i, x in enumerate(cl):
        gr.append(send(cr.functions.revealUpdate(rnd, upd(i, rnd),
                                                 salt(i, rnd)), x))
    g_cr = send(cr.functions.submitAndSettle(cl, sc, 1000, rnd))
    g_er = send(erc.functions.submitAndSettle(cl, sc, 1000, rnd))
    mean = lambda v: int(round(sum(v) / len(v)))
    rows += [("FairPoCCommitReveal", "commitUpdate (mean per client)", n, mean(gc)),
             ("FairPoCCommitReveal", "revealUpdate (mean per client)", n, mean(gr)),
             ("FairPoCCommitReveal", "openReveal", n, g_open),
             ("FairPoCCommitReveal", "submitAndSettle", n, g_cr),
             ("FairPoCERC20", "submitAndSettle", n, g_er),
             ("overhead", "settle difference per client", n,
              int(round((g_cr - g_er) / n))),
             ("overhead", "round total per client", n,
              int(round((sum(gc) + sum(gr) + g_open + g_cr - g_er) / n)))]

print("\nphase rules")
ok = True
for name, passed in checks:
    print("  %-56s %s" % (name, "PASS" if passed else "FAIL"))
    ok = ok and passed
os.makedirs(OUTDIR, exist_ok=True)
path = os.path.join(OUTDIR, "gas_commit_reveal.csv")
with open(path, "w", newline="") as f:
    wtr = csv.writer(f)
    wtr.writerow(["contract", "function", "n", "gas"])
    wtr.writerows(rows)
print("\ngas")
for c_, fn, n, g in rows:
    print("  %-20s %-32s n=%-4s %9d" % (c_, fn, n if n != "" else "-", g))
print("\nwritten: " + path)
if not ok:
    sys.exit("PHASE-RULE CHECKS FAILED")
