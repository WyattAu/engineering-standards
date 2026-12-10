# Execution boundary (Q5-1)

Status: measured 2026-12-10 against trade-tester at `19caa76`, pay-kit and tokenkit at their
working trees. Scope: every surface that can submit an order, move funds, or sign on behalf
of the estate, plus the paper and simulation modes around them. Each claim carries the
file:line it was checked against. Key material is named by path and field only, never by value.

## 1. What signs what

### 1.1 The only real-money signer: the Hyperliquid API wallet

| Fact | Evidence |
|---|---|
| Keyfile: `~/.config/opencode/keys/hl-api.json`, mode 0600 | `trade-tester/docs/deployment-runbook.md:12-13`, `trade-tester/docs/vm-cutover-inventory.md:22-23` |
| Fields read by code: `secret_key`, `account_address`, optional `execution_address` | `trade-tester/scripts/carry_executor.py:53-55`, `trade-tester/scripts/stage1_executor.py:44-46`, `trade-tester/scripts/reconcile_live.py:36-37` |
| The API wallet is trade-only and cannot withdraw | `trade-tester/docs/deployment-runbook.md:9-11` |
| stage1 signs with `Account.from_key(secret_key)` and binds `Exchange` to the master `account_address` | `trade-tester/scripts/stage1_executor.py:34`, `trade-tester/scripts/stage1_executor.py:192-193` |
| carry signs with the same key but binds `Exchange` to the API wallet's own address | `trade-tester/scripts/carry_executor.py:55`, `trade-tester/scripts/carry_executor.py:60-61` |
| The split is deliberate: the API wallet's own account is the execution account | `trade-tester/docs/architecture-review.md:47-50`, `trade-tester/docs/decision-log.md:395` |

What that key can do, exhaustively, as called from code:

| Action | Code path |
|---|---|
| HL perp market order, stage1 fire | `trade-tester/scripts/stage1_executor.py:262` |
| HL perp market order, stage1 autopilot | `trade-tester/scripts/stage1_executor.py:424` |
| HL perp market close, stage1 24h exit | `trade-tester/scripts/stage1_executor.py:304` |
| HL perp market round trip, stage1 micro | `trade-tester/scripts/stage1_executor.py:215`, `trade-tester/scripts/stage1_executor.py:225` |
| HL spot<->perp internal transfer | `trade-tester/scripts/carry_executor.py:341` |
| HL perp short + spot buy, carry fire | `trade-tester/scripts/carry_executor.py:352`, `trade-tester/scripts/carry_executor.py:364` |
| HL perp buyback + spot sell, carry unwind | `trade-tester/scripts/carry_executor.py:230`, `trade-tester/scripts/carry_executor.py:239` |

No withdrawal call exists in the tree: the only transfer call is `usd_class_transfer`
(`trade-tester/scripts/carry_executor.py:341`), which moves the signer's own USDC between
its spot and perp books.

The one other `Exchange` construction is a testnet latency probe with a hardcoded throwaway,
unfunded key (`trade-tester/scripts/testnet_latency_probe.py:8-13`); it cannot trade real funds.

### 1.2 The Uniswap surface: simulation only

- `amm-core` is pure AMM invariant math, no I/O and no keys (`trade-tester/crates/amm-core/src/lib.rs:1-3`).
- `sim-harness` forks chain state read-only over an alloy RPC provider and executes swaps in
  local revm (`trade-tester/crates/sim-harness/src/sim.rs:29-32`, `trade-tester/crates/sim-harness/src/sim.rs:81-84`,
  `trade-tester/crates/sim-harness/src/backend.rs:1-6`). The fork backend's `simulate` is not
  wired (`trade-tester/crates/sim-harness/src/sim.rs:625-626`); replay drives `revm` locally.
- The only `eth_sendRawTransaction` in the repo is an integration test against a local anvil
  instance, not a venue (`trade-tester/crates/sim-harness/tests/twin_replay.rs:117-120`).
- L4 submission is not in this repository: the spec assigns it to a closed binary plus
  contract at M6 (`trade-tester/docs/SPEC.md:54`), and M6 is gated
  (`trade-tester/docs/SPEC.md:156-157`). The live capital ceiling is an owner decision,
  GBP 5k if M5 passes (`trade-tester/docs/SPEC.md:176`).

### 1.3 Payment and auth surfaces (not trading)

- `pay-kit` verifies inbound Stripe and GoCardless webhooks with constant-time HMAC and posts
  settlements to a double-entry ledger (`pay-kit/src/lib.rs:5-18`, `pay-kit/src/lib.rs:79-101`,
  `pay-kit/src/lib.rs:200-205`, `pay-kit/src/lib.rs:271-292`). It initiates no payments and
  reads no keyfile; the webhook secret is caller-supplied.
