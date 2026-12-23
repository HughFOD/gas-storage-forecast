# Forecast statistics review (forecast-statistics)

I computed every number below from the repo's files. `predictions.csv` at git `ff6cf02` (Dec 17) is the last run that still had the supply and regional models. The current file has 4 candidates. Errors are pred − actual, so a positive error means the forecast was too high. I used DM tests on absolute and squared loss with a Newey-West variance, and a moving-block bootstrap with block length 8 and 5–10k draws. The repo is untouched.

## 1. Verdict
The 2022+ backtest is free of mechanical leakage. The model clearly beats the 5-year average: holdout MAE is 12.6 vs 31.2, DM t = −6.5. Only one gain over plain ridge survives a test, ridge+supply (−1.2 Bcf, p = 0.014; reality-check p = 0.024). The customer-weighted ridge, which the site now publishes, is statistically indistinguishable from plain ridge. The live record is 7 weeks long. It shows a too-high bias you would see about 2–3% of the time for this model, and coverage of 3/7 (p = 0.033). It cannot yet say anything about the model vs the analyst consensus except "probably worse" (p = 0.065).

## 2. Recommendations (ranked by impact/effort)

**1. Make supply data robust; don't fall back silently to customer ridge.** Effort S–M. Risk low.
- Evidence (holdout, n = 258), MAE ridge 13.04 / customer ridge 12.59 / ridge+supply 11.83 / regional 13.58:

  | Comparison | DM t | p | 95% CI of MAE gap |
  |---|---|---|---|
  | supply vs ridge | −2.46 | 0.014 | [−2.24, −0.32] |
  | supply vs customer ridge | −1.97 | 0.050 | — |
  | customer vs ridge | −1.18 | 0.24 | [−1.21, +0.36] |

  - Customer vs ridge on 2018-21 was a coin flip: Δ = −0.095, p = 0.80. Customer ridge was closer in 48% of weeks.
  - Supply won in both periods (2018-21: −1.78, p = 0.033).
  - Supply removes the bias: −0.27 Bcf vs ridge +3.95 (my sign convention).
  - A White reality check (best of the 3 ridge variants vs ridge) gives p = 0.024, so supply survives the search.
- Change:
  - Cache `supply_monthly.csv` in git and in the Actions cache, so the model keeps using the last good file.
  - If the cache is older than 4 months, show a visible "fallback model" banner.
- Impact: about 0.8 Bcf MAE live.

**2. Fix the interval centre.** Effort S. Risk low.
- `_range` shifts the band by the median past error. Live, the band's midpoint sat +9.0, +8.8, +7.3, +7.3, +5.8 Bcf above the point forecast (Oct 30 – Nov 27). The range was saying "actual will be higher" while the point said otherwise. The actuals then fell *below* the lower bound in 4 weeks.
- On the holdout the midpoint is no better than the point (customer ridge MAE 12.62 vs 12.59). The shift is pure drift noise.
- Change: centre on the point. Either use symmetric quantiles of |e| (split conformal), or set `c = 0` in `_range`.

**3. Drop the ×1.06 factor and widen ranges by forecast days.** Effort M. Risk low.
- Customer ridge on the holdout:

  | Method | Coverage | Winkler | Width |
  |---|---|---|---|
  | Current (×1.06) | 82.6% | 59.5 | 44.0 |
  | Unscaled | 81.0% | 59.3 | 41.5 |
  | ±6-week calendar window | 82.6% | 57.5 | — |
  | Adaptive conformal | 84.9% | 59.7 | — |

  - No method is distinguishable: every binomial p ≥ 0.05.
  - Even with the factor, 2018-21 coverage only reached 74.5%. The tuned factor buys nothing.
- The real gap is that every backtest row has `forecast_days = 0`: 4203/4203 rows use archive weather. The live Dec 25 row has 7 forecast days and the same ~40 Bcf width as a fully observed week.
- Winter sensitivity is about 1.55 Bcf per weighted HDD (my OLS of change − avg5 on hdd_dev).
  - If a fully forecast week's HDD error has SD 10–15 HDD, weather alone adds 15–23 Bcf SD. That is more than the model's own 17 Bcf SD.
  - Those SD figures are my assumption. Measure them.
