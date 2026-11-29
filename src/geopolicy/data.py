"""Load the bundled San Diego tract layers and rebuild them from CalEnviroScreen 5.0."""

from __future__ import annotations

import logging
import zipfile
from collections.abc import Iterable
from pathlib import Path
from urllib.request import urlretrieve

import geopandas as gpd
import pandas as pd

from geopolicy.config import (
    ASTHMA_COL,
    ASTHMA_FILE,
    CES_ASTHMA_FIELDS,
    CES_COUNTY_FIELDS,
    CES_CSV_URL,
    CES_PM25_FIELDS,
    CES_POPULATION_FIELDS,
    CES_PORTAL_URL,
    CES_POVERTY_FIELDS,
    CES_SHAPEFILE_URL,
    CES_SOURCE_NAME,
    CES_TRACT_FIELDS,
    DATA_FILES,
    DENSITY_FILE,
    EQUAL_AREA_CRS,
    GEOGRAPHIC_CRS,
    GEOMETRY_COL,
    MEDIAN_INCOME_COL,
    PERCENT_SCALE,
    POLLUTION_COL,
    POP_DENSITY_COL,
    POPULATION_COL,
    POVERTY_COL,
    SCORE_INPUTS,
    SOURCE_FILE,
    SQUARE_METRES_PER_SQUARE_MILE,
    STATION_PM25_COL,
    STATIONS_FILE,
    TRACT_ID_COL,
    TRACTS_FILE,
    LayerConfig,
)

logger = logging.getLogger(__name__)


class TractJoinError(ValueError):
    """Raised when joining tract attributes changes the number of tracts."""


def has_all_layers(data_dir: Path) -> bool:
    """Report whether every bundled layer exists under ``data_dir``.

    Args:
        data_dir: Folder holding the San Diego layers.

    Returns:
        True when all files in ``DATA_FILES`` are present.
    """
    return all((data_dir / name).exists() for name in DATA_FILES)


def read_source(data_dir: Path) -> dict[str, object]:
    """Read the provenance row written next to the layers.

    Args:
        data_dir: Folder holding ``SOURCE.csv``.

    Returns:
        Provenance fields (source, portal, URLs, filter, tract count).
    """
    return pd.read_csv(data_dir / SOURCE_FILE).iloc[0].to_dict()


def read_tracts(data_dir: Path) -> gpd.GeoDataFrame:
    """Read tract polygons with their PM2.5 level.

    Args:
        data_dir: Folder holding the tract GeoJSON.

    Returns:
        Tracts with ``tract_id`` (str), ``pollution_level`` and geometry.
    """
    tracts = gpd.read_file(data_dir / TRACTS_FILE)
    tracts[TRACT_ID_COL] = tracts[TRACT_ID_COL].astype(str)
    return tracts[[TRACT_ID_COL, POLLUTION_COL, GEOMETRY_COL]]


def read_stations(data_dir: Path) -> gpd.GeoDataFrame:
    """Read the PM2.5 point layer (one representative point per tract).

    Args:
        data_dir: Folder holding the point GeoJSON.

    Returns:
        Points with ``tract_id`` and ``pm25``.
    """
    return gpd.read_file(data_dir / STATIONS_FILE)


def join_tract_attributes(
    tracts: gpd.GeoDataFrame, density: pd.DataFrame, asthma: pd.DataFrame
) -> gpd.GeoDataFrame:
    """Join density, income proxy, poverty and asthma onto tracts by ``tract_id``.

    Args:
        tracts: Output of :func:`read_tracts`.
        density: Density table with income proxy and poverty columns.
        asthma: Asthma table.

    Returns:
        Tracts with every score input as a column (missing values kept as NaN).

    Raises:
        TractJoinError: If a join adds or drops tracts.
    """
    n_tracts = len(tracts)
    joined = tracts.merge(
        density[[TRACT_ID_COL, POP_DENSITY_COL, MEDIAN_INCOME_COL, POVERTY_COL]],
        on=TRACT_ID_COL,
        how="left",
        validate="one_to_one",
    )
    joined = joined.merge(asthma, on=TRACT_ID_COL, how="left", validate="one_to_one")
    if len(joined) != n_tracts:
        raise TractJoinError(f"join changed the number of tracts: {n_tracts} -> {len(joined)}")
    return joined


