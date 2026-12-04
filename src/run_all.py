"""Run the whole pipeline end to end.

    python -m src.run_all              # uses the climate CSV already in data/raw
    python -m src.run_all --download   # re-downloads NASA POWER data first (~5 minutes)
"""
import argparse

from src import clean_loggers, climate_risk, figures_and_exports, simulate_loggers


def main(download: bool) -> None:
    if download:
        from src import download_climate
        download_climate.main("2000-01-01", "2025-12-31")
    print("1/4 climate checks, exposure, trends, risk score"); climate_risk.run()
    print("2/4 simulating logger data (synthetic)"); simulate_loggers.simulate()
    print("3/4 cleaning loggers + MKT"); clean_loggers.run()
    print("4/4 figures + Tableau extracts"); figures_and_exports.figures(); figures_and_exports.tableau_extracts()
    print("Done.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--download", action="store_true")
    main(ap.parse_args().download)
