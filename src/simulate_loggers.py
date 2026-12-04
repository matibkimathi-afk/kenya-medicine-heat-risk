"""Simulate one year of store-room temperature/humidity logger data for 12 sample facilities.

THE LOGGER DATA IS SYNTHETIC. It is driven by the real NASA POWER daily climate for each
facility's county (2025), plus a building effect and a daily cycle, and then has realistic
sensor faults injected on purpose so the cleaning pipeline has something real to catch:

  - gaps (logger offline / battery dead)
  - stuck sensor (the same value repeated for many hours)
  - spikes (single impossible readings, e.g. 85 °C or -40 °C)
  - slow drift (sensor calibration creeping upwards)
  - duplicated timestamps (the same record uploaded twice)
  - humidity above 100 %

Output: data/raw/logger_readings_raw.parquet, data/reference/facilities.csv,
        data/reference/injected_faults.csv (the answer key, used to score the cleaner)
"""
import numpy as np
import pandas as pd

from src import config as C

RNG = np.random.default_rng(42)

# Sample facilities: names are generic, not real facilities.
FACILITIES = [
    ("F01", "Lodwar sub-county hospital store", "Turkana", "Hospital", 2.0),
    ("F02", "Garissa dispensary", "Garissa", "Dispensary", 4.0),
    ("F03", "Hola health centre", "Tana River", "Health centre", 3.5),
    ("F04", "Mombasa county pharmacy store", "Mombasa", "Hospital", 1.0),
    ("F05", "Kilifi dispensary", "Kilifi", "Dispensary", 3.5),
    ("F06", "Wajir health centre", "Wajir", "Health centre", 3.0),
    ("F07", "Kitui dispensary", "Kitui", "Dispensary", 3.5),
    ("F08", "Kisumu county hospital store", "Kisumu", "Hospital", 1.5),
    ("F09", "Machakos health centre", "Machakos", "Health centre", 2.5),
    ("F10", "Nairobi county medical store", "Nairobi", "Hospital", 0.5),
    ("F11", "Nakuru dispensary", "Nakuru", "Dispensary", 3.0),
    ("F12", "Eldoret health centre", "Uasin Gishu", "Health centre", 2.0),
]


def simulate(year: int = 2025) -> None:
    climate = pd.read_parquet(C.CLIMATE_CSV)
    climate["county"] = climate.county.astype(str)
    climate = climate[climate.date.dt.year == year]
    counties = pd.read_csv(C.COUNTIES_CSV).set_index("county")

    fac = pd.DataFrame(FACILITIES, columns=["facility_id", "facility_name", "county",
                                            "facility_type", "building_offset_c"])
    fac["lat"] = fac.county.map(counties.lat) + RNG.normal(0, 0.05, len(fac)).round(3)
    fac["lon"] = fac.county.map(counties.lon) + RNG.normal(0, 0.05, len(fac)).round(3)
    fac["synthetic"] = True
    fac.to_csv(C.REF / "facilities.csv", index=False)

    frames, faults = [], []
    hours = np.arange(24)
    for f in fac.itertuples():
        cl = climate[climate.county == f.county].set_index("date")
        ts = pd.date_range(f"{year}-01-01", f"{year}-12-31 23:00", freq="h")
        day = ts.normalize()
        tmax = cl.t2m_max_c.reindex(day).values
        tmean = cl.t2m_c.reindex(day).values
        rh = cl.rh2m_pct.reindex(day).values
        h = ts.hour.values
        # daily cycle: coolest ~06:00, warmest ~15:00; amplitude from the real daily range
        amp = np.maximum(tmax - tmean, 1.0)
        cycle = np.cos((h - 15) / 24 * 2 * np.pi)
        # buildings damp and delay the outdoor cycle and add heat in the afternoon
        temp = tmean + 0.8 * amp * cycle + f.building_offset_c * (cycle > 0) * cycle + RNG.normal(0, 0.3, len(ts))
        hum = np.clip(rh - 8 * cycle + RNG.normal(0, 2, len(ts)), 5, 99)
        df = pd.DataFrame({"facility_id": f.facility_id, "timestamp": ts,
                           "temp_c": temp.round(1), "rh_pct": hum.round(1)})

        n = len(df)
        # 1) gaps: 2-4 outages of 6-72 hours
        for _ in range(RNG.integers(2, 5)):
            s = RNG.integers(0, n - 80); L = int(RNG.integers(6, 73))
            faults.append((f.facility_id, "gap", df.timestamp.iloc[s], L))
            df = df.drop(df.index[s:s + L], errors="ignore")
        df = df.reset_index(drop=True); n = len(df)
        # 2) drift on a third of loggers: +0.0 rising to +3 °C over the last 60 days
        if f.facility_id in ("F02", "F07", "F11", "F05"):
            s = n - 60 * 24
            df.loc[s:, "temp_c"] = (df.loc[s:, "temp_c"] + np.linspace(0, 3, n - s)).round(1)
            faults.append((f.facility_id, "drift", df.timestamp.iloc[s], n - s))
        # 3) stuck sensor: one run of 12-48 hours
        s = RNG.integers(0, n - 50); L = int(RNG.integers(12, 49))
        df.loc[s:s + L - 1, "temp_c"] = df.loc[s, "temp_c"]
        faults.append((f.facility_id, "stuck", df.timestamp.iloc[s], L))
        # 4) spikes: 3-6 single impossible readings
        for _ in range(RNG.integers(3, 7)):
            i = RNG.integers(0, n)
            df.loc[i, "temp_c"] = RNG.choice([85.0, -40.0, 99.9, 0.0])
            faults.append((f.facility_id, "spike", df.timestamp.iloc[i], 1))
        # 5) humidity over 100 %
        for _ in range(RNG.integers(1, 4)):
            i = RNG.integers(0, n)
            df.loc[i, "rh_pct"] = 101 + RNG.integers(0, 20)
            faults.append((f.facility_id, "rh_over_100", df.timestamp.iloc[i], 1))
        # 6) duplicated uploads: 20-50 rows sent twice
        dup = df.sample(int(RNG.integers(20, 51)), random_state=int(RNG.integers(1e6)))
        faults.append((f.facility_id, "duplicate", dup.timestamp.min(), len(dup)))
        df = pd.concat([df, dup]).sort_values("timestamp")
        frames.append(df)

    raw = pd.concat(frames, ignore_index=True)
    raw.to_parquet(C.LOGGER_RAW, index=False)
    pd.DataFrame(faults, columns=["facility_id", "fault", "start", "length_rows"]).to_csv(
        C.REF / "injected_faults.csv", index=False)
    print(f"Simulated {len(raw):,} hourly readings for {len(fac)} facilities.")


if __name__ == "__main__":
    simulate()
