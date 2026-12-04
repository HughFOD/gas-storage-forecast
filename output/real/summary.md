# Natural gas storage nowcast: results (analyze data)

Last EIA week in the data: **2026-11-27**. Every forecast was made using only information available before that week's release (walk-forward). The model was chosen on 2018-2021; the headline is scored on 2022 onward, 256 weeks the model choices never saw.

## Headline

- Best model: **Ridge + supply data**, average miss **11.8 Bcf** a week, vs **31.0 Bcf** for the 5-year average (62% smaller).
- Beat the 5-year average in **73%** of weeks.
- Called the direction of the surprise vs the 5-year average correctly in **88%** of weeks.
- The 80% range contained the real number **75%** of the time.

## All methods, 2022 onward, 256 weeks the model choices never saw

| model                            |   MAE (Bcf) |   RMSE (Bcf) |   bias (Bcf) |   beats 5-yr avg (% of weeks) |   surprise direction right (%) |   80% range covered (%) |
|:---------------------------------|------------:|-------------:|-------------:|------------------------------:|-------------------------------:|------------------------:|
| Weather-adjusted 5-yr avg        |        18.4 |         24   |         -1.5 |                          62.5 |                           79.6 |                    75   |
| Ridge regression                 |        13.1 |         17   |         -4   |                          72.3 |                           86.4 |                    79.3 |
| Gradient boosting                |        16.2 |         21.5 |         -2.5 |                          68.4 |                           81.9 |                    73.4 |
| Ridge, customer-weighted weather |        12.6 |         16.4 |         -3.1 |                          73.4 |                           86.4 |                    77   |
| Ridge + supply data              |        11.8 |         15.7 |          0.2 |                          73.4 |                           88.2 |                    75.4 |
| Regional model                   |        13.6 |         17.9 |         -1.4 |                          75.4 |                           87.3 |                    77.7 |
| 5-year average                   |        31   |         45.1 |         -0.1 |                           0   |                          nan   |                    77   |
| Same week last year              |        39.8 |         59.3 |         -0.2 |                          38.7 |                           53.4 |                    78.1 |
| Last week's change               |        34.9 |         53.2 |         -0   |                          46.1 |                           64.7 |                    76.2 |

## All methods, 2018 onward

| model                            |   MAE (Bcf) |   RMSE (Bcf) |   bias (Bcf) |   beats 5-yr avg (% of weeks) |   surprise direction right (%) |   80% range covered (%) |
|:---------------------------------|------------:|-------------:|-------------:|------------------------------:|-------------------------------:|------------------------:|
| Weather-adjusted 5-yr avg        |        20.3 |         26.1 |         -2.6 |                          57.4 |                           74.7 |                    74.9 |
| Ridge regression                 |        14.4 |         18.4 |         -5.1 |                          69.5 |                           85.2 |                    77.9 |
| Gradient boosting                |        17.8 |         24.2 |         -2.2 |                          65.4 |                           80.5 |                    76.1 |
| Ridge, customer-weighted weather |        14.2 |         17.9 |         -5   |                          69.5 |                           84.5 |                    77.2 |
| Ridge + supply data              |        13   |         16.8 |         -0.1 |                          71.8 |                           88   |                    77.2 |
| Regional model                   |        14   |         18.1 |         -3.2 |                          72.5 |                           85.7 |                    76.3 |
| 5-year average                   |        29.9 |         44.1 |         -0.6 |                           0   |                          nan   |                    77.9 |
| Same week last year              |        39.5 |         58   |         -0.2 |                          37.4 |                           51.6 |                    75.9 |
| Last week's change               |        34.6 |         51.9 |         -0.4 |                          43   |                           63.9 |                    76.8 |

## Nowcast for weeks EIA hasn't released yet

- Week ending **Fri Dec 04, 2026**: **-13 Bcf** (80% range -34 to +1); 5-year average -113 (6 of 7 days use forecast weather, so less certain). EIA releases it Thu Dec 10.

## Model vs analyst consensus

Over 4 weeks from data/consensus.csv: model miss 16.5 Bcf vs consensus 5.2 Bcf; model closer in 0% of weeks.

## Data checks

- unexplained change: 5

Details in quality.csv.
