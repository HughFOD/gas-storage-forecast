# Product / editorial review: docs/index.html, gasstore/website.py, README.md

**Rechecked Dec 23 against commit 344ebfd (Dec 22 run).** Every issue below is still live. The page still says "EIA reports Thursday, Dec 24, 10:30 a.m. ET". The log still has report_due 2026-12-24T10:30 for the week ending Dec 18 (locked Dec 22 21:31Z at −86.6, range −104.8 to −65.6). EIA actually releases **today, Wed Dec 23, at 12:00 ET**, so the 11:07 ET cron run today must not overwrite that lock if it starts late. Hero numbers quoted below come from the Dec 20 build and have moved by 1 to 2 Bcf.

Screenshots: reviews/shots/ (1280 and 390 px, light and dark; `*-fold.png`, `*-full.png`, `*-part*.png`). Google Fonts could not load offline, so the condensed display font shows as Arial in the shots. I could not judge the typeface.

## 1. Verdict
In 5 seconds the forecast is obvious (−85 Bcf, with its range and the 5-yr avg on one scale). Whether to trust it is not obvious, and the page tilts that answer the flattering way. Everything above the fold scores the model against the weakest benchmark (the 5-yr average). The one result a trader cares about, "closer than analysts 1 of 6", is buried mid-paragraph. The page never says the model has run too high in 6 of the 7 locked weeks. There are also several plain errors a hiring manager would spot: a wrong release date this week, a "largest miss" claim the data contradicts, 17 vs 21 cities, two different "model forecasts" for the same week, and a stale README. Fix those, put the honest scoreboard first, and the locked, commit-timestamped forecast log becomes the project's strongest selling point instead of a footnote.

## 2. Recommendations (ranked by impact/effort)

**R1. Wrong report date in the hero; the lock rule misses Christmas Eve (impact: high, effort: S, risk: low).**
- The hero says "EIA reports **Thursday, Dec 24, 10:30 a.m. ET**". EIA's schedule lists the alternate release as **Wednesday Dec 23, 12:00 p.m. ET** (https://ir.eia.gov/ngs/schedule.html). The same page lists Nov 13 (Fri, Veterans Day) and Nov 25 (Wed noon).
- Cause: website.py builds the date as `wk + pd.Timedelta(days=6)` and ignores `forecastlog.report_due`. `report_due` itself only treats `thu.day == 25` as a holiday, so the log has `report_due 2026-12-24T10:30`.
- Integrity risk: the cron runs at 11:07 ET and GitHub cron often starts late. A Dec 23 run starting after noon would publish a "locked" forecast after the release.
- Fix: add `config.ALT_RELEASE = {"2026-11-06": "2026-11-13 10:30", "2026-11-20": "2026-11-25 12:00", "2026-12-18": "2026-12-23 12:00"}` (from the EIA page), use it in `report_due`, and have the hero call `forecastlog.report_due(wk)`.
- Make the h1 dynamic: `f"What will {due:%A}'s gas storage report show?"`. This week's report is not on Thursday.

**R2. Put the honest scoreboard where the eye lands (high, S, low).**
- Replace the "Last report" verdict card with a one-row scoreboard directly under the hero, built from `live` in `build()`:
  "**Live since Oct 30 (forecasts locked before release):** beat the 5-yr avg **5 of 7** · beat the analyst survey **1 of 6** · forecast too high **6 of 7** (avg +11 Bcf)."
- Keep last week's bars as a small second line.
- In the hero side column, add an "Analyst survey" value under the 5-yr average, filled from `consensus.csv` for the week, or "not yet published (Wednesday)".
- Reason: a trading-desk reader discounts "beats the 5-yr avg" as table stakes. Showing the loss to consensus first is what makes the rest believable.

