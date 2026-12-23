# Expert-role reviews (December 23, 2026)

Five reviews of this project, each written by an AI agent (Claude) asked to act as a senior
specialist in one field. They are AI-generated, not reviews by human experts. Each one read
the code and results independently, ran its own checks, and cited sources where it used
outside facts. Treat the figures as their analysis at that date; some are estimates they
flag as unverified.

| Review | Focus |
|---|---|
| [Gas market fundamentals](gas-fundamentals.md) | Why the model ran too high this autumn; which free supply/demand data would fix it |
| [Forecast statistics](forecast-statistics.md) | Leakage checks, how optimistic the backtest is, which gains are statistically real, ranges, the live record |
| [Meteorology](meteorology.md) | Degree-day construction, forecast vs observed weather, weighting, missing weather drivers |
| [Data pipeline engineering](pipeline-engineering.md) | The silent EIA download failures, reliability, tests, reproducibility |
| [Product and editorial](product-editorial.md) | How the site reads to a trader or hiring manager; claims that overstated |

## Acted on the same day
- Forecast lock uses EIA's published holiday release schedule (the Dec 23 release is Wednesday at noon).
- EIA downloads: polite retries, a second route through the weekly report file, last-good copies kept,
  and outages shown on the site instead of a silent model switch.
- Ranges centred on the forecast; days already past no longer counted as "forecast" days.
- An honest scoreboard at the top (against the 5-year average, the analyst survey, and how often
  the forecast was too high), a bias warning, and several overstated sentences corrected.
- [PREREGISTRATION.md](../PREREGISTRATION.md): rules frozen for a clean live record from Dec 18, 2026.

## Still open
- An EIA API key for reliable downloads.
- A weekly supply/demand balance (EIA Natural Gas Weekly Update), NOAA gas-weighted degree days,
  wider ranges for weeks that rely on weather forecasts, a cold-snap freeze-off signal.