def drop_incomplete_tracts(tracts: gpd.GeoDataFrame) -> tuple[gpd.GeoDataFrame, int]:
    """Drop tracts missing any priority-score input.

    Args:
        tracts: Output of :func:`join_tract_attributes`.

    Returns:
        The complete tracts (index reset) and the number dropped.
    """
    missing = tracts[list(SCORE_INPUTS)].isna().any(axis=1)
    return tracts[~missing].reset_index(drop=True), int(missing.sum())


def load_tracts(data_dir: Path) -> tuple[gpd.GeoDataFrame, int, int]:
    """Load and join the bundled layers as in the article's "Load and Inspect" step.

    Args:
        data_dir: Folder holding the San Diego layers.

    Returns:
        Complete tracts, the tract count before dropping, and the number dropped.
    """
    tracts = read_tracts(data_dir)
    density = pd.read_csv(data_dir / DENSITY_FILE, dtype={TRACT_ID_COL: str})
    asthma = pd.read_csv(data_dir / ASTHMA_FILE, dtype={TRACT_ID_COL: str})
    joined = join_tract_attributes(tracts, density, asthma)
    complete, n_dropped = drop_incomplete_tracts(joined)
    return complete, len(joined), n_dropped


def find_column(frame: pd.DataFrame, candidates: Iterable[str]) -> str:
    """Find the first candidate field present in ``frame``, ignoring case.

    Args:
        frame: Table to search.
        candidates: Field names to try, in order.

    Returns:
        The matching column name as spelled in ``frame``.

    Raises:
        KeyError: If no candidate is present.
    """
    lower = {column.lower(): column for column in frame.columns}
    candidates = tuple(candidates)
    for name in candidates:
        if name in frame.columns:
            return name
        if name.lower() in lower:
            return lower[name.lower()]
    raise KeyError(f"none of {candidates} found in {list(frame.columns)}")


def estimate_income_proxy(poverty_pct: pd.Series, config: LayerConfig) -> pd.Series:
    """Map CES poverty percent to a median-income proxy (CES has no income field).

    Higher poverty gives a lower proxy income, which keeps the article's
    ``density / income`` score form.

    Args:
        poverty_pct: Poverty indicator, in percent.
        config: Proxy ceiling and floor.

    Returns:
        Proxy median income, in USD.
    """
    share_above_poverty = 1.0 - poverty_pct.clip(0, PERCENT_SCALE) / PERCENT_SCALE
    return (config.income_ceiling_usd * share_above_poverty).clip(lower=config.income_floor_usd)


def build_county_layers(ces: gpd.GeoDataFrame, config: LayerConfig) -> gpd.GeoDataFrame:
    """Filter the statewide CES layer to one county and derive the analysis columns.

    Args:
        ces: Statewide CalEnviroScreen tracts with their original field names.
        config: County filter and income-proxy settings.

    Returns:
        County tracts in ``GEOGRAPHIC_CRS`` with tract id, population, density,
        income proxy, poverty, asthma, PM2.5 and geometry; tracts lacking
        asthma, PM2.5 or poverty are dropped.

    Raises:
        ValueError: If no tract matches the county.
    """
    county_col = find_column(ces, CES_COUNTY_FIELDS)
    tract_col = find_column(ces, CES_TRACT_FIELDS)
    pop_col = find_column(ces, CES_POPULATION_FIELDS)
    pm_col = find_column(ces, CES_PM25_FIELDS)
    asthma_col = find_column(ces, CES_ASTHMA_FIELDS)
    pov_col = find_column(ces, CES_POVERTY_FIELDS)

    in_county = ces[county_col].astype(str).str.contains(config.county_name, case=False, na=False)
    county = ces[in_county].copy()
    if county.empty:
        raise ValueError(f"no {config.county_name!r} tracts in the CalEnviroScreen layer")

    county = county.to_crs(GEOGRAPHIC_CRS)
    county[TRACT_ID_COL] = county[tract_col].astype(str).str.replace(r"\.0$", "", regex=True)
    area_sqmi = county.to_crs(EQUAL_AREA_CRS).geometry.area / SQUARE_METRES_PER_SQUARE_MILE
    county[POP_DENSITY_COL] = county[pop_col].astype(float) / area_sqmi.clip(
        lower=config.min_area_sqmi
    )
    county[ASTHMA_COL] = pd.to_numeric(county[asthma_col], errors="coerce")
    county[POLLUTION_COL] = pd.to_numeric(county[pm_col], errors="coerce")
    county[POVERTY_COL] = pd.to_numeric(county[pov_col], errors="coerce")
    county[MEDIAN_INCOME_COL] = estimate_income_proxy(county[POVERTY_COL], config)
    county[POPULATION_COL] = pd.to_numeric(county[pop_col], errors="coerce")

    keep = [
        TRACT_ID_COL,
        POPULATION_COL,
        POP_DENSITY_COL,
        MEDIAN_INCOME_COL,
        POVERTY_COL,
        ASTHMA_COL,
        POLLUTION_COL,
        GEOMETRY_COL,
    ]
    return county[keep].dropna(subset=[ASTHMA_COL, POLLUTION_COL, POVERTY_COL])