**R3. Add a one-sentence "read" and a bias warning to the hero (high, S, low).**
- Today the card gives numbers and no interpretation.
- Add this text, generated from `pred`, `avg5`, `lower`, `upper` and the live bias: "The model expects about 11 Bcf less withdrawn than the 5-yr average, but the 5-yr average is inside its 80% range. Recently it has run high: in 6 of the last 7 weeks it forecast more gas than EIA reported."
- Replace `fc_note`: "slightly increasing uncertainty" is unsupported, because the ranges come from backtest weeks with observed weather. New text: "5 of 7 days are still weather forecasts. The range comes from weeks with measured weather, so it is too narrow until Wednesday."
- The next-week line ("early estimate ... −47 Bcf") was −47 on Dec 19 and is −61 on Dec 22 (range −79 to −39), about 57 Bcf away from that week's 5-yr avg (−118, from forecast_log.csv). That is a bold call stated casually. Either show its range, the 5-yr avg and "7 of 7 days forecast", or drop it.

**R4. Two different "model forecasts" for the same weeks (high, S, low).**
- The live table shows Nov 13 **+16**, Nov 20 **−2**, Dec 11 **−44**. Just below, "Last eight reports" shows **+25**, **−9**, **−45** for the same weeks, because `rc` comes from today's re-fit walk-forward `pb`. A reviewer will read that as quietly rewritten history.
- Fix: delete the "Last eight reports" table. It duplicates the live table, and the 52-square grid already covers the backtest.
- If you keep it, overwrite rows with locked values when `week_ending in live.week_ending` and add a footnote: "backtest rows are re-run each day with today's code; live rows are frozen."

**R5. Wrong or stale copy to correct (high, S, none).**
- The model-change note is false. The page says the model changed from "ridge + supply data to ridge, customer-weighted weather **when newer candidates were added**". The Dec 19 switch happened because the EIA supply and regional downloads failed (run_notes.json: `"Ridge + supply data": "skipped: no 'cust' input"`).
  - Generate the reason from run_notes, and show a hero badge: "Running on fallback model: EIA supply data unavailable since Dec 19."
- "Daily temperatures from **17 cities**": config/run_notes list 21. Use `len(config.CITIES)`. The weighting sentence ("weighted toward the gas-heated North-East...") describes the old hand weights. Change it to "weighted by each state's gas-heating customers (winter) and gas-fired power burn (summer), EIA 2024".
- "The largest was **Winter Storm Uri** in February 2021": false for the published model. Its Uri miss is 44 Bcf (−294 vs −338). Its largest misses are Jun 11 2021 (+63), Dec 30 2022 (Winter Storm Elliott, −62) and Jan 6 2023 (the Elliott rebound, +61).
  - Generate the finding from the top-|error| week. Annotate the flagged weeks with causes ("Winter Storm Elliott").
  - Use "−221" with a real minus sign (it is currently a hyphen, `r['detail']` raw).
- Heading "Backtest: every week since 2022", whose first line is "The last 52 weeks": rename it "Backtest: the last 52 weeks".
- "Storage change follows it closely" (Cold weeks chart): the dashed series spikes upward in warm spells and storage doesn't follow. Cut the chart (see R6).
- One name per concept: "Closer than baseline", "Beat the standard guess" and "Closer than 5-yr avg" all mean one thing. "Average miss" and "Typical miss" are the same MAE. Use "beat 5-yr avg" and "average miss" everywhere.

**R6. Cut and reorder: the page is 8,300 px on desktop and 12,100 px on mobile (medium, M, low).** Proposed order:
1. Hero, with the read line and analyst slot.
2. Scoreboard (R2).
3. Live record table.
4. Backtest: 4 tiles, 52-week grid, forecast-vs-actual chart, typical-miss chart.
5. **Limitations and next steps** (new, 4 bullets). Put the money test here, collapsed in `<details>`, with the headline "No trading edge: −$24,510 per contract over 111 reports, t = −0.9 (indistinguishable from zero)."
6. How it works, plus the methods table.
7. Flagged weeks and Terms in `<details>`.
8. About.

