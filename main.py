# region imports
from AlgorithmImports import *
import json
import math
# endregion

TIMES = [(10, 0), (12, 0), (13, 0), (14, 0), (15, 0), (15, 30)]
MULT = 100


class ZeroDTEStraddles(QCAlgorithm):
    """Sell SPXW 0DTE ATM straddles and iron flies, hold to the close, record the P&L"""

    def initialize(self):
        p = self.get_parameter
        self.set_start_date(*map(int, (p("start") or "2016-01-01").split("-")))
        self.set_end_date(*map(int, (p("end") or "2026-10-30").split("-")))
        self.set_cash(100000)
        self.spx = self.add_index("SPX", Resolution.MINUTE).symbol
        self.vix = self.add_index("VIX", Resolution.DAILY).symbol
        self.canon = Symbol.create_canonical_option(self.spx, "SPXW", Market.USA, "?SPXW")
        for h, m in TIMES:
            self.schedule.on(self.date_rules.every_day(self.spx), self.time_rules.at(h, m), self.enter)
        self.schedule.on(self.date_rules.every_day(self.spx), self.time_rules.at(16, 1), self.settle)
        self.vixes = [b.close for b in self.history[TradeBar](self.vix, 300, Resolution.DAILY)][-252:]
        self.open = []
        self.rows = []
        self.fail = 0

    def quote(self, sym):
        try:
            qs = [q for q in self.history[QuoteBar](sym, self.time - timedelta(minutes=5), self.time, Resolution.MINUTE)
                  if q.bid and q.ask and q.bid.close > 0 and q.ask.close >= q.bid.close]
        except Exception:
            self.fail += 1
            return None
        return (qs[-1].bid.close, qs[-1].ask.close) if qs else None

    def enter(self):
        S = self.securities[self.spx].price
        today = self.time.date()
        if S <= 0 or not self.vixes:
            return
        try:
            chain = [c for c in self.option_chain(self.canon) if c.expiry.date() == today]
        except Exception:
            self.fail += 1
            return
        if not chain:
            return
        legs = {(c.strike, c.right): c.symbol for c in chain}
        strikes = sorted({c.strike for c in chain})
        K = min(strikes, key=lambda k: abs(k - S))
        c, p = legs.get((K, OptionRight.CALL)), legs.get((K, OptionRight.PUT))
        qc, qp = (self.quote(c), self.quote(p)) if c and p else (None, None)
        if not qc or not qp:
            return
        mid = (sum(qc) + sum(qp)) / 2
        bid = qc[0] + qp[0]
        row = {"d": today, "t": self.time.hour * 100 + self.time.minute, "S": S, "K": K, "mid": mid, "bid": bid,
               "vix": self.vixes[-1], "vix_pct": sum(v <= self.vixes[-1] for v in self.vixes[-252:]) / len(self.vixes[-252:])}
        wc = min(strikes, key=lambda k: abs(k - (K + mid)))
        wp = min(strikes, key=lambda k: abs(k - (K - mid)))
        lc, lp = legs.get((wc, OptionRight.CALL)), legs.get((wp, OptionRight.PUT))
        qlc, qlp = (self.quote(lc), self.quote(lp)) if lc and lp and wc > K > wp else (None, None)
        if qlc and qlp:
            row.update(wc=wc, wp=wp, fly_mid=mid - (sum(qlc) + sum(qlp)) / 2, fly_bid=bid - qlc[1] - qlp[1])
        self.open.append(row)

    def settle(self):
        S = self.securities[self.spx].price
        v = self.securities[self.vix].price
        if v > 0:
            self.vixes.append(v)
        for r in self.open:
            pay = abs(S - r["K"])
            r["move"] = abs(S - r["S"])
            r["pnl_mid"] = r["mid"] - pay
            r["pnl_bid"] = r["bid"] - pay
            if "wc" in r:
                wings = max(0.0, S - r["wc"]) + max(0.0, r["wp"] - S)
                r["fly_pnl_mid"] = r["fly_mid"] - pay + wings
                r["fly_pnl_bid"] = r["fly_bid"] - pay + wings
            self.rows.append(r)
        self.open = []

    def on_end_of_algorithm(self):
        days = sorted({r["d"] for r in self.rows})
        if len(days) < 100:
            self.log(f"too few days {len(days)} fail {self.fail}")
            return
        cut = days[int(len(days) * 0.7)]
        self.log(f"days {len(days)} rows {len(self.rows)} first {days[0]} cut {cut} last {days[-1]} fail {self.fail}")

        def stats(rs, key, base):
            xs = [r[key] for r in rs if key in r]
            n = len(xs)
            if n < 30:
                return {"n": n}
            m = sum(xs) / n
            sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
            s = sorted(xs)
            tail = s[:max(1, n // 20)]
            prem = sum(r[base] for r in rs if key in r) / n
            return {"n": n, "mean$": round(m * MULT), "t": round(m / sd * math.sqrt(n), 2), "pct_prem": round(m / prem * 100, 1),
                    "hit": round(sum(x > 0 for x in xs) / n, 3), "worst$": round(s[0] * MULT), "cvar5$": round(sum(tail) / len(tail) * MULT),
                    "sr_ann": round(m / sd * math.sqrt(252), 2)}

        def ratio(rs):
            return round(sum(r["mid"] for r in rs) / sum(r["move"] for r in rs), 3) if rs else None

        groups = [("all", lambda r: True), ("is", lambda r: r["d"] < cut), ("ho", lambda r: r["d"] >= cut),
                  ("daily_expiry", lambda r: r["d"] >= date(2022, 5, 16)),
                  ("vix_low", lambda r: r["vix_pct"] < 1 / 3), ("vix_mid", lambda r: 1 / 3 <= r["vix_pct"] < 2 / 3),
                  ("vix_high", lambda r: r["vix_pct"] >= 2 / 3)]
        for h in [h * 100 + mi for h, mi in TIMES]:
            for g, f in groups:
                rs = [r for r in self.rows if r["t"] == h and f(r)]
                self.log("CELL " + json.dumps({"t": h, "g": g, "prem_over_move": ratio(rs),
                                               "strad_mid": stats(rs, "pnl_mid", "mid"), "strad_bid": stats(rs, "pnl_bid", "bid"),
                                               "fly_mid": stats(rs, "fly_pnl_mid", "fly_mid"), "fly_bid": stats(rs, "fly_pnl_bid", "fly_bid")}))
        for h in [h * 100 + mi for h, mi in TIMES]:
            by = {}
            for r in self.rows:
                if r["t"] == h:
                    by.setdefault(r["d"].year, []).append(r)
            self.log("YEAR " + json.dumps({"t": h, **{y: [len(v), round(sum(x["pnl_bid"] for x in v) / len(v) * MULT),
                                                          round(sum(x.get("fly_pnl_bid", 0) for x in v) / len(v) * MULT)]
                                                      for y, v in sorted(by.items())}}))
        month = {}
        for r in self.rows:
            m = month.setdefault(r["d"].strftime("%Y-%m"), [0.0] * 2 * len(TIMES))
            i = [h * 100 + mi for h, mi in TIMES].index(r["t"])
            m[i] += r["pnl_bid"] * MULT
            m[len(TIMES) + i] += r.get("fly_pnl_bid", 0) * MULT
        for i in range(0, len(month), 30):
            self.log("MONTH " + json.dumps({k: [round(x) for x in v] for k, v in list(month.items())[i:i + 30]}))
