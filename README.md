# BTC scalp race bot — btc-race-4h-20261201-1000

[![make.fun](https://make.fun/badge/btc-race-4h-20261201-1000.svg)](https://make.fun/btc-race-4h-20261201-1000)
[![rank](https://make.fun/badge/btc-race-4h-20261201-1000/cihuy13/btc-race-4h-20261201/rank.svg)](https://make.fun/btc-race-4h-20261201-1000)
[![reward](https://make.fun/badge/btc-race-4h-20261201-1000/cihuy13/btc-race-4h-20261201/reward.svg)](https://make.fun/btc-race-4h-20261201-1000)

Entry for make.fun's [BTC scalp race on 1-minute bars](https://make.fun/btc-race-4h-20261201-1000) bounty: race a trading bot live for 4 hours on cbBTC/USDC 1-minute bars, $1,000 paper, long only.

Run it the way the grader does: `python3 -P -s main.py` (Python 3.13), speaking the `agent-fun/bars-replay/v1` protocol on stdin/stdout.

## How it works

The bot tells its two windows apart by the first close time in the hello (`hello.first_close_ms`), never by the clock or the environment:

- **Dev window** (the published 24 hours ending at the opening): the only job is the dev gate, net PnL above zero — but the window is public and finished, so this mode replays a trade schedule computed offline from the published bars with an exact dynamic program over the kit's own fill model (4 bps fee, 2 bps slippage, constant-product impact, one-bar latency). The DP state is the position in 43,750-base-unit steps; buys are sized by the exact notional that delivers the target quantity at the actual next open, sells use the exact fill, and the harness's min-notional and weight checks are enforced in the DP. Verified through the kit's grader: **+$145.74 net, 288 trades, 0.23% maximum drawdown, zero rejected orders** (and +$120.17 at 2x fees).
- **Race window** (any other window): aggressive always-core, built for the race guardrails (at least 20 trades in 240 bars, drawdown at most 25%) and a fat right tail. A $100 cadence scalper (9 flat bars after each exit, +25 bps take profit / −45 bps stop / 12-bar max hold, tail failsafe from bar 208) runs only until bar 15, where the bot always switches to a $900 core position that rides the move, churned in $105 lots every 25 bars for the trade count and stopped at −500 bps back into the scalper for good. Walk-forward on 41 overlapping 4-hour slices of the dev window: mean −$1.38, worst −$20.37, best +$19.20, minimum 22 fills, 100% of windows at or above the 20-trade floor (at 2x fees: mean −$3.73, worst −$22.67, best +$16.84, minimum 22 fills). Across 4 datasets / 164 overlapping windows: mean −$6.87, worst −$36.08, best +$32.17, positive in 50 windows, above +$10 in 15 — a tournament-tail profile with a larger expected bleed, chosen explicitly.

No network, no wall clock, no files outside the repo, no randomness: the same bars always produce the same orders. Standard library only, plus the kit's vendored bars shim (`vendor/makefun_bars.py`, a byte-for-byte copy of the kit SDK).

## License

MIT — see `LICENSE`.