- Change:
  - Widen with `half = 1.28·sqrt(σ_model² + (β·σ_HDD(k))²)`, where k = number of forecast days.
  - Estimate σ_HDD(k) from the Open-Meteo [Historical Forecast API](https://open-meteo.com/en/docs/historical-forecast-api) or the [Previous Runs API](https://open-meteo.com/en/docs/previous-runs-api), 2022+.
  - Better still, rerun the 2022+ backtest on as-of-lock-time forecast weather. That is the only honest backtest for a forecast locked on Wednesday.

**4. Pre-register a fresh holdout from today.** Effort S. Risk none.
- The 2022+ set is reused. It was shown on the site while 3 candidates and 7 features were added (commit `46cf646`), and the published model has switched 3 times in 9 log rows.
- Estimated optimism from picking the best of K on the holdout, under equal skill:
  - best of 4 ridge variants: 0.37 Bcf (95th percentile 0.75)
  - best of 6 candidates: 0.68 Bcf (1.29)

  That is 3–6% of MAE. The feature search on top of that can't be measured.
- Red flag: relative to the 5-year average the model looks *better* on the holdout than on validation (MAE ratio 0.40 vs 0.56). Real out-of-sample results usually get worse, not better.
- Change:
  - Commit `PREREG.md` with a git hash. It fixes the model (supply, with customer ridge as the declared fallback), features, α, interval rule, metric (MAE vs consensus and vs avg5) and sample size.
  - Score only `forecast_log.csv` from 2026-12-18 on.
  - For any future model search, use nested walk-forward: select inside an expanding window, then score the next year.

**5. Size the live test properly.** Effort S.
- Model vs consensus (6 weeks): loss gap +6.7 Bcf, SD 7.0, t = 2.36, p = 0.065. Sign test 1/6, p = 0.22. Consensus MAE 5.0 vs model 11.7.
- Weeks needed for 80% power at 5%, n = (2.8·SD/δ)²:

  | True gap δ | SD 7 | SD 10 |
  |---|---|---|
  | 6.7 Bcf | 8 | 17 |
  | 4 Bcf | 24 | 49 |
  | 2 Bcf | 96 | 196 |

- To claim "beats consensus" would need roughly 2–4 years of weekly reports. Showing "worse than consensus" will likely be significant within about 10 more weeks.
- Vs the 5-year average, 5/7 is p = 0.45 on a sign test. That is meaningless, but the holdout already settles it.
- Log the consensus every week, from a single source. There are currently 4 different sources.

**6. Monitor bias formally.** Effort S.
- Live errors: +6.0, +14.2, −3.7, +22.0, +12.6, +11.8, +10.5. Mean +10.5, t = 3.51, p = 0.013; 6/7 too high (sign test p = 0.125).
- Against the model's own history (backtest errors, autocorrelation ≈ 0), a 7-week mean ≥ 10.5 happens in:
  - 2.4% of windows for ridge, 2.8% for customer ridge
  - 10.4% for the supply model, so not unusual for that one
- 6-of-7 too high: 2.2% (ridge) and 12.6% (supply).
- The bias is the *opposite* of history: the backtest averages −5 (too low). Same-season Oct 30 – Dec 11 bias by year swung from −19 to +10. This is real drift, not a code bug.
- The backtest for these same weeks shows similar errors (customer ridge +6 to +15). So it is the model, not the live pipeline.
- Change: publish a CUSUM / 8-week rolling-bias chart with ±2·17/√8 = ±12 Bcf limits. This doesn't need re-estimation. Do not ad-hoc correct; the supply model is the principled fix.

**7. Make the lock rule data-driven.** Effort S. Risk low.
- `report_due` hard-codes the holidays. EIA's [schedule](https://ir.eia.gov/ngs/schedule.html) shows:
  - **Fri Nov 13, 2026** (Veterans Day): the code assumed Thu Nov 12.
  - **Wed Dec 23, 12:00** (Christmas): the code assumes Thu Dec 24 10:30.
  - Juneteenth 2025: Wed Jun 18.
- No leakage resulted so far. Locks only err late in these cases, and once EIA publishes, the week has an actual and drops out of `nowcast` targets, so the row freezes anyway.
- The risk: a delayed cron run at 16:07 UTC on Dec 23 is 7 minutes after noon ET.
- Change: parse the schedule page into `data/report_schedule.csv`, and lock at `min(scheduled, Thursday 10:30)`.

## 3. Other leakage checks (all pass)
- `features.py`: every lag is a `shift(≥1)`. avg5, normals and last_year come only from prior years. The scaler is fit on training rows only.
- `_walk_one` trains on `week_ending < t`. Intervals use only errors from before t.
- `nowcast`: chained lags are correct.
- Supply lag: a 3-month lag ≥ EIA's ~2-month NGM lag, so it is safe. It uses today's *revised* vintage, which is a minor optimism.
- 2024 state weights applied to 2018+: mild look-ahead. The customer-weighting gain is insignificant anyway (p = 0.24).
- Pacific = L48 − 4 regions: uses only week-t storage to build week-t's target. It is not a predictor, so no leakage.

## 4. Wrong or misleading on the site
- "**The model was designed using 2018-2021 only, so none of these weeks were used to build it**": not true after repeated looks. Say "2022+ was visible while later candidates were added; expect ~0.4–0.7 Bcf optimism".
- "**EIA reports Thursday, Dec 24, 10:30 a.m. ET**": EIA's schedule says Wed Dec 23, 12:00 p.m.
- "**80% of actual storage reports are expected to fall within this range**": only 3 of 7 live weeks landed inside. And the Dec 25 range (7 forecast days) ignores weather-forecast error.
- "**changed from ridge + supply data to ridge, customer-weighted weather**": the log shows Ridge regression (Oct 30 – Nov 27), then supply (Dec 4–11), then customer ridge (Dec 18+).
- The headline "**13 Bcf**" is customer ridge's 12.59. That is not distinguishable from plain ridge's 13.04, and it is worse than supply's 11.83.
- "**A plain linear model beat gradient-boosted trees**": correct (DM t = −3.66, p = 0.0003).
- `run_notes.json` says "**skipped: no 'cust' input**" for supply. The actual cause is missing supply columns.
