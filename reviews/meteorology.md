# Meteorology review: gas-storage-forecast

## 1. Verdict
The degree-day pipeline is sound in its basics: it computes HDD per city before weighting (correct), uses base 65F, takes a 10-year normal, and already includes HDD^2 and lagged-HDD terms. Its weaknesses are in how the weather is labeled and what the ranges assume. The "forecast days" label is wrong: past days are counted as projections. The 80% ranges ignore weather-forecast uncertainty completely, so forecast-heavy weeks show ranges that are far too narrow. The city weighting puts 15.5% of the heating weight on Los Angeles plus San Francisco and models all of New York State with New York City. None of this is fatal, but a weather desk would fix all of it before trusting the number.

## 2. Recommendations (ranked by impact/effort)

**R1. Ranges ignore weather-forecast error. Effort S-M; high impact; low risk.**
- What is wrong: in `models.py` the functions `nowcast()` and `_range()` build the range only from past backtest errors. Those errors were all scored with actual weather (forecast_days=0 throughout 2018-26). The range never looks at `forecast_days`.
- Evidence: the week ending Dec 25 is logged with 7 forecast days and a range of -65 to -25 Bcf (`data/forecast_log.csv`). That is the same width as a week with fully known weather.
- Sensitivity from the repo's own data: in Dec-Feb weeks since 2015, the change moves about **1.56 Bcf per weighted weekly HDD**, computed by regressing `weekly_features.csv` change_bcf on hdd. So a 1F error in the week's average temperature is 7 HDD, or about 11 Bcf. A typical 1.5-2F error in a 1-7 day forecast of a weighted weekly mean adds roughly 16-22 Bcf (1 sigma). That alone is about the whole current half-width.
- Change: fetch ensemble members from `https://ensemble-api.open-meteo.com/v1/ensemble`. Use ECMWF IFS 0.25° (51 members) and GFS 0.25° (31 members), both free ([docs](https://open-meteo.com/en/docs/ensemble-api)). For each member, compute the weighted weekly HDD/CDD. Then:
  - `sd_wx = 1.56 * std(member weekly HDD)` (use the CDD slope in summer)
  - `half_new = sqrt(half_old**2 + (1.2816*sd_wx)**2)`
  - That is 21 calls per run, which is fine on Actions.
- Also report the ensemble-mean prediction. It is a better center than one deterministic run.

**R2. "N of 7 days rely on weather projections" is mislabeled. Effort S; credibility fix.**
- What is wrong: in `weather.fetch_daily`, every day pulled from the forecast API (`past_days=14`) gets `source='forecast'`, including days already in the past. The archive end is hard-coded as `today - 6`.
- Evidence: the week ending Dec 18 was logged on 2026-12-19T19:47Z with `forecast_days=5`, but all 7 of its days were already over. Open-Meteo says past days are "archived forecasts" ([docs](https://open-meteo.com/en/docs)). These are 0-24h analysis-quality values, not projections.
- Change: in `weekly_degree_days`, set `fc = (date >= run_date)` and keep a separate `recent` count for past days that came from the forecast API.
- The archive lag can also be shortened. Open-Meteo's archive "Best Match combines IFS HRES, ERA5 and ERA5-Land". IFS is updated "every 6 hours with no delay" and the IFS long-window analysis has a 2-day delay. ERA5 has a 5-day delay ([docs](https://open-meteo.com/en/docs/historical-weather-api)).

**R3. Data homogeneity: one source for history, a measured bias for recent days. Effort S; medium impact; low risk.**
- What is wrong: the archive's best_match switches model by period (ERA5 / ERA5-Land / IFS 9 km). The forecast API's default model for North America is NOAA RRFS, with coarser models filling in further out. So the 2000-2026 training data and the final few days come from different grids and physics.
- Change: request the archive with `models=era5` so the history is homogeneous. For each city, compute the mean difference between the forecast-API past days and ERA5 over the last 30 overlapping days, and subtract it from the recent days.
- Why it matters: a 0.5F bias over 5 days is about 4 Bcf in winter. That is the same size as the persistent ~-12 Bcf live bias the brief describes, so it should be ruled out.
- Keep the daily mean as the 24-hour hourly mean. Do not mix in NWS/CPC (Tmax+Tmin)/2 values without retraining. The two definitions differ systematically by up to about 1F.

**R4. Check the storage-week window. Effort S; possibly large impact in cold-snap weeks.**
- What is wrong: `week_ending()` builds Saturday-Friday weeks. My understanding (from memory, NOT confirmed: https://ir.eia.gov/ngs/notes.html only says stocks are "as of the report date") is that EIA-912 inventories are taken on the Friday morning of the report week, so a report's flows would cover gas days roughly **Friday through Thursday**. Check this in the EIA-912 form instructions before changing anything.
- Why it matters: if this is right, the weather window is off by one day. In a cold snap, one day can be 20+ weighted HDD, which is about 30 Bcf.
- Change: shift the window one day earlier (Friday-Thursday days, still labeled by the Friday). Better still, use an effective temperature `Teff_d = 0.7*T_d + 0.3*T_{d-1}`, the standard utility thermal-inertia form, which also captures building lag. Validate with the walk-forward test on 2018-21.

**R5. Fix the weighting: consumption, not customer count, and better city coverage. Effort M; medium impact.**
- What is wrong:
  - With `config.city_weights()`, Los Angeles (0.093) plus San Francisco (0.062) together outweigh Chicago (0.085) in heating. California has the most customers, but per-customer use and weather sensitivity there are much lower than in the Midwest.
  - All 4.6M New York State customers map to New York City. Upstate (Buffalo, Syracuse, Albany) runs much colder in winter.
  - Miami carries 10.8% of the cooling weight, yet it has the least variable temperatures in Florida.
  - The California cooling cities (downtown LA, SF) are marine-moderated, so they miss Central Valley and Inland Empire heat.
- Change:
  - Weight heating by state residential+commercial consumption in November-March (EIA state consumption series) instead of customer counts.
  - Add Buffalo (42.89, -78.88), Sacramento (38.58, -121.49), Riverside (33.95, -117.40), Tampa (27.95, -82.46) and San Antonio (29.42, -98.49).
  - Set NY to 0.6 New York City + 0.4 Buffalo, and FL to 0.5 Tampa + 0.5 Miami.
- Free alternative or benchmark: NOAA CPC daily gas-customer-weighted HDD, `https://ftp.cpc.ncep.noaa.gov/htdocs/degree_days/weighted/daily_data/<YYYY>/UtilityGas.Heating.txt` (plus Population.Cooling.txt). It has daily data since 1981 and the 2026 files were updated on Dec 19 2026. Over plain HTTPS, so GitHub Actions can fetch it.
  - CPC also publishes NDFD-based 7-day forecast degree days, archived daily since 2014 under `.../weighted/daily_forecasts_7day/YYYY/MM/DD/`. That allows an honest backtest that includes real forecast error, which is the calibration R1 needs.
  - CPC's legacy weekly tables (wsahddy.txt) are stale: they still use 2000 Census populations and 1971-2000 normals. Avoid them.
- City coordinates: I checked all 21 and they are correct to about 0.05°. The state-to-region mapping matches EIA's five storage regions.

**R6. Model under-responds to winter weather anomalies. Effort S; medium impact.**
- Evidence: in the 2022-26 holdout winters (customer ridge, 105 weeks), the error (pred minus actual) rises with HDD deviation:
  - slope +0.12 Bcf per weekly HDD, correlation 0.24
  - weeks more than 30 HDD warmer than normal: bias -9.6 Bcf
  - weeks more than 30 HDD colder than normal: bias +5.2 Bcf
- Likely causes: ridge shrinkage of the weather coefficients, plus rising winter sensitivity as gas-fired power generation grows.
- Change: leave `hdd`/`hdd_dev` unpenalized (or scale them up before the ridge), or weight recent winters more heavily.
- Note: the Nov-Dec 2026 overshoot (+10 to +15 Bcf in warm weeks) has the *opposite* sign. That points to demand outside weather (LNG feedgas, power) and is not a weather problem.

**R7. Missing drivers, in order of value. Effort M each.**
- (a) **Cold-snap and freeze-off flag:** the number of days with Tmin below about 10F at producing-basin points (Pittsburgh, Midland TX at 31.99,-102.08, Williston ND at 48.15,-103.62), using Open-Meteo `temperature_2m_min`. Production loss and demand spikes coincide. The largest holdout misses were Winter Storm Elliott: Dec 30 2022 (+62 Bcf) and Jan 6 2023 (-61 Bcf).
- (b) **Wind-generation proxy for power burn:** `wind_speed_100m` at wind-belt points (Amarillo, Dodge City, central Iowa). This matters most in summer and shoulder months, where the model is weakest.
- (c) **Texas-specific CDD and CDD^2.** Texas is about 17% of US power burn, and ERCOT heat load is strongly nonlinear.
- (d) **Wind-adjusted HDD:** `HDD * (1 + 0.02*max(0, wind_mph - 8))`, a typical utility form. Expect a small gain, under 1 Bcf MAE.
- (e) **Weekday/weekend day weights** of about 1.0/0.9 on daily HDD. Small gain.
- (f) **Cloud cover / solar (`shortwave_radiation_sum`)** for California and Texas power burn. Summer only.

**R8. Normals are noisy. Effort S.**
- What is wrong: the normal is a 10-year mean of a single calendar week. The standard error is about 0.3 x the interannual standard deviation, roughly 10-12 HDD in winter.
- Change: average a centered ±7-day window across the 10 years.

## 3. Wrong or misleading on the website
- "**{fc} of the 7 days in this forecast still rely on weather projections, slightly increasing uncertainty.**"
  - The count includes past days. The Dec 18 week showed 5 while all 7 days were already over.
  - The uncertainty is not increased at all: the range ignores forecast_days. For a week that is all forecast, the extra error is not "slight": it is about ±20 Bcf at 80% in winter.
- "**All 7 days of weather in this forecast are already measured.**" These are reanalysis/model-analysis values (ERA5/IFS), not station measurements. Say "observed (reanalysis)".
- "**Daily temperatures from 17 cities**" is wrong for the live model, which uses 21 cities with customer and power-burn weights.
- "**weighted toward the gas-heated North-East and Midwest in winter**" is not true of the live customer-weighted model: California is the second-largest heating weight.
- Open-Meteo's free API is for non-commercial use only ([pricing/licence](https://open-meteo.com/en/docs/historical-weather-api)). That is fine for a portfolio, but a trading-firm deployment would need a paid licence or NOAA data.
