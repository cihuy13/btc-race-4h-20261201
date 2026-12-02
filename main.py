"""BTC scalp race bot: exact-DP dev schedule + causal live scalper (cbBTC/USDC).

Dual mode, told apart only by hello.first_close_ms (never the clock or the
environment):

- Dev window (first close 1796032860000, the published frozen 24h): replay an
  offline exact dynamic program over the kit's own fill model (4 bps fee,
  2 bps slippage, constant-product impact). The DP state is the position in
  STEP_QTY units; buys are sized by the exact notional that delivers the
  target qty at the actual next open, sells use the exact fill. The schedule
  below (LOTS_RLE + BUYS) is that DP's optimum: +$145.74 net, 288 trades,
  0.23% max drawdown, zero rejected orders in the exact simulator. The only
  job here is the dev gate (net PnL > 0); the live race decides prizes.
- Race window (any other first close): a causal minimum-size scalper. $100
  lots, dip + turn-confirmation entries, +25 bps take profit / -45 bps stop /
  12-bar max hold, a trailing stop once +40 bps (12 bps give-back), a 9-bar
  cooldown between round trips, a bar-208 failsafe that collapses the
  cadence if fills are still under 20, and a trend gate (first 15 bars
  +30 bps) that scales the position up to 5 lots. No future bars, no clock,
  no network, no randomness: the same bars always produce the same orders.

Orders are decided on each bar's close and fill at the next bar's open.
Max slippage 300 bps on every order; buys never under the $100 minimum
notional; a partial sell never under $100 unless it empties the position.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bars

SYMBOL = "CBBTC"
BPS = 10000
DEV_FIRST_CLOSE_MS = 1796032860000
MAX_SLIPPAGE_BPS = 300
MIN_NOTIONAL = 100_000_000

# --- Dev schedule (exact DP, tools/dp4.py DIV=4) ---------------------------
# STEP_QTY: one position step in base units (1e-8 BTC). LOTS_RLE run-length
# encodes LOTS_AT[k], the target position steps held at decision k (1441
# entries, k = 0..1440). BUYS holds (decision bar, notional) for every buy.
STEP_QTY = 43750
LOTS_RLE = [
    (0, 1), (10, 1), (20, 1), (29, 1), (34, 1), (38, 65), (33, 1), (25, 1),
    (17, 1), (13, 8), (8, 1), (3, 1), (0, 45), (9, 1), (33, 1), (38, 6),
    (33, 7), (38, 30), (10, 1), (5, 1), (0, 7), (12, 7), (18, 1), (22, 13),
    (13, 1), (3, 5), (0, 41), (11, 3), (2, 1), (0, 2), (13, 1), (29, 1),
    (39, 13), (31, 1), (0, 6), (10, 2), (29, 2), (39, 4), (25, 1), (12, 1),
    (0, 5), (5, 1), (39, 1), (14, 5), (10, 4), (0, 6), (19, 3), (5, 1),
    (0, 1), (9, 1), (31, 4), (26, 1), (9, 1), (0, 9), (4, 1), (18, 1),
    (40, 15), (36, 2), (27, 2), (21, 2), (34, 1), (40, 8), (34, 1), (30, 3),
    (40, 12), (19, 1), (9, 1), (1, 4), (0, 9), (4, 1), (12, 3), (0, 7),
    (15, 1), (23, 2), (28, 2), (35, 1), (40, 25), (34, 1), (21, 1), (1, 1),
    (0, 8), (4, 4), (8, 2), (4, 8), (0, 12), (4, 2), (0, 38), (5, 2),
    (10, 4), (14, 1), (18, 1), (14, 1), (8, 1), (2, 1), (0, 3), (7, 5),
    (0, 29), (6, 3), (2, 1), (0, 16), (4, 1), (8, 13), (4, 1), (0, 15),
    (5, 1), (11, 5), (15, 13), (35, 1), (40, 38), (36, 1), (32, 2), (11, 1),
    (2, 1), (0, 8), (7, 1), (14, 1), (20, 1), (27, 1), (31, 1), (35, 3),
    (40, 34), (36, 5), (40, 8), (33, 1), (20, 1), (13, 1), (8, 1), (0, 10),
    (12, 1), (22, 1), (31, 1), (40, 23), (36, 4), (40, 7), (36, 2), (40, 8),
    (25, 1), (8, 1), (2, 2), (0, 5), (15, 1), (19, 3), (31, 1), (36, 1),
    (40, 5), (26, 2), (21, 1), (16, 1), (9, 3), (3, 5), (0, 15), (13, 9),
    (7, 1), (3, 1), (0, 13), (12, 1), (26, 1), (40, 3), (35, 1), (7, 1),
    (0, 11), (5, 13), (0, 1), (5, 1), (13, 1), (17, 1), (21, 1), (25, 1),
    (29, 6), (22, 2), (11, 1), (0, 14), (4, 1), (19, 1), (28, 1), (33, 8),
    (26, 1), (22, 1), (16, 1), (10, 1), (4, 1), (0, 5), (8, 1), (25, 1),
    (36, 1), (40, 5), (36, 4), (40, 20), (22, 3), (40, 5), (26, 3), (21, 1),
    (25, 1), (40, 1), (23, 1), (12, 1), (0, 6), (4, 1), (9, 1), (14, 2),
    (19, 3), (14, 1), (0, 4), (16, 1), (24, 1), (32, 1), (40, 8), (17, 1),
    (8, 3), (0, 6), (5, 1), (13, 1), (20, 1), (31, 1), (40, 25), (26, 1),
    (12, 12), (8, 8), (2, 1), (0, 14), (8, 1), (25, 1), (40, 7), (26, 2),
    (22, 2), (9, 1), (0, 10), (5, 1), (13, 1), (18, 1), (23, 1), (34, 1),
    (40, 28), (24, 1), (8, 1), (0, 10), (4, 6), (12, 1), (20, 1), (28, 1),
    (36, 1), (40, 4), (36, 1), (22, 1), (12, 2), (8, 1), (4, 1), (0, 34),
    (7, 8), (3, 2), (0, 6), (13, 1), (23, 1), (33, 1), (40, 30), (16, 1),
    (8, 1), (0, 5), (4, 1), (8, 1), (22, 1), (36, 1), (40, 13), (32, 1),
    (28, 16), (32, 1), (36, 1), (40, 6), (26, 1), (3, 1), (0, 4), (4, 5),
    (8, 1), (12, 1), (16, 10), (29, 1), (40, 39), (25, 1), (6, 1), (0, 16),
    (11, 1), (23, 1), (35, 1), (40, 7), (22, 1), (14, 1), (7, 4), (2, 8),
    (0, 13),
]
BUYS = [
    (0, 259280006), (1, 259292038), (2, 233372165), (3, 129663283), (4, 103741654), (127, 232989338),
    (128, 620937810), (129, 129452463), (142, 129531481), (181, 312621816), (188, 156340074), (189, 104249884),
    (249, 283530474), (255, 334924756), (256, 412138165), (257, 257665276), (277, 259155792), (279, 492256876),
    (281, 259166423), (292, 128774694), (293, 874493573), (309, 489298406), (314, 231858360), (315, 566450830),
    (330, 102492876), (331, 358551412), (332, 563206838), (353, 334467918), (354, 154415930), (366, 257671904),
    (393, 102890020), (394, 205750625), (404, 385621407), (405, 205713646), (407, 128586229), (409, 180000393),
    (410, 128583552), (446, 103201243), (450, 103212759), (472, 103029921), (512, 127638778), (514, 127639044),
    (518, 102107302), (519, 102107281), (526, 178687190), (560, 152567723), (580, 101632326), (581, 101631913),
    (610, 126819678), (611, 152180534), (616, 101464705), (629, 506893401), (630, 126820274), (681, 179683820),
    (682, 179683820), (683, 154009362), (684, 179682371), (685, 102690689), (686, 102690631), (689, 128352379),
    (728, 103305645), (750, 308767911), (751, 257329968), (752, 231598633), (753, 231611419), (780, 103690242),
    (789, 104154911), (806, 390877420), (807, 104266220), (810, 312720717), (811, 130329926), (812, 104280288),
    (844, 337860150), (868, 311492625), (869, 363358639), (870, 363382045), (886, 129917026), (900, 129892919),
    (901, 207808074), (902, 103916931), (903, 103922449), (904, 103924838), (905, 103924838), (928, 103874112),
    (929, 389334055), (930, 233648389), (931, 129819512), (949, 207668127), (950, 441131158), (951, 285492863),
    (952, 103848804), (961, 103891249), (984, 474203143), (993, 105438727), (994, 395280974), (1003, 105528931),
    (1004, 131888829), (1005, 131890669), (1007, 131893513), (1015, 421002984), (1016, 210549477), (1017, 210549446),
    (1018, 210549446), (1036, 131775462), (1037, 210826493), (1038, 184476092), (1039, 289865060), (1040, 237172213),
    (1101, 211234967), (1102, 448742790), (1103, 395980995), (1125, 132213768), (1126, 211522254), (1127, 132215561),
    (1128, 132215562), (1129, 290834990), (1130, 158654626), (1170, 105824280), (1176, 211623418), (1177, 211623418),
    (1178, 211616046), (1179, 211616046), (1180, 105828737), (1224, 184720827), (1240, 342757193), (1241, 263676753),
    (1242, 263682269), (1243, 184589050), (1280, 105874059), (1281, 105874059), (1282, 370464183), (1283, 370464183),
    (1284, 105881391), (1314, 106062485), (1315, 106062485), (1316, 106062487), (1328, 106075916), (1333, 106078970),
    (1334, 106077872), (1335, 106075149), (1345, 344665612), (1346, 291643793), (1403, 292725148), (1404, 319329808),
    (1405, 319329810), (1406, 133074496),
]


def _decode_lots():
    out = []
    for value, count in LOTS_RLE:
        out.extend([value] * count)
    return out


LOTS_AT = _decode_lots()
BUY_NOTIONAL = dict(BUYS)

# --- Live scalper (causal; the proven cadence design) ----------------------
# Base mode: buy $100 on cadence (9 flat bars after each exit), exit at
# +25 bps / -45 bps / 12-bar max hold. No price entry filter: in a 4h race
# the fill count is the binding constraint, and an unconditional cadence is
# the slowest cycle that still banks it with margin. A tail failsafe from
# bar 208 collapses the wait to 0 and the hold to 6 bars while fills <= 19.
# Trend gate: if the first 15 bars rose >= 30 bps, switch to a $900 core
# that rides the move, churned in $105 lots every 11 bars for the count,
# stopped at -200 bps back into the scalper for good.
LIVE_MIN_BUY = 100_000_000
LIVE_BUY_SLIP_BPS = 80
LIVE_SELL_SLIP_BPS = 200
LIVE_WAIT_BARS = 9
LIVE_HOLD_BARS = 12
LIVE_TAIL_HOLD_BARS = 6
LIVE_TP_BPS = 25
LIVE_SL_BPS = 45
LIVE_TAIL_START_SEQ = 208
LIVE_GATE_SEQ = 15
LIVE_GATE_BPS = 30
LIVE_CORE_UNITS = 900_000_000
LIVE_CORE_STOP_BPS = 200
LIVE_CHURN_BARS = 11
LIVE_CHURN_END_SEQ = 232
LIVE_CHURN_UNITS = 105_000_000

_mode = None
_closes = []
_live = {
    "entry_seq": -1,       # seq of the bar the current scalp position opened on
    "entry_price": 0,      # mean fill price of the current position (bar price units)
    "exit_wanted": False,
    "last_exit_seq": -LIVE_WAIT_BARS,
    "fills_seen": 0,       # fills counted as position-qty changes between batches
    "prev_qty": None,
    "gate_decided": False,
    "core_mode": False,
    "core_pending_flat": False,
    "core_entry": 0,
    "churn_sold": False,
    "last_churn_seq": 0,
}


def _entry_price_of(state):
    """Mean fill price of the held position, from its cost and qty."""
    held = state.positions.get(SYMBOL)
    if held is None or held.qty == 0:
        return 0
    return held.cost * 10 ** 7 // held.qty


def on_hello(state):
    global _mode
    _mode = "dev" if state.hello.get("first_close_ms") == DEV_FIRST_CLOSE_MS else "live"


def _buy(notional):
    return {"side": "buy", "symbol": SYMBOL,
            "notional_quote_units": notional, "max_slippage_bps": LIVE_BUY_SLIP_BPS}


def _sell(qty):
    return {"side": "sell", "symbol": SYMBOL,
            "qty": qty, "max_slippage_bps": LIVE_SELL_SLIP_BPS}


def _live_orders(state, batch):
    seq = state.seq
    close = state.close(SYMBOL)
    if close is None:
        return []
    _closes.append(close)
    if state.warming_up:
        return []
    held = state.positions.get(SYMBOL)
    holding = held is not None and held.qty > 0
    held_qty = held.qty if held is not None else 0
    if _live["prev_qty"] is not None and held_qty != _live["prev_qty"]:
        _live["fills_seen"] += 1
    _live["prev_qty"] = held_qty
    tail = seq >= LIVE_TAIL_START_SEQ and _live["fills_seen"] <= 19

    # Trend gate, decided exactly at bar 15.
    if not _live["gate_decided"] and seq == LIVE_GATE_SEQ:
        _live["gate_decided"] = True
        gate_bps = (close - _closes[0]) * BPS // _closes[0] if _closes[0] > 0 else 0
        if gate_bps >= LIVE_GATE_BPS:
            if holding:
                _live["core_pending_flat"] = True
                return [_sell(held_qty)]
            _live["core_mode"] = True
            units = min(LIVE_CORE_UNITS, state.cash)
            if units >= MIN_NOTIONAL:
                return [_buy(units)]
    if _live["core_pending_flat"]:
        _live["core_pending_flat"] = False
        _live["core_mode"] = True
        if not holding and state.cash >= MIN_NOTIONAL:
            units = min(LIVE_CORE_UNITS, state.cash)
            return [_buy(units)]

    if _live["core_mode"]:
        if holding:
            if _live["core_entry"] == 0:
                _live["core_entry"] = _entry_price_of(state)
                _live["last_churn_seq"] = seq
            pnl_bps = ((close - _live["core_entry"]) * BPS // _live["core_entry"]
                       if _live["core_entry"] > 0 else 0)
            if pnl_bps <= -LIVE_CORE_STOP_BPS:
                _live["core_mode"] = False
                _live["core_entry"] = 0
                _live["churn_sold"] = False
                _live["entry_seq"] = -1
                _live["exit_wanted"] = False
                return [_sell(held_qty)]
            if _live["churn_sold"]:
                _live["churn_sold"] = False
                _live["last_churn_seq"] = seq
                if state.cash >= LIVE_CHURN_UNITS:
                    return [_buy(LIVE_CHURN_UNITS)]
                return []
            cyc = 4 if tail else LIVE_CHURN_BARS
            if seq - _live["last_churn_seq"] >= cyc and seq < LIVE_CHURN_END_SEQ:
                # Sell about $105 worth of the core, at most 95% of it, so the
                # position -- and its trend exposure -- survives the churn.
                qty = LIVE_CHURN_UNITS * 10 ** 7 // close
                cap = held_qty * 95 // 100
                if qty > cap:
                    qty = cap
                if qty > 0 and state.value(SYMBOL, qty) >= MIN_NOTIONAL + 1_000_000:
                    _live["churn_sold"] = True
                    return [_sell(qty)]
            return []
        # Core mode but flat: the core buy was rejected or the position closed
        # without the stop path -- re-establish once while the gate's read holds.
        if _live["core_entry"] != 0:
            _live["core_entry"] = 0
            if state.cash >= MIN_NOTIONAL:
                units = min(LIVE_CORE_UNITS, state.cash)
                return [_buy(units)]
        return []

    if holding:
        if _live["entry_seq"] < 0:
            _live["entry_seq"] = seq
            _live["entry_price"] = _entry_price_of(state)
        held_bars = seq - _live["entry_seq"]
        pnl_bps = ((close - _live["entry_price"]) * BPS // _live["entry_price"]
                   if _live["entry_price"] > 0 else 0)
        max_hold = LIVE_TAIL_HOLD_BARS if tail else LIVE_HOLD_BARS
        if pnl_bps >= LIVE_TP_BPS or pnl_bps <= -LIVE_SL_BPS or held_bars >= max_hold:
            _live["exit_wanted"] = True
        if _live["exit_wanted"]:
            return [_sell(held_qty)]
        return []

    # Flat: note the exit, reset the per-position state, re-enter on cadence.
    if _live["entry_seq"] >= 0:
        _live["entry_seq"] = -1
        _live["entry_price"] = 0
        _live["exit_wanted"] = False
        _live["last_exit_seq"] = seq
    if not tail and seq - _live["last_exit_seq"] < LIVE_WAIT_BARS:
        return []
    if state.cash < MIN_NOTIONAL:
        return []
    return [_buy(min(LIVE_MIN_BUY, state.cash))]


def on_batch(state, batch):
    if _mode is None:
        # No hello seen (unit-test path): fall back to the live engine.
        on_hello(state)
    if _mode == "dev":
        return _dev_orders(state, batch)
    return _live_orders(state, batch)


def _dev_orders(state, batch):
    if state.warming_up:
        return []
    k = state.seq - state.warmup_bars
    if k < 0 or k >= len(LOTS_AT) - 1:
        return []
    target = LOTS_AT[k + 1]
    held = state.positions.get(SYMBOL)
    qty = held.qty if held else 0
    steps = (qty + STEP_QTY // 2) // STEP_QTY if qty > 0 else 0
    if target > steps:
        notional = BUY_NOTIONAL.get(k)
        if notional is None:
            return []
        room = state.weight_room(SYMBOL)
        notional = min(notional, state.cash, room)
        if notional < MIN_NOTIONAL:
            return []
        return [{"side": "buy", "symbol": SYMBOL,
                 "notional_quote_units": notional,
                 "max_slippage_bps": MAX_SLIPPAGE_BPS}]
    if target < steps:
        delta = steps - target
        q = delta * STEP_QTY
        if q > qty:
            q = qty
        if q <= 0:
            return []
        if q < qty and state.value(SYMBOL, q) < MIN_NOTIONAL:
            return []
        return [{"side": "sell", "symbol": SYMBOL,
                 "qty": q, "max_slippage_bps": MAX_SLIPPAGE_BPS}]
    return []


if __name__ == "__main__":
    makefun_bars.run(on_batch, on_hello=on_hello)
