#!/usr/bin/env python3
"""
Geospatial Analysis Models for Econometric Analysis of Public Policy

Runnable companion for:
https://medium.com/@kyle-t-jones/geospatial-analysis-models-for-econometric-analysis-of-public-policy-153eb5dd25eb

Grounded in SDG&E's AWS re:Invent 2022 ENU306 fleet-decarbonization framing
(see REFERENCES.md): visualize internal+external socioeconomic/environmental
layers, generate simple spatial analytics, then score where fleet EV rollout
most benefits underserved communities.

Uses a small San Diego–like demo dataset (generated if missing).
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

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "outputs"


def ensure_demo_data() -> None:
    needed = [
        DATA / "population_density.csv",
        DATA / "asthma_rates.csv",
    ]
    has_tracts = (DATA / "sd_census_tracts.geojson").exists() or (
        DATA / "sd_census_tracts.shp"
    ).exists()
    has_aq = (DATA / "air_quality_stations.geojson").exists() or (
        DATA / "air_quality_stations.shp"
    ).exists()
    if all(p.exists() for p in needed) and has_tracts and has_aq:
        return
    script = ROOT / "scripts" / "generate_demo_data.py"
    subprocess.check_call([sys.executable, str(script)])


def read_vector(stem: str) -> gpd.GeoDataFrame:
    # Prefer shapefile when present: some GeoJSON readers coerce IDs like
    # "T0000" into datetime.time and break attribute joins.
    shp = DATA / f"{stem}.shp"
    geojson = DATA / f"{stem}.geojson"
    path = shp if shp.exists() else geojson
    if not path.exists():
        raise FileNotFoundError(f"Missing spatial layer: {stem}.geojson/.shp under {DATA}")
    gdf = gpd.read_file(path)
    if "tract_id" in gdf.columns:
        gdf["tract_id"] = gdf["tract_id"].astype(str)
    return gdf


def maybe_basemap(ax) -> None:
    # Opt-in only: many tile providers now require API keys.
    if os.environ.get("GEO_BASEMAP", "").lower() not in {"1", "true", "yes"}:
        return
    try:
        import contextily as ctx

        ctx.add_basemap(ax, crs="EPSG:4326", source=ctx.providers.OpenStreetMap.Mapnik)
    except Exception as exc:  # network / provider issues should not fail the smoke
        print(f"Basemap skipped: {exc}")


def main() -> None:
    ensure_demo_data()
    OUT.mkdir(parents=True, exist_ok=True)

    census_tracts = read_vector("sd_census_tracts")
    population_density = pd.read_csv(DATA / "population_density.csv")
    pollution = read_vector("air_quality_stations")
    asthma_rates = pd.read_csv(DATA / "asthma_rates.csv")

    census_tracts = census_tracts.merge(population_density, on="tract_id")
    census_tracts = census_tracts.merge(asthma_rates, on="tract_id")
    print(census_tracts.head())

    # Population density map
    ax = census_tracts.plot(
        column="pop_density", cmap="OrRd", legend=True, figsize=(10, 10)
    )
    ax.set_title("Population Density by Census Tract in San Diego (demo)")
    maybe_basemap(ax)
    plt.tight_layout()
    plt.savefig(OUT / "population_density.png", dpi=150)
    plt.close()

    # Pollution stations
    ax = pollution.plot(color="red", markersize=20, alpha=0.6, figsize=(10, 10))
    ax.set_title("Air Quality Monitoring Stations in San Diego (demo)")
    maybe_basemap(ax)
    plt.tight_layout()
    plt.savefig(OUT / "pollution_levels.png", dpi=150)
    plt.close()

    # Spatial join: stations within tracts → mean PM2.5
    joined = gpd.sjoin(
        census_tracts[["tract_id", "geometry"]],
        pollution[["pm25", "geometry"]],
        how="left",
        predicate="contains",
    )
    pollution_by_tract = (
        joined.groupby("tract_id", as_index=False)["pm25"].mean().rename(
            columns={"pm25": "pollution_level"}
        )
    )
    census_tracts = census_tracts.merge(pollution_by_tract, on="tract_id", how="left")
    census_tracts["pollution_level"] = census_tracts["pollution_level"].fillna(
        census_tracts["pollution_level"].median()
    )

    # Moran's I (spatial autocorrelation of pollution)
    w = Queen.from_dataframe(census_tracts, use_index=False)
    w.transform = "r"
    moran = Moran(census_tracts["pollution_level"].to_numpy(), w)
    print(f"Moran's I: {moran.I:.4f}, p-value: {moran.p_norm:.4g}")

    # Priority score: higher density + asthma + pollution, lower income
    # → stand-in for "maximize positive impact on underserved communities"
    # when sequencing fleet EV infrastructure (ENU306 fleet decarbonization).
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
        "Fleet EV priority for underserved communities (demo)\n"
        "density × asthma × PM2.5 / income"
    )
    maybe_basemap(ax)
    plt.tight_layout()
    plt.savefig(OUT / "priority_areas.png", dpi=150)
    plt.close()

    top = census_tracts.nlargest(5, "priority_score")[
        [
            "tract_id",
            "pop_density",
            "median_income",
            "asthma_rate",
            "pollution_level",
            "priority_score",
        ]
    ]
    print("\nTop tracts for fleet-EV community impact (demo):")
    print(top.to_string(index=False))
    top.to_csv(OUT / "top_priority_tracts.csv", index=False)
    print(f"\nWrote figures under {OUT}")
    print(
        "Reference: ENU306 SDG&E × AWS re:Invent 2022 — "
        "https://d1.awsstatic.com/events/Summits/reinvent2022/"
        "ENU306_Cutting-carbon-where-it-matters-the-most-How-SDGandE-innovates-with-AWS.pdf"
    )


if __name__ == "__main__":
    main()
