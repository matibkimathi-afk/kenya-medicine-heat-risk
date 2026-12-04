"""Charts for the README/brief and tidy extracts for the Tableau Public dashboard."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src import config as C

BAND_COLORS = {"Very high": "#B2182B", "High": "#EF8A62", "Moderate": "#FDDBC7", "Low": "#D1E5F0"}
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})


def figures() -> None:
    risk = pd.read_csv(C.PROCESSED / "county_risk.csv")
    cy = pd.read_csv(C.PROCESSED / "county_year.csv")
    cm = pd.read_csv(C.PROCESSED / "county_month.csv")
    fs = pd.read_csv(C.PROCESSED / "facility_summary.csv")

    # 1. risk ranking, all 47 counties
    r = risk.sort_values("risk_score")
    fig, ax = plt.subplots(figsize=(8, 11))
    ax.barh(r.county, r.risk_score, color=[BAND_COLORS[b] for b in r.risk_band], edgecolor="#555", lw=0.3)
    ax.set_xlabel("Medicine heat-risk score (0-100)")
    ax.set_title(f"Medicine storage heat risk by county ({C.RECENT_YEARS[0]}-{C.RECENT_YEARS[1]})", loc="left")
    for b, c in BAND_COLORS.items():
        ax.bar(0, 0, color=c, label=b)
    ax.legend(title="Risk band", loc="lower right", frameon=False)
    fig.tight_layout(); fig.savefig(C.FIGURES / "01_county_risk_ranking.png", dpi=150); plt.close(fig)

    # 2. month x county heatmap of days above 30 °C (top 20 counties)
    top = risk.nsmallest(20, "risk_rank").county.tolist()
    hm = cm[cm.county.isin(top)].pivot(index="county", columns="month", values="days_over_30").reindex(top)
    fig, ax = plt.subplots(figsize=(9, 7))
    im = ax.imshow(hm.values, cmap="Reds", aspect="auto", vmin=0, vmax=31)
    ax.set_xticks(range(12), ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"])
    ax.set_yticks(range(len(top)), top)
    fig.colorbar(im, ax=ax, label="Avg days a month the store room passes 30 °C (est.)")
    ax.set_title("When the risk peaks: top 20 counties by month", loc="left")
    fig.tight_layout(); fig.savefig(C.FIGURES / "02_monthly_heatmap.png", dpi=150); plt.close(fig)

    # 3. annual days above 30 °C, selected counties
    sel = ["Turkana", "Garissa", "Mombasa", "Kitui", "Kisumu", "Nairobi"]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for c in sel:
        d = cy[cy.county == c]
        ax.plot(d.year, d.days_over_30, label=c, lw=1.6)
    ax.set_ylabel("Days a year above 30 °C (est. indoor)")
    ax.set_title("Exposure is set mainly by geography, and has been high for 25 years", loc="left")
    ax.legend(ncol=3, frameon=False)
    fig.tight_layout(); fig.savefig(C.FIGURES / "03_annual_exposure.png", dpi=150); plt.close(fig)

    # 4. facility MKT vs label limits
    f = fs.sort_values("mkt_c")
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(f.facility_name, f.mkt_c, color="#4393C3")
    ax.axvline(25, color="#EF8A62", ls="--", label="Store below 25 °C")
    ax.axvline(30, color="#B2182B", ls="--", label="Store below 30 °C")
    ax.set_xlabel("Mean kinetic temperature, 2025 (°C)")
    ax.set_title("Sample store rooms (synthetic loggers): effective storage temperature", loc="left")
    ax.legend(frameon=False, loc="lower right")
    fig.tight_layout(); fig.savefig(C.FIGURES / "04_facility_mkt.png", dpi=150); plt.close(fig)


def tableau_extracts() -> None:
    """Flat CSVs that load straight into Tableau Public (Text file connection)."""
    risk = pd.read_csv(C.PROCESSED / "county_risk.csv")
    risk.to_csv(C.TABLEAU / "t1_county_risk.csv", index=False)

    cy = pd.read_csv(C.PROCESSED / "county_year.csv")
    cy = cy.merge(risk[["county_code", "lat", "lon", "risk_band"]], on="county_code")
    cy.to_csv(C.TABLEAU / "t2_county_year.csv", index=False)

    cm = pd.read_csv(C.PROCESSED / "county_month.csv")
    cm["month_name"] = pd.to_datetime(cm.month, format="%m").dt.strftime("%b")
    cm = cm.merge(risk[["county_code", "risk_band", "risk_rank"]], on="county_code")
    cm.to_csv(C.TABLEAU / "t3_county_month.csv", index=False)

    fs = pd.read_csv(C.PROCESSED / "facility_summary.csv")
    fs.to_csv(C.TABLEAU / "t4_facility_summary.csv", index=False)
    fd = pd.read_csv(C.PROCESSED / "facility_daily.csv")
    fd.to_csv(C.TABLEAU / "t5_facility_daily.csv", index=False)


if __name__ == "__main__":
    figures()
    tableau_extracts()
    print("figures and Tableau extracts written")
