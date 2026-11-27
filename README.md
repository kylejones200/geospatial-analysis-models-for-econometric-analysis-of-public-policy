# Geospatial Analysis Models for Econometric Analysis of Public Policy

Medium: [article](https://medium.com/@kyle-t-jones/geospatial-analysis-models-for-econometric-analysis-of-public-policy-153eb5dd25eb)

Case study: [ENU306 — How SDG&E innovates with AWS (PDF)](https://d1.awsstatic.com/events/Summits/reinvent2022/ENU306_Cutting-carbon-where-it-matters-the-most-How-SDGandE-innovates-with-AWS.pdf)

## Data

**Real CalEnviroScreen 5.0** tracts for San Diego County (California Open Data / OEHHA). See [DATA_SOURCES.md](DATA_SOURCES.md).

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/fetch_calenviroscreen.py   # if data/ not present
python main.py
```

## What it runs

1. Load CES San Diego tracts (density, poverty→income proxy, asthma, PM2.5)
2. Map population density and PM2.5
3. Moran’s I on PM2.5
4. Fleet-EV community priority score → `outputs/`

## Disclaimer

Educational/demo code only. Not affiliated with SDG&E, AWS, or OEHHA. Not financial, safety, or engineering advice.

## License

MIT — see [LICENSE](LICENSE).
