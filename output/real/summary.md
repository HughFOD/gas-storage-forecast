# Natural gas storage nowcast: results (analyze data)

Last EIA week in the data: **2026-12-04**. Every forecast was made using only information available before that week's release (walk-forward). The model was chosen on 2018-2021; the headline is scored on 2022 onward, 257 weeks the model choices never saw.

## Headline

- Best model: **Ridge + supply data**, average miss **11.8 Bcf** a week, vs **31.2 Bcf** for the 5-year average (62% smaller).
- Beat the 5-year average in **74%** of weeks.
- Called the direction of the surprise vs the 5-year average correctly in **88%** of weeks.
- The 80% range contained the real number **84%** of the time.

## All methods, 2022 onward, 257 weeks the model choices never saw

| model                            |   MAE (Bcf) |   RMSE (Bcf) |   bias (Bcf) |   beats 5-yr avg (% of weeks) |   surprise direction right (%) |   80% range covered (%) |
|:---------------------------------|------------:|-------------:|-------------:|------------------------------:|-------------------------------:|------------------------:|
| Weather-adjusted 5-yr avg        |        18.5 |         24   |         -1.6 |                          62.6 |                           79.7 |                    80.5 |
| Ridge regression                 |        13   |         16.9 |         -4   |                          72.4 |                           86.5 |                    83.3 |
| Gradient boosting                |        16.2 |         21.5 |         -2.5 |                          68.5 |                           82   |                    80.5 |
| Ridge, customer-weighted weather |        12.6 |         16.4 |         -3   |                          73.5 |                           86.5 |                    82.5 |
| Ridge + supply data              |        11.8 |         15.7 |          0.2 |                          73.5 |                           88.3 |                    83.7 |
| Regional model                   |        13.6 |         17.9 |         -1.3 |                          75.5 |                           87.4 |                    81.3 |
| 5-year average                   |        31.2 |         45.4 |         -0.4 |                           0   |                          nan   |                    81.3 |
| Same week last year              |        40.3 |         59.9 |         -0.8 |                          38.5 |                           53.2 |                    80.9 |
| Last week's change               |        34.8 |         53.1 |         -0   |                          46.3 |                           64.9 |                    79.8 |

## All methods, 2018 onward

| model                            |   MAE (Bcf) |   RMSE (Bcf) |   bias (Bcf) |   beats 5-yr avg (% of weeks) |   surprise direction right (%) |   80% range covered (%) |
|:---------------------------------|------------:|-------------:|-------------:|------------------------------:|-------------------------------:|------------------------:|
| Weather-adjusted 5-yr avg        |        20.3 |         26.1 |         -2.7 |                          57.5 |                           74.8 |                    77.1 |
| Ridge regression                 |        14.4 |         18.4 |         -5.1 |                          69.5 |                           85.2 |                    80.4 |
| Gradient boosting                |        17.8 |         24.2 |         -2.2 |                          65.5 |                           80.5 |                    79.7 |
| Ridge, customer-weighted weather |        14.1 |         17.9 |         -4.9 |                          69.5 |                           84.5 |                    79.5 |
| Ridge + supply data              |        13   |         16.8 |         -0.1 |                          71.9 |                           88   |                    82.4 |
| Regional model                   |        14   |         18.1 |         -3.2 |                          72.5 |                           85.8 |                    79   |
| 5-year average                   |        30.1 |         44.2 |         -0.8 |                           0   |                          nan   |                    81.6 |
| Same week last year              |        39.8 |         58.3 |         -0.6 |                          37.3 |                           51.5 |                    79.5 |
| Last week's change               |        34.6 |         51.8 |         -0.4 |                          43.1 |                           64   |                    79.5 |

## Nowcast for weeks EIA hasn't released yet

- Week ending **Fri Dec 11, 2026**: **-44 Bcf** (80% range -67 to -26); 5-year average -97 (1 of 7 days use forecast weather, so less certain). EIA releases it Thu Dec 17.
- Week ending **Fri Dec 18, 2026**: **-81 Bcf** (80% range -104 to -63); 5-year average -98 (7 of 7 days use forecast weather, so less certain). EIA releases it Thu Dec 24.

## Model vs analyst consensus

Over 6 weeks from data/consensus.csv: model miss 16.7 Bcf vs consensus 5.0 Bcf; model closer in 0% of weeks.

## Data checks

- unexplained change: 5

Details in quality.csv.
