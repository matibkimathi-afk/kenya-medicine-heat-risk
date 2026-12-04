"""Download daily climate data for Kenya's 47 county headquarters from NASA POWER.

Source: NASA POWER daily point API (https://power.larc.nasa.gov), community "AG".
Variables: T2M_MAX (daily max air temp at 2 m, °C), T2M (daily mean, °C), RH2M (relative humidity at 2 m, %).

Usage:
    python -m src.download_climate            # 2000-01-01 to 2025-12-31
    python -m src.download_climate --end 2026-06-30
"""
import argparse
import time

import pandas as pd
import requests

from src.config import CLIMATE_CSV, COUNTIES_CSV

API = "https://power.larc.nasa.gov/api/temporal/daily/point"
PARAMS = "T2M_MAX,T2M,RH2M"


def fetch_point(lat: float, lon: float, start: str, end: str, retries: int = 4) -> pd.DataFrame:
    query = {
        "parameters": PARAMS, "community": "AG", "latitude": lat, "longitude": lon,
        "start": start.replace("-", ""), "end": end.replace("-", ""), "format": "JSON",
    }
    for attempt in range(retries):
        try:
            r = requests.get(API, params=query, timeout=120)
            r.raise_for_status()
            p = r.json()["properties"]["parameter"]
            df = pd.DataFrame({
                "date": pd.to_datetime(list(p["T2M_MAX"].keys()), format="%Y%m%d"),
                "t2m_max_c": list(p["T2M_MAX"].values()),
                "t2m_c": list(p["T2M"].values()),
                "rh2m_pct": list(p["RH2M"].values()),
            })
            return df
        except (requests.RequestException, KeyError) as e:
            wait = 5 * (attempt + 1)
            print(f"  retry {attempt + 1} after error: {e} (waiting {wait}s)")
            time.sleep(wait)
    raise RuntimeError(f"Failed to download lat={lat}, lon={lon}")


def main(start: str, end: str) -> None:
    counties = pd.read_csv(COUNTIES_CSV)
    frames = []
    for c in counties.itertuples():
        print(f"{c.county_code:>2} {c.county}")
        df = fetch_point(c.lat, c.lon, start, end)
        df.insert(0, "county_code", c.county_code)
        df.insert(1, "county", c.county)
        df.insert(2, "hq_town", c.hq_town)
        df.insert(3, "lat", c.lat)
        df.insert(4, "lon", c.lon)
        frames.append(df)
        time.sleep(1)  # be polite to the API
    out = pd.concat(frames, ignore_index=True)
    for col in ("county", "hq_town"):
        out[col] = out[col].astype("category")
    CLIMATE_CSV.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(CLIMATE_CSV, index=False, compression="zstd")
    print(f"Saved {len(out):,} rows to {CLIMATE_CSV}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2000-01-01")
    ap.add_argument("--end", default="2025-12-31")
    a = ap.parse_args()
    main(a.start, a.end)
