"""Spatial autocorrelation and the fleet-electrification priority score."""

from __future__ import annotations

from dataclasses import dataclass

import geopandas as gpd
import pandas as pd
from esda.moran import Moran
from libpysal.weights import Queen

from geopolicy.config import (
    ASTHMA_COL,
    MEDIAN_INCOME_COL,
    POLLUTION_COL,
    POP_DENSITY_COL,
    PRIORITY_COL,
    TOP_TRACT_COLUMNS,
)


@dataclass(frozen=True)
class MoranResult:
    """Global Moran's I under the normality assumption.

    Attributes:
        statistic: Moran's I (unitless; 0 means no spatial autocorrelation).
        p_value: Two-sided p-value under normality.
    """

    statistic: float
    p_value: float


def compute_morans_i(
    tracts: gpd.GeoDataFrame, column: str = POLLUTION_COL, transform: str = "r"
) -> MoranResult:
    """Compute global Moran's I of ``column`` with Queen contiguity weights.

    Args:
        tracts: Tract polygons.
        column: Variable to test.
        transform: libpysal weights transform (``"r"`` row-standardises).

    Returns:
        Moran's I and its normal-approximation p-value.
    """
    weights = Queen.from_dataframe(tracts, use_index=False)
    weights.transform = transform
    moran = Moran(tracts[column].to_numpy(), weights)
    return MoranResult(statistic=float(moran.I), p_value=float(moran.p_norm))


def add_priority_score(tracts: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Add the article's priority score: density / income x asthma x PM2.5.

    Args:
        tracts: Tracts with density, income proxy, asthma and PM2.5 columns.

    Returns:
        A copy with ``priority_score`` added.
    """
    scored = tracts.copy()
    scored[PRIORITY_COL] = (
        scored[POP_DENSITY_COL]
        * (1.0 / scored[MEDIAN_INCOME_COL])
        * scored[ASTHMA_COL]
        * scored[POLLUTION_COL]
    )
    return scored


def select_top_tracts(scored: gpd.GeoDataFrame, top_n: int) -> pd.DataFrame:
    """Return the ``top_n`` tracts by priority score.

    Args:
        scored: Output of :func:`add_priority_score`.
        top_n: Number of tracts.

    Returns:
        A plain DataFrame with the reported columns, highest score first.
    """
    return scored.nlargest(top_n, PRIORITY_COL)[list(TOP_TRACT_COLUMNS)]
