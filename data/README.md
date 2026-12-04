# Data

| File | Real or synthetic | Description |
|---|---|---|
| `raw/kenya_county_daily_climate_2000_2025.parquet` | **Real** | NASA POWER daily `T2M_MAX`, `T2M`, `RH2M` at each county HQ, 2000-01-01 to 2025-12-31 (446,359 rows). Rebuild with `python -m src.download_climate`. |
| `raw/logger_readings_raw.parquet` | Synthetic | Hourly store-room readings for 12 sample facilities, 2025, with planted faults |
| `reference/counties.csv` | Reference | 47 counties, headquarters town and approximate HQ coordinates |
| `reference/facilities.csv` | Synthetic | The 12 sample facilities (generic names) |
| `reference/injected_faults.csv` | Synthetic | Answer key of planted faults, used to score the cleaning rules |
| `processed/` | Derived | Outputs of `python -m src.run_all` |

Source credit: NASA Langley Research Center (LaRC) POWER Project, funded through the NASA Earth Science/Applied Science Program.
