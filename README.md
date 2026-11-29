# Geospatial Analysis Models for Econometric Analysis of Public Policy

Companion code for
[the Medium article](https://medium.com/@kyle-t-jones/geospatial-analysis-models-for-econometric-analysis-of-public-policy-153eb5dd25eb).
The published text, with its code listings, is in [`article.md`](article.md).

The article follows the San Diego Gas & Electric fleet-electrification question from AWS
re:Invent 2022 ([ENU306 PDF](https://d1.awsstatic.com/events/Summits/reinvent2022/ENU306_Cutting-carbon-where-it-matters-the-most-How-SDGandE-innovates-with-AWS.pdf)):
where should fleet EV investment land first so pollution reduction reaches vulnerable
communities? It joins CalEnviroScreen 5.0 tract layers for San Diego County, maps population
density and PM2.5, tests PM2.5 for spatial autocorrelation with Moran's I, and ranks tracts by a
priority score `density / income × asthma × PM2.5`.

## Quick start

```bash
uv sync
uv run geopolicy           # same as: uv run python -m geopolicy  (or: python main.py)
uv run geopolicy fetch     # rebuild data/ from the CalEnviroScreen 5.0 download (network)
uv run pytest -q
```

`geopolicy` logs the numbers below and writes three maps to `figures/`. Options: `--data-dir`,
`--figure-dir`, `--no-figures`, `--top-n`, `--output-log`. Without uv:
`pip install -r requirements.txt`, then `python scripts/fetch_calenviroscreen.py` and
`python main.py`, as in the article.

## Results

736 San Diego County tracts, none missing a score input.

- Moran's I on PM2.5 (Queen contiguity, row-standardised weights): **0.8937**, p = 2.4e-281.
  PM2.5 is strongly clustered, as the article states (about 0.89).
- Highest-priority tract: 6073005202 (score 369.5), followed by 6073002707 (364.6) and
  6073015901 (300.2). The top ten combine dense population, 23-67% poverty, high asthma rates
  and the county's higher PM2.5 levels.

The full log of `uv run geopolicy`, including the top-ten table, is in
[`output.log`](output.log) (`--output-log` writes it elsewhere).

Maps: [`figures/population_density.png`](figures/population_density.png),
[`figures/pollution_levels.png`](figures/pollution_levels.png),
[`figures/priority_areas.png`](figures/priority_areas.png).

## Article section to code

| Article section | Code |
| --- | --- |
| Data: CalEnviroScreen (California GIS) | `geopolicy.data.fetch_layers`, `build_county_layers`, `estimate_income_proxy` |
| Load and Inspect | `geopolicy.data.load_tracts` (`read_tracts`, `join_tract_attributes`, `drop_incomplete_tracts`) |
| Map Density and Pollution | `geopolicy.plotting.plot_density`, `plot_pollution` |
| Moran's I on PM2.5 | `geopolicy.spatial.compute_morans_i` |
| Priority Score for Fleet Electrification | `geopolicy.spatial.add_priority_score`, `select_top_tracts`; `geopolicy.plotting.plot_priority` |

Settings live in `geopolicy.config`: `LayerConfig` (county filter, income-proxy ceiling and floor)
and `AnalysisConfig` (weights transform, top-n, figure size and resolution). The defaults are the
article's values. `tests/test_article_parity.py` runs the article's listings verbatim and checks
the package gives the same Moran's I and the same top-ten ranking.

## Data

[CalEnviroScreen 5.0](https://publish.data.ca.gov/dataset/calenviroscreen-5-0) (OEHHA / CalEPA,
California Open Data), filtered to San Diego County. The derived county layers (about 1.1 MB) are
bundled in `data/`; field mapping and download URLs are in [DATA_SOURCES.md](DATA_SOURCES.md).
CalEnviroScreen has no median-income field, so `median_income` is a proxy derived from the CES
poverty indicator. Tests use a seeded synthetic grid (`tests/conftest.py`) and need no network.

Background on the case study: [REFERENCES.md](REFERENCES.md).

## Disclaimer

Educational code only. Not affiliated with SDG&E, AWS, or OEHHA. Not financial, safety, or
engineering advice.

## License

MIT, see [LICENSE](LICENSE).
