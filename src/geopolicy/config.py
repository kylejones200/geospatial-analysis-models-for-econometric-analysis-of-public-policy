"""Named settings and fixed facts for the geospatial policy companion.

Run settings an analyst might change live in frozen dataclasses and can be
overridden from the CLI. Fixed facts (file layout, column names, source URLs,
unit conversions) are module constants. The defaults reproduce the article.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

# Repository layout: this file is src/geopolicy/config.py, so the root is two levels up.
REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"
FIGURE_DIR = REPO_ROOT / "figures"
CACHE_DIR = REPO_ROOT / ".cache" / "calenviroscreen"  # statewide downloads, gitignored
OUTPUT_LOG = REPO_ROOT / "output.log"  # copy of every reported line, rewritten each run

# Bundled San Diego County layers (file names under DATA_DIR).
TRACTS_FILE = "sd_census_tracts.geojson"
DENSITY_FILE = "population_density.csv"
ASTHMA_FILE = "asthma_rates.csv"
STATIONS_FILE = "air_quality_stations.geojson"
SOURCE_FILE = "SOURCE.csv"
DATA_FILES = (TRACTS_FILE, DENSITY_FILE, ASTHMA_FILE, STATIONS_FILE, SOURCE_FILE)

# Figure file names under FIGURE_DIR (the article saves the same names under outputs/).
DENSITY_FIGURE = "population_density.png"
POLLUTION_FIGURE = "pollution_levels.png"
PRIORITY_FIGURE = "priority_areas.png"

# Tract columns used by the analysis.
TRACT_ID_COL = "tract_id"
POP_DENSITY_COL = "pop_density"  # residents per square mile
MEDIAN_INCOME_COL = "median_income"  # USD; poverty-derived proxy, see DATA_SOURCES.md
POVERTY_COL = "poverty_pct"  # percent of residents below twice the federal poverty level
ASTHMA_COL = "asthma_rate"  # asthma ED visits per 10,000 residents (CES indicator)
POLLUTION_COL = "pollution_level"  # PM2.5 annual mean, micrograms per cubic metre
POPULATION_COL = "population"  # residents (ACS 2024)
PRIORITY_COL = "priority_score"
STATION_PM25_COL = "pm25"  # PM2.5 at the tract representative point, micrograms per cubic metre
GEOMETRY_COL = "geometry"

SCORE_INPUTS = (POP_DENSITY_COL, MEDIAN_INCOME_COL, ASTHMA_COL, POLLUTION_COL)
TOP_TRACT_COLUMNS = (
    TRACT_ID_COL,
    POP_DENSITY_COL,
    MEDIAN_INCOME_COL,
    POVERTY_COL,
    ASTHMA_COL,
    POLLUTION_COL,
    PRIORITY_COL,
)

# CalEnviroScreen 5.0 on California Open Data (OEHHA / CalEPA).
CES_PORTAL_URL = "https://publish.data.ca.gov/dataset/calenviroscreen-5-0"
CES_CSV_URL = (
    "https://publish.data.ca.gov/dataset/72b28c84-ceac-4886-9f71-d422470d2223/"
    "resource/c4e277e0-cf23-4a8f-b07e-c8544c5d3d2b/download/calenviroscreen50_070126.csv"
)
CES_SHAPEFILE_URL = (
    "https://publish.data.ca.gov/dataset/72b28c84-ceac-4886-9f71-d422470d2223/"
    "resource/e3d16016-1828-424f-85a6-f7731033d338/download/"
    "calenviroscreen50results_f_070126.shp.zip"
)
CES_SOURCE_NAME = "CalEnviroScreen 5.0 (OEHHA / CalEPA)"

# Candidate CES shapefile field names (shapefiles truncate and rename fields between releases).
CES_COUNTY_FIELDS = ("county",)
CES_TRACT_FIELDS = ("tract",)
CES_POPULATION_FIELDS = ("ACS2024Pop", "TotPop", "Population")
CES_PM25_FIELDS = ("pm", "PM2_5", "pm2_5")
CES_ASTHMA_FIELDS = ("asthma",)
CES_POVERTY_FIELDS = ("pov", "Poverty")

# Coordinate reference systems.
GEOGRAPHIC_CRS = "EPSG:4326"  # WGS 84 longitude/latitude, used by the bundled GeoJSON
EQUAL_AREA_CRS = "EPSG:3310"  # California Albers, metres; used for tract areas

SQUARE_METRES_PER_SQUARE_MILE = 2_589_988.11  # exact to 0.01 m^2 (1 mi = 1609.344 m)
PERCENT_SCALE = 100.0  # percent per unit fraction


@dataclass(frozen=True)
class LayerConfig:
    """Settings for building the San Diego layers from the statewide CES shapefile.

    Attributes:
        county_name: Substring matched (case-insensitive) in the CES county field.
        income_ceiling_usd: Proxy median income at 0% poverty, in USD.
        income_floor_usd: Lowest proxy median income, in USD.
        min_area_sqmi: Smallest tract area used as a density denominator, in
            square miles; guards against division by zero on degenerate shapes.
    """

    county_name: str = "San Diego"
    income_ceiling_usd: float = 120_000.0
    income_floor_usd: float = 15_000.0
    min_area_sqmi: float = 1e-6


@dataclass(frozen=True)
class AnalysisConfig:
    """Settings for the Moran's I check, priority ranking and figures.

    Attributes:
        weights_transform: libpysal weights transform; ``"r"`` row-standardises
            the Queen contiguity weights as in the article.
        top_n: Number of highest-priority tracts reported.
        figure_size_inches: Map figure size (width, height), in inches.
        figure_dpi: Raster resolution of saved maps, in dots per inch.
        station_marker_size_points: Marker size of the PM2.5 points, in points^2.
        station_alpha: Opacity of the PM2.5 points (0 to 1).
        choropleth_alpha: Opacity of the PM2.5 choropleth under the points (0 to 1).
    """

    weights_transform: str = "r"
    top_n: int = 10
    figure_size_inches: tuple[float, float] = (10.0, 10.0)
    figure_dpi: int = 150
    station_marker_size_points: float = 4.0
    station_alpha: float = 0.35
    choropleth_alpha: float = 0.85
