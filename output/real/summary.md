# Natural gas storage nowcast: results (analyze data)

Last EIA week in the data: **2026-12-18**. Every forecast was made using only information available before that week's release (walk-forward). The model was chosen on 2018-2021; the headline is scored on 2022 onward, 259 weeks the model choices never saw.

## Headline

- Best model: **Ridge + supply data**, average miss **11.8 Bcf** a week, vs **31.1 Bcf** for the 5-year average (62% smaller).
- Beat the 5-year average in **73%** of weeks.
- Called the direction of the surprise vs the 5-year average correctly in **88%** of weeks.
- The 80% range contained the real number **83%** of the time.

## All methods, 2022 onward, 259 weeks the model choices never saw

| model                            |   MAE (Bcf) |   RMSE (Bcf) |   bias (Bcf) |   beats 5-yr avg (% of weeks) |   surprise direction right (%) |   80% range covered (%) |
|:---------------------------------|------------:|-------------:|-------------:|------------------------------:|-------------------------------:|------------------------:|
| Weather-adjusted 5-yr avg        |        18.6 |         24.1 |         -1.4 |                          62.5 |                           79.8 |                    80.7 |
| Ridge regression                 |        13.1 |         16.9 |         -3.9 |                          72.2 |                           86.5 |                    82.6 |
| Gradient boosting                |        16.1 |         21.4 |         -2.4 |                          68.3 |                           82.1 |                    79.2 |
| Ridge, customer-weighted weather |        12.6 |         16.3 |         -2.9 |                          73.4 |                           86.5 |                    83.4 |
| Ridge + supply data              |        11.8 |         15.6 |          0.3 |                          73.4 |                           88.3 |                    83   |
| Regional model                   |        13.5 |         17.8 |         -1.4 |                          75.3 |                           87.4 |                    82.6 |
| 5-year average                   |        31.1 |         45.3 |         -0.6 |                           0   |                          nan   |                    79.5 |
| Same week last year              |        40.7 |         60.2 |         -1.5 |                          38.2 |                           52.9 |                    79.2 |
| Last week's change               |        34.8 |         53   |          0.3 |                          46.3 |                           65   |                    80.3 |

## All methods, 2018 onward

| model                            |   MAE (Bcf) |   RMSE (Bcf) |   bias (Bcf) |   beats 5-yr avg (% of weeks) |   surprise direction right (%) |   80% range covered (%) |
|:---------------------------------|------------:|-------------:|-------------:|------------------------------:|-------------------------------:|------------------------:|
| Weather-adjusted 5-yr avg        |        20.3 |         26.1 |         -2.5 |                          57.5 |                           74.8 |                    79.6 |
| Ridge regression                 |        14.4 |         18.4 |         -5   |                          69.4 |                           85.3 |                    82.7 |
| Gradient boosting                |        17.8 |         24.1 |         -2.1 |                          65.4 |                           80.5 |                    80.5 |
| Ridge, customer-weighted weather |        14.1 |         17.9 |         -4.9 |                          69.4 |                           84.5 |                    82.7 |
| Ridge + supply data              |        13   |         16.8 |         -0   |                          71.8 |                           88   |                    81.7 |
| Regional model                   |        13.9 |         18   |         -3.2 |                          72.4 |                           85.8 |                    80.8 |
| 5-year average                   |        30   |         44.2 |         -0.9 |                           0   |                          nan   |                    78.8 |
| Same week last year              |        40   |         58.5 |         -0.9 |                          37.2 |                           51.4 |                    78.6 |
| Last week's change               |        34.6 |         51.8 |         -0.2 |                          43.2 |                           64.1 |                    79.6 |

## Nowcast for weeks EIA hasn't released yet

- Week ending **Fri Dec 25, 2026**: **-66 Bcf** (80% range -86 to -46); 5-year average -118 (3 of 7 days use forecast weather, so less certain). EIA releases it Thu Dec 31.

## Model vs analyst consensus

Over 6 weeks from data/consensus.csv: model miss 16.7 Bcf vs consensus 5.0 Bcf; model closer in 0% of weeks.

## Data checks

- unexplained change: 5

Details in quality.csv.
