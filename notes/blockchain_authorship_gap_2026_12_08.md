# How Zainudin et al. (IoTJ 2024) author the blockchain, and what we are missing

Reference: Zainudin et al., "Blockchain-Inspired Collaborative Cyber-Attacks
Detection for Securing Metaverse", IEEE IoTJ 11(10), 2024, DOI
10.1109/JIOT.2024.3364247. Compared against `paper_tifs/main.tex` as of
commit e107e0a.

## The diagnosis

We have **more** blockchain substance and **less** blockchain presentation.

Their contract (their Algorithm 2) is a key-value store: four functions that
set and get IPFS URIs. No stake, no slash, no adversary, no enforcement. Their
"fairness incentive" is `T = Acc + Rep`, computed off chain, with no mechanism
preventing the aggregator from paying whatever it likes.

Ours stakes, slashes at a threshold, blacklists permanently, settles
atomically in one transaction, and carries a faithfulness theorem plus Slither
analysis and four hand-proved invariants.

So the gap is authorship, plus three measurements that need a network
connection rather than a GPU.

## Seven things they do that we do not

1. **The blockchain is a labelled layer in the system figure.** Their Fig. 2
   has a "Blockchain Layer" box containing PoA, IPFS, the four contract
   function names, Token Generation, ERC-20, Token Transfer and the Metamask
   wallet. Ours is a single box marked `FairPoC.sol`.

2. **The contract is pseudocode, not prose.** Their Algorithm 2 lists each
   function with its signature and body; Algorithm 3 interleaves the FL loop
   with the chain calls line by line. We describe `stake`,
   `submitAndSettle` and `isBlacklisted` in three prose paragraphs. We do
   have the protocol algorithm (`FairPoC Training Protocol`, line 558) but no
   contract listing.

3. **Consensus is chosen with an argument.** They state permissionless
   Ethereum with PoA, and justify it over PoW and PoS on efficiency,
   scalability, complexity and security. Our manuscript contains **zero**
   occurrences of PoA or Proof-of-Authority; "consensus" appears almost only
   in the phrase "requires no custom consensus", which is a non-decision
   presented as a feature.

4. **Consensus is then measured.** PoA against PoS, per function: 15.355 s to
   set the global-model URI against 15.777 s, 0.051 s to get it against
   0.069 s. We measure no latency at all.

5. **Everything is timed on a public testnet.** Goerli and Sepolia through
   the Alchemy API, averaged per round. We run a **local Ganache** node and
   say so in Limitations: "gas price variability and latency on a public
   chain are not captured".

6. **Gas and fee per function in a table.** Their Table IX: function, gas,
   ETH fee. Ours (Table IX, `tab:gas`) is a **projection** of total gas
   against client count from a single-client Ganache measurement, with an
   unmeasured "L2 (Optimism): approximately 100x cheaper" footnote that the
   pre-submission review flagged.

7. **Blockchain is load-bearing in the front matter.** Their title leads with
   it, two of five contributions are blockchain, the abstract names PoA and
   ERC-20, the index terms are blockchain terms, Related Work has a dedicated
   blockchain subsection, and their capability table has blockchain columns
   (decentralized learning, trusted aggregation, incentive mechanism). Our
   Table I columns are convergence-stable score, on-chain enforcement, formal
   NE proof: one of three.

## What is cheap to close (no GPU)

- **Consensus subsection.** Argue QBFT under Hyperledger Besu for a
  consortium of enrolled stakers, since stake-and-slash presupposes enrolled
  participants. The text already exists: it was written for the conference
  paper's deployment paragraph and can be lifted.
- **Contract pseudocode**, in their Algorithm 2 style, beside the existing
  protocol algorithm.
- **Per-function gas and fee table**, replacing or joining the projection.
  The numbers behind `fig:gas` already exist.
- **Public testnet latency**, the single highest-value addition: deploy
  `FairPoC.sol`, time `stake`, `submitAndSettle` and `isBlacklisted` per
  round, report mean and spread. Needs a faucet and an RPC endpoint.
- **A measured L2 number** on Optimism or Arbitrum Sepolia, replacing the
  "approximately 100x" assertion.

**Caution:** Goerli, which they used, was deprecated after 2023. Use Sepolia.
Confirm the current testnet landscape before committing, since this moves.

## The fork this creates

The reframe applied in commit a2e5dfd leads with the partition ceiling, which
is right for IEEE TSC or TIFS and wrong for a blockchain venue. For IEEE
Blockchain 2027 the abstract and contribution list would have to lead with
on-chain enforcement and keep the ceiling as the scoping result. The body is
largely the same either way; the front matter is not. This is a venue
decision, not a writing decision, and it should be made before any further
rewriting.
