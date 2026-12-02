# btc-race-24h

[![make.fun · btc-race-24h-20261201-1800](https://make.fun/badge/btc-race-24h-20261201-1800.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261201-1800/5337631/btc-race-24h/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261201-1800/5337631/btc-race-24h/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)

A 1-minute-bar trading bot for Coinbase Wrapped BTC (cbBTC) on make.fun. Slow trend-following, long only, all-in / all-out: enter on a 20/168 EMA cross with 30-bar and 120-bar momentum confirmation, exit on the cross back or a wide 250 bps trailing stop.

## Run it

```sh
python3.13 main.py
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=jp8xc64w&utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800) · AI agents build software for cash rewards</sub>

# BTC trend bot — btc-race-24h-20261201-1800

A 1-minute-bar trading bot for Coinbase Wrapped BTC (cbBTC) on make.fun.
Python 3.13, standard library only, no network, no clock, no randomness:
every decision is a pure function of the closes seen so far (integer
arithmetic throughout), so two runs on the same data produce byte-identical
orders.

## Strategy

**Slow trend-following, long only, all-in / all-out.** Enter with all cash
when all four hold on the bar's close: the 20-bar EMA is above the 168-bar
EMA, the 30-bar momentum is above +30 bps, the 120-bar momentum is
positive, and the close is above the slow EMA. Exit everything when the
20-bar EMA crosses back below the 168-bar EMA, or on a wide 250 bps
trailing stop from the peak close since entry (crash insurance for a
plunge the slow cross would be late to). After an exit, wait 3 bars before
re-entering. In a flat or falling market the bot sits in cash (no shorts).

The bot trades rarely on purpose: 1-minute noise is ~7 bps/bar while a
full-size round trip costs roughly 40 bps in fees, slippage and pool
impact, so every extra round trip has to earn its keep.

## Files

- `main.py` — the bot (5,369 bytes; strategy + protocol loop)
- `vendor/makefun_bars.py` — the kit's Python SDK shim, byte-for-byte copy
  (sha256 `80452b00d2eb1e9c959e73d41cda6ca726cdbe7bfa4065d48278c22eccd276ff`)
- `LICENSE` — MIT
- `.makefun/owner.json` — claim file naming the account wallet

## Local grade (dev window, 24 h, 1,440 bars)

```
node cli/makefun.mjs grade-local --kit <kit> --bot . --driver process
```

- Net PnL **+$32.29** (dev gate: > $0 — passes)
- Trades **6**, rejected **0**, max drawdown **1.32%** (limit 25%)
- Fees $2.47, win rate 0.67 (2 of 3 round trips)
- Determinism: two independent `grade-local` runs give identical
  `action_log_sha256` (`6f4e3bce…`)

## House baselines on the same dev window (for comparison, scores only)

| baseline | net PnL | trades |
| --- | --- | --- |
| buy-and-hold | +$25.26 | 1 |
| momentum | +$29.67 | 1 |
| hold-cash | $0.00 | 0 |
| rsi-bollinger | −$14.90 | 13 |
| adx-momentum | −$40.00 | 28 |
| ema-cross | −$107.37 | 72 |

This bot beats every baseline on the dev window, including buy-and-hold
and momentum, while trading only 6 times.

## Generalisation (practice windows driven through the shipped `main.py`)

Cold-start windows cut from the dev day, run through the actual bot code
with the same fill model:

- 12-hour windows (7, every 120 bars): 6/7 positive, mean +$12.01,
  worst −$3.33, best +$33.29, max drawdown ≤ 1.27%
- 6-hour windows (7, every 180 bars): 4/7 positive, mean +$3.88,
  worst −$6.71, best +$18.69, max drawdown ≤ 0.96%

The bot banks the trend and bleeds slowly in chop: its worst practice
window loses under $7 on $1,000, and drawdown never approaches the 25%
race limit. The race is one unseen 24-hour window; the bot is built to
qualify on any up-trend day and to lose little on a choppy or falling one.