- `tokenkit` signs and verifies JWTs for authentication (`tokenkit/src/service.rs:122`,
  `tokenkit/src/service.rs:141-144`). It is an auth-token signer, not a transaction signer.
- x402: no implementation exists in trade-tester or pay-kit. The roadmap names it as a surface
  to read (`engineering-standards/docs/QUANT-WORKSHOP-ROADMAP.md:190`), but the estate's
  signing surfaces are Hyperliquid only, per the table above. The x402 material available to
  agents is external skill text (`~/.agents/skills/roundhouse-x402`, `~/.agents/skills/agent-payment-x402`)
  describing third-party CLIs and MCP servers, none of which is configured as an estate signer.

## 2. Venues reachable today

| Venue or rail | Reachable today | Evidence |
|---|---|---|
| Hyperliquid mainnet, perps | Yes, real money, stage1 | `trade-tester/scripts/stage1_executor.py:192-193` |
| Hyperliquid mainnet, spot | Yes, real money, carry | `trade-tester/scripts/carry_executor.py:60-61`, `trade-tester/scripts/carry_executor.py:364` |
| Hyperliquid mainnet, internal transfer | Yes, own funds | `trade-tester/scripts/carry_executor.py:341` |
| Hyperliquid testnet | Probe only | `trade-tester/scripts/testnet_latency_probe.py:11` |
| Uniswap v2/v3 | Simulated only, no submission | `trade-tester/crates/sim-harness/src/sim.rs:29-32`, `trade-tester/docs/SPEC.md:54` |
| x402 payment rails | Not implemented; no signer or key consumer exists | `engineering-standards/docs/QUANT-WORKSHOP-ROADMAP.md:190` |
| Binance | Market data only (public endpoints); a key file is checked for presence, never used to sign | `trade-tester/scripts/opportunities.py:93-96` |
| Polymarket | Read-only market data; paper quoting on the recorded book | `trade-tester/scripts/polymarket_scan.py:15`, `trade-tester/scripts/polymarket_scan.py:33-35`, `trade-tester/scripts/paper_quoter.py:10` |
| Stripe, GoCardless | Inbound settlement webhooks only | `pay-kit/src/lib.rs:79-101`, `pay-kit/src/lib.rs:200-205` |

## 3. Modes

### 3.1 Paper (the fleet default)

- The supervisor runs roughly twenty paper machines plus the registry-driven runner
  (`trade-tester/scripts/fleet_supervisor.sh:40-44`, `trade-tester/scripts/fleet_supervisor.sh:101-113`,
  `trade-tester/scripts/strategy_runner.py:888-891`).
- Lifecycle: scan, open, hold, settle, journal, with HALT and state-ownership checks
  (`trade-tester/scripts/paper_machine.py:97-127`, `trade-tester/scripts/paper_machine.py:138-190`,
  `trade-tester/scripts/paper_machine.py:194-227`).
- Paper fills are per-strategy approximations, not one broker: carry settles from mark, basis
  and funding series (`trade-tester/scripts/carry_paper.py:13-17`, `trade-tester/scripts/carry_paper.py:104-130`);
  the maker assumes any bar touch fills, explicitly an optimistic bound
  (`trade-tester/scripts/maker_mvp.py:6-8`, `trade-tester/tests/test_maker_mvp.py:54-62`);
  only `paper_quoter` models queue position from the live trade stream
  (`trade-tester/scripts/paper_quoter.py:10`, `trade-tester/scripts/paper_quoter.py:136-142`).
- State is per machine: `data/hl/<machine>-paper.json`, journal `data/hl/<machine>-journal.jsonl`
  (`trade-tester/scripts/paper_machine.py:106`, `trade-tester/scripts/strategy_runner.py:26-28`).

### 3.2 Live

- stage1 modes: status, dryrun, fire, monitor, autopilot, micro
  (`trade-tester/scripts/stage1_executor.py:1-16`). `fire` requires `--execute`
  (`trade-tester/scripts/stage1_executor.py:246`). `autopilot` requires
  `data/STAGE1_ARMED`, re-read every pass so removing it disarms a running loop
  (`trade-tester/scripts/stage1_executor.py:341-359`), and holds one position at a time
  (`trade-tester/scripts/stage1_executor.py:369-374`).
- carry modes: status, dryrun, fire (`trade-tester/scripts/carry_executor.py:18-24`);
  `fire` without `--execute` prints the legs and exits (`trade-tester/scripts/carry_executor.py:334-336`).
