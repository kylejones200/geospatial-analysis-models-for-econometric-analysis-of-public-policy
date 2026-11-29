"""Parity: the article's published code fences and the package give the same numbers."""

from __future__ import annotations

import contextlib
import io
import re
from pathlib import Path

import pytest

import geopolicy.plotting  # noqa: F401 - selects the Agg backend before the article imports pyplot
from geopolicy.config import DATA_DIR
from geopolicy.data import load_tracts
from geopolicy.spatial import add_priority_score, compute_morans_i, select_top_tracts

ARTICLE = Path(__file__).resolve().parents[1] / "article.md"
TOP_N = 10  # the article's nlargest(10, ...)


@pytest.fixture(scope="module")
def article_namespace(tmp_path_factory) -> dict:
    """Run every python fence of article.md in one namespace, from a folder with data/."""
    workdir = tmp_path_factory.mktemp("article")
    (workdir / "data").symlink_to(DATA_DIR)
    (workdir / "outputs").mkdir()
    blocks = re.findall(r"```python\n(.*?)```", ARTICLE.read_text(encoding="utf-8"), re.S)
    namespace: dict = {}
    with contextlib.chdir(workdir), contextlib.redirect_stdout(io.StringIO()):
        for block in blocks:
            exec(block, namespace)  # noqa: S102 - trusted, repo-local article code
    namespace["outputs"] = workdir / "outputs"
    return namespace


def test_article_has_four_python_fences():
    assert len(re.findall(r"```python\n", ARTICLE.read_text(encoding="utf-8"))) == 4


def test_morans_i_matches_article(article_namespace):
    tracts, _, _ = load_tracts(DATA_DIR)
    result = compute_morans_i(tracts)
    assert result.statistic == pytest.approx(article_namespace["moran"].I, rel=1e-12)
    assert result.statistic == pytest.approx(0.89, abs=0.005)  # "Moran's I ≈ 0.89" in the article


def test_priority_ranking_matches_article(article_namespace):
    top = select_top_tracts(add_priority_score(load_tracts(DATA_DIR)[0]), TOP_N)
    article_top = article_namespace["top"]
    assert top["tract_id"].tolist() == article_top["tract_id"].tolist()
    assert top["priority_score"].to_numpy() == pytest.approx(
        article_top["priority_score"].to_numpy(), rel=1e-12
    )


def test_article_writes_its_three_maps(article_namespace):
    names = sorted(path.name for path in article_namespace["outputs"].iterdir())
    assert names == ["pollution_levels.png", "population_density.png", "priority_areas.png"]
