#!/usr/bin/env python3
"""
Geospatial Analysis Models for Econometric Analysis of Public Policy

Runnable companion for:
https://medium.com/@kyle-t-jones/geospatial-analysis-models-for-econometric-analysis-of-public-policy-153eb5dd25eb

Uses real CalEnviroScreen 5.0 tracts for San Diego County (California GIS /
data.ca.gov). See DATA_SOURCES.md and REFERENCES.md.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use(os.environ.get("MPLBACKEND", "Agg"))
import matplotlib.pyplot as plt
import pandas as pd
from esda.moran import Moran
from libpysal.weights import Queen

plt.style.use(Path(__file__).with_name("article.mplstyle"))

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "outputs"


def ensure_real_data() -> None:
    needed = [
        DATA / "sd_census_tracts.geojson",
        DATA / "population_density.csv",
        DATA / "asthma_rates.csv",
        DATA / "air_quality_stations.geojson",
        DATA / "SOURCE.csv",
    ]
    if all(p.exists() for p in needed):
        return
    script = ROOT / "scripts" / "fetch_calenviroscreen.py"
    subprocess.check_call([sys.executable, str(script)])


def read_vector(stem: str) -> gpd.GeoDataFrame:
    geojson = DATA / f"{stem}.geojson"
    shp = DATA / f"{stem}.shp"
    path = geojson if geojson.exists() else shp
    if not path.exists():
        raise FileNotFoundError(f"Missing spatial layer: {stem} under {DATA}")
    gdf = gpd.read_file(path)
    if "tract_id" in gdf.columns:
        gdf["tract_id"] = gdf["tract_id"].astype(str)
    return gdf


def maybe_basemap(ax) -> None:
    if os.environ.get("GEO_BASEMAP", "").lower() not in {"1", "true", "yes"}:
        return
    try:
        import contextily as ctx

        ctx.add_basemap(ax, crs="EPSG:4326", source=ctx.providers.OpenStreetMap.Mapnik)
    except Exception as exc:
        print(f"Basemap skipped: {exc}")


def main() -> None:
    ensure_real_data()
    OUT.mkdir(parents=True, exist_ok=True)

    source = pd.read_csv(DATA / "SOURCE.csv").iloc[0].to_dict()
    print(f"Data source: {source.get('source')}")
    print(f"Portal: {source.get('portal')}")
    print(f"Tracts: {source.get('n_tracts')}")

    census_tracts = read_vector("sd_census_tracts")
    census_tracts = census_tracts[["tract_id", "pollution_level", "geometry"]]
    population_density = pd.read_csv(
        DATA / "population_density.csv", dtype={"tract_id": str}
    )
    pollution = read_vector("air_quality_stations")
    asthma_rates = pd.read_csv(DATA / "asthma_rates.csv", dtype={"tract_id": str})

    # Join the tract attributes explicitly on tract_id
    n_tracts = len(census_tracts)
    census_tracts = census_tracts.merge(
        population_density[["tract_id", "pop_density", "median_income", "poverty_pct"]],
        on="tract_id",
        how="left",
        validate="one_to_one",
    )
    census_tracts = census_tracts.merge(
        asthma_rates, on="tract_id", how="left", validate="one_to_one"
    )
    assert len(census_tracts) == n_tracts, "join changed the number of tracts"
    inputs = ["pop_density", "median_income", "asthma_rate", "pollution_level"]
    missing = census_tracts[inputs].isna().any(axis=1)
    print(f"tracts: {n_tracts}; tracts missing a score input: {int(missing.sum())}")
    census_tracts = census_tracts[~missing].reset_index(drop=True)
    print(census_tracts[["tract_id", "pop_density", "asthma_rate", "pollution_level"]].head())

    ax = census_tracts.plot(
        column="pop_density", cmap="OrRd", legend=True, figsize=(10, 10)
    )
    ax.set_title("Population Density by Census Tract — San Diego County (CalEnviroScreen)")
    maybe_basemap(ax)
    plt.tight_layout()
    plt.savefig(OUT / "population_density.png", dpi=150)
    plt.close()

    # CES PM2.5 as point symbols (tract representative points) + choropleth backup feel
    ax = census_tracts.plot(
        column="pollution_level", cmap="YlOrRd", legend=True, figsize=(10, 10), alpha=0.85
    )
    pollution.plot(ax=ax, color="black", markersize=4, alpha=0.35)
    ax.set_title("PM2.5 (CalEnviroScreen) — San Diego County tracts")
    maybe_basemap(ax)
    plt.tight_layout()
    plt.savefig(OUT / "pollution_levels.png", dpi=150)
    plt.close()

    w = Queen.from_dataframe(census_tracts, use_index=False)
    w.transform = "r"
    moran = Moran(census_tracts["pollution_level"].to_numpy(), w)
    print(f"Moran's I (PM2.5): {moran.I:.4f}, p-value: {moran.p_norm:.4g}")

    # Article score shape; median_income is a poverty-derived proxy (see DATA_SOURCES.md).
    census_tracts["priority_score"] = (
        census_tracts["pop_density"]
        * (1.0 / census_tracts["median_income"])
        * census_tracts["asthma_rate"]
        * census_tracts["pollution_level"]
    )

    ax = census_tracts.plot(
        column="priority_score", cmap="Reds", legend=True, figsize=(10, 10)
    )
    ax.set_title(
        "Fleet EV priority for underserved communities (CalEnviroScreen)\n"
        "density × asthma × PM2.5 / income_proxy(poverty)"
    )
    maybe_basemap(ax)
    plt.tight_layout()
    plt.savefig(OUT / "priority_areas.png", dpi=150)
    plt.close()

    top = census_tracts.nlargest(10, "priority_score")[
        [
            "tract_id",
            "pop_density",
            "median_income",
            "poverty_pct",
            "asthma_rate",
            "pollution_level",
            "priority_score",
        ]
    ]
    print("\nTop tracts for fleet-EV community impact:")
    print(top.to_string(index=False))
    top.to_csv(OUT / "top_priority_tracts.csv", index=False)
    print(f"\nWrote figures under {OUT}")


if __name__ == "__main__":
    main()
