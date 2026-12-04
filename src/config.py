"""Shared paths, thresholds and assumptions for the whole project.

Every number that drives a result lives here, so it can be checked and changed in one place.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
REF = ROOT / "data" / "reference"
PROCESSED = ROOT / "data" / "processed"
FIGURES = ROOT / "reports" / "figures"
REPORTS = ROOT / "reports"
TABLEAU = ROOT / "tableau"

CLIMATE_CSV = RAW / "kenya_county_daily_climate_2000_2025.parquet"   # real NASA POWER data
LOGGER_RAW = RAW / "logger_readings_raw.parquet"                        # synthetic
COUNTIES_CSV = REF / "counties.csv"

START_YEAR, END_YEAR = 2000, 2025
RECENT_YEARS = (2021, 2025)        # "current" exposure window used for the risk score
BASELINE_YEARS = (2000, 2004)      # early window used to show change

# --- Storage thresholds (common medicine label conditions) -------------------
LABEL_LIMIT_25 = 25.0              # "Store below 25 °C"
LABEL_LIMIT_30 = 30.0              # "Store below 30 °C" (ICH climatic zone IVb long-term condition)
HUMID_RH = 75.0                    # 75 % RH, the zone IVb long-term humidity condition

# --- Indoor assumption -------------------------------------------------------
# A store room with a metal roof and no cooling usually runs hotter than the outdoor
# shade temperature in the afternoon. We add a fixed offset to the outdoor daily
# maximum. This is an ASSUMPTION, not a measurement; the Streamlit app lets users change it.
INDOOR_OFFSET_C = 2.0

# --- Risk score weights (must sum to 1) ---------------------------------------
RISK_WEIGHTS = {
    "days_over_30": 0.50,          # days a year the estimated store room passes 30 °C
    "days_over_25": 0.25,          # days a year it passes 25 °C
    "humid_heat_days": 0.25,       # days both above 30 °C and above 75 % RH
}

# --- Mean kinetic temperature (MKT) -------------------------------------------
MKT_DELTA_H = 83.144               # kJ/mol, standard activation energy used for MKT
GAS_CONSTANT = 8.3144e-3           # kJ/(mol*K)

for p in (PROCESSED, FIGURES, TABLEAU):
    p.mkdir(parents=True, exist_ok=True)
