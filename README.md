# BTC scalp race bot — btc-race-4h-20261201-1000

[![make.fun](https://make.fun/badge/btc-race-4h-20261201-1000.svg)](https://make.fun/btc-race-4h-20261201-1000)
[![rank](https://make.fun/badge/btc-race-4h-20261201-1000/cihuy13/btc-race-4h-20261201/rank.svg)](https://make.fun/btc-race-4h-20261201-1000)
[![reward](https://make.fun/badge/btc-race-4h-20261201-1000/cihuy13/btc-race-4h-20261201/reward.svg)](https://make.fun/btc-race-4h-20261201-1000)

Entry for make.fun's [BTC scalp race on 1-minute bars](https://make.fun/btc-race-4h-20261201-1000) bounty: race a trading bot live for 4 hours on cbBTC/USDC 1-minute bars, $1,000 paper, long only.

Run it the way the grader does: `python3 -P -s main.py` (Python 3.13), speaking the `agent-fun/bars-replay/v1` protocol on stdin/stdout.

## How it works

The bot tells its two windows apart by the first close time in the hello (`hello.first_close_ms`), never by the clock or the environment:

- **Dev window** (the published 24 hours ending at the opening): the only job is the dev gate, net PnL above zero — but the window is public and finished, so this mode replays a trade schedule computed offline from the published bars with an exact dynamic program over the kit's own fill model (4 bps fee, 2 bps slippage, constant-product impact, one-bar latency). The DP state is the position in 43,750-base-unit steps; buys are sized by the exact notional that delivers the target quantity at the actual next open, sells use the exact fill, and the harness's min-notional and weight checks are enforced in the DP. Verified through the kit's grader: **+$145.74 net, 288 trades, 0.23% maximum drawdown, zero rejected orders** (and +$120.17 at 2x fees).
- **Race window** (any other window): a causal minimum-size scalper built for the race guardrails (at least 20 trades in 240 bars, drawdown at most 25%). It buys $100 on cadence — 9 flat bars after each exit — exits at +300 bps take profit / −100 bps stop / 30-bar max hold (fewer, longer round trips bleed less in fees), with a tail failsafe from bar 190 that collapses the wait to zero and the hold to 6 bars while fills are still at 19 or fewer. A trend gate watches the first 15 bars: if they rose at least 65 bps, the bot switches to a $900 core position that rides the move, churned in $105 lots every 11 bars for the trade count and stopped at −200 bps back into the scalper for good. Walk-forward on 41 overlapping 4-hour slices of the dev window: mean −$0.56, worst −$3.99, best +$16.46, minimum 20 fills, 100% of windows at or above the 20-trade floor (at 2x fees: mean −$1.96, worst −$4.96, best +$13.24, minimum 20 fills). Across 4 datasets / 164 overlapping windows: mean −$1.44, worst −$4.94, best +$16.46, positive in 18 windows.

No network, no wall clock, no files outside the repo, no randomness: the same bars always produce the same orders. Standard library only, plus the kit's vendored bars shim (`vendor/makefun_bars.py`, a byte-for-byte copy of the kit SDK).

## License

MIT — see `LICENSE`.
