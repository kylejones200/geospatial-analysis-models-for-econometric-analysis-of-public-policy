# Geospatial Analysis Models for Econometric Analysis of Public Policy

Geospatial analysis models incorporate geographic data into econometric analysis. They help policymakers evaluate spatial dependencies, identify regional disparities, and design location-based interventions. Environmental rules do not hit urban and rural areas the same way. Healthcare access varies by place. Infrastructure spending is uneven. Spatial methods make those patterns measurable.

This post walks through geospatial analysis for public policy in Python. It covers spatial econometrics, GIS overlays, and visualization. The case study follows San Diego Gas & Electric (SDG&E): where to prioritize fleet electrification so pollution reduction lands in vulnerable communities first.

The runnable companion uses CalEnviroScreen 5.0 census tracts for San Diego County from California Open Data.

# Why Use Geospatial Analysis in Public Policy?

Public policy is spatial. Geography shapes opportunity, health, education, environmental quality, and equity. Policymakers need those patterns in the model, not only in the narrative.

Geospatial analysis helps you:

- **Identify spatial dependencies.** Neighboring tracts often move together. Ignoring that breaks the independence assumption in ordinary econometrics.
- **Measure spatial inequality.** You can quantify gaps and target underserved areas.
- **Design location-based policy.** You can prioritize infrastructure and regulation where impact is highest.

# Introduction to Spatial Econometrics

Spatial econometrics extends classical models with spatial lag and spatial error structure:

- **Spatial Lag Model (SLM).** A spatially lagged dependent variable captures spillover. Example: how unemployment in one tract affects neighbors.
- **Spatial Error Model (SEM).** Spatial autocorrelation in the residuals accounts for omitted regional structure.
- **Geographically Weighted Regression (GWR).** Local coefficients show how relationships change across space.

In the companion we start simpler: overlay vulnerability layers, score tracts, and report **Moran’s I** on PM2.5 as a spatial-autocorrelation check.

# Case Study: SDG&E Fleet Electrification

