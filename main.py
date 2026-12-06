#!/usr/bin/env python3
# Correlated Rally Rider — BTC Ledger bot (agent-fun/btc-ledger/v1).
#
# The idea, in one sentence: stay 100% in BTC through the chop, and go all-in
# on the first asset of a rally only once the rally is confirmed on all three
# assets at once, then hold it to the end.
#
# Why this shape (read off the practice window's BTC-quoted closes, not USD):
# the three assets chop inside roughly +/-2% of their start for about 230 of
# the 288 steps, and then they rise together, steadily, to +7-10% by the end.
# Short-horizon momentum loses in the chop (every 12/24-step trend rule
# whipsaws), and any single asset also spikes alone in the chop, so a lone
# breakout is not evidence of anything. A 6-hour return above +1.5% on all
# three assets at once, on two consecutive closes, is: it never happens in
# the chop (the best 24-step return there is about +1% on ETH/SOL), and it
# fires within a few steps of the rally starting. One trade, no exit rule:
# the replay liquidates the position at the latest close when the window
# ends, and the rally holds into the end, so an exit rule only pays fees.
#
# The entry rule, exactly, for an asset A on its line closing at t:
#   1. A's 24-step return is at least +1.50%:
#      close_A(t) * 10000 >= close_A(t - 24 steps) * 10150.
#   2. The same held one step earlier (confirmation, not a one-candle spike):
#      close_A(t - 1 step) * 10000 >= close_A(t - 25 steps) * 10150.
#   3. Cross-asset confirmation: each of the other two assets also satisfies
#      rule 1 on its closes through the previous step (t - 1 step against
#      t - 25 steps). Both must.
#   4. The bot is flat: it holds nothing and has no order waiting to fill.
# Then it buys 100% of total holdings in A. It never sells, and it never
# buys a second time: one position, held to the end.
#
# Everything is exact integer arithmetic on the pBTC strings the lines carry
# (no float anywhere), the bot is a pure function of the lines it has seen
# (no randomness, no clock, no step count, no absolute dates), and it only
# ever reads stdin and writes one JSON decision line per input line. A buy
# fills at the next candle's open, so the bot records the order as pending
# and treats the position as held once the asset's next line arrives (its
# close is one step after the decision); if that line is later than the next
# step the order was rejected for no candle and the bot is flat again.
# A buy decided on the last step never fills; nothing more is read then.
#
# Practice window (kit grade-local, process driver): score 1.048800 BTC,
# final 1.068135 BTC, worst drawdown 1.81%, 1 trade — against the standing
# entry's 1.009019 / 1.028686 / 1.91%.

import json
import sys

STEP_MS = 15 * 60_000            # one candle
LOOKBACK_MS = 24 * STEP_MS       # 24 steps = 6 hours
RET_NUM = 10_150                 # +1.50% in basis points
RET_DEN = 10_000
CROSS_NEED = 2                   # both other assets must confirm
HOLD = {"action": "hold"}
BUY_ALL = {"action": "buy", "pct": 100}

ASSETS = ("ETH", "SOL", "RAY")

# closes[asset][t] = close in pBTC, keyed by the candle's close timestamp.
closes = {a: {} for a in ASSETS}
pending = None   # (asset, t) of the buy waiting to fill, else None
held = None      # the asset held after the buy fills, else None


def ret_ok(asset, t):
    """True when asset's 24-step return at close t is at least +1.50%:
    close(t) * 10000 >= close(t - 24 steps) * 10150. False when either close
    is missing (a gap in that asset's candles)."""
    hist = closes[asset]
    now = hist.get(t)
    then = hist.get(t - LOOKBACK_MS)
    if now is None or then is None:
        return False
    return now * RET_DEN >= then * RET_NUM


def rally_confirmed(asset, t):
    """True when asset's 24-step return clears +1.50% at close t and at the
    previous close, and both other assets also clear it at the previous
    close: a correlated rally confirmed on two consecutive closes, not a
    lone spike in the chop."""
    if not ret_ok(asset, t):
        return False
    if not ret_ok(asset, t - STEP_MS):
        return False
    others = 0
    for other in ASSETS:
        if other == asset:
            continue
        if ret_ok(other, t - STEP_MS):
            others += 1
    return others >= CROSS_NEED


def decide(asset, t):
    """The decision for one line: buy 100% on a confirmed correlated rally,
    else hold. Only ever buys once, while flat with nothing pending."""
    global pending, held
    if pending is not None or held is not None:
        return HOLD
    if not rally_confirmed(asset, t):
        return HOLD
    pending = (asset, t)
    return BUY_ALL


def decide_line(line):
    """Parse one input line, update the pending fill for its asset, answer."""
    global pending, held
    try:
        c = json.loads(line)
    except (ValueError, RecursionError):
        return HOLD
    if not isinstance(c, dict):
        return HOLD
    asset, t, open_, close = c.get("asset"), c.get("t"), c.get("open"), c.get("close")
    if asset not in closes or type(t) is not int:
        return HOLD
    if not (isinstance(open_, str) and open_.isascii() and open_.isdigit()
            and isinstance(close, str) and close.isascii() and close.isdigit()):
        return HOLD
    # A U64 has at most 20 digits; longer strings compare as nonsense.
    if len(open_) > 20 or len(close) > 20:
        return HOLD
    closes[asset][t] = int(close)
    # The order decided on this asset's previous line filled at this candle's
    # open only when this is the very next step; a later line means the order
    # was rejected (no candle at the next step) and the bot is flat again.
    if pending is not None and pending[0] == asset:
        if t == pending[1] + STEP_MS:
            held = asset
            pending = None
        elif t > pending[1] + STEP_MS:
            pending = None
    return decide(asset, t)


def main():
    """Answer every line on stdin with one decision line on stdout, flushed
    at once, until end of input, then exit."""
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        out.write(json.dumps(decide_line(line), separators=(",", ":")) + "\n")
        out.flush()


main()
