# Cleaning and selection

## Cleaning rules — all 1,578 buildings

| rule                      |   buildings |   readings |   share_of_observed_% |
|:--------------------------|------------:|-----------:|----------------------:|
| zero run >= 24 h          |         538 |    1024246 |                  3.88 |
| stuck meter >= 24 h       |         447 |    1926095 |                  7.30 |
| spike > 3x training p99.9 |          75 |      26555 |                  0.10 |

## Cleaning rules — 200 selected buildings

| rule                      |   buildings |   readings |   share_of_observed_% |
|:--------------------------|------------:|-----------:|----------------------:|
| zero run >= 24 h          |          57 |      51909 |                  1.50 |
| stuck meter >= 24 h       |          53 |     112149 |                  3.23 |
| spike > 3x training p99.9 |          11 |         30 |                  0.00 |

## Selection (2016 completeness after cleaning ≥ 90%, 40 per type, seed 42)

| space_usage                   |   eligible |   selected |
|:------------------------------|-----------:|-----------:|
| Education                     |        455 |         40 |
| Office                        |        216 |         40 |
| Entertainment/public assembly |        139 |         40 |
| Public services               |        116 |         40 |
| Lodging/residential           |         90 |         40 |

## Modelling table

- 3,508,800 rows = 200 buildings × 17,544 hours
- Target missing: 1.12% before cleaning → 5.80% after
- Air temperature missing after 3 h forward fill: 0.07%