- The supervisor runs `carry_executor.py fire --execute` every 10 minutes
  (`trade-tester/scripts/fleet_supervisor.sh:38`), and stage1 autopilot plus monitor
  (`trade-tester/scripts/fleet_supervisor.sh:31-32`). Carry is DISARMED by default: `fire --execute`
  places no orders unless `data/CARRY_ARMED` exists, re-read every pass (the stage1 pattern,
  `trade-tester/scripts/carry_executor.py:287-291`).
- The trade-tester MCP surface is read-only getters plus three guarded action tools:
  `run_audit` (read-only audits), `restart_machine` (dry-run by default, allowlisted to
  `_machine.py` scripts, so it cannot restart the live executors), `refresh_candles`
  (append-only tape writes, which feed the stage1 freshness gate)
  (`trade-tester/scripts/mcp_server.py:303-305`, `trade-tester/scripts/mcp_server.py:314-325`,
  `trade-tester/scripts/mcp_server.py:327-328`, `trade-tester/scripts/mcp_server.py:349-375`,
  `trade-tester/scripts/mcp_server.py:380-392`, `trade-tester/scripts/stage1_executor.py:52`).
  It exposes no order or transfer tool.

## 4. Safety limits

Code-enforced:

| Limit | Value or behavior | Evidence |
|---|---|---|
| Global kill switch | `data/HALT` stops every trading loop | `trade-tester/scripts/freshness.py:11-16`, `trade-tester/scripts/carry_executor.py:279`, `trade-tester/scripts/stage1_executor.py:50`, `trade-tester/scripts/stage1_executor.py:361`, `trade-tester/scripts/paper_machine.py:103` |
| stage1 arm switch | `data/STAGE1_ARMED`, re-read each pass | `trade-tester/scripts/stage1_executor.py:341-359` |
| carry arm switch | `data/CARRY_ARMED`, DISARMED by default; `fire --execute` places no orders without it, re-read each pass | `trade-tester/scripts/carry_executor.py:287-291` |
| stage1 order size | min($75, 80% of equity), floored to 2dp | `trade-tester/scripts/stage1_executor.py:39-40`, `trade-tester/scripts/stage1_executor.py:108-111` |
| stage1 minimum float | $25 account value | `trade-tester/scripts/stage1_executor.py:70` |
| stage1 concurrency | one open position | `trade-tester/scripts/stage1_executor.py:369-374` |
| stage1 fire serialization | ledger file lock, then consumed/traded markers | `trade-tester/scripts/stage1_executor.py:401-404`, `trade-tester/scripts/stage1_executor.py:436-440` |
| stage1 slippage guard | 2% on market orders, 1.5% on micro | `trade-tester/scripts/stage1_executor.py:262`, `trade-tester/scripts/stage1_executor.py:424`, `trade-tester/scripts/stage1_executor.py:215` |
| carry size | $12 per leg-pair, also min($12, 80% of account) | `trade-tester/scripts/carry_executor.py:43`, `trade-tester/scripts/carry_executor.py:152` |
| carry entry bar | +0.15%/day funding | `trade-tester/scripts/carry_executor.py:41`, `trade-tester/scripts/carry_executor.py:124` |
| carry concurrency | one leg-pair per pass | `trade-tester/scripts/carry_executor.py:322` |
| carry exit | 24h hold, reduce-only perp buyback | `trade-tester/scripts/carry_executor.py:42`, `trade-tester/scripts/carry_executor.py:230-239` |
| carry slippage guard | IOC limit at mid -/+ 1% | `trade-tester/scripts/carry_executor.py:352`, `trade-tester/scripts/carry_executor.py:364` |
| Cross-machine exposure | max 2 machines per base coin | `trade-tester/scripts/portfolio.py:29`, `trade-tester/scripts/portfolio.py:67-78` |
| Live reconciliation | fills vs journal every 60s; positions vs journal every 5 min | `trade-tester/scripts/fleet_supervisor.sh:39`, `trade-tester/scripts/ops_watchdog.sh:55`, `trade-tester/scripts/reconcile_live.py:8` |
| Kill-switch drill | monthly, skipped if HALT is real; covers both live executors | `trade-tester/scripts/ops_watchdog.sh:343-352`, `trade-tester/scripts/drill_killswitch.sh` |
| Account authority | API wallet cannot withdraw | `trade-tester/docs/deployment-runbook.md:9-11` |

Policy-level, not enforced by code:

- The GBP 5k live capital ceiling is an open owner decision
  (`trade-tester/docs/SPEC.md:176`), not a coded balance cap. The code caps per-order
  notional, not account float; the float is operator-funded
  (`trade-tester/docs/deployment-runbook.md:5-7`).
