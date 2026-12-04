# Kenya Medicine Heat-Risk Explorer

**Which Kenyan counties, and which months, put medicines in health-facility store rooms at the highest risk of being stored above their label temperature?**

Many medicines are labelled *"store below 25 °C"* or *"store below 30 °C"*. Most dispensaries and health centres in Kenya have no air conditioning, and few record store-room temperatures. Heat-damaged medicines can lose potency without any visible sign.

This project turns 26 years of **real daily climate data for all 47 counties** into a county priority list for cooling and temperature monitoring. It also includes a **logger data-quality pipeline** that cleans store-room temperature records and calculates **mean kinetic temperature (MKT)**, the standard measure for judging storage conditions over time.

**Live app:** [kenya-medicine-heat-risk.streamlit.app](https://kenya-medicine-heat-risk.streamlit.app) · **Tableau dashboard:** [Kenya Medicine Heat-Risk Explorer on Tableau Public](https://public.tableau.com/app/profile/benson.kimathi/viz/KenyaMedicineHeat-RiskExplorer/KenyaMedicineHeat-RiskExplorer)

![Logger data quality tab](reports/figures/app_logger_qc.png)

---

## Key results

| | |
|---|---|
| **27 of 47 counties** are High or Very high risk | Estimated store rooms pass 30 °C on most days of the year (2021-2025) |
| **10 counties pass 30 °C on 300+ days a year** | Tana River, Mombasa, Kwale, Wajir, Garissa, Mandera, Kitui, Marsabit, Turkana, Isiolo |
| **The coast adds humidity to the heat** | Kilifi (201 days), Lamu (156) and Mombasa/Kwale (153) have the most days that are both above 30 °C and above 75 % humidity, a hard combination for moisture-sensitive tablets and capsules |
| **Risk peaks in March and October** | Before the long and short rains. July is the coolest month even in high-risk counties |
| **7 of 12 sample store rooms had a yearly MKT above 25 °C** | 4 (Turkana, Garissa, Tana River, Wajir) were above 30 °C: stock in them was effectively stored above even the warmer label limit *(synthetic logger data)* |
| **The cleaning rules caught every planted fault** | 53 spikes, 12 stuck-sensor runs, 23 invalid humidity readings, 4 drifting loggers and 398 duplicate rows, with no false stuck-sensor flags |

![County risk ranking](reports/figures/01_county_risk_ranking.png)

![Monthly heatmap](reports/figures/02_monthly_heatmap.png)

**What this means:** heat risk is driven by geography and season. In the arid north and east, and on the coast, it is near year-round. A cooling and monitoring programme should start with the 12 Very high counties, and stock rotation and deliveries should avoid the March and October peaks.

---

## What's in the project

| Part | What it does | Data |
|---|---|---|
| `src/download_climate.py` | Downloads daily max/mean temperature and humidity, 2000-2025, for each county headquarters from the NASA POWER API | **Real** |
| `src/climate_risk.py` | Data checks, estimated store-room exposure, Mann-Kendall trends, 0-100 risk score and bands | **Real** |
| `src/simulate_loggers.py` | One year of hourly logger readings for 12 sample stores, driven by the real county climate, with sensor faults planted on purpose | Synthetic |
| `src/clean_loggers.py` | Flags duplicates, out-of-range values, spikes, stuck sensors, invalid humidity and calibration drift; calculates MKT and excursions; scores itself against the planted faults | Synthetic |
| `src/figures_and_exports.py` | Charts, Tableau extracts and compact files for the app | — |
| `app.py` | Streamlit app: risk map, county explorer, logger quality checks, and an **upload tool that cleans any logger CSV and returns MKT** | — |
| `tableau/` | Five tidy CSVs plus a step-by-step guide for the Tableau Public dashboard | — |
| `reports/` | Data-check report, logger quality report and a 2-page policy brief | — |

## Method

1. **Climate data (real).** NASA POWER daily point data at each county headquarters: `T2M_MAX`, `T2M`, `RH2M`. 446,359 county-days, no missing values, no impossible values.
2. **Estimated store-room temperature** = outdoor daily maximum + 2 °C (assumption for buildings without cooling; adjustable in the app).
3. **Exposure** per county and year: days above 25 °C, days above 30 °C, and "hot and humid" days (above 30 °C and above 75 % RH, the ICH climatic zone IVb long-term storage condition).
4. **Risk score (0-100)** = share of the year above 30 °C (50 %) + above 25 °C (25 %) + hot and humid (25 %), averaged over 2021-2025. Bands: Low < 15, Moderate 15-40, High 40-65, Very high > 65.
5. **Trend:** Mann-Kendall test with Sen's slope on each county's annual mean daily maximum.
6. **Loggers (synthetic):** hourly series built from the real county climate, a daily cycle and a building effect, then damaged with gaps, stuck values, spikes, drift, duplicates and humidity over 100 %. Because the faults are known, the cleaner's catch rate can be measured.
7. **MKT** with ΔH = 83.144 kJ/mol, per USP 〈1079〉/ICH practice.

## Limitations (read before using the numbers)

- **NASA POWER is a gridded reanalysis (~50 km cells), not station data.** 11 groups of nearby county HQs fall in the same cell and share identical data (e.g. Mombasa = Kwale; Kisumu = Nandi = Vihiga). The app flags these. Highland towns inside a mixed cell can read too warm (Nairobi), and lake or lowland towns sharing a cell with highlands can read too cool (Kisumu).
- **Trends:** this dataset shows a slight *fall* in daily maximum temperature for 21 counties and a significant rise for only 1. Treat this as a feature of the reanalysis, not evidence of cooling. Trend conclusions need station records. The risk score uses recent levels, not trends.
- **One point per county.** Large counties contain hotter and cooler areas.
- **The +2 °C indoor offset is an assumption.** Real logger data would replace it.
- **Logger data is synthetic.** No real facility data was used. Facility names are generic.

## Run it

```bash
git clone https://github.com/matibkimathi-afk/kenya-medicine-heat-risk.git
cd kenya-medicine-heat-risk
python -m venv .venv && .venv\Scripts\activate      # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

python -m src.run_all              # rebuilds everything from data/raw (~10 seconds)
python -m src.run_all --download   # re-downloads NASA POWER data first (~5 minutes)
streamlit run app.py
```

## Tools

Python · pandas · NumPy · pymannkendall · matplotlib · Plotly · Streamlit · Tableau Public · NASA POWER API

## Data source

NASA Langley Research Center (LaRC) POWER Project, funded through the NASA Earth Science/Applied Science Program. Daily data obtained from https://power.larc.nasa.gov.

---

**Benson Mati Kimathi** · Data Analyst · BSc Applied Statistics with IT · [GitHub](https://github.com/matibkimathi-afk)
See also: [Bank customer churn prediction](https://github.com/matibkimathi-afk/bank-customer-churn-prediction) · [Kenya mobile money forecast](https://github.com/matibkimathi-afk/kenya-mobile-money-forecast)
