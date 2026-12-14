// SPDX-License-Identifier: MIT
pragma solidity 0.8.20;

/**
 * FairPoCCommitReveal: FairPoCERC20 with a commit-reveal phase for updates.
 *
 * Motivation. An adaptive client that can read the other clients' updates
 * for the current round can copy their mean direction, do no training, and
 * still be scored as a typical contributor. Commit-reveal removes the
 * in-round view: every client first posts a binding commitment to its
 * update, and updates are disclosed only after the aggregator closes the
 * commit phase. A copier is then limited to information from earlier rounds.
 *
 * Protocol per round r:
 *   1. commitUpdate(r, c) with c = keccak256(abi.encode(client, r, h, salt)),
 *      where h is the hash of the serialised update. Binding c to the
 *      sender's address prevents replaying another client's commitment.
 *   2. openReveal(r), aggregator only. No commitment is accepted afterwards.
 *   3. revealUpdate(r, h, salt). The contract checks the opening and stores
 *      h, so anyone holding the update can audit it against the chain.
 *   4. submitAndSettle(...) requires a stored reveal for every listed client.
 *
 * Scope. The phase boundary is set by the aggregator, consistent with the
 * threat model of a malicious client and an honest-but-auditable aggregator.
 * A client that commits and never reveals cannot be listed for settlement
 * and therefore earns nothing in that round. Token, staking, slashing and
 * distribution logic is unchanged from FairPoCERC20.
 */
contract FairPoCCommitReveal {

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

    event Staked(address indexed client, uint256 amount, uint256 round);
    event Rewarded(address indexed client, uint256 amount, uint256 round);
    event Slashed(address indexed client, uint256 amount, uint256 round,
                  uint256 scoreE4, uint256 thresholdE4);
    event Blacklisted(address indexed client, uint256 round);
    event ScoreSubmitted(address indexed client, uint256 round, uint256 scoreE4);

    // ------------------------------------------------------ commit-reveal
    mapping(uint256 => mapping(address => bytes32)) public commitment;
    mapping(uint256 => mapping(address => bytes32)) public revealedHash;
    mapping(uint256 => bool) public revealOpen;

    event Committed(address indexed client, uint256 indexed round, bytes32 commitment);
    event RevealOpened(uint256 indexed round);
    event Revealed(address indexed client, uint256 indexed round, bytes32 updateHash);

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

    // ----------------------------------------------------------- staking
    function stake(uint256 round) external {
        require(!blacklisted[msg.sender], "Client is blacklisted");
        require(balanceOf[msg.sender] >= STAKE_AMOUNT, "Insufficient balance to stake");
        _move(msg.sender, address(this), STAKE_AMOUNT);
        stakes[msg.sender] += STAKE_AMOUNT;
        emit Staked(msg.sender, STAKE_AMOUNT, round);
    }

    // ------------------------------------------------------ commit-reveal
    function commitUpdate(uint256 round, bytes32 c) external {
        require(!blacklisted[msg.sender], "Client is blacklisted");
        require(stakes[msg.sender] > 0, "Stake before committing");
        require(!revealOpen[round], "Commit phase closed");
        require(c != bytes32(0), "Empty commitment");
        require(commitment[round][msg.sender] == bytes32(0), "Already committed");
        commitment[round][msg.sender] = c;
        emit Committed(msg.sender, round, c);
    }

    function openReveal(uint256 round) external onlyAggregator {
        require(!revealOpen[round], "Reveal already open");
        revealOpen[round] = true;
        emit RevealOpened(round);
    }

    function revealUpdate(uint256 round, bytes32 updateHash, bytes32 salt) external {
        require(revealOpen[round], "Reveal phase not open");
        require(updateHash != bytes32(0), "Empty update hash");
        require(revealedHash[round][msg.sender] == bytes32(0), "Already revealed");
        require(
            commitment[round][msg.sender] ==
                keccak256(abi.encode(msg.sender, round, updateHash, salt)),
            "Opening does not match commitment");
        revealedHash[round][msg.sender] = updateHash;
        emit Revealed(msg.sender, round, updateHash);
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
            emit ScoreSubmitted(clients[i], round, scoresE4[i]);
            // Scale-invariant slash test. Slash when client i's share of the
            // submitted total falls below SLASH_THRESHOLD/SCALE of an equal
            // share, i.e. s_i/S < tau/n, written without division as
            // s_i * n * SCALE < SLASH_THRESHOLD * S. The rule therefore does
            // not depend on the aggregator normalising its scores to SCALE.
            if (scoresE4[i] * n * SCALE < SLASH_THRESHOLD * totalScore) {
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

    function _distribute(
        address[] calldata clients,
        uint256[] calldata scoresE4,
        bool[]    memory   honest,
        uint256            totalPool,
        uint256            honestTotalScore,
        uint256            n,
        uint256            round
    ) internal {
        for (uint i = 0; i < n; i++) {
            if (!honest[i]) continue;
            uint256 share = (honestTotalScore > 0)
                ? (totalPool * scoresE4[i]) / honestTotalScore
                : totalPool / n;
            if (share > 0) {
                _move(address(this), clients[i], share);
            }
            emit Rewarded(clients[i], share, round);
        }
    }

    function submitAndSettle(
        address[] calldata clients,
        uint256[] calldata scoresE4,
        uint256            rewardPool,
        uint256            round
    ) external onlyAggregator {
        require(clients.length == scoresE4.length, "Length mismatch");
        require(balanceOf[aggregator] >= rewardPool, "Insufficient reward pool");

        uint256 n = clients.length;
        require(n > 0, "No clients");

        require(revealOpen[round], "Reveal phase not open");
        uint256 totalScore = 0;
        for (uint i = 0; i < n; i++) {
            require(revealedHash[round][clients[i]] != bytes32(0),
                    "Client did not reveal");
            totalScore += scoresE4[i];
        }
        require(totalScore > 0, "All scores zero");

        bool[] memory honest = new bool[](n);
        (uint256 slashPool, uint256 honestTotalScore) =
            _classifyAndSlash(clients, scoresE4, totalScore, round, honest);

        if (rewardPool > 0) {
            _move(aggregator, address(this), rewardPool);
        }
        _distribute(clients, scoresE4, honest,
                    rewardPool + slashPool, honestTotalScore, n, round);
    }

    // ------------------------------------------------------ view helpers
    function isBlacklisted(address a) external view returns (bool) {
        return blacklisted[a];
    }

    function slashedTotal(address a) external view returns (uint256) {
        return totalSlashed[a];
    }
}
