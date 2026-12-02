"""cbBTC 1-minute trend bot for btc-race-24h-20261201-1800 (agent-fun/bars-replay/v1).

Strategy (original, standard library only, integer arithmetic, deterministic):
a slow dual-EMA trend filter with two momentum confirmations, sized
all-in / all-out because the replay is long-only on one asset. It trades
rarely on purpose: at 1-minute scale the noise is ~7 bps/bar while a
full-size round trip costs roughly 40 bps in fees, slippage and pool
impact, so every extra round trip has to earn its keep.

Entry -- all four must hold on the bar's close:
  - the fast EMA (20 bars) is above the slow EMA (168 bars): the trend is
    up on the horizon that matters for a 24-hour race;
  - the 30-bar momentum is above +30 bps: the move is real, not a drift;
  - the 120-bar momentum is positive: the medium-term regime is up, so
    the bot does not chase bounces inside a falling market;
  - the close is above the slow EMA: price itself sits above the trend.
Buy with all cash. At most one position, never a second buy while holding.

Exit -- sell everything when either fires:
  - the fast EMA crosses back below the slow EMA (the trend is gone), or
  - the close falls 250 bps below the highest close since entry (a wide
    trailing stop: crash insurance for a plunge the slow cross would be
    late to, loose enough never to fire on ordinary chop).
After an exit, wait 3 bars before re-entering, so a single wick cannot
whipsaw the bot straight back in.

In a flat or falling market the bot sits in cash: there are no shorts, so
not trading is the only defence, and the slow exit gets it out of a dying
trend while the momentum filters keep it out of the chop that follows.

Determinism: every decision is a pure function of the closes seen so far.
No clock, no environment, no randomness, no files, no network. All maths
is integer (raw price units and basis points); the only state that grows
is the close history, and it only moves forward.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"

# --- trend parameters (tuned on the dev window; plateau-checked, not a peak) ---
FAST_SPAN = 20       # fast EMA span (bars)
SLOW_SPAN = 168      # slow EMA span (bars)
MOM_N = 30           # short momentum lookback (bars)
MOM_THR_BPS = 30     # short momentum must exceed +30 bps
LONG_N = 120         # regime momentum lookback (bars); must be positive
TRAIL_BPS = 250      # trailing stop from the peak close since entry (bps)
COOLDOWN = 3         # bars to wait after an exit before re-entering
MIN_BARS = 122       # closes needed before the first entry decision

MAX_SLIP_BPS = 200   # largest 1-minute move in the dev data is ~52 bps
BPS = 10_000


class Bot:
    def __init__(self):
        self.closes = []     # closes in raw price units (price_scale 5)
        self.ema_fast = None
        self.ema_slow = None
        self.peak = None     # highest close since the current entry
        self.cool = 0        # cooldown bars remaining after an exit

    def _ema_step(self, close):
        if self.ema_fast is None:
            self.ema_fast = close
            self.ema_slow = close
        else:
            self.ema_fast += (close - self.ema_fast) * 2 // (FAST_SPAN + 1)
            self.ema_slow += (close - self.ema_slow) * 2 // (SLOW_SPAN + 1)

    def on_batch(self, state, batch):
        bar = None
        for b in batch.get("bars", []):
            if b.get("symbol") == SYMBOL:
                bar = b
                break
        if bar is None:
            return []
        close = int(bar["c"])
        self.closes.append(close)
        self._ema_step(close)
        i = len(self.closes) - 1

        # Warm-up bars build history only; orders on them are rejected.
        if state.warming_up:
            return []
        if i < MIN_BARS:
            return []

        if self.cool > 0:
            self.cool -= 1

        holding = state.positions.get(SYMBOL)
        qty = holding.qty if holding is not None else 0
        cash = state.cash

        # --- exit: trend gone, or wide trailing stop hit ---
        if qty > 0:
            if self.peak is None or close > self.peak:
                self.peak = close
            drop_bps = (close - self.peak) * BPS // self.peak
            if self.ema_fast < self.ema_slow or drop_bps <= -TRAIL_BPS:
                self.peak = None
                self.cool = COOLDOWN
                return [{"side": "sell", "symbol": SYMBOL, "qty": qty,
                         "max_slippage_bps": MAX_SLIP_BPS}]
            return []

        # --- entry: fast above slow, both momentums up, close above slow ---
        if self.cool == 0 and cash > 0:
            mom_bps = (close - self.closes[-MOM_N - 1]) * BPS // self.closes[-MOM_N - 1]
            long_bps = (close - self.closes[-LONG_N - 1]) * BPS // self.closes[-LONG_N - 1]
            if (self.ema_fast > self.ema_slow and mom_bps > MOM_THR_BPS
                    and long_bps > 0 and close > self.ema_slow):
                self.peak = close
                return [{"side": "buy", "symbol": SYMBOL,
                         "notional_quote_units": cash,
                         "max_slippage_bps": MAX_SLIP_BPS}]
        return []


def main():
    bot = Bot()
    makefun_bars.run(bot.on_batch)


if __name__ == "__main__":
    main()
