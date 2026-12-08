# BTC Ledger bot: slow-trend rider (Python 3.13, standard library only)
#
# Strategy (see STRATEGY.md): per asset, buy 40% of total holdings when the
# close is above its 96-candle (24h) moving average and the 4-candle (1h)
# momentum is at least +1.00%; hold the position while the close stays above
# that average; sell everything when the close falls below it, or when it
# falls 4.00% below the highest close since entry (a crash guard for a drop
# faster than the slow average can follow). After an exit, wait 16 steps (4h)
# before re-entering the same asset. In the last two steps of the window,
# close any open position (an order decided on the last step never fills).
# No fitted take-profit: the moving-average exit is the main exit, the
# trailing stop only a guard.
#
# The protocol (agent-fun/btc-ledger/v1): one JSON candle line on stdin, one
# JSON decision line on stdout, in lockstep, until stdin closes.
#   in:  {"asset":"ETH","t":<close ms>,"open":"...","high":"...","low":"...","close":"...","volume":"0"}
#   out: {"action":"hold"} | {"action":"buy","pct":N} | {"action":"sell","pct":N}  (N whole, 20..100)
# Prices are decimal integer strings in pBTC (10^-12 BTC) per whole unit.
# An order decided on a line fills at the open of that asset's next candle,
# so the bot mirrors the replay ledger exactly: it tracks its BTC balance, its
# quantities, and its pending orders, and sizes every trade from the total
# holdings E (BTC balance plus positions at their latest closes) the same way
# the replay does. All arithmetic is exact Python integers; no floats, no
# randomness, no clock, no network, no files. The same input gives the same
# output on every run.

import json
import sys

STEP_MS = 15 * 60_000
PBTC = 10 ** 12
UNIVERSE = ("ETH", "SOL", "RAY")

MA_N = 96          # 24 hours of 15-minute candles
MOM_N = 4          # 1 hour
MOM_BP = 100       # +1.00% over MOM_N candles to enter
BUY_PCT = 40       # percent of total holdings per buy
STOP_BP = 400      # -4.00% below the peak close since entry to exit
COOLDOWN = 16      # steps to wait after an exit before re-entering
LAST_STEPS_HOLD = 2
FEE_NUM = 9970
FEE_DEN = 10000

HOLD = '{"action":"hold"}'


def after_fee(x):
    return (x * FEE_NUM) // FEE_DEN


class Bot:
    def __init__(self):
        self.btc = PBTC
        self.qty = {a: 0 for a in UNIVERSE}
        self.latest = {}
        self.pending = {}   # asset -> {"side", "t", "amount"}
        self.hist = {a: [] for a in UNIVERSE}
        self.t0 = None
        self.step = 0
        self.cool_until = {a: -1 for a in UNIVERSE}
        self.last_exit_step = {a: -1 for a in UNIVERSE}
        self.peak = {}   # asset -> highest close since its current entry

    def equity(self):
        e = self.btc
        for a in UNIVERSE:
            q = self.qty[a]
            if q > 0 and a in self.latest:
                e += (q * self.latest[a]) // PBTC
        return e

    def _settle(self, cd):
        """Apply this asset's pending fill: it filled at this candle's open
        when this is the very next step; otherwise it was rejected and nothing
        changed."""
        a = cd["asset"]
        p = self.pending.get(a)
        if p is None:
            return
        if cd["t"] == p["t"] + STEP_MS:
            if p["side"] == "buy":
                q = (after_fee(p["amount"]) * PBTC) // cd["o"]
                if q > 0:
                    self.btc -= p["amount"]
                    self.qty[a] += q
                    self.peak[a] = cd["o"]
            else:
                gross = (p["amount"] * cd["o"]) // PBTC
                self.btc += after_fee(gross)
                self.qty[a] -= p["amount"]
                if self.qty[a] == 0:
                    self.peak.pop(a, None)
        del self.pending[a]

    def _ma(self, a, n):
        h = self.hist[a]
        if len(h) < n:
            return None
        return sum(h[-n:]) // n

    def _buy(self, cd, pct):
        a = cd["asset"]
        if a in self.pending:
            return HOLD
        e = self.equity()
        want = (e * pct) // 100
        waiting = sum(p["amount"] for p in self.pending.values()
                      if p["side"] == "buy")
        if want > self.btc - waiting:
            want = self.btc - waiting
            if want <= 0:
                return HOLD
            pct = (want * 100) // e
            if pct < 20:
                return HOLD
            want = (e * pct) // 100
            if want > self.btc - waiting:
                return HOLD
        self.pending[a] = {"side": "buy", "t": cd["t"], "amount": want}
        return json.dumps({"action": "buy", "pct": pct}, separators=(",", ":"))

    def _sell(self, cd, pct):
        a = cd["asset"]
        if a in self.pending:
            return HOLD
        if self.qty[a] <= 0:
            return HOLD
        e = self.equity()
        want = (e * pct) // 100
        q = (want * PBTC) // cd["c"]
        if q == 0:
            return HOLD
        q = min(q, self.qty[a])
        self.pending[a] = {"side": "sell", "t": cd["t"], "amount": q}
        return json.dumps({"action": "sell", "pct": pct}, separators=(",", ":"))

    def decide(self, line):
        try:
            c = json.loads(line)
        except (ValueError, RecursionError):
            return HOLD
        if not isinstance(c, dict):
            return HOLD
        asset, t, open_, close = c.get("asset"), c.get("t"), c.get("open"), c.get("close")
        if not isinstance(asset, str) or asset not in UNIVERSE:
            return HOLD
        if type(t) is not int:
            return HOLD
        if not (isinstance(open_, str) and open_.isascii() and open_.isdigit()
                and isinstance(close, str) and close.isascii() and close.isdigit()):
            return HOLD
        if len(open_) > 20 or len(close) > 20:
            return HOLD
        if self.t0 is None:
            self.t0 = t
        self.step = (t - self.t0) // STEP_MS
        cd = {"asset": asset, "t": t, "o": int(open_), "c": int(close)}
        self._settle(cd)
        self.latest[asset] = cd["c"]
        self.hist[asset].append(cd["c"])
        if asset in self.peak:
            self.peak[asset] = max(self.peak[asset], cd["c"])
        if len(self.hist[asset]) > MA_N + 2:
            self.hist[asset] = self.hist[asset][-(MA_N + 2):]
        h = self.hist[asset]
        if len(h) < max(MA_N, MOM_N) + 1:
            return HOLD
        # Last two steps: close any open position; an order on the last step
        # never fills, so nothing is opened here.
        if self.step >= 288 - LAST_STEPS_HOLD:
            if self.qty[asset] > 0 and asset not in self.pending:
                return self._sell(cd, 100)
            return HOLD
        cval = cd["c"]
        ma = self._ma(asset, MA_N)
        mom = (cval * 10000) // h[-1 - MOM_N] - 10000
        held = self.qty[asset] > 0
        if held:
            if asset in self.peak and cval * 10000 < self.peak[asset] * (10000 - STOP_BP):
                self.last_exit_step[asset] = self.step
                self.cool_until[asset] = self.step + COOLDOWN
                return self._sell(cd, 100)
            if ma is not None and cval < ma:
                self.last_exit_step[asset] = self.step
                self.cool_until[asset] = self.step + COOLDOWN
                return self._sell(cd, 100)
            return HOLD
        if self.step < self.cool_until[asset]:
            return HOLD
        if ma is not None and cval > ma and mom >= MOM_BP:
            return self._buy(cd, BUY_PCT)
        return HOLD


def main():
    bot = Bot()
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        out.write(bot.decide(line) + "\n")
        out.flush()


main()
