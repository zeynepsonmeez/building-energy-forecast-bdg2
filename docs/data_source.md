# Data Source and Licence

**Dataset:** Building Data Genome Project 2 (BDG2)
**Verified:** 17 November 2026 (files downloaded and audited)

## Access

| Source | Location | Licence |
|---|---|---|
| GitHub repository | https://github.com/buds-lab/building-data-genome-project-2 | CC BY-SA (LICENSE file; titled "4.0 Unported", text is 3.0) |
| Zenodo v1.0 archive | https://doi.org/10.5281/zenodo.3887306 | CC BY 4.0 (Zenodo API record) |
| Data descriptor paper | https://doi.org/10.1038/s41597-020-00712-x | CC BY 4.0 |

The two sources state different licences, so this project follows the more restrictive one,
**CC BY-SA**: the source is credited, changes are documented, and no raw or processed data is
redistributed here (`data/` is git-ignored). Run `python -m src.data.download` to fetch it.

## Files used

Files are downloaded from the repository's Git LFS media URLs (`configs/config.yaml` → `source`).

| File | Path in source repo | Content |
|---|---|---|
| electricity.csv | data/meters/raw/electricity.csv | Hourly electricity use in kWh; rows = hours, columns = buildings |
| metadata.csv | data/metadata/metadata.csv | Building attributes (primary use, floor area, site, timezone, …) |
| weather.csv | data/weather/weather.csv | Hourly weather per site (NOAA ISD-Lite) |

All timestamps are **local time**, so meters and weather join on `site_id + timestamp`.
The unit and UTC-alignment errors of the Kaggle (GEPIII) release are fixed in BDG2 (Miller et al., 2020).

## Preprocessing already applied by the source

According to the data descriptor, even the `raw` folder has had negative readings set to NaN,
constant or duplicate meters removed, and values above mean + 3 SD of the log-transformed series
set to NaN. That last threshold was computed over both years, i.e. it includes our test period —
a small source-level leakage that is reported as a limitation.

## Personal data and ethics

No personal data. Buildings carry pseudonyms (e.g. `Raven_Education_Nina`) and locations are
city-level. High-resolution consumption can still reveal a building's occupancy pattern.

## Citation

Miller, C., Kathirgamanathan, A., Picchetti, B., Arjunan, P., Park, J. Y., Nagy, Z., Raftery, P.,
Hobson, B. W., Shi, Z., & Meggers, F. (2020). The Building Data Genome Project 2, energy meter data
from the ASHRAE Great Energy Predictor III competition. *Scientific Data, 7*, 368.
https://doi.org/10.1038/s41597-020-00712-x
