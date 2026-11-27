# Medium edit checklist

Paste from the local paste page:

```bash
python scripts/medium_paste.py
# open http://127.0.0.1:8767/
```

Or paste from [`ARTICLE.md`](ARTICLE.md).

## Must-fix on the live post

1. Point readers at the companion: https://github.com/kylejones200/geospatial-analysis-models-for-econometric-analysis-of-public-policy
2. Replace synthetic / missing `data/*.shp` snippets with CalEnviroScreen GeoJSON paths and `scripts/fetch_calenviroscreen.py`.
3. Link data: https://publish.data.ca.gov/dataset/calenviroscreen-5-0
4. Link case study PDF: ENU306 SDG&E × AWS re:Invent 2022.
5. Note: CES has poverty, not median income — income in the score is a documented proxy.
6. Upload figures from `outputs/population_density.png`, `outputs/pollution_levels.png`, `outputs/priority_areas.png`.
