#!/usr/bin/env python3
"""Generate a small San Diego–like demo geospatial dataset for the article companion."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from shapely.geometry import Point, box
import geopandas as gpd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(42)

    # Rough San Diego County bounding box (WGS84).
    minx, miny, maxx, maxy = -117.35, 32.55, -116.85, 33.15
    n_rows, n_cols = 6, 8
    dx = (maxx - minx) / n_cols
    dy = (maxy - miny) / n_rows

    tracts = []
    pop_rows = []
    asthma_rows = []
    for i in range(n_rows):
        for j in range(n_cols):
            # Avoid IDs like "T0000" — GeoJSON/pandas can parse those as times.
            tract_id = f"SD_{i:02d}_{j:02d}"
            x0 = minx + j * dx
            y0 = miny + i * dy
            # Full cells so Queen contiguity has neighbors (needed for Moran's I).
            geom = box(x0, y0, x0 + dx, y0 + dy)
            tracts.append({"tract_id": tract_id, "geometry": geom})

            # Higher density / asthma / lower income toward the southwest coast.
            coastal = (n_cols - j) / n_cols
            urban = 1.0 - abs(i - n_rows / 2) / (n_rows / 2)
            pop_density = 800 + 9000 * coastal * urban + rng.normal(0, 200)
            median_income = 95000 - 45000 * coastal + rng.normal(0, 3000)
            asthma_rate = 4 + 18 * coastal * (0.5 + 0.5 * urban) + rng.normal(0, 0.5)
            pop_rows.append(
                {
                    "tract_id": tract_id,
                    "pop_density": max(100.0, float(pop_density)),
                    "median_income": max(25000.0, float(median_income)),
                }
            )
            asthma_rows.append(
                {
                    "tract_id": tract_id,
                    "asthma_rate": max(1.0, float(asthma_rate)),
                }
            )

    gdf = gpd.GeoDataFrame(tracts, crs="EPSG:4326")
    gdf.to_file(DATA / "sd_census_tracts.geojson", driver="GeoJSON")
    # Also write a shapefile stem path the article mentions (GeoJSON is primary).
    try:
        gdf.to_file(DATA / "sd_census_tracts.shp")
    except Exception:
        pass

    pd.DataFrame(pop_rows).to_csv(DATA / "population_density.csv", index=False)
    pd.DataFrame(asthma_rows).to_csv(DATA / "asthma_rates.csv", index=False)

    # Air quality monitoring stations (points with PM2.5).
    stations = []
    for k in range(18):
        x = float(rng.uniform(minx + 0.02, maxx - 0.02))
        y = float(rng.uniform(miny + 0.02, maxy - 0.02))
        # Worse air nearer the coast (lower x).
        pm25 = 6 + 18 * ((maxx - x) / (maxx - minx)) + float(rng.normal(0, 1.5))
        stations.append(
            {
                "station_id": f"AQ{k:02d}",
                "pm25": max(1.0, pm25),
                "geometry": Point(x, y),
            }
        )
    aq = gpd.GeoDataFrame(stations, crs="EPSG:4326")
    aq.to_file(DATA / "air_quality_stations.geojson", driver="GeoJSON")
    try:
        aq.to_file(DATA / "air_quality_stations.shp")
    except Exception:
        pass

    print(f"Wrote demo data under {DATA}")


if __name__ == "__main__":
    main()
