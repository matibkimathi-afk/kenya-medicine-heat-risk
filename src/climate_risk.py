"""County heat-exposure metrics, trends and a 0-100 medicine heat-risk score.

Inputs : data/raw/kenya_county_daily_climate_2000_2025.parquet (real NASA POWER data)
Outputs: data/processed/climate_daily_checked.csv (not committed; large)
         data/processed/county_year.csv        (annual exposure per county)
         data/processed/county_month.csv       (monthly climatology, recent window)
         data/processed/county_risk.csv        (risk score, rank, trend)
         reports/climate_data_checks.md
"""
import numpy as np
import pandas as pd
import pymannkendall as mk

from src import config as C


# ----------------------------------------------------------------------------- checks
def load_and_check(path=C.CLIMATE_CSV) -> tuple[pd.DataFrame, list[str]]:
    df = pd.read_parquet(path)
    df["county"] = df.county.astype(str)
    df["hq_town"] = df.hq_town.astype(str)
    notes = []
    n0 = len(df)
    notes.append(f"Rows loaded: {n0:,}; counties: {df.county.nunique()}; "
                 f"dates {df.date.min():%Y-%m-%d} to {df.date.max():%Y-%m-%d}.")

    dup = df.duplicated(["county_code", "date"]).sum()
    df = df.drop_duplicates(["county_code", "date"])
    notes.append(f"Duplicate county-date rows removed: {dup}.")

    # NASA POWER uses -999 for missing values
    for col in ["t2m_max_c", "t2m_c", "rh2m_pct"]:
        miss = (df[col] <= -900).sum() + df[col].isna().sum()
        df.loc[df[col] <= -900, col] = np.nan
        notes.append(f"Missing `{col}` values (incl. -999 fill): {miss}.")

    expected = (pd.Timestamp(f"{C.END_YEAR}-12-31") - pd.Timestamp(f"{C.START_YEAR}-01-01")).days + 1
    per = df.groupby("county").size()
    gaps = per[per != expected]
    notes.append(f"Counties with an incomplete daily series: {len(gaps)} (expected {expected:,} days each).")

    bad_order = (df.t2m_max_c < df.t2m_c).sum()
    notes.append(f"Days where daily max < daily mean (physically impossible): {bad_order}.")
    out_t = ((df.t2m_max_c < 0) | (df.t2m_max_c > 50)).sum()
    out_rh = ((df.rh2m_pct < 0) | (df.rh2m_pct > 100)).sum()
    notes.append(f"Out-of-range values (Tmax outside 0-50 °C: {out_t}; RH outside 0-100 %: {out_rh}).")
    df = df[~(df.t2m_max_c < df.t2m_c)]

    # NASA POWER is gridded (~0.5 x 0.625 degrees). Nearby county HQs can fall in the same
    # grid cell and receive identical series. Detect and record this rather than hide it.
    sig = df.sort_values("date").groupby("county").t2m_max_c.apply(lambda s: hash(tuple(s.round(2))))
    shared = sig[sig.duplicated(keep=False)]
    groups = shared.groupby(shared).apply(lambda s: sorted(s.index)).tolist()
    if groups:
        notes.append("Counties sharing one NASA POWER grid cell (identical series): "
                     + "; ".join(" = ".join(g) for g in groups) + ".")
    df["shared_grid_cell"] = df.county.isin(shared.index)
    return df, notes


# ----------------------------------------------------------------------------- exposure
def add_exposure(df: pd.DataFrame, offset: float = C.INDOOR_OFFSET_C) -> pd.DataFrame:
    df = df.copy()
    df["year"] = df.date.dt.year
    df["month"] = df.date.dt.month
    df["indoor_max_est_c"] = df.t2m_max_c + offset
    df["over_25"] = df.indoor_max_est_c > C.LABEL_LIMIT_25
    df["over_30"] = df.indoor_max_est_c > C.LABEL_LIMIT_30
    df["humid_heat"] = df.over_30 & (df.rh2m_pct > C.HUMID_RH)
    return df


