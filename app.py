"""Kenya Medicine Heat-Risk Explorer (Streamlit).

Run:  streamlit run app.py
"""
import io

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src import config as C
from src.clean_loggers import clean, mean_kinetic_temperature

st.set_page_config(page_title="Kenya Medicine Heat-Risk Explorer", page_icon="🌡️", layout="wide")

BAND_COLORS = {"Very high": "#B2182B", "High": "#EF8A62", "Moderate": "#FDDBC7", "Low": "#92C5DE"}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


# ----------------------------------------------------------------------------- data
@st.cache_data
def load_climate() -> pd.DataFrame:
    d = pd.read_parquet(C.CLIMATE_CSV, columns=["county_code", "county", "date", "t2m_max_c", "t2m_c", "rh2m_pct"])
    d["county"] = d.county.astype(str)
    d["year"] = d.date.dt.year
    d["month"] = d.date.dt.month
    return d


@st.cache_data
def load_static():
    counties = pd.read_csv(C.COUNTIES_CSV)
    risk_base = pd.read_csv(C.PROCESSED / "county_risk.csv")
    fac = pd.read_csv(C.PROCESSED / "facility_summary.csv")
    raw = pd.read_parquet(C.LOGGER_RAW)
    cleaned = pd.read_parquet(C.PROCESSED / "logger_readings_clean.parquet")
    raw["timestamp"] = pd.to_datetime(raw.timestamp)
    cleaned["timestamp"] = pd.to_datetime(cleaned.timestamp)
    return counties, risk_base, fac, raw, cleaned


