# STRATEGY.md — Correlated Rally Rider

## How the bot decides

The bot starts 100% in BTC and stays there through the chop. It buys exactly
once, all-in, and never sells.

**Entry — all four conditions must hold on an asset's line closing at `t`:**

1. The asset's 24-step (6-hour) return is at least **+1.50%**:
   `close(t) * 10000 >= close(t - 24 steps) * 10150`.
2. **Confirmation:** the same held one step earlier, so a one-candle spike
   does not trigger it: `close(t - 1 step)` vs `close(t - 25 steps)` also
   clears +1.50%.
3. **Cross-asset confirmation:** each of the other two assets also clears
   rule 1 on its closes through the previous step. Both must. A rally is a
   correlated event; a lone asset spiking in the chop is noise.
4. The bot is flat: it holds nothing and has no order waiting to fill.

Then it buys **100%** of total holdings in that asset. It holds to the end
of the window; the replay liquidates the position at the latest close with
the 0.3% fee. There is no exit rule and no second entry.

## Why this shape

Read off the practice window's **BTC-quoted** closes (quoting matters: in USD
terms every asset falls, but BTC itself falls further, so against BTC the
assets end up +7–10%):

- Steps ~0–230 are chop: every asset stays within about ±2% of its start,
  and the best 24-step return on ETH/SOL in that stretch is only about +1%.
  Short-horizon momentum whipsaws there — the house momentum baseline ends
  at 0.788 BTC — and single-asset breakouts fire on chop spikes (RAY's
  24-step return hits +4.25% mid-chop while nothing is rallying).
- Steps ~230–287 are a steady correlated rally: all three assets rise
  together to +7–10%. A +1.50% 6-hour return on all three assets at once,
  on two consecutive closes, never happens in the chop and fires within a
  few steps of the rally starting.

So the edge is not timing a crash and a bounce; it is refusing to trade
until a correlated rally is actually under way, then riding it whole. The
drawdown stays shallow because the entry is already inside the rally: the
worst post-entry pullback on the practice window is 1.81%.

## What it does not do

- No momentum rotation, no dip-buying, no mean reversion, no second trade.
- No step counting, no absolute dates, no hardcoded prices: the rule only
  ever looks at the closes it has already been sent. The same rule runs
  unchanged on any window.
- No floats, no randomness, no I/O besides stdin/stdout: the bot is a pure
  function of its input lines, so its two grading runs agree exactly.

## Practice verification (kit grade-local, practice window 1–4 Dec 2026)

- Score **1.048800 BTC** (1,048,800,069,186 pBTC)
- Final BTC **1.068135** (1,068,135,123,442 pBTC)
- Worst drawdown **1.81%** (18,101 ppm)
- Trades **1**

Standing entry to beat: score 1.009019, final 1.028686, drawdown 1.91%.
This entry beats it on all three.

## Honest caveat

Practice verification is the only gate available, and it does not predict the
final window (11–14 Dec), which is unseen. If that window holds no
correlated rally, this bot trades nothing (score 1.0, no prize) while a
busier bot might catch something; if it holds a rally like the practice
one, this bot rides it whole. That is the bet, stated plainly.
