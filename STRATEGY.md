# Strategy: slow-trend rider

## Idea

The practice window (1–4 Dec 2026) trends up in BTC terms for all three
assets, but its 15-minute candles are noisy (standard deviation about
0.3–0.5% per candle) and a round trip costs 0.6% in fees, so a bot that
trades every candle bleeds out: the house momentum baseline scores 0.62 BTC
on the practice window, against 1.00 for doing nothing. The way to win here
is to trade rarely, only on a confirmed slow trend, and to let the trend run.

## Rules

Per asset (ETH, SOL, RAY, each quoted in BTC), on every 15-minute candle:

1. **Enter** — buy 40% of total holdings when both hold:
   - the close is above its 96-candle (24-hour) moving average, and
   - the close is at least 1.00% above the close 4 candles (1 hour) ago.
   The moving average needs 96 candles of history, so the bot does nothing
   on the first day of the window; it would rather miss the first day than
   trade blind.
2. **Hold** — while the close stays above the 96-candle average, do nothing.
   Pullbacks inside the trend are not exits.
3. **Exit** — sell the whole position when the close falls below the
   96-candle average, or when it falls 4.00% below the highest close since
   entry (a crash guard for a drop faster than the slow average can follow;
   backtest: adding it changes neither the practice score nor the
   time-reversed score). After an exit, wait 16 steps (4 hours) before
   re-entering the same asset, so a choppy crossing does not whipsaw the bot.
4. **End of window** — in the last two steps, close any open position. An
   order decided on the last step never fills.

There is no take-profit: the moving-average exit is the main exit, and the
4% trailing stop is only a guard against a fast crash.

## Ledger

The bot mirrors the replay ledger exactly in integers: BTC balance,
quantities, pending orders, and total holdings E (balance plus positions at
their latest closes). A buy spends floor(E × 40 / 100) and is only sent when
the BTC balance covers it after the buys already waiting to fill; a sell
sells floor(E × 100 / 100) worth, capped at the position held. An order
fills at the next candle's open, so the bot books each fill when that
asset's next line arrives. Every trade is sized from E the same way the
replay sizes it, so a buy is never rejected for insufficient BTC.

## Backtest (local simulator, exact replay of the kit's practice window)

Practice window, 288 steps, 1–4 Dec 2026, all three assets:

| bot | score (BTC) | final (BTC) | worst drawdown | trades |
| --- | --- | --- | --- | --- |
| hold (no trades) | 1.0000 | 1.0000 | 0.00% | 0 |
| house momentum baseline | 0.6209 | 0.7880 | 21.20% | 440 |
| this bot | 1.0528 | 1.0733 | 1.91% | 8 |

Robustness: first half of the window 0.9928, second half 1.0176; on the
time-reversed window (a synthetic steady downtrend) 0.9737 — the bot exits
on the average cross and mostly stays in BTC. A stricter +1.50% entry
threshold scores 1.0449 on the practice window and 1.0000 on the reversed
one (it never trades there); the +1.00% threshold was chosen because it
keeps the full practice score while still trading in a downtrend.

The simulator was verified against the kit's own `grade-local`: it
reproduces the house momentum baseline's score, final BTC, drawdown and
trade count exactly.
