# Geospatial Analysis Models for Econometric Analysis of Public Policy

Medium: [article](https://medium.com/@kyle-t-jones/geospatial-analysis-models-for-econometric-analysis-of-public-policy-153eb5dd25eb)

Case study reference (AWS re:Invent 2022 ENU306):  
[Cutting carbon where it matters the most: How SDG&E innovates with AWS (PDF)](https://d1.awsstatic.com/events/Summits/reinvent2022/ENU306_Cutting-carbon-where-it-matters-the-most-How-SDGandE-innovates-with-AWS.pdf)

## Business context

SDG&E’s re:Invent talk frames fleet decarbonization as:

> How might we design our fleet transition to maximize our positive impact on **underserved communities** through informed decision-making?

They combine internal fleet/facility data with environmental and socioeconomic public data, visualize it geospatially, generate simple analytics, then optimize where to act. This companion reproduces that **context-building** pattern in Python: overlay population density, income, asthma burden, and PM2.5; measure spatial autocorrelation (Moran’s I); score tracts for electrification priority.

See [REFERENCES.md](REFERENCES.md) for the slide mapping.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

Demo San Diego–like layers are auto-generated under `data/` if missing. Figures and a top-tracts CSV land in `outputs/`.

## Disclaimer

Educational/demo code only. Not affiliated with SDG&E or AWS. Not financial, safety, or engineering advice. Demo geometries are synthetic, not official TIGER/Line boundaries. Verify independently before any operational use.

## License

MIT — see [LICENSE](LICENSE).
