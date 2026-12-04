"""Clean and quality-check store-room logger data, then summarise heat exposure per facility.

Rules (each reading gets a flag; flagged readings are excluded from exposure metrics):
  duplicate     same facility + timestamp seen before          -> drop the copy
  out_of_range  temp outside -5..60 °C                         -> flag
  spike         > 8 °C away from the 7-hour rolling median     -> flag
  stuck         same value for >= 8 consecutive hours          -> flag the run
  rh_invalid    humidity outside 0..100 %                      -> set humidity to missing
  drift         30-day residual vs. county climate rises > 1.5 °C -> flag (warn, keep values)
Gaps are measured, not filled: exposure is reported over the hours actually observed.

Outputs: data/processed/logger_readings_clean.csv
         data/processed/facility_summary.csv
         data/processed/facility_daily.csv
         reports/logger_data_quality_report.md
"""
import numpy as np
import pandas as pd

from src import config as C


def mean_kinetic_temperature(temps_c: pd.Series) -> float:
    """MKT (USP <1079>/ICH): one temperature with the same degradation effect as the varying series."""
    t = temps_c.dropna().values + 273.15
    if len(t) == 0:
        return np.nan
    dh_r = C.MKT_DELTA_H / C.GAS_CONSTANT
    return float(dh_r / -np.log(np.mean(np.exp(-dh_r / t))) - 273.15)


def flag_stuck(s: pd.Series, min_len: int = 8) -> pd.Series:
    run_id = (s != s.shift()).cumsum()
    run_len = s.groupby(run_id).transform("size")
    return run_len >= min_len


OUTDOOR: dict = {}


def load_outdoor() -> None:
    """Daily outdoor mean temperature (real NASA POWER) for each facility's county."""
    fac = pd.read_csv(C.REF / "facilities.csv")
    cl = pd.read_parquet(C.CLIMATE_CSV, columns=["county", "date", "t2m_c"])
    cl["county"] = cl.county.astype(str)
    for f in fac.itertuples():
        OUTDOOR[f.facility_id] = cl[cl.county == f.county].set_index("date").t2m_c


