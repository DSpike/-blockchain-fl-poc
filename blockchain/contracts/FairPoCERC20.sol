// SPDX-License-Identifier: MIT
pragma solidity 0.8.20;

/**
 * FairPoCERC20: FairPoC with the complete EIP-20 interface.
 *
 * The original FairPoC.sol keeps an internal balance ledger and exposes no
 * EIP-20 functions, so the tokens it accounts for cannot be held in a wallet
 * or moved outside the federation. This version implements EIP-20 in full
 * (transfer, approve, transferFrom, allowance, Transfer, Approval) while
 * keeping the stake-and-slash semantics byte-for-byte identical.
 *
 * Supply invariant: the sum over all balances, the contract's own included,
 * equals totalSupply after every call. Staked tokens are held by the contract
 * rather than in a side mapping, so a wallet or explorer sees the true
 * circulating supply at all times.
 *
 * No external calls: every movement of value is a storage write plus a
 * Transfer event. Settlement credits balances and leaves withdrawal to the
 * holder, so a recipient cannot halt settlement and cannot re-enter.
 */
contract FairPoCERC20 {

    // ------------------------------------------------------------- EIP-20
    string  public constant name     = "FairPoC Contribution Token";
    string  public constant symbol   = "FPC";
    uint8   public constant decimals = 18;

    uint256 public immutable totalSupply;
    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;

    event Transfer(address indexed from, address indexed to, uint256 value);
    event Approval(address indexed owner, address indexed spender, uint256 value);

    // ------------------------------------------------------ FairPoC state
    address public immutable aggregator;
    uint256 public constant STAKE_AMOUNT    = 1000;
    uint256 public constant SLASH_THRESHOLD = 3000;   // 30% of equal share
    uint256 public constant SCALE           = 10000;

    mapping(address => uint256) public stakes;
    mapping(address => bool)    public blacklisted;
    mapping(address => uint256) public totalSlashed;
    uint256 public roundsSettled;
    mapping(uint256 => bool) public settled;   // a round can be settled once (Algorithm 2)
    uint256 public currentRound;               // lowest round still open for staking
    // roundsSettled counts completed settlements; the share threshold applies once roundsSettled > 0
    // (one-round warm-up).
    mapping(uint256 => uint256) public roundPool;  // reward pool escrowed by fundRound() before any stake
    // Each client holds at most one outstanding stake, tagged with its round.
    // Settlement must list every client that staked for the round, and if
    // the round is not settled by its deadline, clients and the task owner
    // reclaim their stakes and the pool.
    uint256 public constant SETTLE_WINDOW = 7200;     // blocks (one day at 12 s per block)
    mapping(address => uint256) public stakeRound;     // round of the outstanding stake
    mapping(uint256 => uint256) public stakerCount;    // clients staked for each round
    mapping(uint256 => uint256) public settleDeadline; // block number, set once by fundRound()

    event Staked(address indexed client, uint256 amount, uint256 round);
    event Rewarded(address indexed client, uint256 amount, uint256 round);
    event Slashed(address indexed client, uint256 amount, uint256 round,
                  uint256 scoreE4, uint256 thresholdE4);
    event Blacklisted(address indexed client, uint256 round);
    event ScoreSubmitted(address indexed client, uint256 round, uint256 scoreE4, bytes32 updateHash);
    event RoundCommitted(uint256 indexed round, bytes32 valSetHash, bytes32 modelHash);
    event RoundFunded(uint256 indexed round, uint256 amount);
    event StakeReclaimed(address indexed client, uint256 amount, uint256 round);
    event PoolReclaimed(uint256 indexed round, uint256 amount);

    modifier onlyAggregator() {
        require(msg.sender == aggregator, "Only aggregator");
        _;
    }

    constructor(uint256 initialSupply) {
        aggregator          = msg.sender;
        totalSupply         = initialSupply;
        balanceOf[msg.sender] = initialSupply;
        emit Transfer(address(0), msg.sender, initialSupply);
    }

    // ------------------------------------------------ EIP-20 transfers
    function _move(address from, address to, uint256 value) internal {
        require(to != address(0), "Transfer to zero address");
        uint256 b = balanceOf[from];
        require(b >= value, "Insufficient balance");
        unchecked { balanceOf[from] = b - value; }
        balanceOf[to] += value;
        emit Transfer(from, to, value);
    }

    function transfer(address to, uint256 value) external returns (bool) {
        _move(msg.sender, to, value);
        return true;
    }

    function approve(address spender, uint256 value) external returns (bool) {
        allowance[msg.sender][spender] = value;
        emit Approval(msg.sender, spender, value);
        return true;
    }

    function transferFrom(address from, address to, uint256 value)
        external returns (bool)
    {
        uint256 a = allowance[from][msg.sender];
        require(a >= value, "Insufficient allowance");
        if (a != type(uint256).max) {
            allowance[from][msg.sender] = a - value;
        }
        _move(from, to, value);
        return true;
    }

    // ----------------------------------------------------------- funding
    // The task owner escrows a round's reward pool in the contract before
    // any client can stake for that round. The pool can be set once and is
    // paid out only by submitAndSettle(), so it cannot be lowered or
    // withdrawn after clients have committed their stakes.
    function fundRound(uint256 round, uint256 amount) external onlyAggregator {
        require(round >= currentRound && !settled[round], "Round closed");
        require(settleDeadline[round] == 0, "Round already funded");
        require(amount > 0, "Empty pool");
        _move(aggregator, address(this), amount);
        roundPool[round] = amount;
        settleDeadline[round] = block.number + SETTLE_WINDOW;
        emit RoundFunded(round, amount);
    }

    // ----------------------------------------------------------- staking
    function stake(uint256 round) external {
        require(round >= currentRound && !settled[round], "Round closed");
        require(roundPool[round] > 0, "Round not funded");
        require(block.number <= settleDeadline[round], "Round expired");
        require(!blacklisted[msg.sender], "Client is blacklisted");
        require(msg.sender != aggregator, "Aggregator cannot stake");
        require(stakes[msg.sender] == 0, "Stake outstanding");
        require(balanceOf[msg.sender] >= STAKE_AMOUNT, "Insufficient balance to stake");
        _move(msg.sender, address(this), STAKE_AMOUNT);
        stakes[msg.sender]     = STAKE_AMOUNT;
        stakeRound[msg.sender] = round;
        stakerCount[round]    += 1;
        emit Staked(msg.sender, STAKE_AMOUNT, round);
    }

    // ------------------------------------------------- submit and settle
    function _classifyAndSlash(
        address[] calldata clients,
        uint256[] calldata scoresE4,
        uint256            totalScore,
        uint256            round,
        bool[]  memory     honest
    ) internal returns (uint256 slashPool, uint256 honestTotalScore) {
        uint256 n = clients.length;
        for (uint i = 0; i < n; i++) {
            // Only a client holding a stake for this round can be scored:
            // the aggregator cannot pay an address that did not stake, a
            // blacklisted client (whose stake was confiscated), itself, or
            // the same client twice (its stake is cleared on first visit).
            require(stakes[clients[i]] > 0 && stakeRound[clients[i]] == round,
                    "Client has no stake for round");
            // Zero-update rule: the aggregator assigns score 0 to a client
            // whose update norm is below 1% of the round median (paper
            // Eq. zero_rule); a zero score is slashed in every round.
            // Scale-invariant slash test, applied from the second settled
            // round on (one-round warm-up): slash when client i's share of
            // the submitted total falls below SLASH_THRESHOLD/SCALE of an
            // equal share, i.e. s_i/S < tau/n, written without division as
            // s_i * n * SCALE < SLASH_THRESHOLD * S, so the rule does not
            // depend on the aggregator normalising its scores to SCALE.
            if (scoresE4[i] == 0 ||
                (roundsSettled > 0 &&
                 scoresE4[i] * n * SCALE < SLASH_THRESHOLD * totalScore)) {
                uint256 penalty = stakes[clients[i]];
                stakes[clients[i]]        = 0;
                totalSlashed[clients[i]] += penalty;
                blacklisted[clients[i]]   = true;
                slashPool                += penalty;
                honest[i]                 = false;
                emit Slashed(clients[i], penalty, round, scoresE4[i],
                             (SLASH_THRESHOLD * totalScore) / (n * SCALE));
                emit Blacklisted(clients[i], round);
            } else {
                honest[i]         = true;
                honestTotalScore += scoresE4[i];
                uint256 back      = stakes[clients[i]];
                stakes[clients[i]] = 0;
                if (back > 0) {
                    _move(address(this), clients[i], back);
                }
            }
        }
    }

    function _commit(
        address[] calldata clients,
        uint256[] calldata scoresE4,
        bytes32[] calldata updateHashes,
        uint256            round
    ) internal {
        for (uint i = 0; i < clients.length; i++) {
            emit ScoreSubmitted(clients[i], round, scoresE4[i], updateHashes[i]);
        }
    }

    function _distribute(
        address[] calldata clients,
        uint256[] calldata scoresE4,
        bool[]    memory   honest,
        uint256            totalPool,
        uint256            honestTotalScore,
        uint256            n,
        uint256            round
    ) internal {
        // The last paid client receives the rounding remainder, so the whole
        // pool and every confiscated stake leave the contract at settlement.
        // At least one client is always paid: the highest score holds a
        // share of at least 1/n > SLASH_THRESHOLD/(n*SCALE), and an
        // all-zero score list reverts in submitAndSettle().
        uint256 last = n;
        for (uint i = 0; i < n; i++) {
            if (honest[i]) last = i;
        }
        uint256 paid = 0;
        for (uint i = 0; i < n; i++) {
            if (!honest[i]) continue;
            uint256 share = (i == last)
                ? totalPool - paid
                : (totalPool * scoresE4[i]) / honestTotalScore;
            paid += share;
            if (share > 0) {
                _move(address(this), clients[i], share);
            }
            emit Rewarded(clients[i], share, round);
        }
    }

    function submitAndSettle(
        address[] calldata clients,
        uint256[] calldata scoresE4,
        bytes32[] calldata updateHashes,
        bytes32            valSetHash,
        bytes32            modelHash,
        uint256            round
    ) external onlyAggregator {
        require(!settled[round], "Round already settled");
        uint256 rewardPool = roundPool[round];
        require(rewardPool > 0, "Round not funded");
        require(block.number <= settleDeadline[round], "Round expired");
        // Every client that staked for the round is settled exactly once: each
        // listed client must hold this round's stake, which is cleared on its
        // first visit, and the list is as long as the round's staker count.
        require(clients.length == stakerCount[round], "Every staker must be settled");
        require(clients.length == scoresE4.length &&
                clients.length == updateHashes.length, "Length mismatch");
        // Commitments: the hash of each scored update, of the shared validation set and of the round's starting
        // model, so that anyone holding the data can recompute a score and compare it with the one paid.
        emit RoundCommitted(round, valSetHash, modelHash);
        _commit(clients, scoresE4, updateHashes, round);

        uint256 n = clients.length;
        require(n > 0, "No clients");

        uint256 totalScore = 0;
        for (uint i = 0; i < n; i++) {
            totalScore += scoresE4[i];
        }
        require(totalScore > 0, "All scores zero");

        bool[] memory honest = new bool[](n);
        (uint256 slashPool, uint256 honestTotalScore) =
            _classifyAndSlash(clients, scoresE4, totalScore, round, honest);

        _distribute(clients, scoresE4, honest,
                    rewardPool + slashPool, honestTotalScore, n, round);
        roundsSettled += 1;
        settled[round] = true;
        if (round >= currentRound) currentRound = round + 1;
    }

    // ------------------------------------------------------------ refunds
    // If the aggregator does not settle a round by its deadline, settlement
    // is closed for good and every client that staked for it, and the task
    // owner for the pool, recover their tokens.
    function _expired(uint256 round) internal view returns (bool) {
        return !settled[round] && settleDeadline[round] != 0 &&
               block.number > settleDeadline[round];
    }

    function reclaimStake(uint256 round) external {
        require(_expired(round), "Round not expired");
        require(stakeRound[msg.sender] == round && stakes[msg.sender] > 0, "No stake for round");
        uint256 amount = stakes[msg.sender];
        stakes[msg.sender] = 0;
        _move(address(this), msg.sender, amount);
        emit StakeReclaimed(msg.sender, amount, round);
    }

    function reclaimPool(uint256 round) external onlyAggregator {
        require(_expired(round), "Round not expired");
        uint256 amount = roundPool[round];
        require(amount > 0, "No pool");
        roundPool[round] = 0;
        _move(address(this), aggregator, amount);
        emit PoolReclaimed(round, amount);
    }

    // ------------------------------------------------------ view helpers
    function isBlacklisted(address a) external view returns (bool) {
        return blacklisted[a];
    }

    function slashedTotal(address a) external view returns (uint256) {
        return totalSlashed[a];
    }
}