@st.cache_data
def exposure(offset: float, limit: float, rh_limit: float, years: tuple[int, int]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    d = load_climate()
    d = d.assign(indoor=d.t2m_max_c + offset)
    d["over_limit"] = d.indoor > limit
    d["over_25"] = d.indoor > 25
    d["humid_heat"] = d.over_limit & (d.rh2m_pct > rh_limit)
    cy = d.groupby(["county_code", "county", "year"]).agg(
        days_over_limit=("over_limit", "sum"), days_over_25=("over_25", "sum"),
        humid_heat_days=("humid_heat", "sum"), mean_tmax_c=("t2m_max_c", "mean")).reset_index()
    rec = d[d.year.between(*years)]
    n = years[1] - years[0] + 1
    cm = rec.groupby(["county", "month"]).agg(days_over_limit=("over_limit", "sum"),
                                              mean_tmax_c=("t2m_max_c", "mean"),
                                              mean_rh=("rh2m_pct", "mean")).reset_index()
    cm["days_over_limit"] = cm.days_over_limit / n
    r = cy[cy.year.between(*years)].groupby(["county_code", "county"]).agg(
        days_over_limit=("days_over_limit", "mean"), days_over_25=("days_over_25", "mean"),
        humid_heat_days=("humid_heat_days", "mean"), mean_tmax_c=("mean_tmax_c", "mean")).reset_index()
    w = C.RISK_WEIGHTS
    r["risk_score"] = (100 * (w["days_over_30"] * r.days_over_limit + w["days_over_25"] * r.days_over_25
                              + w["humid_heat_days"] * r.humid_heat_days) / 365).round(1)
    r["risk_band"] = pd.cut(r.risk_score, [-0.1, 15, 40, 65, 100.1],
                            labels=["Low", "Moderate", "High", "Very high"]).astype(str)
    r["risk_rank"] = r.risk_score.rank(ascending=False, method="min").astype(int)
    return r.sort_values("risk_rank"), cy, cm


counties, risk_base, fac, raw_logs, clean_logs = load_static()

# ----------------------------------------------------------------------------- sidebar
st.sidebar.title("Settings")
offset = st.sidebar.slider("Store room runs hotter than outdoors by (°C)", 0.0, 6.0, C.INDOOR_OFFSET_C, 0.5,
                           help="Assumption. Metal roofs and no ventilation push store rooms above the outdoor "
                                "shade temperature. 0 = outdoor temperature only.")
limit = st.sidebar.selectbox("Label storage limit", [30.0, 25.0], format_func=lambda x: f"Store below {x:.0f} °C")
years = st.sidebar.select_slider("Years for the risk score", options=list(range(2000, 2026)), value=C.RECENT_YEARS)
st.sidebar.caption("Climate: NASA POWER daily data, 2000-2025 (real). Logger data: synthetic, for demonstration.")

risk, cy, cm = exposure(offset, limit, C.HUMID_RH, years)
risk = risk.merge(counties[["county_code", "lat", "lon", "hq_town"]], on="county_code")
risk = risk.merge(risk_base[["county_code", "shared_grid_cell", "trend_tmax_c_per_decade", "trend_tmax_p"]],
                  on="county_code")

# ----------------------------------------------------------------------------- header
st.title("🌡️ Kenya Medicine Heat-Risk Explorer")
st.markdown("Where and when are medicines in Kenyan health facilities most likely to be stored above their "
            "label temperature? Built on 26 years of real daily climate data for all 47 counties.")

k1, k2, k3, k4 = st.columns(4)
k1.metric("Counties at High or Very high risk", int(risk.risk_band.isin(["High", "Very high"]).sum()), help="Out of 47")
k2.metric(f"Counties where the store room passes {limit:.0f} °C on 300+ days a year",
          int((risk.days_over_limit >= 300).sum()))
k3.metric("Highest-risk county", risk.iloc[0].county, f"score {risk.iloc[0].risk_score:.0f}/100", delta_color="off")
k4.metric("Sample stores with yearly MKT above 25 °C", f"{int((fac.mkt_c > 25).sum())} of {len(fac)}",
          help="Mean kinetic temperature from the synthetic logger data")

tab1, tab2, tab3, tab4, tab5 = st.tabs(["🗺️ County risk", "📈 County explorer", "🧪 Logger data quality",
                                        "📤 Check your own logger", "ℹ️ Method & limits"])

# ----------------------------------------------------------------------------- tab 1
with tab1:
    c1, c2 = st.columns([3, 2])
    with c1:
        fig = px.scatter_map(risk, lat="lat", lon="lon", color="risk_band", size="risk_score", size_max=22,
                             color_discrete_map=BAND_COLORS, hover_name="county",
                             hover_data={"risk_score": True, "days_over_limit": ":.0f", "humid_heat_days": ":.0f",
                                         "lat": False, "lon": False, "risk_band": False},
                             category_orders={"risk_band": list(BAND_COLORS)},
                             zoom=4.9, center={"lat": 0.3, "lon": 37.9}, height=620,
                             labels={"days_over_limit": f"Days/yr > {limit:.0f} °C", "humid_heat_days": "Hot + humid days/yr",
                                     "risk_band": "Risk band", "risk_score": "Risk score"})
        fig.update_layout(map_style="open-street-map", margin=dict(l=0, r=0, t=0, b=0),
                          legend=dict(yanchor="top", y=0.98, xanchor="left", x=0.01))
        st.plotly_chart(fig, width="stretch")
    with c2:
        st.subheader("Priority list")
        show = risk[["risk_rank", "county", "risk_score", "risk_band", "days_over_limit", "humid_heat_days"]].rename(
            columns={"risk_rank": "Rank", "county": "County", "risk_score": "Score", "risk_band": "Band",
                     "days_over_limit": f"Days > {limit:.0f} °C", "humid_heat_days": "Hot + humid days"})
        st.dataframe(show, hide_index=True, height=560,
                     column_config={"Score": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.0f")})
        st.download_button("Download priority list (CSV)", risk.to_csv(index=False), "county_heat_risk.csv", "text/csv")

# ----------------------------------------------------------------------------- tab 2
with tab2:
    county = st.selectbox("County", sorted(risk.county), index=sorted(risk.county).index("Garissa"))
    row = risk[risk.county == county].iloc[0]
    a, b, c, d = st.columns(4)
    a.metric("Risk score", f"{row.risk_score:.0f}/100", row.risk_band, delta_color="off")
    b.metric(f"Days a year > {limit:.0f} °C (est. indoor)", f"{row.days_over_limit:.0f}")
    c.metric("Hot + humid days a year", f"{row.humid_heat_days:.0f}")
    sig = "significant" if row.trend_tmax_p < 0.05 else "not significant"
    d.metric("Trend in daily max temp", f"{row.trend_tmax_c_per_decade:+.2f} °C/decade", sig, delta_color="off")
    if row.shared_grid_cell:
        st.info("This county's headquarters falls in the same NASA POWER grid cell as a neighbouring county, "
                "so the two share one climate series. Treat county-level differences with care.")
    l, r = st.columns(2)
    with l:
        m = cm[cm.county == county].copy()
        m["Month"] = [MONTHS[i - 1] for i in m.month]
        fig = px.bar(m, x="Month", y="days_over_limit", color="days_over_limit", color_continuous_scale="Reds",
                     range_color=(0, 31), labels={"days_over_limit": f"Days > {limit:.0f} °C"},
                     title=f"Average days a month above {limit:.0f} °C ({years[0]}-{years[1]})")
        fig.update_layout(coloraxis_showscale=False, height=380)
        st.plotly_chart(fig, width="stretch")
    with r:
        y = cy[cy.county == county]
        fig = px.line(y, x="year", y="days_over_limit", markers=True,
                      labels={"days_over_limit": f"Days > {limit:.0f} °C", "year": "Year"},
                      title="Days a year above the limit, 2000-2025")
        fig.update_layout(height=380)
        st.plotly_chart(fig, width="stretch")

# ----------------------------------------------------------------------------- tab 3
with tab3:
    st.caption("⚠️ Synthetic logger data: one year of hourly readings for 12 sample stores, driven by the real "
               "county climate, with sensor faults injected on purpose.")
    names = fac.set_index("facility_id").facility_name.to_dict()
    fid = st.selectbox("Facility", list(names), format_func=lambda x: f"{x} – {names[x]}")
    f = fac[fac.facility_id == fid].iloc[0]
    a, b, c, d, e = st.columns(5)
    a.metric("Completeness", f"{f.completeness_pct:.1f}%")
    b.metric("Duplicates removed", int(f.duplicates_removed))
    c.metric("Spikes / out of range", int(f.spikes + f.out_of_range))
    d.metric("Stuck-sensor hours", int(f.stuck_hours))
    e.metric("Mean kinetic temp.", f"{f.mkt_c:.1f} °C",
             "above 25 °C" if f.mkt_c > 25 else "within 25 °C", delta_color="inverse" if f.mkt_c > 25 else "normal")
    if f.drift_hours_flagged > 0:
        st.warning(f"Calibration drift suspected over {int(f.drift_hours_flagged)} hours near the end of the year: "
                   "readings creep up against the outdoor climate. Recalibrate or replace this logger.")

    raw_f = raw_logs[raw_logs.facility_id == fid].sort_values("timestamp")
    cl_f = clean_logs[clean_logs.facility_id == fid].sort_values("timestamp")
    fig = go.Figure()
    fig.add_trace(go.Scattergl(x=raw_f.timestamp, y=raw_f.temp_c, mode="lines", name="Raw",
                               line=dict(color="#BBBBBB", width=1)))
    ok = cl_f[cl_f.usable]
    fig.add_trace(go.Scattergl(x=ok.timestamp, y=ok.temp_c, mode="lines", name="Clean (usable)",
                               line=dict(color="#2166AC", width=1)))
    for flag, colour, label in [("flag_spike", "#D6604D", "Spike"), ("flag_out_of_range", "#B2182B", "Out of range"),
                                ("flag_stuck", "#762A83", "Stuck sensor")]:
        x = cl_f[cl_f[flag]]
        if len(x):
            fig.add_trace(go.Scattergl(x=x.timestamp, y=x.temp_c, mode="markers", name=label,
                                       marker=dict(color=colour, size=6)))
    fig.add_hline(y=25, line_dash="dash", line_color="#EF8A62", annotation_text="25 °C")
    fig.add_hline(y=30, line_dash="dash", line_color="#B2182B", annotation_text="30 °C")
    fig.update_layout(height=430, yaxis_title="Store room temperature (°C)", yaxis_range=[-5, 50],
                      legend=dict(orientation="h", y=1.08), margin=dict(t=30))
    st.plotly_chart(fig, width="stretch")
    st.caption("Spikes at 85 °C or -40 °C are off the chart; they are listed in the quality report.")

    st.subheader("All sample stores")
    st.dataframe(fac[["facility_id", "facility_name", "county", "facility_type", "completeness_pct", "mkt_c",
                      "max_temp_c", "pct_hours_over_25", "pct_hours_over_30", "days_with_excursion_over_30"]]
                 .rename(columns={"mkt_c": "MKT °C", "max_temp_c": "Max °C", "pct_hours_over_25": "% hours > 25 °C",
                                  "pct_hours_over_30": "% hours > 30 °C",
                                  "days_with_excursion_over_30": "Days with excursion > 30 °C",
                                  "completeness_pct": "Completeness %"}), hide_index=True)

# ----------------------------------------------------------------------------- tab 4
with tab4:
    st.markdown("Upload an hourly logger export to run the same quality checks and get the mean kinetic temperature. "
                "Required columns: `timestamp`, `temp_c`; optional: `rh_pct`.")
    sample = raw_logs[raw_logs.facility_id == "F02"][["timestamp", "temp_c", "rh_pct"]]
    st.download_button("Download a sample file to try", sample.to_csv(index=False), "sample_logger.csv", "text/csv")
    up = st.file_uploader("Logger CSV", type="csv")
    if up is not None:
        try:
            u = pd.read_csv(up)
            missing = {"timestamp", "temp_c"} - set(u.columns)
            if missing:
                st.error(f"Missing column(s): {', '.join(sorted(missing))}")
            else:
                if "rh_pct" not in u:
                    u["rh_pct"] = np.nan
                u["facility_id"] = "UPLOAD"
                u["timestamp"] = pd.to_datetime(u.timestamp, errors="coerce")
                bad_ts = int(u.timestamp.isna().sum())
                u = u.dropna(subset=["timestamp"])
                from src import clean_loggers as CL
                CL.OUTDOOR["UPLOAD"] = pd.Series(dtype=float)  # no outdoor reference: drift check skipped
                cu, qc = clean(u[["facility_id", "timestamp", "temp_c", "rh_pct"]])
                use = cu[cu.usable]
                q = qc.iloc[0]
                a, b, c, d = st.columns(4)
                a.metric("Rows read", len(u) + bad_ts)
                b.metric("Problems flagged", int(q.duplicates_removed + q.out_of_range + q.spikes + q.stuck_hours + bad_ts))
                mkt = mean_kinetic_temperature(use.temp_c)
                c.metric("Mean kinetic temperature", f"{mkt:.1f} °C")
                d.metric("Hours above 30 °C", f"{100 * (use.temp_c > 30).mean():.1f}%")
                st.write(f"Unreadable timestamps: {bad_ts} · duplicates: {int(q.duplicates_removed)} · "
                         f"out of range: {int(q.out_of_range)} · spikes: {int(q.spikes)} · stuck hours: {int(q.stuck_hours)}")
                verdict = ("above 30 °C: stock labelled 'store below 30 °C' has effectively been stored too warm."
                           if mkt > 30 else "above 25 °C: stock labelled 'store below 25 °C' is at risk."
                           if mkt > 25 else "within 25 °C for the period covered.")
                (st.error if mkt > 25 else st.success)(f"MKT is {verdict}")
                buf = io.StringIO(); cu.to_csv(buf, index=False)
                st.download_button("Download cleaned file with flags", buf.getvalue(), "logger_clean.csv", "text/csv")
        except Exception as e:  # keep the app alive on any malformed upload
            st.error(f"Could not read that file: {e}")

# ----------------------------------------------------------------------------- tab 5
with tab5:
    st.markdown(f"""
**Question.** Which counties, and which months, put medicines in health-facility store rooms at the highest risk of
being stored above their label temperature?

**Climate data (real).** NASA POWER daily point data, 2000-2025, at each county headquarters: daily maximum and
mean air temperature at 2 m and relative humidity. 446,359 county-days, no missing values.

**Estimated store-room temperature.** Outdoor daily maximum + an offset (default {C.INDOOR_OFFSET_C} °C, set in the
sidebar) for buildings without cooling. This is an assumption; real loggers would replace it.

**Risk score (0-100).** Weighted share of the year that is: above the label limit (50 %), above 25 °C (25 %),
and both above the limit and above 75 % humidity (25 %). Bands: Low < 15, Moderate 15-40, High 40-65, Very high > 65.

**Trend.** Mann-Kendall test and Sen's slope on each county's annual mean of daily maximum temperature.

**Logger data (synthetic).** 12 sample stores, hourly for 2025, built from the real county climate plus a building
effect, with faults injected: gaps, stuck sensors, spikes, drift, duplicates and humidity over 100 %. The cleaning
rules caught every spike, invalid-humidity reading, duplicate and drifting logger and stuck-sensor run (possible to measure only because the faults were planted).

**Mean kinetic temperature (MKT).** The single temperature that would cause the same degradation as the varying
real temperatures (ΔH = 83.144 kJ/mol), the standard measure for judging storage over time.

**Limits.**
- NASA POWER is a gridded reanalysis (~50 km cells), not a weather station. Several nearby county HQs share one
  cell and therefore identical data, and highland towns inside a mixed cell can read too warm (e.g. Nairobi).
- One point per county; large counties contain cooler and hotter areas.
- The indoor offset is assumed, not measured.
- No facility list is included; facility points in the logger tab are synthetic samples.
""")
