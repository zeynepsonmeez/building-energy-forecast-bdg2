# Data audit — BDG2 raw files

## Files

| File | Rows | Columns |
|---|---|---|
| electricity.csv | 17,544 | 1,579 (timestamp + 1,578 buildings) |
| metadata.csv | 1,636 | 32 |
| weather.csv | 331,166 | 10 |

- Period: 2016-01-01 00:00:00 – 2017-12-31 23:00:00 (local time)
- Duplicate timestamps: 0 · missing hours vs. a regular hourly grid: 0
- electricity.csv read time (pandas): 3.8 s

## Target (electricity, kWh)

- Missing: 4.74% · zero: 4.19% · negative: 0
- Missing in 2016: 5.37%
- Missing in 2017: 4.11%

## Building types (all electricity buildings)

| Type | Buildings | Share |
|---|---|---|
| Education | 604 | 38.28% |
| Office | 296 | 18.76% |
| Entertainment/public assembly | 203 | 12.86% |
| Public services | 166 | 10.52% |
| Lodging/residential | 149 | 9.44% |
| Healthcare | 27 | 1.71% |
| Other | 26 | 1.65% |
| Parking | 23 | 1.46% |
| (missing) | 19 | 1.20% |
| Warehouse/storage | 14 | 0.89% |
| Retail | 11 | 0.70% |
| Manufacturing/industrial | 11 | 0.70% |
| Services | 9 | 0.57% |
| Technology/science | 7 | 0.44% |
| Food sales and service | 6 | 0.38% |
| Utility | 4 | 0.25% |
| Religious worship | 3 | 0.19% |

## Candidate buildings

- 2016 completeness ≥ 90%: 1344 buildings
- … and in the 5 selected types: 1218 buildings

| Type | Candidates |
|---|---|
| Education | 525 |
| Office | 262 |
| Entertainment/public assembly | 174 |
| Public services | 138 |
| Lodging/residential | 119 |

## Quality issues in the 1218 candidates

| Issue | Buildings affected | Share of cells |
|---|---|---|
| Zero runs ≥ 24 h | 419 (34%) | 3.84% |
| Constant non-zero runs ≥ 24 h (stuck meter) | 367 (30%) | 3.91% |
| Spikes: log1p(kWh) > median + 5·IQR (2016-fitted) | 96 | 0.39% |
| Missing | – | 1.30% |

## Weather missingness

| Column | Missing |
|---|---|
| timestamp | 0.00% |
| site_id | 0.00% |
| airTemperature | 0.04% |
| cloudCoverage | 51.63% |
| dewTemperature | 0.10% |
| precipDepth1HR | 40.22% |
| precipDepth6HR | 94.52% |
| seaLvlPressure | 6.53% |
| windDirection | 3.93% |
| windSpeed | 0.17% |

## Metadata missingness

| Column | Missing |
|---|---|
| site_id | 0.00% |
| sqm | 0.00% |
| sqft | 0.00% |
| timezone | 0.00% |
| sub_primaryspaceusage | 1.28% |
| primaryspaceusage | 1.28% |
| site_id_kaggle | 2.26% |
| electricity | 3.55% |
| building_id_kaggle | 11.43% |
| lat | 14.49% |
| lng | 14.49% |
| yearbuilt | 50.06% |
| subindustry | 64.61% |
| industry | 64.61% |
| chilledwater | 66.08% |
| numberoffloors | 73.04% |
| steam | 77.38% |
| eui | 81.72% |
| occupants | 85.94% |
| heatingtype | 86.86% |
| hotwater | 88.69% |
| rating | 88.75% |
| gas | 89.18% |
| source_eui | 90.04% |
| site_eui | 90.04% |
| energystarscore | 90.04% |
| water | 91.08% |
| irrigation | 97.74% |
| date_opened | 98.72% |
| leed_level | 99.02% |
| solar | 99.69% |
