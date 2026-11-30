# Error analysis — test period, Random Forest with history

Relative error = sum |actual − predicted| / sum actual (%). Bias = sum(actual − predicted) / sum actual (positive = under-prediction).

## By building type

| space_usage     |   Random Forest (with history) |   Seasonal naive (last week) |   bias % |
|:----------------|-------------------------------:|-----------------------------:|---------:|
| Education       |                            6.6 |                          8.2 |      3.0 |
| Entertainment   |                           14.5 |                         19.5 |      4.0 |
| Lodging         |                            8.3 |                         12.2 |      2.4 |
| Office          |                           12.0 |                         15.6 |      4.0 |
| Public services |                            8.6 |                         12.8 |      1.3 |

## By hour (weekday / weekend)

|   hour |   ('Random Forest (with history)', 0) |   ('Random Forest (with history)', 1) |   ('Seasonal naive (last week)', 0) |   ('Seasonal naive (last week)', 1) |   ('bias %', 0) |   ('bias %', 1) |
|-------:|--------------------------------------:|--------------------------------------:|------------------------------------:|------------------------------------:|----------------:|----------------:|
|      0 |                                   8.9 |                                   9.6 |                                11.8 |                                13.2 |             3.0 |             4.1 |
|      1 |                                   8.5 |                                   8.4 |                                11.5 |                                11.0 |             2.9 |             3.3 |
|      2 |                                   8.1 |                                   9.1 |                                11.0 |                                12.7 |             2.1 |             3.6 |
|      3 |                                   7.7 |                                   8.4 |                                10.8 |                                11.5 |             1.8 |             3.3 |
|      4 |                                   7.7 |                                   7.7 |                                10.8 |                                11.2 |             1.5 |             3.4 |
|      5 |                                   7.7 |                                   8.3 |                                10.7 |                                11.0 |             1.9 |             2.5 |
|      6 |                                   8.4 |                                   8.4 |                                11.3 |                                11.6 |             2.2 |             2.5 |
|      7 |                                   8.9 |                                   8.9 |                                11.6 |                                11.9 |             2.9 |             1.8 |
|      8 |                                   9.4 |                                   9.3 |                                12.5 |                                12.5 |             3.1 |             1.4 |
|      9 |                                   9.9 |                                  10.0 |                                13.1 |                                13.1 |             3.4 |             1.3 |
|     10 |                                  10.8 |                                  11.1 |                                14.1 |                                13.7 |             3.9 |             1.1 |
|     11 |                                  10.6 |                                  11.1 |                                14.3 |                                13.9 |             4.0 |             1.6 |
|     12 |                                  10.4 |                                  11.4 |                                13.9 |                                14.3 |             3.8 |             2.4 |
|     13 |                                  10.3 |                                  11.2 |                                13.7 |                                14.7 |             4.1 |             2.4 |
|     14 |                                  10.4 |                                  11.2 |                                14.0 |                                14.8 |             4.3 |             2.6 |
|     15 |                                  10.4 |                                  11.4 |                                13.8 |                                15.1 |             4.1 |             2.9 |
|     16 |                                  10.3 |                                  11.4 |                                13.5 |                                15.4 |             4.2 |             3.0 |
|     17 |                                  10.2 |                                  11.5 |                                13.5 |                                15.7 |             3.9 |             3.5 |
|     18 |                                  10.1 |                                  11.2 |                                13.3 |                                15.8 |             3.8 |             3.6 |
|     19 |                                  10.1 |                                  11.4 |                                13.2 |                                15.7 |             3.7 |             3.6 |
|     20 |                                  10.0 |                                  11.5 |                                13.1 |                                15.5 |             3.5 |             3.8 |
|     21 |                                   9.7 |                                  11.2 |                                13.0 |                                15.1 |             3.3 |             4.0 |
|     22 |                                   9.7 |                                  10.6 |                                13.2 |                                14.6 |             2.5 |             4.5 |
|     23 |                                   9.5 |                                  10.2 |                                12.4 |                                14.2 |             2.2 |             4.6 |

## Ten worst days (all buildings pooled)

| date                |   Random Forest (with history) |   Seasonal naive (last week) |   bias % | weekday   |
|:--------------------|-------------------------------:|-----------------------------:|---------:|:----------|
| 2017-11-25 00:00:00 |                           28.1 |                         42.9 |    -12.7 | Saturday  |
| 2017-12-08 00:00:00 |                           21.6 |                         22.5 |     -5.3 | Friday    |
| 2017-11-27 00:00:00 |                           20.8 |                         20.7 |     13.2 | Monday    |
| 2017-12-09 00:00:00 |                           19.6 |                         12.8 |     14.2 | Saturday  |
| 2017-11-24 00:00:00 |                           18.7 |                         33.4 |     -6.2 | Friday    |
| 2017-11-28 00:00:00 |                           18.4 |                         11.3 |     13.8 | Tuesday   |
| 2017-10-03 00:00:00 |                           18.0 |                         18.6 |      9.6 | Tuesday   |
| 2017-11-23 00:00:00 |                           15.7 |                         24.0 |     -7.7 | Thursday  |
| 2017-09-04 00:00:00 |                           14.7 |                         20.8 |     -4.6 | Monday    |
| 2017-09-11 00:00:00 |                           14.2 |                         19.7 |     10.6 | Monday    |

## Ten worst buildings

| building_id              | type          | site   |   CV(RMSE) % |   naive CV(RMSE) % |   NMBE % |   test ÷ 2016 mean |   test hours scored |   worst week share of error % |
|:-------------------------|:--------------|:-------|-------------:|-------------------:|---------:|-------------------:|--------------------:|------------------------------:|
| Fox_assembly_Jerrod      | Entertainment | Fox    |        192.9 |              205.3 |     11.2 |                1.0 |                4116 |                           9.7 |
| Eagle_assembly_Candice   | Entertainment | Eagle  |        111.9 |              130.5 |     23.5 |                1.1 |                4416 |                           5.3 |
| Hog_office_Thomas        | Office        | Hog    |        111.6 |              117.6 |     25.0 |                0.4 |                3634 |                           8.9 |
| Rat_assembly_Gerald      | Entertainment | Rat    |        108.4 |               58.8 |    -24.1 |                0.2 |                3884 |                          21.9 |
| Lamb_assembly_Dorathy    | Entertainment | Lamb   |         90.5 |              107.3 |      4.0 |                0.3 |                1105 |                          18.9 |
| Lamb_office_Donita       | Office        | Lamb   |         80.2 |              107.9 |      1.2 |                1.0 |                1153 |                          29.1 |
| Bull_office_Efren        | Office        | Bull   |         74.5 |              100.6 |      2.0 |                0.9 |                4415 |                          17.0 |
| Lamb_education_Logan     | Education     | Lamb   |         62.9 |               69.0 |      7.4 |                0.7 |                2784 |                           7.5 |
| Bobcat_assembly_Franklin | Entertainment | Bobcat |         47.7 |               63.9 |      7.4 |                0.9 |                4410 |                           7.8 |
| Wolf_education_Josefa    | Education     | Wolf   |         47.2 |               63.0 |      8.3 |                0.9 |                4415 |                           6.7 |

Median over all buildings: CV(RMSE) 16.8 %, worst-week share of error 8.2 % (an even spread over the ~26 test weeks would be ~4 %).

## Example buildings in the figure

- well predicted (10th percentile): Rat_public_Mabel
- typical (median): Eagle_lodging_Edgardo
- poorly predicted (worst): Fox_assembly_Jerrod
