# Logger data quality report

> The logger data is **synthetic** (see `src/simulate_loggers.py`). Faults were injected on purpose,
> which lets us measure how many the cleaning rules catch.

Raw rows: 103,938 | after de-duplication: 103,540 | usable after flags: 103,110 (99.6%)

## Faults caught by the cleaning rules

| fault            |   injected |   caught |
|:-----------------|-----------:|---------:|
| spike            |         53 |       53 |
| stuck            |         12 |       12 |
| rh_over_100      |         23 |       23 |
| drift            |          4 |        4 |
| duplicate (rows) |        398 |      398 |

## Per-facility quality

| facility_id   |   raw_rows |   duplicates_removed |   missing_hours |   completeness_pct |   out_of_range |   spikes |   stuck_hours |   rh_invalid |   drift_hours_flagged |   usable_hours |
|:--------------|-----------:|---------------------:|----------------:|-------------------:|---------------:|---------:|--------------:|-------------:|----------------------:|---------------:|
| F01           |       8605 |                   29 |             184 |               97.9 |              3 |        3 |            45 |            1 |                     0 |           8528 |
| F02           |       8693 |                   31 |              98 |               98.9 |              5 |        5 |            17 |            2 |                   336 |           8640 |
| F03           |       8583 |                   29 |             206 |               97.6 |              1 |        3 |            47 |            2 |                     0 |           8504 |
| F04           |       8676 |                   28 |             112 |               98.7 |              4 |        5 |            22 |            2 |                     0 |           8621 |
| F05           |       8781 |                   41 |              20 |               99.8 |              1 |        3 |            21 |            2 |                   312 |           8716 |
| F06           |       8690 |                   21 |              91 |               99   |              4 |        5 |            43 |            1 |                     0 |           8621 |
| F07           |       8635 |                   49 |             174 |               98   |              3 |        5 |            26 |            1 |                   384 |           8555 |
| F08           |       8560 |                   26 |             226 |               97.4 |              2 |        4 |            37 |            2 |                     0 |           8493 |
| F09           |       8707 |                   33 |              86 |               99   |              3 |        4 |            34 |            1 |                     0 |           8636 |
| F10           |       8701 |                   43 |             102 |               98.8 |              5 |        6 |            23 |            3 |                     0 |           8629 |
| F11           |       8715 |                   40 |              85 |               99   |              3 |        6 |            27 |            3 |                   360 |           8642 |
| F12           |       8592 |                   28 |             196 |               97.8 |              4 |        4 |            35 |            3 |                     0 |           8525 |

## Heat exposure (usable hours only)

| facility_id   | facility_name                    | county      | facility_type   |   mkt_c |   max_temp_c |   pct_hours_over_25 |   pct_hours_over_30 |   days_with_excursion_over_30 |
|:--------------|:---------------------------------|:------------|:----------------|--------:|-------------:|--------------------:|--------------------:|------------------------------:|
| F01           | Lodwar sub-county hospital store | Turkana     | Hospital        |    31.6 |         40.5 |                93.1 |                50.3 |                           356 |
| F02           | Garissa dispensary               | Garissa     | Dispensary      |    31.6 |         44.2 |                75.3 |                46.2 |                           361 |
| F03           | Hola health centre               | Tana River  | Health centre   |    31.3 |         44   |                73.9 |                44.2 |                           355 |
| F06           | Wajir health centre              | Wajir       | Health centre   |    31.2 |         42.6 |                79.4 |                45.5 |                           360 |
| F05           | Kilifi dispensary                | Kilifi      | Dispensary      |    29   |         37.4 |                83.7 |                31.3 |                           352 |
| F04           | Mombasa county pharmacy store    | Mombasa     | Hospital        |    27.6 |         38.5 |                59.8 |                21.7 |                           236 |
| F07           | Kitui dispensary                 | Kitui       | Dispensary      |    27.5 |         38.5 |                48.8 |                29.8 |                           351 |
| F09           | Machakos health centre           | Machakos    | Health centre   |    23.9 |         34.6 |                35.7 |                 9   |                           209 |
| F10           | Nairobi county medical store     | Nairobi     | Hospital        |    21.9 |         31.9 |                22.9 |                 0.8 |                            25 |
| F08           | Kisumu county hospital store     | Kisumu      | Hospital        |    21.4 |         30.5 |                13.8 |                 0.1 |                             3 |
| F12           | Eldoret health centre            | Uasin Gishu | Health centre   |    20.3 |         30.9 |                 9.1 |                 0.1 |                             4 |
| F11           | Nakuru dispensary                | Nakuru      | Dispensary      |    17.3 |         26.9 |                 0.7 |                 0   |                             0 |

MKT = mean kinetic temperature (ΔH = 83.144 kJ/mol). An MKT above the label limit means the
stock has, in effect, been stored above its labelled condition over the year.