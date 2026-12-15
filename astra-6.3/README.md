# Astra 6.3

**XAUUSD intraday strategy search · 15 December 2026**

**I could not establish a reliably profitable strategy.** The two London breakouts selected on 2016–21 both lost money in each of the following two years. A New York breakout made **$364.99 over 276 simulated trades** across all eight years. It earned 94.3% of that profit in 2022–23 and stood out only after examining the later results. It is the strongest research lead in this search.

All dollar figures are cumulative hypothetical P&L for **one troy ounce each time**, after spread, commission and slippage unless specified. There is no compounding. Account returns would require a capital base, margin assumptions and a sizing rule.

| Rule | When selected | 2016–21 | 2022 | 2023 | 2022–23 total | Later trades |
|---|---|---:|---:|---:|---:|---:|
| London breakout in Asia's direction | Before replay, ranked first | +$241.93 | −$168.90 | −$39.10 | **−$208.00** | 221 |
| London breakout after a normal Asian range | Before replay, ranked second | +$192.75 | −$187.22 | −$10.79 | **−$198.01** | 172 |
| New York breakout after a wide Asian range | After replay | +$20.84 | +$198.19 | +$145.97 | **+$344.16** | 78 |

![Cumulative net profit for the London leader and the exploratory New York rule. London gives back most of its gains after 2021 while New York earns almost all its profit in the final two years.](comparison.svg)

## What the New York result suggests

