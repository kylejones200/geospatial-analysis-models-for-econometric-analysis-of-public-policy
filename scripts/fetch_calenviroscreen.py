#!/usr/bin/env python3
"""
Download CalEnviroScreen 5.0 and write San Diego County layers for the companion.

Source: California Open Data / OEHHA
https://publish.data.ca.gov/dataset/calenviroscreen-5-0
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path
from urllib.request import urlretrieve

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CACHE = ROOT / ".cache" / "calenviroscreen"

CES_CSV = (
    "https://publish.data.ca.gov/dataset/72b28c84-ceac-4886-9f71-d422470d2223/"
    "resource/c4e277e0-cf23-4a8f-b07e-c8544c5d3d2b/download/calenviroscreen50_070126.csv"
)
CES_SHP_ZIP = (
    "https://publish.data.ca.gov/dataset/72b28c84-ceac-4886-9f71-d422470d2223/"
    "resource/e3d16016-1828-424f-85a6-f7731033d338/download/"
    "calenviroscreen50results_f_070126.shp.zip"
)


def download(url: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        print(f"Using cached {dest}")
        return dest
    print(f"Downloading {url}")
    urlretrieve(url, dest)
    return dest


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)

    csv_path = download(CES_CSV, CACHE / "ces50.csv")
    shp_zip = download(CES_SHP_ZIP, CACHE / "ces50_shp.zip")

    extract_dir = CACHE / "shp"
    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(shp_zip) as zf:
        zf.extractall(extract_dir)
    shp = next(extract_dir.rglob("*.shp"))

    gdf = gpd.read_file(shp)
    # Normalize column names used below (shapefile may truncate).
    cols = {c.lower(): c for c in gdf.columns}

    def col(*names: str) -> str:
        for n in names:
            if n in gdf.columns:
                return n
            if n.lower() in cols:
                return cols[n.lower()]
        raise KeyError(f"None of {names} found in {list(gdf.columns)[:30]}")

    county_col = col("county")
    tract_col = col("tract")
    pop_col = col("ACS2024Pop", "TotPop", "Population")
    pm_col = col("pm", "PM2_5", "pm2_5")
    asthma_col = col("asthma")
    pov_col = col("pov", "Poverty")

    sd = gdf[gdf[county_col].astype(str).str.contains("San Diego", case=False, na=False)].copy()
    if sd.empty:
        raise RuntimeError("No San Diego rows in CalEnviroScreen shapefile")

    sd = sd.to_crs("EPSG:4326")
    sd["tract_id"] = sd[tract_col].astype(str).str.replace(r"\.0$", "", regex=True)

    # Area in square miles for density
    sd_eq = sd.to_crs("EPSG:3310")  # CA Albers, meters
    sd["area_sqmi"] = sd_eq.geometry.area / 2_589_988.11
    sd["pop_density"] = sd[pop_col].astype(float) / sd["area_sqmi"].clip(lower=1e-6)
    sd["asthma_rate"] = pd.to_numeric(sd[asthma_col], errors="coerce")
    sd["pollution_level"] = pd.to_numeric(sd[pm_col], errors="coerce")
    sd["poverty_pct"] = pd.to_numeric(sd[pov_col], errors="coerce")
    # Income proxy from CES poverty % (CES does not publish median income).
    # Higher poverty → lower proxy income, keeps article score form density/income.
    sd["median_income"] = (120_000.0 * (1.0 - sd["poverty_pct"].clip(0, 100) / 100.0)).clip(
        lower=15_000.0
    )
    sd["population"] = pd.to_numeric(sd[pop_col], errors="coerce")

    keep = [
        "tract_id",
        "population",
        "pop_density",
        "median_income",
        "poverty_pct",
        "asthma_rate",
        "pollution_level",
        "geometry",
    ]
    out = sd[keep].dropna(subset=["asthma_rate", "pollution_level", "poverty_pct"])
    out.to_file(DATA / "sd_census_tracts.geojson", driver="GeoJSON")

    out.drop(columns="geometry").assign(
        pop_density=out["pop_density"],
        median_income=out["median_income"],
    )[["tract_id", "pop_density", "median_income", "poverty_pct", "population"]].to_csv(
        DATA / "population_density.csv", index=False
    )
    out[["tract_id", "asthma_rate"]].to_csv(DATA / "asthma_rates.csv", index=False)

    # Point layer for the article's "air quality stations" map: tract centroids
    # labeled with CES PM2.5 (tract-level modeled concentrations from CalEnviroScreen).
    pts = out.copy()
    pts["geometry"] = pts.geometry.representative_point()
    pts = pts.rename(columns={"pollution_level": "pm25"})
    pts[["tract_id", "pm25", "geometry"]].to_file(
        DATA / "air_quality_stations.geojson", driver="GeoJSON"
    )

    meta = pd.DataFrame(
        [
            {
                "source": "CalEnviroScreen 5.0 (OEHHA / CalEPA)",
                "portal": "https://publish.data.ca.gov/dataset/calenviroscreen-5-0",
                "csv_url": CES_CSV,
                "shapefile_url": CES_SHP_ZIP,
                "filter": "county contains 'San Diego'",
                "n_tracts": len(out),
            }
        ]
    )
    meta.to_csv(DATA / "SOURCE.csv", index=False)
    print(f"Wrote San Diego CES layers: {len(out)} tracts → {DATA}")


if __name__ == "__main__":
    main()
