"""Deterministic core satellite bot for the Stocks Race 24h competition.

The core captures slow positive drift by buying one 20% of equity slice in
each symbol after 60 minutes and holding those positions to harness
settlement. Tiny $5 tactical legs trade dips of at least 50 bps from a
30-bar high, exiting at +80 bps, -60 bps, or after 120 bars. The tactical
legs are small because every round trip pays fees, slippage, and pool
impact; the core supplies drift exposure while the tactical sleeve provides
trade count for the 20-trade guardrail. All decisions use only replay input,
fixed symbol order, and integer money amounts, so runs are deterministic.
"""

import os
import sys
from collections import deque

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOLS = ("NVDAX", "QQQX", "SPYX", "TSLAX")


class SymbolState:
    def __init__(self):
        self.closes = deque(maxlen=30)
        self.core_qty = None
        self.core_sent = False
        self.tac_qty = 0
        self.tac_entry = None
        self.tac_age = 0
        self.tac_cooldown = 0
        self.tac_pending = False
        self.tac_exit_pending = False


STATES = {symbol: SymbolState() for symbol in SYMBOLS}


def _aggregate_qty(state, symbol):
    position = state.positions.get(symbol)
    return 0 if position is None else int(position.qty)


def _core_notional(state, symbol):
    minimum = int(state.hello.get("caps", {}).get("min_notional_quote_units", 1_000_000))
    amount = state.equity * 2000 // 10000
    room = state.weight_room(symbol)
    if amount > room:
        amount = room
    if amount > state.cash:
        amount = state.cash
    return amount if amount >= minimum else 0


def _tactical_allowed(state, symbol):
    amount = 5_000_000
    minimum = int(state.hello.get("caps", {}).get("min_notional_quote_units", 1_000_000))
    if amount < minimum or amount > state.weight_room(symbol) or amount > state.cash:
        return 0
    return amount


def on_batch(state, batch):
    orders = []
    bars_by_symbol = {bar["symbol"]: bar for bar in batch["bars"]}

    for symbol in SYMBOLS:
        ss = STATES[symbol]
        bar = bars_by_symbol.get(symbol)
        if bar is None:
            continue
        close = int(bar["c"])
        aggregate_qty = _aggregate_qty(state, symbol)

        if ss.core_qty is None and aggregate_qty > 0:
            ss.core_qty = aggregate_qty
            ss.tac_qty = 0
            ss.tac_pending = False
        elif ss.core_qty is not None:
            if ss.tac_pending and aggregate_qty > ss.core_qty:
                ss.tac_qty = aggregate_qty - ss.core_qty
                ss.tac_entry = int(bar["o"])
                ss.tac_age = 0
                ss.tac_pending = False
            elif ss.tac_exit_pending and aggregate_qty <= ss.core_qty:
                ss.tac_qty = 0
                ss.tac_entry = None
                ss.tac_age = 0
                ss.tac_exit_pending = False
            else:
                ss.tac_qty = max(0, aggregate_qty - ss.core_qty)

        if ss.tac_cooldown > 0:
            ss.tac_cooldown -= 1
        if ss.tac_qty > 0 and ss.tac_entry is not None:
            ss.tac_age += 1

        old_high = max(ss.closes) if ss.closes else None
        ss.closes.append(close)

        if state.warming_up or state.seq < 60:
            continue

        if state.seq == 60 and not ss.core_sent:
            notional = _core_notional(state, symbol)
            if notional:
                orders.append({"side": "buy", "symbol": symbol,
                               "notional_quote_units": int(notional),
                               "max_slippage_bps": 100})
                ss.core_sent = True
            continue

        if state.seq < 61 or ss.core_qty is None:
            continue

        if ss.tac_qty > 0 and ss.tac_entry is not None and not ss.tac_exit_pending:
            gain_bps = (close - ss.tac_entry) * 10000 / ss.tac_entry
            if gain_bps >= 80 or gain_bps <= -60 or ss.tac_age >= 120:
                orders.append({"side": "sell", "symbol": symbol,
                               "qty": int(ss.tac_qty), "max_slippage_bps": 100})
                ss.tac_exit_pending = True
                ss.tac_cooldown = 5
        elif (old_high is not None and ss.tac_qty == 0 and not ss.tac_pending and
              not ss.tac_exit_pending and ss.tac_cooldown == 0 and
              close * 10000 <= old_high * 9950):
            notional = _tactical_allowed(state, symbol)
            if notional:
                orders.append({"side": "buy", "symbol": symbol,
                               "notional_quote_units": int(notional),
                               "max_slippage_bps": 100})
                ss.tac_pending = True
        if len(orders) >= 4:
            break
    return orders


makefun_bars.run(on_batch)
