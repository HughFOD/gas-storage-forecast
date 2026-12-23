# Pipeline engineering review: gas-storage-forecast

Reviewer role: staff data/ML engineer (production forecasting pipelines). Repo read-only; tests run locally (20 passed, 29 s). Evidence comes from the code, output/real/*, and the GitHub Actions logs of runs 50381696055 (Dec 18) through 51173294759 (Dec 22).

## 0. URGENT: the locked forecast can be overwritten after today's release (Wed Dec 23)

- **The national storage download is also failing. Do not assume it works.** Every run from Dec 19 to Dec 22 logs `Excel download: 403 Client Error: Forbidden for url: .../NW2_EPG0_SWO_R48_BCFw.xls`, followed by `!! Couldn't download new storage data; using the last saved copy.` The run still goes green. The national xls is the only EIA request that has its own fallback (the committed storage.csv), so the failure doesn't show anywhere. Please re-check the lead's statement against these logs.
- **EIA releases week 12-18 today at 12:00 ET** ([ir.eia.gov/ngs/schedule.html](https://ir.eia.gov/ngs/schedule.html): "December 23, 2026 (Updated) Wednesday 12:00 p.m., Christmas Eve and Christmas Day"). `forecastlog.report_due('2026-12-18')` returns **2026-12-24 10:30 ET**, which is 22.5 h too late. The holiday rule at forecastlog.py:27 only knows Thanksgiving, and Dec 25 / Jan 1 / Jul 4 when they fall on a Thursday.
- **What happens today if nothing changes.** Recent scheduled runs started at 19:43–22:55 UTC (14:43–17:55 ET). Today's run will start after the release, and storage is stale because of the 403s. So week 12-18 is still in the nowcast, and `forecastlog.update` rewrites its row after the number is public. The site still says "locked before EIA released the number". The last pre-release row is `2026-12-18 ... -86.6 ... logged_at 2026-12-22T21:31Z`.
- **Fix before 12:00 ET today.** Either disable the workflow for today, or hot-patch `report_due` to use a schedule table (patch 4). Afterwards, add a test that `logged_at < actual release` for every row.

## 1. Verdict

The modelling code is clean for a student project, and the leakage tests are good. The operations layer, though, fails open. Every EIA request has returned 403 from GitHub runners for 4 days, Open-Meteo returned 429 on Dec 20, and the bot still committed a green "Nowcast update" each day, with a silently switched model and (on Dec 20) a stale nowcast under today's date. The lead's outage fix is the right shape. The items below are what it must also cover, plus the timing, locking and reproducibility gaps that a reviewer would catch first.

## 2. Ranked recommendations

**R1. Treat national storage as part of the outage, and add an EIA API fallback in CI (impact high, effort S).** `storage._fetch_api` exists, but update.yml never passes the key, so in CI the fallback is dead code. Add `env: EIA_API_KEY: ${{ secrets.EIA_API_KEY }}` and use API v2 (a different host, `api.eia.gov`) for all three sources: weekly storage by region via the `natural-gas/stor/wkly` facets `R31..R35`, and supply via the `natural-gas/move/expc` and `natural-gas/prod/sum` series. Verify the facet ids against the API browser. Also use one User-Agent constant: there are currently two (storage.py:78 `gas-storage-forecast`, storage.py:173 and supply.py:39 `gas-storage-nowcast`). Use one `requests.Session` and pause about 2 s between EIA requests. Risk: low.

**R2. What the lead's outage fix should not miss (impact high, effort M).**
- *Freshness check on national storage.* A cache read must not count as success. After the Thursday release time plus 3 h, require `latest_week >= expected_week(now)`. If it is one release behind, warn. If it is two behind, the job fails. Today nothing does this, and run.py:124 only re-downloads the data; it never checks the result.
- *Stale nowcast.csv.* run.py:94 writes nowcast.csv only `if not now.empty`. On Dec 20 the forecast weather got a 429, so the nowcast was empty and the Dec 19 file stayed. website.py:673 then printed *today's* date over it. Always write the file (empty plus `status`), and put `generated_at` / `inputs_asof` in it.
- *Lock rows record their inputs.* Add `status` (ok/degraded) and `inputs` (e.g. `storage@2026-12-11,supply@2026-09,regions@none`) columns to forecast_log.csv.
- *Supply month gap.* The nowcast for the supply model needs month (week − 3). EIA's monthly data arrives around month-end, so for a few days a month `_nowcast_one` returns `{}`. If the supply model is the pinned model, the site shows no forecast and nothing gets logged. Forward-fill at most one month and flag it.
- *Regional last-good copy is useless for the nowcast.* `_nowcast_one` needs last week's regional change. A cache that is one week stale means the regional model can't forecast this week. The pin and fallback rule must check per-model input freshness, not only whether the file exists.
- *"Fail loudly" without losing the publish.* Order the steps as analyse → write health.json → build site (with banner) → commit → a final `python -m gasstore.health --strict` that exits 1 on `fail`. The site carries the warning, and GitHub emails the owner about the red run.
- *Misleading note.* `"Ridge + supply data": "skipped: no 'cust' input"` is wrong. The 'cust' frame exists; it just lacks the supply columns, because `features.add_supply` returns the frame unchanged when `monthly is None` (features.py:74), and `_frames_for` (models.py:114-120) returns None without saying why. Confirmed locally: the missing columns are `lng_bcfd, lng_yoy, mex_bcfd, prod_bcfd, prod_yoy`. Patch 1 fixes it.
- *The evaluation set changes with which inputs loaded.* models.py:163 intersects test weeks across all models that ran. The validation and holdout tables, and therefore the website numbers, depend on which downloads worked that day. Score on a fixed week set, or report coverage per model.
- *Selection ties.* The Dec 18 log shows `Ridge + supply data 14.4, Regional model 14.4`. run.py:73 picks the winner by sort order. Pinning removes this; until then, use a tie-break such as `sort_values(["MAE (Bcf)", "model"], kind="stable")`.

**R3. Schedule and lock timing (impact high, effort S).** The cron says 16:07 UTC, but runs started at 06:27, 07:39, 12:34, 19:43, 20:27, 21:22 and 22:59 UTC (Dec 14–22). This drift is a known GitHub behaviour ([upptime note](https://upptime.js.org/blog/2021/01/22/github-actions-schedule-not-working/), [cron drift](https://crontap.com/blog/github-actions-cron-drift-problem)). As a result, the locked forecast is whatever the last run before the deadline happened to produce, and a Thursday run can finish before EIA publishes. Use 3 crons: `30 21 * * 2` (Tue), `0 12 * * 3,4` (pre-lock, about 07:00 ET), and `0 18 * * *` (post-release scoring). The forecastlog design already makes extra runs harmless.

**R4. Holiday release table (impact high, effort S).** Replace the heuristic with an explicit `RELEASE_EXCEPTIONS` dict copied from the EIA schedule page. It is missing Juneteenth (2025-06-18, Wed 12:00), Christmas when it isn't on a Thursday (2026-12-23, and 2025-12-29 Mon), and Veterans Day 2027 (Wed Nov 10). Lock at `min(table, default) - 30 min`. Add a CI check that fails when the next 8 weeks include a date not covered by the table.

**R5. Open-Meteo: rate limits and mixing two weather sources (impact med-high, effort S/M).** The forecast step makes 21 separate calls. One 429 drops *all* recent weeks (weather.py:84-85); it happened on Dec 20 after 3×65 s of sleeps. The API accepts comma-separated `latitude=`/`longitude=` lists ([multi-location](https://openmeteo.substack.com/p/weather-data-for-multiple-locations); limits in [terms](https://open-meteo.com/en/terms)), so make one request, and keep last-good forecast days with a staleness flag. Second issue: training uses reanalysis (archive) temperatures, while every nowcast week uses forecast-model `past_days` values (weather.py:79). Any bias between the two sources goes straight into the live forecast, and it is a candidate cause of the "too high 9 of 10 weeks" pattern. Test: for the overlapping days already in the cache, compute mean(forecast − archive) HDD per week. Also, an archive day is cached once and never refreshed (weather.py:56-61), so early ERA5T values that are later revised stay forever.

**R6. Git publish step (impact med, effort S).** `git push` with no rebase fails if Hugh pushes during the 5–9 min run, and that day's lock update is lost. Use `for i in 1 2 3; do git pull --rebase --autostash && git push && break; sleep 5; done`. Also: .gitignore ignores `data/raw/` and `output/`, but the job uses `git add -f` on them. Un-ignore the files you mean to version (storage.csv, storage_regional.csv, supply_monthly.csv) so a local `git status` shows them.

**R7. Weather cache and reproducibility (impact med, effort S).** The cache key is `weather-${{ github.run_id }}`, so a new entry is saved every day and the cache is lost if evicted. A cold start re-downloads 26 years × 21 cities and will get 429s. Commit `data/raw/weather_daily.csv.gz` (a few MB) or the weekly degree days. Pin dependencies: CI installed numpy 2.5.5 and pandas 3.x, and the logs already show `Pandas4Warning` (weather.py:97, features.py:103, synthetic.py:21). Add a `requirements.lock` (`pip-compile` / `uv pip compile`) and a weekly job that tests unpinned versions. Add `PYTHONUNBUFFERED=1`: all run.py output is stamped at one second (`20:00:21`), so if the job times out you lose the log. Seeds are fine (Ridge is deterministic, HGB uses `random_state`).

## 3. Test gaps (add these)
1. `report_due` against the EIA exception table (Dec 23 2026, Jun 18 2025), plus a guard that every `logged_at < release`.
2. `fetch_storage` with a successful but *stale* download, or a cache fallback after the release → freshness error.
3. `fetch_regional`/`fetch_supply` with 403 and no cache → a note naming the input and the reason; with a stale cache → the model is excluded from the nowcast and listed as stale.
4. `walk_forward` without supply → `NOTES` names the missing columns, not "no 'cust' input".
5. Empty nowcast → nowcast.csv rewritten with status, and the site shows a banner instead of the old numbers.
6. The pinned model stays published when another candidate wins validation, or when an optional input fails.
7. The evaluation week set doesn't change when an optional model drops out.
8. The weather forecast step with a 429 on city 1 → last-good is used and flagged; archive values win on overlap (already covered).
9. A `parse_xls` header that doesn't say "Date" → raise an error instead of silently parsing from row 0 (storage.py:25-26).
10. The website builds from a run with missing inputs, and the text names the reason.

## 4. Code-quality items (file:line)
- models.py:152 — the misleading skip reason (see R2).
- website.py:594-597 — "The published model changed from ridge + supply data to ridge, customer-weighted weather **when newer candidates were added**". This is false (the switch happened because downloads failed). It also only compares the last two models used; the log contains 3.
- website.py:673/691 — the page header shows today's date, not the data's timestamp.
- storage.py:140 `SPANS`, models.py:107 `NOTES` — module-level mutable globals that leak between runs and tests. Return them instead.
- supply.py:17-24 duplicates storage.py:20-31 (xls parsing). forecastlog.py:27 duplicates the holiday logic in features.py:46-56.
- `fetch_regional(refresh=True)` / `fetch_supply(refresh=True)` default to downloading, but `fetch_storage(refresh=False)` doesn't. The same flag name means opposite defaults.
- storage.py:178 — when the htm page is empty, it falls back to `REGION_XLS`, which config says "stopped updating in May": silently using stale data.
- run.py:130-131 — `regional = monthly = None` set after the if/else instead of in the demo branch. run.py:138 `sys.exit(main())` where main returns None. run.py:54-63 — diagnostics hard-coded to "East", with an import inside the function. run.py:1 docstring says to use step*.py "rather than this", but CI runs it.
- weather.py:42 `raise RuntimeError("unreachable")`; repeated `import time`/`requests` inside functions (weather.py:24, 69; storage.py:52, 75, 166).
- README.md:20 and step3_run_real_data.py say "17 cities" (there are 21).

## 5. Wrong or misleading on the site
- "The published model changed from ridge + supply data to ridge, customer-weighted weather when newer candidates were added" — false; the cause was an EIA outage.
- "Every forecast below was published and saved before EIA released the number" — true today, false after today's run unless R4/§0 is fixed.
- "Updated automatically every day after EIA's report" — runs start anywhere from 06:00 to 23:00 UTC, and since Dec 19 the storage data hasn't actually updated.
- The headline holdout figure (12.6 vs 11.8 Bcf) changes depending on which downloads worked. Pin the model and fix the scoring week set.

## Patches

**1. models.py — the real skip reason**
```diff
-def _frames_for(M, frames: dict) -> dict | None:
+def _frames_for(M, frames: dict) -> tuple[dict | None, str]:
     if M.frame == "regions":
         regs = frames.get("regions")
-        return dict(regs) if regs and all(set(M.features) <= set(f.columns) for f in regs.values()) else None
+        if not regs:
+            return None, "no regional storage data"
+        miss = sorted(set(M.features) - set.intersection(*(set(f.columns) for f in regs.values())))
+        return (None, f"missing columns {miss}") if miss else (dict(regs), "")
     f = frames.get(M.frame)
-    return {"": f} if f is not None and set(M.features) <= set(f.columns) else None
+    if f is None:
+        return None, f"no '{M.frame}' frame"
+    miss = sorted(set(M.features) - set(f.columns))
+    return (None, f"missing columns {miss} (supply data not loaded?)") if miss else ({"": f}, "")
@@ walk_forward / nowcast
-        fs = _frames_for(M, frames)
+        fs, why = _frames_for(M, frames)
         if fs is None:
-            NOTES[M.name] = f"skipped: no '{M.frame}' input"
+            NOTES[M.name] = f"skipped: {why}"
```

**2. run.py — publish the pinned model, record health, never keep a stale nowcast**
```diff
-    best = val.sort_values("MAE (Bcf)").iloc[0]["model"]
+    winner = val.sort_values(["MAE (Bcf)", "model"], kind="stable").iloc[0]["model"]
+    avail = set(pred["model"])
+    best = next(m for m in [config.PUBLISHED_MODEL, *config.FALLBACK_MODELS] if m in avail)
+    health = {"published": best, "pinned": config.PUBLISHED_MODEL, "validation_winner": winner,
+              "status": "ok" if best == config.PUBLISHED_MODEL else "degraded",
+              "inputs_asof": inputs_asof, "warnings": warnings}
+    (out / "health.json").write_text(json.dumps(health, indent=1, default=str))
@@
-    if not now.empty:
-        now.round(...).to_csv(out / "nowcast.csv", index=False)
+    (now if not now.empty else pd.DataFrame(columns=["week_ending", "model", "pred"])) \
+        .assign(generated_at=pd.Timestamp.now(tz="UTC").isoformat(), status=health["status"]) \
+        .round({"pred": 1, "lower": 1, "upper": 1}).to_csv(out / "nowcast.csv", index=False)
```

**3. update.yml**
```diff
+env:
+  PYTHONUNBUFFERED: "1"
+  EIA_API_KEY: ${{ secrets.EIA_API_KEY }}
 on:
   schedule:
-    - cron: "7 16 * * *"
+    - cron: "30 21 * * 2"     # Tue evening
+    - cron: "0 12 * * 3,4"    # ~07:00 ET Wed/Thu, before any lock
+    - cron: "0 18 * * *"      # after the release, scoring
@@
-          path: data/raw/weather_daily.csv
-          key: weather-${{ github.run_id }}
+          path: data/raw/weather_daily.csv
+          key: weather-${{ hashFiles('gasstore/config.py') }}-${{ github.run_id }}
+          restore-keys: weather-${{ hashFiles('gasstore/config.py') }}-
@@
-          git add -f docs output/real data/raw/storage.csv data/forecast_log.csv data/consensus.csv
+          git add -f docs output/real data/raw/storage.csv data/raw/storage_regional.csv \
+                     data/raw/supply_monthly.csv data/forecast_log.csv data/consensus.csv
           if git diff --cached --quiet; then echo "No changes"; exit 0; fi
           git commit -m "Nowcast update $(date -u +%Y-%m-%d)"
-          git push
+          for i in 1 2 3; do git pull --rebase --autostash && git push && break; sleep 10; done
+      - name: Fail loudly if inputs are stale (after publishing the banner)
+        run: python -m gasstore.health --strict
```

**4. forecastlog.py — EIA's actual schedule**
```diff
+# From https://ir.eia.gov/ngs/schedule.html (update every December).
+RELEASE_EXCEPTIONS = {  # week_ending -> release time ET
+    "2025-06-13": "2025-06-18 12:00", "2025-11-21": "2025-11-26 12:00",
+    "2025-12-19": "2025-12-29 12:00", "2025-12-26": "2025-12-31 12:00",
+    "2026-11-20": "2026-11-25 12:00", "2026-12-18": "2026-12-23 12:00",
+    "2027-11-05": "2027-11-10 12:00", "2027-11-19": "2027-11-24 12:00",
+}
 def report_due(week_ending) -> pd.Timestamp:
     w = pd.Timestamp(week_ending)
+    default = pd.Timestamp((w + pd.Timedelta(days=6)).date()).tz_localize(ET) + pd.Timedelta(hours=10, minutes=30)
+    exc = RELEASE_EXCEPTIONS.get(f"{w:%Y-%m-%d}")
+    return min(default, pd.Timestamp(exc).tz_localize(ET)) if exc else default
```
(Later releases, such as Veterans Day on a Friday, keep the earlier Thursday lock, which is conservative. Remove the old heuristic.)
