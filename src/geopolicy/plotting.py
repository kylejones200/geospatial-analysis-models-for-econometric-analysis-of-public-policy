"""Choropleth maps of density, PM2.5 and priority (shared article style)."""

from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")  # file output only; no display needed

import matplotlib.pyplot as plt  # noqa: E402 - backend must be chosen first

from geopolicy.config import (  # noqa: E402
    POLLUTION_COL,
    POP_DENSITY_COL,
    PRIORITY_COL,
    AnalysisConfig,
)

STYLE_PATH = Path(__file__).with_name("article.mplstyle")
DENSITY_CMAP = "OrRd"
POLLUTION_CMAP = "YlOrRd"
PRIORITY_CMAP = "Reds"
STATION_COLOR = "black"

DENSITY_TITLE = "Population Density by Census Tract — San Diego County (CalEnviroScreen)"
POLLUTION_TITLE = "PM2.5 (CalEnviroScreen) — San Diego County tracts"
PRIORITY_TITLE = (
    "Fleet EV priority for underserved communities (CalEnviroScreen)\n"
    "density × asthma × PM2.5 / income_proxy(poverty)"
)


def save_figure(path: Path, config: AnalysisConfig) -> Path:
    """Save the current figure to ``path`` and close it.

    Args:
        path: Output image path; parent folders are created.
        config: Resolution settings.

    Returns:
        The path written.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(path, dpi=config.figure_dpi)
    plt.close()
    return path


def plot_column(
    tracts: gpd.GeoDataFrame,
    column: str,
    cmap: str,
    title: str,
    path: Path,
    config: AnalysisConfig,
    alpha: float = 1.0,
) -> Path:
    """Draw a choropleth of one column and save it.

    Args:
        tracts: Tract polygons.
        column: Column to shade.
        cmap: Matplotlib colormap name.
        title: Axes title.
        path: Output image path.
        config: Figure size and resolution.
        alpha: Fill opacity (0 to 1).

    Returns:
        The path written.
    """
    plt.style.use(STYLE_PATH)
    ax = tracts.plot(
        column=column, cmap=cmap, legend=True, figsize=config.figure_size_inches, alpha=alpha
    )
    ax.set_title(title)
    return save_figure(path, config)


def plot_density(tracts: gpd.GeoDataFrame, path: Path, config: AnalysisConfig) -> Path:
    """Map population density by tract."""
    return plot_column(tracts, POP_DENSITY_COL, DENSITY_CMAP, DENSITY_TITLE, path, config)


def plot_pollution(
    tracts: gpd.GeoDataFrame, stations: gpd.GeoDataFrame, path: Path, config: AnalysisConfig
) -> Path:
    """Map tract PM2.5 with the representative PM2.5 points on top.

    Args:
        tracts: Tract polygons with ``pollution_level``.
        stations: PM2.5 point layer.
        path: Output image path.
        config: Figure, marker and opacity settings.

    Returns:
        The path written.
    """
    plt.style.use(STYLE_PATH)
    ax = tracts.plot(
        column=POLLUTION_COL,
        cmap=POLLUTION_CMAP,
        legend=True,
        figsize=config.figure_size_inches,
        alpha=config.choropleth_alpha,
    )
    stations.plot(
        ax=ax,
        color=STATION_COLOR,
        markersize=config.station_marker_size_points,
        alpha=config.station_alpha,
    )
    ax.set_title(POLLUTION_TITLE)
    return save_figure(path, config)


def plot_priority(scored: gpd.GeoDataFrame, path: Path, config: AnalysisConfig) -> Path:
    """Map the fleet-EV priority score."""
    return plot_column(scored, PRIORITY_COL, PRIORITY_CMAP, PRIORITY_TITLE, path, config)
