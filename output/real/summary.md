# Natural gas storage nowcast: results (analyze data)

Last EIA week in the data: **2026-12-25**. Every forecast was made using only information available before that week's release (walk-forward). The model was chosen on 2018-2021; the headline is scored on 2022 onward, 260 weeks the model choices never saw.

## Headline

- Best model: **Ridge + supply data**, average miss **11.8 Bcf** a week, vs **31.2 Bcf** for the 5-year average (62% smaller).
- Beat the 5-year average in **73%** of weeks.
- Called the direction of the surprise vs the 5-year average correctly in **88%** of weeks.
- The 80% range contained the real number **83%** of the time.

## All methods, 2022 onward, 260 weeks the model choices never saw

| model                            |   MAE (Bcf) |   RMSE (Bcf) |   bias (Bcf) |   beats 5-yr avg (% of weeks) |   surprise direction right (%) |   80% range covered (%) |
|:---------------------------------|------------:|-------------:|-------------:|------------------------------:|-------------------------------:|------------------------:|
| Weather-adjusted 5-yr avg        |        18.5 |         24   |         -1.4 |                          62.7 |                           79.9 |                    80.8 |
| Ridge regression                 |        13.1 |         16.9 |         -3.8 |                          72.3 |                           86.6 |                    82.7 |
| Gradient boosting                |        16.1 |         21.4 |         -2.4 |                          68.5 |                           82.1 |                    79.2 |
| Ridge, customer-weighted weather |        12.6 |         16.3 |         -2.9 |                          73.5 |                           86.6 |                    83.5 |
| Ridge + supply data              |        11.8 |         15.6 |          0.3 |                          73.5 |                           88.4 |                    83.1 |
| Regional model                   |        13.5 |         17.8 |         -1.4 |                          75.4 |                           87.5 |                    82.7 |
| 5-year average                   |        31.2 |         45.3 |         -0.7 |                           0   |                          nan   |                    79.6 |
| Same week last year              |        40.7 |         60.2 |         -1.3 |                          38.1 |                           53.1 |                    79.2 |
| Last week's change               |        34.8 |         52.9 |          0.2 |                          46.5 |                           65.2 |                    80.4 |

## All methods, 2018 onward

| model                            |   MAE (Bcf) |   RMSE (Bcf) |   bias (Bcf) |   beats 5-yr avg (% of weeks) |   surprise direction right (%) |   80% range covered (%) |
|:---------------------------------|------------:|-------------:|-------------:|------------------------------:|-------------------------------:|------------------------:|
| Weather-adjusted 5-yr avg        |        20.3 |         26.1 |         -2.5 |                          57.6 |                           74.9 |                    79.6 |
| Ridge regression                 |        14.4 |         18.4 |         -5   |                          69.5 |                           85.3 |                    82.7 |
| Gradient boosting                |        17.7 |         24.1 |         -2.2 |                          65.5 |                           80.6 |                    80.6 |
| Ridge, customer-weighted weather |        14.1 |         17.9 |         -4.8 |                          69.5 |                           84.6 |                    82.7 |
| Ridge + supply data              |        12.9 |         16.7 |          0   |                          71.9 |                           88.1 |                    81.8 |
| Regional model                   |        13.9 |         18   |         -3.2 |                          72.5 |                           85.8 |                    80.8 |
| 5-year average                   |        30.1 |         44.2 |         -1   |                           0   |                          nan   |                    78.9 |
| Same week last year              |        40   |         58.5 |         -0.8 |                          37.1 |                           51.5 |                    78.7 |
| Last week's change               |        34.5 |         51.7 |         -0.3 |                          43.3 |                           64.2 |                    79.6 |

## Nowcast for weeks EIA hasn't released yet

- Week ending **Fri Jan 01, 2027**: **-68 Bcf** (80% range -87 to -48); 5-year average -85 (1 of 7 days use forecast weather, so less certain). EIA releases it Thu Jan 07.

## Model vs analyst consensus

Over 6 weeks from data/consensus.csv: model miss 16.7 Bcf vs consensus 5.0 Bcf; model closer in 0% of weeks.

## Data checks

- unexplained change: 5

Details in quality.csv.
