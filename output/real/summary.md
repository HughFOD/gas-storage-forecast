# Natural gas storage nowcast: results (analyze data)

Last EIA week in the data: **2026-12-11**. Every forecast was made using only information available before that week's release (walk-forward). The model was chosen on 2018-2021; the headline is scored on 2022 onward, 258 weeks the model choices never saw.

## Headline

- Best model: **Ridge + supply data**, average miss **11.8 Bcf** a week, vs **31.2 Bcf** for the 5-year average (62% smaller).
- Beat the 5-year average in **74%** of weeks.
- Called the direction of the surprise vs the 5-year average correctly in **88%** of weeks.
- The 80% range contained the real number **84%** of the time.

## All methods, 2022 onward, 258 weeks the model choices never saw

| model                            |   MAE (Bcf) |   RMSE (Bcf) |   bias (Bcf) |   beats 5-yr avg (% of weeks) |   surprise direction right (%) |   80% range covered (%) |
|:---------------------------------|------------:|-------------:|-------------:|------------------------------:|-------------------------------:|------------------------:|
| Weather-adjusted 5-yr avg        |        18.5 |         24   |         -1.5 |                          62.8 |                           79.8 |                    80.6 |
| Ridge regression                 |        13   |         16.9 |         -3.9 |                          72.5 |                           86.5 |                    83.3 |
| Gradient boosting                |        16.1 |         21.4 |         -2.5 |                          68.6 |                           82.1 |                    80.6 |
| Ridge, customer-weighted weather |        12.6 |         16.3 |         -2.9 |                          73.6 |                           86.5 |                    82.6 |
| Ridge + supply data              |        11.8 |         15.6 |          0.3 |                          73.6 |                           88.3 |                    83.7 |
| Regional model                   |        13.6 |         17.8 |         -1.4 |                          75.6 |                           87.4 |                    81.4 |
| 5-year average                   |        31.2 |         45.4 |         -0.6 |                           0   |                          nan   |                    81.4 |
| Same week last year              |        40.6 |         60.2 |         -1.2 |                          38.4 |                           52.9 |                    80.6 |
| Last week's change               |        34.8 |         53   |          0.1 |                          46.5 |                           65   |                    79.8 |

## All methods, 2018 onward

| model                            |   MAE (Bcf) |   RMSE (Bcf) |   bias (Bcf) |   beats 5-yr avg (% of weeks) |   surprise direction right (%) |   80% range covered (%) |
|:---------------------------------|------------:|-------------:|-------------:|------------------------------:|-------------------------------:|------------------------:|
| Weather-adjusted 5-yr avg        |        20.3 |         26.1 |         -2.6 |                          57.6 |                           74.8 |                    77.1 |
| Ridge regression                 |        14.4 |         18.4 |         -5.1 |                          69.6 |                           85.3 |                    80.5 |
| Gradient boosting                |        17.7 |         24.1 |         -2.2 |                          65.5 |                           80.5 |                    79.8 |
| Ridge, customer-weighted weather |        14.1 |         17.9 |         -4.9 |                          69.6 |                           84.5 |                    79.5 |
| Ridge + supply data              |        13   |         16.8 |         -0   |                          71.9 |                           88   |                    82.4 |
| Regional model                   |        13.9 |         18   |         -3.2 |                          72.6 |                           85.8 |                    79   |
| 5-year average                   |        30.1 |         44.2 |         -0.9 |                           0   |                          nan   |                    81.7 |
| Same week last year              |        39.9 |         58.5 |         -0.8 |                          37.3 |                           51.4 |                    79.3 |
| Last week's change               |        34.5 |         51.8 |         -0.3 |                          43.3 |                           64.1 |                    79.5 |

## Nowcast for weeks EIA hasn't released yet

- Week ending **Fri Dec 18, 2026**: **-86 Bcf** (80% range -108 to -67); 5-year average -98 (6 of 7 days use forecast weather, so less certain). EIA releases it Thu Dec 24.

## Model vs analyst consensus

Over 6 weeks from data/consensus.csv: model miss 16.7 Bcf vs consensus 5.0 Bcf; model closer in 0% of weeks.

## Data checks

- unexplained change: 5

Details in quality.csv.
