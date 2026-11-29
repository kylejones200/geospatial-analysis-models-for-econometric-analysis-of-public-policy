"""Moran's I and the priority score on small synthetic grids."""

from __future__ import annotations

import geopandas as gpd
import pytest
from shapely.geometry import box

from geopolicy.data import load_tracts
from geopolicy.spatial import add_priority_score, compute_morans_i, select_top_tracts


def make_grid(values_by_cell) -> gpd.GeoDataFrame:
    """Unit squares on a grid with one value per cell (row-major)."""
    rows = [
        {"value": value, "geometry": box(j, i, j + 1, i + 1)}
        for i, row in enumerate(values_by_cell)
        for j, value in enumerate(row)
    ]
    return gpd.GeoDataFrame(rows)


def test_morans_i_is_high_for_a_smooth_gradient():
    grid = make_grid([[float(j) for j in range(8)] for _ in range(8)])
    result = compute_morans_i(grid, "value")
    assert result.statistic > 0.7
    assert result.p_value < 1e-6


def test_morans_i_is_negative_for_a_checkerboard():
    grid = make_grid([[float((i + j) % 2) for j in range(8)] for i in range(8)])
    assert compute_morans_i(grid, "value").statistic < 0


def test_priority_score_is_density_over_income_times_asthma_times_pm(data_dir):
    tracts, _, _ = load_tracts(data_dir)
    scored = add_priority_score(tracts)
    expected = (
        tracts["pop_density"]
        / tracts["median_income"]
        * tracts["asthma_rate"]
        * tracts["pollution_level"]
    )
    assert scored["priority_score"].to_numpy() == pytest.approx(expected.to_numpy())
    assert "priority_score" not in tracts.columns  # input left unchanged


def test_select_top_tracts_orders_by_score(data_dir):
    scored = add_priority_score(load_tracts(data_dir)[0])
    top = select_top_tracts(scored, 5)
    assert len(top) == 5
    assert top["priority_score"].is_monotonic_decreasing
    assert top["priority_score"].iloc[0] == scored["priority_score"].max()
    assert list(top.columns)[0] == "tract_id"
