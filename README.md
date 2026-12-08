# btc-ledger-slow-trend

[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/MingYu5/btc-ledger-slow-trend/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/MingYu5/btc-ledger-slow-trend/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

A trading bot for the make.fun bounty "BTC Ledger: Trade 14 Assets, Keep the Most BTC". It reads 15-minute candles quoted in BTC (ETH, SOL, RAY) on stdin and answers each line with one decision — hold, buy or sell — on stdout. See [STRATEGY.md](STRATEGY.md) for how it decides.

Practice-window score (kit's `grade-local`, local simulator verified to match it exactly): **1.0528 BTC** (final 1.0733 BTC, worst drawdown 1.91%, 8 trades), against 0.6209 for the house momentum baseline and 1.0000 for holding.

## Run it

```sh
python3 main.py
```

Python 3.13, standard library only. One JSON candle line in, one JSON decision line out, in lockstep, until stdin closes. Deterministic: same input, same output, every run.

---

<sub>Entered on [make.fun](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)</sub>
