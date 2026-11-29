# Data sources

Real San Diego layers are built from **CalEnviroScreen 5.0** (California GIS / OEHHA on data.ca.gov).

| Layer | File | Origin |
|-------|------|--------|
| Census tracts + geometry | `data/sd_census_tracts.geojson` | CES 5.0 shapefile, `county` contains `San Diego` |
| Population density / income proxy | `data/population_density.csv` | `ACS2024Pop` / tract area; income proxy from CES `pov` |
| Asthma | `data/asthma_rates.csv` | CES `asthma` |
| PM2.5 points | `data/air_quality_stations.geojson` | Tract representative points with CES `pm` |
| Provenance | `data/SOURCE.csv` | Download URLs + tract count |

## Portal links

- Dataset: https://publish.data.ca.gov/dataset/calenviroscreen-5-0  
- CSV: https://publish.data.ca.gov/dataset/72b28c84-ceac-4886-9f71-d422470d2223/resource/c4e277e0-cf23-4a8f-b07e-c8544c5d3d2b/download/calenviroscreen50_070126.csv  
- Shapefile zip: https://publish.data.ca.gov/dataset/72b28c84-ceac-4886-9f71-d422470d2223/resource/e3d16016-1828-424f-85a6-f7731033d338/download/calenviroscreen50results_f_070126.shp.zip  
- San Diego County CES map service: https://gis-public.sandiegocounty.gov/arcgis/rest/services/CES_40_SanDiegoCounty/MapServer  

## Refresh

```bash
uv run geopolicy fetch      # or: python scripts/fetch_calenviroscreen.py
uv run geopolicy            # or: python main.py
```

Caches full statewide downloads under `.cache/calenviroscreen/` (gitignored).

## Notes

- CalEnviroScreen does **not** publish median household income. `median_income` in this repo is a **documented proxy** from the CES poverty indicator, `120,000 × (1 − poverty% / 100)` USD floored at 15,000 USD (`geopolicy.data.estimate_income_proxy`), so the article’s `density / income × asthma × PM2.5` score runs. Prefer interpreting `poverty_pct` for equity analysis.
- PM2.5 is CES tract-level modeled concentration, not raw EPA monitor timeseries.
