#!/usr/bin/env python3
"""Download the data behind the example figure and write its four CSV files.

Source: World Bank, World Development Indicators (CC BY 4.0), series
SH.DYN.MORT (under-5 mortality, UN IGME estimates) and NY.GDP.PCAP.PP.KD
(GDP per capita, PPP). The World Bank revises both series, so a later download
can give slightly different numbers.

Usage:
    python examples/under5_mortality/get_data.py
"""

from __future__ import annotations

import json
from pathlib import Path
from urllib.request import urlopen

import pandas as pd

API = "https://api.worldbank.org/v2"
HERE = Path(__file__).resolve().parent
FIRST, MIDDLE, LAST = 1990, 2005, 2024
COUNTRIES = ["Pakistan", "Bangladesh", "India", "Nepal", "Sri Lanka"]
REGIONS = {
    "SSF": "Sub-Saharan Africa",
    "SAS": "South Asia",
    "MEA": "Middle East, North Africa,\nAfghanistan & Pakistan",
    "EAS": "East Asia & Pacific",
    "LCN": "Latin America & Caribbean",
    "ECS": "Europe & Central Asia",
    "NAC": "North America",
}


def fetch(path: str) -> list[dict]:
    """Return all rows of one World Bank API query."""
    with urlopen(f"{API}/{path}&format=json&per_page=20000", timeout=120) as reply:
        return json.load(reply)[1]


def series(indicator: str) -> pd.DataFrame:
    """Return one indicator as country code, country, year and value."""
    rows = fetch(f"country/all/indicator/{indicator}?date={FIRST}:{LAST}")
    frame = pd.DataFrame(
        {
            "code": [r["countryiso3code"] for r in rows],
            "country": [r["country"]["value"] for r in rows],
            "year": [int(r["date"]) for r in rows],
            "value": [r["value"] for r in rows],
        }
    )
    return frame.dropna(subset=["value"])


def main() -> None:
    # Regional totals sit in the same list as countries and carry region "NA".
    region = {c["id"]: c["region"]["id"] for c in fetch("country?") if c["region"]["id"] != "NA"}
    rate = series("SH.DYN.MORT")
    rate = rate[rate["code"].isin(region)].assign(region=lambda f: f["code"].map(region))

    trend = rate[rate["country"].isin(COUNTRIES)].sort_values(["country", "year"])
    trend[["country", "year", "value"]].to_csv(HERE / "trend.csv", index=False)

    years = rate[rate["year"].isin([FIRST, MIDDLE, LAST])].sort_values(["year", "country"])
    years[["country", "year", "value"]].to_csv(HERE / "years.csv", index=False)

    median = years.pivot_table(index="region", columns="year", values="value", aggfunc="median")
    regions = median.sort_values(LAST).reset_index().melt("region", value_name="value")
    regions["region"] = regions["region"].map(REGIONS)
    regions.round(1).to_csv(HERE / "regions.csv", index=False)

    income = series("NY.GDP.PCAP.PP.KD").query("year == @LAST")[["code", "value"]]
    latest = rate[rate["year"] == LAST][["code", "country", "value"]]
    both = latest.merge(income, on="code", suffixes=("_rate", "_income"))
    both = both.rename(columns={"value_rate": "rate", "value_income": "income"})
    both[["country", "income", "rate"]].round(1).to_csv(HERE / "income.csv", index=False)

    for name in ("trend", "regions", "income", "years"):
        print(f"{name}.csv: {len(pd.read_csv(HERE / f'{name}.csv'))} rows")


if __name__ == "__main__":
    main()