def county_year(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby(["county_code", "county", "year"])
    out = g.agg(
        mean_tmax_c=("t2m_max_c", "mean"),
        mean_rh_pct=("rh2m_pct", "mean"),
        days_over_25=("over_25", "sum"),
        days_over_30=("over_30", "sum"),
        humid_heat_days=("humid_heat", "sum"),
        hottest_day_c=("t2m_max_c", "max"),
    ).reset_index()
    return out.round(2)


def county_month(df: pd.DataFrame) -> pd.DataFrame:
    recent = df[df.year.between(*C.RECENT_YEARS)]
    n_years = C.RECENT_YEARS[1] - C.RECENT_YEARS[0] + 1
    g = recent.groupby(["county_code", "county", "month"])
    out = g.agg(
        mean_tmax_c=("t2m_max_c", "mean"),
        mean_rh_pct=("rh2m_pct", "mean"),
        days_over_25=("over_25", "sum"),
        days_over_30=("over_30", "sum"),
        humid_heat_days=("humid_heat", "sum"),
    ).reset_index()
    for c in ["days_over_25", "days_over_30", "humid_heat_days"]:
        out[c] = out[c] / n_years            # average days per month
    return out.round(2)


# ----------------------------------------------------------------------------- trends
def trend_table(cy: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (code, county), g in cy.groupby(["county_code", "county"]):
        g = g.sort_values("year")
        t_days = mk.original_test(g.days_over_30.values)
        t_temp = mk.original_test(g.mean_tmax_c.values)
        rows.append({
            "county_code": code, "county": county,
            "trend_days_over_30_per_decade": round(t_days.slope * 10, 1),
            "trend_days_over_30_p": round(t_days.p, 4),
            "trend_tmax_c_per_decade": round(t_temp.slope * 10, 2),
            "trend_tmax_p": round(t_temp.p, 4),
        })
    t = pd.DataFrame(rows)
    t["warming_significant"] = (t.trend_tmax_p < 0.05) & (t.trend_tmax_c_per_decade > 0)
    return t


# ----------------------------------------------------------------------------- risk
def risk_table(cy: pd.DataFrame, trends: pd.DataFrame) -> pd.DataFrame:
    recent = cy[cy.year.between(*C.RECENT_YEARS)]
    base = cy[cy.year.between(*C.BASELINE_YEARS)]
    r = recent.groupby(["county_code", "county"]).agg(
        days_over_25=("days_over_25", "mean"),
        days_over_30=("days_over_30", "mean"),
        humid_heat_days=("humid_heat_days", "mean"),
        mean_tmax_c=("mean_tmax_c", "mean"),
        mean_rh_pct=("mean_rh_pct", "mean"),
    ).reset_index()
    b = base.groupby("county_code").agg(days_over_30_baseline=("days_over_30", "mean")).reset_index()
    r = r.merge(b, on="county_code").merge(trends, on=["county_code", "county"])
    r["change_days_over_30"] = r.days_over_30 - r.days_over_30_baseline

    # each component scaled to 0-1 by dividing by 365 days, so scores are comparable across runs
    score = sum(w * (r[k] / 365.0) for k, w in C.RISK_WEIGHTS.items())
    r["risk_score"] = (100 * score).round(1)
    r["risk_band"] = pd.cut(r.risk_score, [-0.1, 15, 40, 65, 100.1],
                            labels=["Low", "Moderate", "High", "Very high"]).astype(str)
    r["risk_rank"] = r.risk_score.rank(ascending=False, method="min").astype(int)
    counties = pd.read_csv(C.COUNTIES_CSV)
    r = counties.merge(r, on=["county_code", "county"])
    r["shared_grid_cell"] = r.county.isin(SHARED)
    return r.sort_values("risk_rank").round(2)


SHARED: set = set()


def run(offset: float = C.INDOOR_OFFSET_C) -> dict:
    df, notes = load_and_check()
    SHARED.update(df.loc[df.shared_grid_cell, "county"].unique())
    df = add_exposure(df, offset)
    cy = county_year(df)
    cm = county_month(df)
    tr = trend_table(cy)
    rk = risk_table(cy, tr)

    df.to_csv(C.PROCESSED / "climate_daily_checked.csv", index=False)
    cy.to_csv(C.PROCESSED / "county_year.csv", index=False)
    cm.to_csv(C.PROCESSED / "county_month.csv", index=False)
    rk.to_csv(C.PROCESSED / "county_risk.csv", index=False)

    md = ["# Climate data checks", "",
          "Source: NASA POWER daily point data (MERRA-2 based), one grid point per county headquarters.", ""]
    md += [f"- {n}" for n in notes]
    md += ["", f"Indoor estimate = outdoor daily maximum + {offset} °C (assumption).", ""]
    (C.REPORTS / "climate_data_checks.md").write_text("\n".join(md), encoding="utf-8")
    return {"daily": df, "county_year": cy, "county_month": cm, "risk": rk}


if __name__ == "__main__":
    out = run()
    rk = out["risk"]
    print(rk[["risk_rank", "county", "risk_score", "risk_band", "days_over_30",
              "humid_heat_days", "trend_tmax_c_per_decade", "warming_significant"]].head(15).to_string(index=False))