Other cuts and fixes:
- Cut the "Cold weeks drain storage" chart. Move "Where storage stands" below the methods, or cut it: it is context, not evidence about the model.
- Colour consistency: the storage chart draws 2026 in blue and 2025 in orange and makes the 5-yr average grey. That breaks the blue = model / orange = 5-yr avg rule. Use 2026 = `--ink`, 2025 = `--faint`, 5-yr avg = `--heat` dashed.
- Mobile: at 390 px the live table shows only "Week ending" and "Locked" (`390-light-full-part1.png`). Model, Survey and EIA sit off-screen. Fix: `@media(max-width:600px){.live th:nth-child(2),.live td:nth-child(2){display:none}}`, and put the lock time in a `title` on the week cell.

**R7. Add what a hiring manager scans for in 60 seconds (high, S, none).**
- Add an "About this project" block before the footer, in 3 lines:
  - Who: name, programme/school, email/LinkedIn.
  - What it shows: walk-forward ridge, frozen forecast log with git timestamps, 29 tests in CI, daily GitHub Actions.
  - Links: code, methodology (README#method), license.
- Link each live row to the commit that wrote it. The log has hashes for Oct 30 to Nov 27, but only "daily run" for Dec 4 onward. Store the hash on every row.
- State the selection caveat plainly. "The model was designed using 2018-2021 only, so none of these weeks were used to build it" overstates things: candidates were added in late 2026 after 2022+ results were visible. On 2018-21 the customer-weighted ridge (16.04) and plain ridge (16.14) are tied (metrics_validation.csv). The customer weights also come from 2024 EIA data.
  - Rewrite: "Models are chosen on 2018-21 errors only; 2022 onward is reported, not tuned on, though I could see it while developing."

**R8. README is a stale front door (medium, S, none).** It contradicts the site in five places:
- "Ridge regression 13.1", 253 weeks, 86%. The site shows customer ridge 12.6, 258 weeks, 87%.
- "17 cities" (config has 21).
- "City weights are hand-set approximations" (the model now uses customer weights).
- "production, LNG exports... are not in the model yet" (ridge + supply exists).
- The "80% ranges ... contained the real number 80%" claim (now 83%).

Its only live result is Oct 30, and the URL is hughod.com while the brief says hughfod.github.io. I couldn't check either from here; make the README, canonical and og:url agree.

Rewrite the top to say:
- One-line result with both benchmarks: "Backtest 2022-26: 12.6 Bcf average miss vs 31 for the 5-yr average. Live since Oct 30 2026: beat the 5-yr avg 5/7, beat analyst consensus 1/6."
- A "What's honest about this" list: locked log, walk-forward tests, no trading edge.
- Limitations, kept current.
- `python run.py`, alongside the PyCharm steps.
- Author/contact and a LICENSE.

Have website.py write the README's results block, so it can't drift again.

## 3. Wrong or misleading text on the site (exact quotes)
- "EIA reports Thursday, Dec 24, 10:30 a.m. ET": wrong. It is Wed Dec 23, 12:00 ET.
- "What will Thursday's gas storage report show?": wrong this week.
- "The published model changed ... when newer candidates were added": the Dec 19 change was a data-failure fallback.
- "Daily temperatures from 17 cities": the model uses 21.
- "The largest was Winter Storm Uri in February 2021": not the published model's largest miss.
- "Backtest: every week since 2022" sits over a 52-week grid.
- "slightly increasing uncertainty": unquantified, and the range is not widened for forecast days.
- "none of these weeks were used to build it": overstated (see R7).
- "gas prices move when the number surprises traders" (lede) next to the tile "17¢ ... vs 17¢ on other days". Reconcile it: "Daily prices are too coarse to show the reaction; intraday data would."
- Model forecasts that differ for the same week between the live table and "Last eight reports" (Nov 13: +16 vs +25).
- "EIA reported -221 Bcf; the model said -159.": hyphen instead of a minus sign, and no cause given (Winter Storm Elliott).