def clean(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    if not OUTDOOR:
        load_outdoor()
    raw = raw.copy()
    raw["timestamp"] = pd.to_datetime(raw.timestamp)
    log = []
    out = []
    for fid, g in raw.groupby("facility_id"):
        n_raw = len(g)
        g = g.sort_values("timestamp")
        dups = g.duplicated(["facility_id", "timestamp"]).sum()
        g = g.drop_duplicates(["facility_id", "timestamp"]).set_index("timestamp")

        g["flag_out_of_range"] = ~g.temp_c.between(-5, 60)
        med = g.temp_c.where(~g.flag_out_of_range).rolling(7, center=True, min_periods=3).median()
        g["flag_spike"] = (g.temp_c - med).abs() > 8
        g["flag_stuck"] = flag_stuck(g.temp_c)
        g["flag_rh_invalid"] = ~g.rh_pct.between(0, 100)
        g.loc[g.flag_rh_invalid, "rh_pct"] = np.nan

        # drift: the logger-minus-outdoor difference should be stable for a building.
        # Compare each 30-day window with the facility's own first-half-year baseline.
        daily = g.temp_c.where(~(g.flag_out_of_range | g.flag_spike | g.flag_stuck)).resample("D").mean()
        outdoor = OUTDOOR.get(fid)
        resid = daily - outdoor.reindex(daily.index)
        baseline = resid.iloc[:182].median()
        drift_days = (resid.rolling(30, min_periods=20).mean() - baseline) > 1.5
        g["flag_drift"] = drift_days.reindex(g.index.normalize()).fillna(False).values

        g["usable"] = ~(g.flag_out_of_range | g.flag_spike | g.flag_stuck)
        full = pd.date_range(g.index.min().normalize(), g.index.max().normalize() + pd.Timedelta("23h"), freq="h")
        missing_hours = len(full) - len(g)
        log.append({
            "facility_id": fid, "raw_rows": n_raw, "duplicates_removed": int(dups),
            "missing_hours": int(missing_hours),
            "completeness_pct": round(100 * len(g) / len(full), 1),
            "out_of_range": int(g.flag_out_of_range.sum()), "spikes": int(g.flag_spike.sum()),
            "stuck_hours": int(g.flag_stuck.sum()), "rh_invalid": int(g.flag_rh_invalid.sum()),
            "drift_hours_flagged": int(g.flag_drift.sum()),
            "usable_hours": int(g.usable.sum()),
        })
        out.append(g.reset_index())
    return pd.concat(out, ignore_index=True), pd.DataFrame(log)


def summarise(clean_df: pd.DataFrame, qc: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    fac = pd.read_csv(C.REF / "facilities.csv")
    u = clean_df[clean_df.usable]
    rows = []
    for fid, g in u.groupby("facility_id"):
        rows.append({
            "facility_id": fid,
            "mean_temp_c": round(g.temp_c.mean(), 1),
            "max_temp_c": round(g.temp_c.max(), 1),
            "mkt_c": round(mean_kinetic_temperature(g.temp_c), 1),
            "pct_hours_over_25": round(100 * (g.temp_c > C.LABEL_LIMIT_25).mean(), 1),
            "pct_hours_over_30": round(100 * (g.temp_c > C.LABEL_LIMIT_30).mean(), 1),
            "days_with_excursion_over_30": int((g.set_index("timestamp").temp_c.resample("D").max() > 30).sum()),
        })
    s = fac.merge(pd.DataFrame(rows), on="facility_id").merge(qc, on="facility_id")
    s["mkt_over_25"] = s.mkt_c > C.LABEL_LIMIT_25
    s["mkt_over_30"] = s.mkt_c > C.LABEL_LIMIT_30
    daily = (u.set_index("timestamp").groupby("facility_id")
             .resample("D").agg({"temp_c": ["min", "mean", "max"], "rh_pct": "mean"}))
    daily.columns = ["min_temp_c", "mean_temp_c", "max_temp_c", "mean_rh_pct"]
    daily = daily.reset_index().rename(columns={"timestamp": "date"})
    num = daily.select_dtypes("number").columns
    daily[num] = daily[num].round(1)
    daily = daily.merge(fac[["facility_id", "facility_name", "county", "facility_type"]], on="facility_id")
    return s.sort_values("mkt_c", ascending=False), daily


def score_against_answer_key(clean_df: pd.DataFrame) -> pd.DataFrame:
    """How many injected faults did the cleaner catch? (possible only because the data is synthetic)"""
    key = pd.read_csv(C.REF / "injected_faults.csv", parse_dates=["start"])
    res = []
    flagcol = {"spike": ["flag_spike", "flag_out_of_range"], "stuck": ["flag_stuck"],
               "rh_over_100": ["flag_rh_invalid"], "drift": ["flag_drift"]}
    cd = clean_df.set_index(["facility_id", "timestamp"])
    for fault, cols in flagcol.items():
        k = key[key.fault == fault]
        caught = 0
        for r in k.itertuples():
            try:
                row = cd.loc[(r.facility_id, r.start)]
            except KeyError:
                continue
            if fault == "drift":
                sub = clean_df[(clean_df.facility_id == r.facility_id) & (clean_df.timestamp >= r.start)]
                caught += int(sub.flag_drift.any())
            else:
                caught += int(any(bool(row[c]) for c in cols))
        res.append({"fault": fault, "injected": len(k), "caught": caught})
    res.append({"fault": "duplicate (rows)", "injected": int(key[key.fault == "duplicate"].length_rows.sum()),
                "caught": None})
    return pd.DataFrame(res)


def run() -> None:
    raw = pd.read_parquet(C.LOGGER_RAW)
    clean_df, qc = clean(raw)
    summary, daily = summarise(clean_df, qc)
    score = score_against_answer_key(clean_df)
    dup_total = int(qc.duplicates_removed.sum())
    score.loc[score.fault == "duplicate (rows)", "caught"] = dup_total

    clean_df.to_parquet(C.PROCESSED / "logger_readings_clean.parquet", index=False)
    summary.to_csv(C.PROCESSED / "facility_summary.csv", index=False)
    daily.to_csv(C.PROCESSED / "facility_daily.csv", index=False)

    md = ["# Logger data quality report", "",
          "> The logger data is **synthetic** (see `src/simulate_loggers.py`). Faults were injected on purpose,",
          "> which lets us measure how many the cleaning rules catch.", "",
          f"Raw rows: {len(raw):,} | after de-duplication: {len(clean_df):,} | "
          f"usable after flags: {int(clean_df.usable.sum()):,} "
          f"({100 * clean_df.usable.mean():.1f}%)", "",
          "## Faults caught by the cleaning rules", "", score.to_markdown(index=False), "",
          "## Per-facility quality", "", qc.to_markdown(index=False), "",
          "## Heat exposure (usable hours only)", "",
          summary[["facility_id", "facility_name", "county", "facility_type", "mkt_c", "max_temp_c",
                   "pct_hours_over_25", "pct_hours_over_30", "days_with_excursion_over_30"]]
          .to_markdown(index=False), "",
          "MKT = mean kinetic temperature (ΔH = 83.144 kJ/mol). An MKT above the label limit means the",
          "stock has, in effect, been stored above its labelled condition over the year."]
    (C.REPORTS / "logger_data_quality_report.md").write_text("\n".join(md), encoding="utf-8")
    print(score.to_string(index=False))
    print(summary[["facility_id", "county", "mkt_c", "pct_hours_over_30", "completeness_pct"]].to_string(index=False))


if __name__ == "__main__":
    run()
