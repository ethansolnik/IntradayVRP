# IntradayVRP

Are same-day SPX options overpriced, and can you collect it after costs?

Every day an SPXW contract expires (Mon/Wed/Fri until May 2022, daily after), sell the ATM straddle at one of six times between 10:00 and 15:30 ET and hold it to the 16:00 close. The iron fly variant buys wings one straddle-width out. P&L is per 1 lot, with the straddle sold at the bid and the wings bought at the ask; the mid is reported as a frictionless bound. Quotes are SPXW minute bid/ask on QuantConnect, settled on the SPX close.

2,078 expiry days, Jan 2016 to Oct 2026. Rows before 2024-05-06 (70% of days) are in-sample, after are held out. Nothing was fitted, the split just shows whether the result is stable.

![Cumulative P&L](results/cumulative_pnl.png)

## Results

Short straddle sold at the bid, mean P&L per lot per day (t-stat):

| Entry | All days | In-sample | Held out | Daily-expiry era (May 2022 on) | Worst day |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10:00 | -$18 (-0.4) | -$49 (-1.1) | +$55 (0.5) | +$35 (0.5) | -$29,841 |
| 12:00 | +$42 (1.1) | +$12 (0.3) | +$112 (1.1) | +$99 (1.6) | -$37,781 |
| 13:00 | +$47 (1.4) | -$4 (-0.1) | +$166 (1.9) | +$105 (1.9) | -$33,491 |
| 14:00 | +$32 (1.2) | -$25 (-0.9) | +$166 (2.7) | +$123 (2.9) | -$16,558 |
| 15:00 | +$8 (0.4) | -$5 (-0.2) | +$40 (0.9) | +$56 (1.8) | -$10,327 |
| 15:30 | -$6 (-0.4) | -$18 (-1.0) | +$24 (0.7) | +$40 (1.7) | -$8,492 |

Best variants, held out (May 2024 to Oct 2026):

| Variant | Days | Mean / day | t | Hit | Annualized Sharpe | Per lot, 2025 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Straddle, 14:00 | 618 | +$166 | 2.7 | 66% | 1.7 | +$58k |
| Straddle, 13:00 | 624 | +$166 | 1.9 | 67% | 1.2 | +$61k |
| Iron fly, 14:00 | 618 | +$51 | 1.9 | 50% | 1.2 | +$13k |

What it says:

- Since daily expiries started in May 2022, every entry time is positive at the bid, and selling at 13:00 or 14:00 made about $100k+ per lot through Oct 2026. The 14:00 straddle is the strongest result: t 2.9 over 1,110 days.
- Before that it didn't work. In-sample, no entry time is meaningfully positive at the bid, and 13:00 and 14:00 both lost money. So this is a regime that started around when daily expiries were listed, not something that held for ten years. Out of 6 entry times x 7 subsets x 4 P&L measures, a t of 2.7-2.9 needs more live data before it counts.
- The premium is thin. Same-day straddles price in 2-7% more movement than SPX delivers over the full sample (up to 13% held out) (`prem_over_move` in the log). At 10:00 that is less than the spread: +$31 a day at the mid becomes -$18 at the bid.
- Tails are the cost. A single day can lose $30k+ per lot, roughly a year of the average day's profit. The iron fly caps that at -$4.9k but pays the ask on two more legs; it only made money held out.
- Splitting by prior-day VIX percentile (`results/backtest_log.txt`) doesn't change the picture.

Caveats: settlement uses the 16:00 SPX minute close rather than the official settlement print, fills assume the touch is available for one lot, and there is no margin or capital charge, so Sharpe is on per-lot P&L, not a return.

## Running

`main.py` is a LEAN algorithm. Create a Python project on QuantConnect, paste it in, and backtest with parameters `start` and `end` (defaults 2016-01-01 to 2026-10-30). It needs SPX index and index option minute data and takes about 20 minutes. Copy the logs into `results/backtest_log.txt`, then:

```bash
pip install -r requirements.txt
python plot.py
```

## Background

- Coval and Shumway (2001), Expected Option Returns. JF.
- Bakshi and Kapadia (2003), Delta-Hedged Gains and the Negative Market Volatility Risk Premium. RFS.
- Bollerslev, Tauchen and Zhou (2009), Expected Stock Returns and Variance Risk Premia. RFS.
- Bailey and López de Prado (2014), The Deflated Sharpe Ratio. JPM.