def write_layers(county: gpd.GeoDataFrame, data_dir: Path) -> None:
    """Write the five bundled files from :func:`build_county_layers` output.

    Args:
        county: County tracts with the analysis columns.
        data_dir: Destination folder (created if missing).
    """
    data_dir.mkdir(parents=True, exist_ok=True)
    county.to_file(data_dir / TRACTS_FILE, driver="GeoJSON")
    county[[TRACT_ID_COL, POP_DENSITY_COL, MEDIAN_INCOME_COL, POVERTY_COL, POPULATION_COL]].to_csv(
        data_dir / DENSITY_FILE, index=False
    )
    county[[TRACT_ID_COL, ASTHMA_COL]].to_csv(data_dir / ASTHMA_FILE, index=False)

    # The article's "air quality stations" layer: tract representative points
    # labelled with the CES modelled PM2.5 (not raw monitor readings).
    points = county.copy()
    points[GEOMETRY_COL] = points.geometry.representative_point()
    points = points.rename(columns={POLLUTION_COL: STATION_PM25_COL})
    points[[TRACT_ID_COL, STATION_PM25_COL, GEOMETRY_COL]].to_file(
        data_dir / STATIONS_FILE, driver="GeoJSON"
    )

    source = {
        "source": CES_SOURCE_NAME,
        "portal": CES_PORTAL_URL,
        "csv_url": CES_CSV_URL,
        "shapefile_url": CES_SHAPEFILE_URL,
        "filter": "county contains 'San Diego'",
        "n_tracts": len(county),
    }
    pd.DataFrame([source]).to_csv(data_dir / SOURCE_FILE, index=False)


def download(url: str, dest: Path) -> Path:
    """Download ``url`` to ``dest`` unless a non-empty copy is already cached.

    Args:
        url: Source URL.
        dest: Local path.

    Returns:
        ``dest``.
    """
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        logger.info("using cached %s", dest.name)
        return dest
    logger.info("downloading %s", url)
    urlretrieve(url, dest)
    return dest


def read_ces_shapefile(cache_dir: Path) -> gpd.GeoDataFrame:
    """Download (or reuse) and read the statewide CES 5.0 shapefile.

    Args:
        cache_dir: Folder for the zip and its extracted files.

    Returns:
        Statewide CES tracts.

    Raises:
        FileNotFoundError: If the archive holds no ``.shp`` file.
    """
    archive = download(CES_SHAPEFILE_URL, cache_dir / "ces50_shp.zip")
    extract_dir = cache_dir / "shp"
    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as zf:
        zf.extractall(extract_dir)
    shapefile = next(extract_dir.rglob("*.shp"), None)
    if shapefile is None:
        raise FileNotFoundError(f"no .shp file in {archive.name}")
    return gpd.read_file(shapefile)


def fetch_layers(data_dir: Path, cache_dir: Path, config: LayerConfig) -> int:
    """Rebuild the bundled San Diego layers from the CES 5.0 download.

    Args:
        data_dir: Destination for the five layer files.
        cache_dir: Download cache.
        config: County filter and income-proxy settings.

    Returns:
        Number of tracts written.
    """
    county = build_county_layers(read_ces_shapefile(cache_dir), config)
    write_layers(county, data_dir)
    return len(county)
