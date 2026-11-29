"""Layer building from a CES-shaped table, the tract join, and the bundled data."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from geopolicy import data
from geopolicy.config import DATA_DIR, DATA_FILES, LayerConfig
from geopolicy.data import (
    build_county_layers,
    drop_incomplete_tracts,
    estimate_income_proxy,
    find_column,
    has_all_layers,
    join_tract_attributes,
    load_tracts,
    read_source,
    read_tracts,
)


def test_find_column_ignores_case_and_tries_candidates_in_order():
    frame = pd.DataFrame(columns=["County", "TotPop"])
    assert find_column(frame, ("county",)) == "County"
    assert find_column(frame, ("ACS2024Pop", "TotPop")) == "TotPop"
    with pytest.raises(KeyError):
        find_column(frame, ("pm",))


def test_income_proxy_falls_with_poverty_and_is_floored():
    proxy = estimate_income_proxy(pd.Series([0.0, 50.0, 95.0, 120.0]), LayerConfig())
    # 120,000 x (1 - share in poverty), floored at 15,000
    assert proxy.tolist() == [120_000.0, 60_000.0, 15_000.0, 15_000.0]


def test_build_county_layers_filters_county_and_derives_columns(synthetic_ces):
    county = build_county_layers(synthetic_ces, LayerConfig())
    assert len(county) == 36  # the 6 x 6 San Diego grid; the Orange row is dropped
    assert county["tract_id"].str.startswith("6073").all()
    assert not county["tract_id"].str.endswith(".0").any()
    # Density = population / area; a 0.01-degree cell near 32.7 N is about 0.36 sq mi.
    area_sqmi = county["population"] / county["pop_density"]
    assert area_sqmi.between(0.3, 0.45).all()
    assert county.crs.to_epsg() == 4326


def test_build_county_layers_drops_tracts_without_indicators(synthetic_ces):
    synthetic_ces.loc[0, "Asthma"] = np.nan
    assert len(build_county_layers(synthetic_ces, LayerConfig())) == 35


def test_build_county_layers_rejects_an_absent_county(synthetic_ces):
    with pytest.raises(ValueError, match="Fresno"):
        build_county_layers(synthetic_ces, LayerConfig(county_name="Fresno"))


def test_written_layers_round_trip(data_dir):
    assert has_all_layers(data_dir)
    assert read_source(data_dir)["n_tracts"] == 36
    tracts, n_tracts, n_missing = load_tracts(data_dir)
    assert (n_tracts, n_missing) == (36, 0)
    expected = {"tract_id", "pollution_level", "pop_density", "median_income", "asthma_rate"}
    assert expected <= set(tracts.columns)
    assert tracts["tract_id"].map(type).eq(str).all()


def test_join_rejects_duplicate_tract_ids(data_dir):
    tracts = read_tracts(data_dir)
    density = pd.read_csv(data_dir / "population_density.csv", dtype={"tract_id": str})
    asthma = pd.read_csv(data_dir / "asthma_rates.csv", dtype={"tract_id": str})
    with pytest.raises(pd.errors.MergeError):
        join_tract_attributes(tracts, density, pd.concat([asthma, asthma.head(1)]))


def test_drop_incomplete_tracts_counts_missing_inputs(data_dir):
    tracts, _, _ = load_tracts(data_dir)
    tracts.loc[[0, 3], "asthma_rate"] = np.nan
    complete, n_dropped = drop_incomplete_tracts(tracts)
    assert n_dropped == 2
    assert len(complete) == 34
    assert complete.index.tolist() == list(range(34))


def test_fetch_layers_writes_every_file(tmp_path, synthetic_ces, monkeypatch):
    monkeypatch.setattr(data, "read_ces_shapefile", lambda cache_dir: synthetic_ces)
    assert data.fetch_layers(tmp_path / "out", tmp_path / "cache", LayerConfig()) == 36
    assert all((tmp_path / "out" / name).exists() for name in DATA_FILES)


def test_bundled_data_has_the_articles_736_tracts():
    # 736 San Diego County tracts, as stated in the article's Data section.
    tracts, n_tracts, n_missing = load_tracts(DATA_DIR)
    assert (n_tracts, n_missing, len(tracts)) == (736, 0, 736)
