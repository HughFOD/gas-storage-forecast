# Gas fundamentals review (role: gas-fundamentals)

## 1. Verdict
This is a sound weather-regression nowcast, about as good as weather alone gets: holdout MAE 12.6 Bcf against 31 for the 5-yr average. But it is not competitive with how the market builds the number. On the 6 locked weeks that have a survey, the model missed by **11.7 Bcf on average and the consensus by 5.0**. The model was too high in 6 of the 7 locked weeks, by +10 to +22 Bcf from Nov 20 to Dec 11. That miss is structural: the model has no weekly view of the supply/demand balance (LNG feedgas, production, Canada imports, power burn), and the only supply data it has is monthly, 3 months old, and since Dec 19 not loading at all. The single biggest fix is to scrape the free weekly S&P Global balance that EIA republishes in the Natural Gas Weekly Update, and use it as the backbone of the model.

## Why the model ran too high this autumn (evidence)
- **Not a weather-forecast problem.** The walk-forward rows in `output/real/predictions.csv` use observed weather (forecast_days=0) and show the same bias: errors were +15, +5, +15, +14, +12, +10 Bcf for weeks ending Nov 6 to Dec 11.
- **Not a warm-weather bias the model always has.** In Nov-Dec 2022-25, very warm weeks (hdd_dev < -30) had a mean error of +1.3 Bcf. So 2026 is a change in regime.
- **The size of the miss matches unmodelled demand.** +12 Bcf/week is about **1.7 Bcf/d** of demand or lost supply. Market facts line up:
  - LNG feedgas ran above 20 Bcf/d from Nov 18 and averaged **20.9 Bcf/d in early December, about 1.7 Bcf/d above last December** ([EdgeX/NGI](https://pro.edgex.exchange/en-US/news/article/us-lng-feedgas-demand-record-december)). It was a record 20.4 on Nov 9, with Plaquemines at about 4.2 and Golden Pass at about 0.8 ([BOE/LSEG](https://boereport.com/2026/11/09/us-lng-feedgas-demand-hits-record-20-4-bcfd-as-export-plants-near-full-capacity/)).
  - Corpus Christi Stage 3 finished its last train on Aug 28 ([EIA](https://www.eia.gov/todayinenergy/detail.php?id=68144)), and Rio Grande LNG train 1 is starting up.
  - Canada imports were **down 17.8% year on year (about 1 Bcf/d)**. Production was up 3.6% year on year, which partly offsets the above ([AGA, Dec 17](https://aga.org/research-policy/resource-library/natural-gas-market-indicators-december-17-2026/)).
  - In a ridge model anchored on `avg5` (2021-25, when LNG was about 6 Bcf/d lower), this ramp shows up only through `dev_lag1`/`dev_lag2`, which recover only part of it and a week late.
- **I cannot fully close the ledger without weekly balance data.** That is exactly the point. The sources themselves disagree: Mexico exports were 5.5 Bcf/d per Rystad (AGA) but "topped 7.3 Bcf/d" per [NGI/EdgeX](https://pro.edgex.exchange/en-US/news/article/natural-gas-futures-surge-toward-4). A 2 Bcf/d gap is 14 Bcf/week, which is why desks use one consistent vendor and correct its bias.
- **Some misses no weather model can catch.** In the week ending Dec 4, South Central *injected* +12 (salt +10) during a draw week ([oilandgas360](https://www.oilandgas360.com/weekly-gas-storage-12-4/)). That is price-driven salt cycling.
- **Cold-tail convexity.** In Nov-Dec 2022-26, cold weeks (hdd_dev > +30) were too high by **+13 Bcf on average** (8 weeks). This fits freeze-offs and the extra withdrawal that comes with extreme cold, which `hdd_sq` does not capture.
- **One idea I tested and rejected.** A year-on-year weather-adjusted baseline scored MAE 20.9 against ridge's 12.6 on 2022-26, so the fix is not "anchor on last year."

## How desks actually do it
The weekly estimate is a **balance**: storage change ≈ 7 × (production + Canada imports − res/comm − industrial − power − LNG feedgas − Mexico − fuel and losses).
- Each input comes from daily pipeline nominations (Genscape/Wood Mac, S&P, Kpler/LSEG, Criterion).
- Analysts then regress the reported EIA number on this "implied flow" and apply a **rolling bias** (the "balancing item"), usually estimated over the last 4-8 weeks of the same season.
- Weather regressions are used mainly to model res/comm and to project forward, not as the whole model.
- Survey consensus typically misses by about 5-7 Bcf, which is consistent with the 5.0 live MAE here.
- A free version of this is possible: S&P's weekly balance as published in the NGWU, plus EIA-930 for power burn.

## 2. Recommendations (ranked by impact/effort)

**1. Scrape the NGWU weekly balance (highest value).**
- **Missing:** any weekly supply/demand data.
- **Source:** `https://www.eia.gov/naturalgas/weekly/` and the archive at `https://www.eia.gov/naturalgas/weekly/archivenew_ngwu/YYYY/MM_DD` (e.g. [2025/09_11](https://www.eia.gov/naturalgas/weekly/archivenew_ngwu/2025/09_11)). Each edition gives, from S&P Global, Thu-Wed averages in Bcf/d: dry production, net Canada imports, power, industrial, res/comm, LNG pipeline receipts and Mexico exports. Published Thursdays, so GitHub Actions can fetch it as plain HTML with no key.
- **Timing:** the edition published a week before the target release covers **5 of the 7 storage-week days** (for example, the Dec 3 edition covers Nov 26 to Dec 2, against the storage week Nov 28 to Dec 4). It is not available for the last 2 days.
- **Change:** add `gasstore/ngwu.py`, which parses the table into a weekly frame.
- **Features:** implied flow = 7 × (supply − demand); LNG and production minus the same week last year.
- **Model:** a new candidate, `change = a + b·implied + weather terms for the 2 missing days`, with an 8-week rolling intercept.
- **Backfill:** about 2016+, roughly 500 pages. The page format has changed over the years, so the parser needs tests.
- **Expected impact:** should remove most of the ~12 Bcf/week autumn bias. My judgment is that holdout MAE could go from about 12.6 to about 8-10 Bcf. This is not backtested.
- **Effort:** M. **Risk:** HTML changes, holiday skips, EIA could drop the S&P table.

**2. Add power burn from EIA-930 (Hourly Electric Grid Monitor).**
- **Source:** API v2 `https://api.eia.gov/v2/electricity/rto/daily-fuel-type-data/data/?frequency=daily&data[0]=value&facets[respondent][]=US48&facets[fueltype][]=NG&api_key=…`. The repo already supports a free key. Lag is under one day, so it covers all 7 days, including the 2 days NGWU misses.
- **Conversion:** Bcf/d ≈ GWh/d × ~7.2 / 1000 (a heat rate of about 7.5 MMBtu/MWh ÷ 1.037). Use power burn as an anomaly against the same week last year. Confirm the route name in the API browser.
- **Expected impact:** about 1-3 Bcf in summer and shoulder weeks; it also replaces weak CDD proxies.
- **Effort:** S-M. **Risk:** EIA-930 data gaps and revisions.

**3. Use NOAA CPC gas-weighted degree days.**
- **Change:** replace the 21-city HDD with `https://ftp.cpc.ncep.noaa.gov/htdocs/degree_days/weighted/daily_data/{YYYY}/UtilityGas.Heating.txt`, plus `Population.Cooling.txt`.
  - These are daily, pipe-delimited files by census division plus CONUS.
  - I verified the heating file runs through Dec 8, 2026, so the lag is a few days. Keep Open-Meteo to fill the last few days and the forecast days.
- **Expected impact:** about 0.5-2 Bcf in winter, and the model would then use the same HDD the market quotes.
- **Effort:** S. **Risk:** low.

**4. Make the monthly supply data timelier, and make failures loud.**
- **Problem:** `config.SUPPLY_LAG_MONTHS = 3` means November weeks still saw August LNG, before CC3 was complete and before Golden Pass and Plaquemines ramped up.
- **Change:** use the STEO current-month estimates through API v2 `steo` (dry production `NGPRPUS`, LNG exports; check the exact IDs in the [STEO data browser](https://www.eia.gov/outlooks/steo/data/browser/)). STEO updates monthly, around the second Tuesday, and costs nothing in lag. EIA-914 has a ~2-month lag.
- **Change:** if `fetch_supply` fails, fail the build or show a banner, instead of quietly switching the published model.
- **Expected impact:** about 0.5-1.5 Bcf. **Effort:** S.

**5. Fix the cold-tail convexity.**
- **Change:** add a production freeze-off proxy: the number of days Pittsburgh, Dallas, Midland or Shreveport (and others) are under 20F, times about 1-3 Bcf/d per event day. Or use a piecewise HDD slope above the 90th percentile.
- **Evidence:** +13 Bcf mean error in cold Nov-Dec weeks.
- **Expected impact:** large in a few weeks (10-20 Bcf on cold-snap weeks), small on average. **Effort:** M.

**6. Score against consensus and archive the survey every week.**
- **Change:** make "beat the survey" the headline metric, and add `consensus_bcf` to the log each Wednesday (Reuters, WSJ or Bloomberg headlines, or Trading Economics).
- **Option:** blending the model with the survey is legitimate if done honestly.
- **Effort:** S.

**7. (Lower priority) Model South Central salt as price-driven.**
- **Change:** the regional model gets a calendar-spread or contango feature, from free CME settlement snapshots if they are available.
- **Skip:** CFTC COT. It tells you nothing about the physical storage number.

## 3. Wrong or misleading on the website (docs/index.html, Dec 22 build)
- **"Daily temperatures from 17 cities"** contradicts `run_notes.json`, which lists 21 cities.
- **"Average miss 13 Bcf vs 31 Bcf for the 5-year average, 60% smaller."** The 5-yr average is a strawman that no trader uses. The live numbers that matter are **11.7 Bcf for the model against 5.0 for the survey**. Put that first.
- **"Direction right 87%: called whether the report would land above or below the 5-year average."** With weather swings this large, that is almost free. Traders care about the direction against consensus, and here that was 1 of 6.
- **"Most of the week-to-week swing is weather."** True of the level, but everyone has the weather. The surprises that move price come from the balance (LNG trips, freeze-offs, salt cycling), and the site never says so.
- **80% range.** The reported number landed inside the range in 47 of the last 52 weeks (90%), so the ranges are too wide for an 80% claim. In winter they are about 40 Bcf wide (e.g. −105 to −66) against a survey spread of about ±10.
- **"Where the forecast is still useful … LNG exports, production and power demand."** The site names the right missing drivers, but the live model currently uses none of them, because the supply download has failed since Dec 19 and the site does not disclose that.
