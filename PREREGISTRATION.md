# Pre-registration (frozen December 23, 2026)

The 2022-2026 backtest was looked at many times while this project was being improved, so it
is a slightly optimistic test. From the week ending **December 18, 2026**, the record that
counts is the live log in `data/forecast_log.csv`: forecasts saved before each EIA release,
with the time shown by the public commit history. These rules are fixed for that record:

- **Published model:** the candidate with the lowest average miss on 2018-2021, among those
  whose inputs loaded. If the preferred model's data fails, the runner-up is published and
  the site says so.
- **Forecast range:** the forecast plus or minus the 80th percentile of the model's absolute
  misses in the same season (injection or withdrawal) over the previous three years.
- **Lock time:** EIA's release time, from its holiday schedule (https://ir.eia.gov/ngs/schedule.html)
  when it differs from Thursday 10:30 a.m. ET. A forecast is never changed after that.
- **Scoring:** average absolute miss in Bcf against EIA's first published number, compared with
  the 5-year average and with the analyst survey (one source per week, recorded in
  `data/consensus.csv`), plus the share of reports inside the range.

Any later change to the model or these rules gets a dated entry below, and is chosen only on
data from before that date.

## Changes
- 2026-12-23: rules above adopted.