[Study I](../portfolio-edition/README.md) found weak directional evidence. [Study II](../gold-session-study-ii/README.md) showed that Asian volatility helped forecast London volatility on its selected sample. Its 20% improvement against HAR measured forecast loss. The 160 development forecasts fell short of the required 500, and [III-D](https://github.com/Ricowrld/xauusd-session-research/blob/codex/study-iii-d/study-iii-d/results/INTERPRETATION.md) also failed its separate planning requirements. Astra 6.3 asks a different question. Can the size of the Asian range help decide when to follow a later price move?

In 2022–23, following **every** New York breakout produced just **+$1.18 across 315 trades**. Restricting entries to quiet Asian sessions lost $222.85 on 114 trades. Restricting them to unusually wide sessions made $344.16 on 78 trades. This comparison emerged during the search and has no independent confirmation.

### Exact exploratory rule

1. Take 71 scheduled midpoint snapshots at five-minute intervals from 00:10 through 06:00 UTC. Require both endpoints, at least 68 observations and a high–low range of at least $0.20.
2. Call the range wide when it is at least 1.25 times the median valid range over the **preceding 25 weekdays**, with at least 15 valid observations.
3. At 08:00 New York local time, compare the midpoint with the Asian high and low. Go long above the high or short below the low. Stay flat inside the range or at either boundary.
4. Enter at 08:01 and exit at 12:00 New York time, subject to the quote and calendar rules below. Take one trade at most per day with no intraday stop or target.

| New York diagnostic | 2016–21 | 2022–23 |
|---|---:|---:|
| Trades | 198 | 78 |
| Midpoint P&L before costs | +$113.04 | +$384.16 |
| Spread paid | $58.54 | $26.74 |
| Commission and assumed slippage | $33.66 | $13.26 |
| Net per trade | +$0.11 | +$4.41 |
| Win rate | 47.5% | 60.3% |
| Profit factor | 1.03 | 2.48 |
| Largest closed-trade drawdown within period | $173.59 | $45.95 |
| Net with an extra $0.34 charged per trade | **−$46.49** | +$317.64 |
| Net with entry at 08:05 instead | +$71.79 | +$311.88 |
| Net excluding the five best trades in each period | **−$173.02** | +$156.64 |

The early profit was only 10.5 cents per trade. In 2019 alone the rule lost $75.56. On 17 March 2020, the worst trade closed down $59.21 and was down $76.27 at one sampled quote. Losses between samples could have been larger. The full-period profit factor was 1.41, with a 51.1% win rate. [Inspect all 276 trades](ny_exploratory.csv).

### What changed on OANDA

The frozen OANDA tables contain session summaries. They cannot reproduce the exact 08:01 fill or the same five-minute Asian highs and lows. Two checks distinguish the price move from the signal definition.

- **Keep the archive dates and directions.** On the 78 later trades the OANDA 08:00–12:00 session proxy gave +$345.90. On the 187 matched early trades the archive lost $7.08 and the OANDA proxy lost $20.34. Eleven early trades lacked matched data. [Matched results](feed_check.csv)
- **Rebuild the signal with OANDA summaries.** Using its 00:00–06:00 bid extrema, New York opening midpoint and the same 1.25 threshold produced 65 later trades. Only 59 matched the archive day and direction. Estimated net fell to +$194.13. Earlier coverage supported 58 trades and +$13.77. [Alternative signal results](signal_check.csv)

Both proxies use session midpoint changes less the median closing spread across session minutes and $0.17. Eligibility depends on completed-session coverage. These comparisons help check measurement sensitivity. They reuse the same market dates, so they cannot supply independent evidence.

## How the search was judged

The [decision record](DESIGN.md) and [code snapshot](https://github.com/Ricowrld/xauusd-session-research/commit/2f7ad4be0f965f6e48aebd3569dfcfcb0d7719df) preceded the later replay. The 2022–23 files had been staged and earlier studies had already used these dates. **The pre-2016 quarantine and 2024+ final holdout were left untouched.** This search leaves the previous studies and their acceptance rules unchanged.

The initial 832 clock rules exposed delayed holiday exits. The final 1,222 rules apply a common calendar filter and include directional and reversal trades, range breaks, opening ranges, seasonal timing, longer sessions and annually refitted ridge regressions. Each rule is evaluated separately. Of these, 57 made money in development, 130 in the later period and only 10 in both. **Zero passed all checks.**

- The two development qualifiers traded the first five-minute observation from 08:35 through 10:00 London time outside the 08:00–08:30 midpoint range by more than 20% of its width. They entered a minute later and exited at 16:00. The first required agreement with the Asian move. The second required an Asian range between 0.80 and 1.25 times the trailing median. Dropping the first rule's five biggest development wins left just $7.51.
- Repeating the selection annually produced no position in 2020 and losses of $157.46, $168.90 and $77.13 in 2021–23. The combined loss was **$403.48**. This is an additional retrospective diagnostic. [Annual choices](walk.csv)
- The New York lead missed the 250 development and 80 later trade minimums and failed the development cost stress and best-year removal. Across the final family, no rule stayed profitable under the higher costs in both periods while also finishing positive in each later year.

### Why the best-looking result is insufficient

For the New York rule, the individual one-sided bootstrap p-values were 0.0065 and 0.0011. Accounting for all 1,222 comparisons raised them to **0.7974 and 0.3549** for five- and twenty-weekday blocks. Both exceed 0.05. Searching the results for a winner makes the single-rule numbers misleading.

Each of 10,000 circular resamples per block length uses the same weekday indices for every rule, including flat days. The comparison uses the largest centred sum divided by its rule-specific bootstrap standard deviation across the family. The reported percentile intervals are marginal. The adjustment covers the final rule set only. It cannot undo earlier exploratory work, regime shifts or the adaptive design of the search. [Full results](rules.csv) · [Background on selection bias](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2460551)

## Data and execution

The source is [Market-Data-Lab at the Study I commit](https://github.com/kevingtlin/Market-Data-Lab/tree/922f83a60cc574e7395fb27397077288055a1ef6). Its claimed Dukascopy origin is unauthenticated. The run used 192 monthly bid and ask files, 2,086 weekdays and 1,055,516 paired snapshots, of which 1,037,088 passed quote filters. This study uses sampled opening quotes. It does not replay the entire tick path.

- Keep minute opens ending in 0, 1, 5 or 6 through 21:01 UTC with positive spread at most $5 and movement on at least one side in the preceding minute. At signal and entry require a spread no greater than $1. No interpolation. A missing exit takes the next eligible snapshot. The maximum recorded base delay was 11 minutes, with no delayed New York lead exits.
- Exclude US federal holidays, 3 July, the Friday after Thanksgiving and 23–26 December using the calendar before entry. The calendar is a proxy for closures. Local clocks use historical daylight saving.
- Long trades buy at ask and sell at bid. Shorts sell at bid and buy at ask. Deduct the [Study I](../quant-gold-session-study/configs/study.json) assumptions of $0.07 round trip commission and $0.05 slippage per side. The cost stress adds $0.34 with spreads unchanged. The entry-delay test uses minute five and checks tradability again.
- No real fills, margin calls, broker size limits, verified news calendar or order-book depth were modelled. One-ounce P&L does not establish feasible position sizing.

## Reproduction and next decision

Use Python 3.12, NumPy 2.3.5, pandas 2.2.3 and Matplotlib 3.10.8. From this directory run the commands below in a working copy. The development run writes intermediate CSVs and the full run replaces them. Downloads require network access. The compressed input hashes refer to extracted snapshots, not original vendor files.

```bash
sha256sum -c DESIGN.sha256
python search.py --development
python search.py
python verify.py
python chart.py
sha256sum -c RESULTS.sha256
```

[Verification](verify.py) reproduced every annual total, reran the development sample without later quotes and independently reconstructed every New York signal and fill. [Input hashes](inputs.csv) · [Execution audit](audit.csv) · [First-ranked London trades](leader.csv) · [Search code](search.py)

**Decision.** Retain the New York rule as a single hypothesis for a new, prospectively specified paper test. Freeze the quote source, trading costs, evaluation date, minimum useful effect and sample requirement before observing fresh returns. Repeatedly tuning the threshold on these same dates would weaken the evidence. There is no validated live strategy here.