- Agent authority is a standing prompt, not a kernel boundary: scheduled agent sessions are
  told never to touch the fire path (`trade-tester/deploy/agent-standing-prompt.md:9-13`) and
  money-path files are Tier A in CODEOWNERS (`trade-tester/deploy/CODEOWNERS.md:1-6`).

Boundary weaknesses found while checking (fixed entries keep the original
finding and add the fix; the rest are open):

- FIXED (trade-tester@2781c57): carry was launched with `--execute` unconditionally and had no arm
  file (`trade-tester/scripts/fleet_supervisor.sh:38`). `fire --execute` now refuses unless
  `data/CARRY_ARMED` exists (DISARMED by default, re-read every pass; dryrun needs no arm file),
  the stage1 pattern.
- OPEN: Both executors cap per order or per pair only (`trade-tester/scripts/stage1_executor.py:39-40`,
  `trade-tester/scripts/carry_executor.py:41-43`); neither has a daily loss limit or an
  aggregate open-exposure cap in code.
- FIXED (trade-tester@328abd3): the private `HALT = "/tmp/opencode/HALT"` constant is removed. The
  one canonical kill switch is `freshness.HALT` = `data/HALT` at the repo root
  (`trade-tester/scripts/freshness.py:10-16`), used by both executors. The old test only asserted
  the constant's suffix; tests now exercise the real HALT file through `freshness.halted()` on both
  executors' fire gates.
- FIXED (trade-tester@afb4b29): the kill-switch drill now covers both live executors: carry
  `fire --execute` must refuse and name HALT, stage1's `gates()` must fail closed under HALT
  (network stubbed so only HALT can fail it), the journals are baselined so any fire row landing
  while halted fails the drill, and the drill skips when HALT is already set for real (a trap always
  clears it). Run 2026-12-10: PASS (carry_rc=1 stage1_rc=0 alive_consumers=4 new_fires=0),
  `verify_fleet` ALL GREEN (124/124).
- FIXED (trade-tester@8d96434): `trade-tester/adr/stage1_executor.py` removed. Content class:
  public code copy, no key material (gitleaks clean; it only read the runtime keyfile). History
  exposure: introduced in one commit (`3e21e4b`) and never carried a secret, so a history rewrite
  is not warranted (owner decision if the stale code copy should leave history too).

## 5. Gaps for Q5-2 (paper-trading loop)

Q5-2's gate is a full unattended session that reconciles its own ledger
(`engineering-standards/docs/QUANT-WORKSHOP-ROADMAP.md:194-196`). What is missing today:

1. **No paper broker abstraction.** Fills come from per-strategy `settle_fn` and ad hoc models
   (`trade-tester/scripts/paper_machine.py:138-190`, `trade-tester/scripts/carry_paper.py:104-130`,
   `trade-tester/scripts/maker_mvp.py:6-8`). Only `paper_quoter` models queue and partial fills
   (`trade-tester/scripts/paper_quoter.py:136-142`), and only for the Polymarket up/down book.
2. **No HL book-based fill model.** Depth is recorded (`trade-tester/scripts/depth_recorder.py:31`)
   but no paper broker consumes it; HL paper machines settle on marks, basis and funding, not on
   the live book.
3. **No unified positions and PnL ledger.** State and journals are per machine
   (`trade-tester/scripts/paper_machine.py:106`); the exposure book only tracks per-coin claims
   (`trade-tester/scripts/portfolio.py:67-78`), with no cash or equity ledger.
4. **Paper does not exercise the live order path.** Paper machines never call the order
   plumbing or the status parser (`trade-tester/scripts/stage1_executor.py:262`,
   `trade-tester/scripts/exec_util.py:44`), so paper evidence says nothing about order lifecycle,
   partials, or rejects.
5. **No session harness or report.** Machines run in supervised loops with logs under
   `/tmp/opencode` (`trade-tester/scripts/fleet_supervisor.sh:38-42`); nothing runs one bounded
   session and reconciles its ledger at the end.
6. **No fee, funding and borrow accounting contract across strategies.** Each settle function
   embeds its own PnL convention (`trade-tester/scripts/carry_paper.py:104-130`), so paper PnL is
   not comparable across families.
7. **The strategy harness is paper-only by construction.** `strategy_runner` instantiates
   `PaperMachine` directly (`trade-tester/scripts/strategy_runner.py:888-891`); there is no venue
   interface to swap a paper broker for a live one (design accepted, not implemented:
   `trade-tester/docs/decision-log.md:86`).
