"""Shared fixtures: a seeded synthetic CalEnviroScreen layer on a square grid.

The real layers are bundled under data/ and rebuilt by ``geopolicy fetch``;
these fixtures keep the tests offline and fast.
"""

from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import numpy as np
import pytest
from shapely.geometry import box

from geopolicy.config import LayerConfig
from geopolicy.data import build_county_layers, write_layers

SEED = 11
GRID_SIDE = 6  # 6 x 6 tracts in the county, plus one row elsewhere
CELL_DEG = 0.01  # cell size in degrees (about 1 km)
ORIGIN_LON, ORIGIN_LAT = -117.2, 32.7  # near downtown San Diego


def make_synthetic_ces(seed: int = SEED) -> gpd.GeoDataFrame:
    """Build a statewide-style CES layer: San Diego grid plus a few Orange County cells.

    PM2.5 rises smoothly from west to east so Moran's I is strongly positive.
    Field names use the shapefile's capitalisation to exercise case-insensitive lookup.
    """
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(GRID_SIDE + 1):
        for j in range(GRID_SIDE):
            county = "San Diego" if i < GRID_SIDE else "Orange"
            x0 = ORIGIN_LON + j * CELL_DEG
            y0 = ORIGIN_LAT + i * CELL_DEG
            rows.append(
                {
                    "County": county,
                    "Tract": float(6073000000 + 100 * i + j),
                    "ACS2024Pop": float(rng.integers(1_000, 6_000)),
                    "PM": 8.0 + 0.2 * j + rng.normal(0, 0.01),
                    "Asthma": float(rng.uniform(20, 60)),
                    "Pov": float(rng.uniform(0, 80)),
                    "geometry": box(x0, y0, x0 + CELL_DEG, y0 + CELL_DEG),
                }
            )
    return gpd.GeoDataFrame(rows, crs="EPSG:4326")


@pytest.fixture()
def synthetic_ces() -> gpd.GeoDataFrame:
    return make_synthetic_ces()


@pytest.fixture()
def data_dir(tmp_path: Path, synthetic_ces: gpd.GeoDataFrame) -> Path:
    """Write the five bundled-layer files for the synthetic San Diego grid."""
    path = tmp_path / "data"
    write_layers(build_county_layers(synthetic_ces, LayerConfig()), path)
    return path