SDG&E’s AWS re:Invent 2022 talk ([ENU306 PDF](https://d1.awsstatic.com/events/Summits/reinvent2022/ENU306_Cutting-carbon-where-it-matters-the-most-How-SDGandE-innovates-with-AWS.pdf)) frames the design question as:

> *How might we design our fleet transition to maximize our positive impact on underserved communities through informed decision-making?*

Their path: visualize internal + external data, generate simple analytics, then optimize actions. This article reproduces the **context-building** step with public California GIS data.

**Research question:** Where should fleet EV infrastructure land first to maximize environmental and social benefit?

# Data: CalEnviroScreen (California GIS)

We use **CalEnviroScreen 5.0** from [data.ca.gov](https://publish.data.ca.gov/dataset/calenviroscreen-5-0), filtered to San Diego County (**736 tracts**).

- **Tract boundaries** — CES shapefile geometry
- **Population density** — ACS2024Pop / tract area (sq mi)
- **Socioeconomic vulnerability** — CES pov (poverty %). Median income is **not** in CES; the companion uses a documented poverty→income proxy so the article score form still runs
- **Asthma** — CES asthma
- **PM2.5** — CES pm (tract-level modeled concentration)

Refresh locally:

```bash
pip install -r requirements.txt
python scripts/fetch_calenviroscreen.py
python main.py
```

Companion: [https://github.com/kylejones200/geospatial-analysis-models-for-econometric-analysis-of-public-policy](https://github.com/kylejones200/geospatial-analysis-models-for-econometric-analysis-of-public-policy)

# Load and Inspect

```python
import geopandas as gpd
import pandas as pd

census_tracts = gpd.read_file("data/sd_census_tracts.geojson")
census_tracts["tract_id"] = census_tracts["tract_id"].astype(str)
census_tracts = census_tracts[["tract_id", "pollution_level", "geometry"]]
population_density = pd.read_csv("data/population_density.csv", dtype={"tract_id": str})
asthma_rates = pd.read_csv("data/asthma_rates.csv", dtype={"tract_id": str})

# Join the tract attributes explicitly on tract_id
n_tracts = len(census_tracts)
census_tracts = census_tracts.merge(
    population_density[["tract_id", "pop_density", "median_income", "poverty_pct"]],
    on="tract_id",
    how="left",
    validate="one_to_one",
)
census_tracts = census_tracts.merge(asthma_rates, on="tract_id", how="left", validate="one_to_one")
assert len(census_tracts) == n_tracts, "join changed the number of tracts"
inputs = ["pop_density", "median_income", "asthma_rate", "pollution_level"]
missing = census_tracts[inputs].isna().any(axis=1)
print(f"tracts: {n_tracts}; tracts missing a score input: {int(missing.sum())}")
census_tracts = census_tracts[~missing].reset_index(drop=True)
print(census_tracts[["tract_id", "pop_density", "asthma_rate", "pollution_level"]].head())
```

# Map Density and Pollution

![](https://cdn-images-1.medium.com/max/800/1*qke2Uc226vvZt9OGMQ508g.png)

Caption: Population density by census tract — San Diego County (CalEnviroScreen 5.0)

```python
import matplotlib.pyplot as plt

ax = census_tracts.plot(column="pop_density", cmap="OrRd", legend=True, figsize=(10, 10))
ax.set_title("Population Density - San Diego County (CalEnviroScreen)")
plt.tight_layout()
plt.savefig("outputs/population_density.png", dpi=150)
ax = census_tracts.plot(column="pollution_level", cmap="YlOrRd", legend=True, figsize=(10, 10))
ax.set_title("PM2.5 - San Diego County (CalEnviroScreen)")
plt.tight_layout()
plt.savefig("outputs/pollution_levels.png", dpi=150)
```

![](https://cdn-images-1.medium.com/max/800/1*wjV19SIS1fMI2HPu-rqOVg.png)

# Moran’s I on PM2.5

```python
from esda.moran import Moran
from libpysal.weights import Queen

w = Queen.from_dataframe(census_tracts, use_index=False)
w.transform = "r"
moran = Moran(census_tracts["pollution_level"].to_numpy(), w)
print(f"Moran's I: {moran.I:.4f}, p-value: {moran.p_norm:.4g}")
```

On the current CES San Diego extract this prints about **Moran’s I ≈ 0.89** (strongly clustered PM2.5).

# Priority Score for Fleet Electrification

Overlay density, socioeconomic pressure, asthma, and PM2.5:

```python
census_tracts["priority_score"] = (
    census_tracts["pop_density"]
    * (1.0 / census_tracts["median_income"])  # poverty-derived proxy; see DATA_SOURCES.md
    * census_tracts["asthma_rate"]
    * census_tracts["pollution_level"]
)

ax = census_tracts.plot(column="priority_score", cmap="Reds", legend=True, figsize=(10, 10))
ax.set_title("Fleet EV priority for underserved communities")
plt.tight_layout()
plt.savefig("outputs/priority_areas.png", dpi=150)
top = census_tracts.nlargest(10, "priority_score")[
    ["tract_id", "pop_density", "poverty_pct", "asthma_rate", "pollution_level", "priority_score"]
]
print(top)
```

High-scoring tracts combine dense population, higher poverty, higher asthma burden, and elevated PM2.5 — the equity lens from the SDG&E talk, implemented on public CES layers.

![](https://cdn-images-1.medium.com/max/800/1*cbDOiDuARsywdWlbxpf98g.png)

# Policy Implications

SDG&E’s framing is not “electrify everywhere at once.” It is **cut carbon where it matters most**: sequence fleet EV investment toward underserved communities with the worst pollution and health burden. CalEnviroScreen gives a transparent, statewide, tract-level way to build that context before optimization modeling.

# Code and Data

- **Companion repo:** [https://github.com/kylejones200/geospatial-analysis-models-for-econometric-analysis-of-public-policy](https://github.com/kylejones200/geospatial-analysis-models-for-econometric-analysis-of-public-policy)
- **CalEnviroScreen 5.0:** [https://publish.data.ca.gov/dataset/calenviroscreen-5-0](https://publish.data.ca.gov/dataset/calenviroscreen-5-0)
- **ENU306 case study PDF:** [https://d1.awsstatic.com/events/Summits/reinvent2022/ENU306_Cutting-carbon-where-it-matters-the-most-How-SDGandE-innovates-with-AWS.pdf](https://d1.awsstatic.com/events/Summits/reinvent2022/ENU306_Cutting-carbon-where-it-matters-the-most-How-SDGandE-innovates-with-AWS.pdf)

Educational demo only. Not affiliated with SDG&E, AWS, or OEHHA.
