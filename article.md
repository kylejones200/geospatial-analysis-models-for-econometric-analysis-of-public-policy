# Geospatial Analysis Models for Econometric Analysis of Public Policy Geospatial analysis models incorporate geographic data into econometric
analysis, enabling policymakers to evaluate spatial dependencies...

### Geospatial Analysis Models for Econometric Analysis of Public Policy
Geospatial analysis models incorporate geographic data into econometric
analysis, enabling policymakers to evaluate spatial dependencies,
identify regional disparities, and design location-based interventions.
Public policy decisions often have spatial components. For example,
environmental regulations have different impacts in urban and rural
areas, healthcare access varies by location, and infrastructure
investments affect communities unevenly. Geospatial analysis captures
these complexities, ensuring accurate and equitable policy evaluation.

This post uses geospatial analysis models for public policy using
Python. It explores spatial econometrics, geographic information systems
(GIS), and spatial visualization techniques. It includes a real-world
case study on how San Diego Gas & Electric (SDG&E) used geospatial
analysis to prioritize fleet electrification, reducing environmental
impact on vulnerable communities.

### Why Use Geospatial Analysis in Public Policy?
Public policy decisions are inherently spatial. Geographic factors
influence economic opportunities, healthcare access, educational
outcomes, environmental quality, and social equity. Policymakers need to
understand these spatial patterns to design effective and equitable
policies.

Geospatial analysis provides the tools to:

- **Identify Spatial Dependencies**: Geographic variables often exhibit
  spatial autocorrelation, where values in one location depend on
  neighboring locations. Ignoring this violates the independence
  assumption in traditional econometric models, leading to biased
  estimates.
- **Evaluate Spatial Inequality**: Geospatial analysis quantifies
  regional disparities, informing targeted interventions in underserved
  areas.
- **Design Location-Based Policies**: It helps optimize resource
  allocation, prioritize infrastructure investments, and implement
  spatially targeted regulations.

Geospatial analysis is essential for accurate public policy evaluation,
ensuring that policies address spatial inequalities and maximize social
welfare. 

### Introduction to Spatial Econometrics
Spatial econometrics extends traditional econometric models by
accounting for spatial dependencies, using spatial lag and spatial error
models:

- **Spatial Lag Model (SLM)**: Introduces spatially lagged dependent
  variables, capturing spatial spillover effects. It answers questions
  like: How does unemployment in one region influence neighboring
  regions?
- **Spatial Error Model (SEM)**: Models spatial autocorrelation in the
  error term, addressing omitted spatial variables. It accounts for
  unobserved regional characteristics influencing policy
  outcomes.
- **Geographically Weighted Regression (GWR)**: Estimates local
  regression coefficients, revealing spatial heterogeneity. It shows how
  policy impacts vary across regions, informing location-specific
  interventions.

These models enhance traditional econometric analysis by capturing
spatial dependencies, ensuring accurate and unbiased policy evaluation. 

### Geospatial Data Sources and Processing
Geospatial analysis relies on spatial data, including:

- **Point Data**: Specific locations, such as schools, hospitals, or
  crime incidents.
- **Polygon Data**: Geographic boundaries, such as census tracts, zip
  codes, or districts.
- **Raster Data**: Continuous surfaces, such as population density,
  pollution levels, or elevation.

Public policy analysis uses geospatial data from multiple sources:

- **Government Agencies**: US Census Bureau, Environmental Protection
  Agency (EPA), and Department of Transportation.
- **Open Data Platforms**: OpenStreetMap, GeoData, and local government
  GIS portals.
- **Remote Sensing**: Satellite imagery for environmental monitoring
  and land use analysis.

Analysts need to know how to collect, process, and analyze geospatial
data using Python's geopandas, PySAL, and rasterio libraries. It ensures
accurate and efficient geospatial data management for public policy
analysis.

### Case Study: San Diego Gas & Electric (SDG&E) --- Prioritizing Fleet Electrification
San Diego Gas & Electric (SDG&E) used geospatial analysis to prioritize
where to electrify their fleet of service vehicles, reducing
environmental impact on vulnerable communities. The policy objective was
to minimize air pollution in communities with high population density,
low socioeconomic status, and high asthma rates.

**Research Question**: Where should SDG&E prioritize fleet
electrification to maximize environmental and social benefits?

**Data Description**:

- **Population Density**: Census tract-level data on population per
  square mile.
- **Socioeconomic Status**: Median income and poverty rates by census
  tract.
- **Health Outcomes**: Asthma hospitalization rates by zip
  code.
- **Air Quality**: PM2.5 pollution levels from EPA monitoring
  stations.
- **Service Vehicle Locations**: SDG&E's current fleet operation
  locations.

**Geospatial Analysis Objective**: Identify high-priority areas by
overlaying population density, socioeconomic vulnerability, health
outcomes, and pollution levels. Prioritize fleet electrification in
areas with high environmental and social impact.

### Data Processing and Visualization in Python
**Step 1: Import Libraries and Load Data**

```python
import geopandas as gpd
import pandas as pd
import matplotlib.pyplot as plt
import contextily as ctx
```

``` 
# Load Census Tract Shapefile
census_tracts = gpd.read_file('data/sd_census_tracts.shp')
```

``` 
# Load Population Density Data
population_density = pd.read_csv('data/population_density.csv')
```

``` 
# Load Pollution Data
pollution = gpd.read_file('data/air_quality_stations.shp')
```

``` 
# Load Asthma Rates Data
asthma_rates = pd.read_csv('data/asthma_rates.csv')
```

``` 
# Merge Population Density Data with Census Tracts
census_tracts = census_tracts.merge(population_density, on='tract_id')
```

``` 
# Display the first few rows
print(census_tracts.head())
```

**Step 2: Visualize Population Density and Pollution Levels**

``` 
# Plot Population Density
ax = census_tracts.plot(column='pop_density', cmap='OrRd', legend=True, figsize=(10, 10))
ax.set_title('Population Density by Census Tract in San Diego')
ctx.add_basemap(ax, source=ctx.providers.Stamen.TonerLite)
plt.savefig('population_density.png')
plt.show()
```

``` 
# Plot Pollution Levels
ax = pollution.plot(color='red', markersize=20, alpha=0.6, figsize=(10, 10))
ax.set_title('Air Quality Monitoring Stations in San Diego')
ctx.add_basemap(ax, source=ctx.providers.Stamen.TonerLite)
plt.savefig('pollution_levels.png')
plt.show()
```

**Step 3: Spatial Overlay and Hotspot Analysis**

```python
from pysal.explore.esda.moran import Moran
from pysal.lib.weights import Queen
```

``` 
# Spatial Join to Aggregate Pollution Levels by Census Tract
census_tracts = gpd.sjoin(census_tracts, pollution, how='left', op='contains')
census_tracts['pollution_level'] = census_tracts.groupby('tract_id')['pm25'].transform('mean')
```

``` 
# Spatial Lag and Autocorrelation Analysis
w = Queen.from_dataframe(census_tracts)
w.transform = 'r'
```

``` 
# Moran's I for Spatial Autocorrelation
moran = Moran(census_tracts['pollution_level'], w)
print(f"Moran's I: {moran.I}, p-value: {moran.p_norm}")
```

**Step 4: Prioritizing Electrification Areas**

- Identify census tracts with high population density, low
  socioeconomic status, and high asthma rates.
- Overlay pollution levels to pinpoint high-impact areas.
- Visualize priority areas for fleet electrification.

``` 
# Identify Priority Areas
census_tracts['priority_score'] = (
    census_tracts['pop_density'] * 
    (1 / census_tracts['median_income']) * 
    census_tracts['asthma_rate'] * 
    census_tracts['pollution_level']
)
```

``` 
# Plot Priority Areas
ax = census_tracts.plot(column='priority_score', cmap='Reds', legend=True, figsize=(10, 10))
ax.set_title('Priority Areas for Fleet Electrification in San Diego')
ctx.add_basemap(ax, source=ctx.providers.Stamen.TonerLite)
plt.savefig('priority_areas.png')
plt.show()
```

### Policy Implications and Recommendations
SDG&E prioritized fleet electrification in high-impact areas, reducing
pollution in vulnerable communities. This geospatial analysis
demonstrated how to identify priority zones using population density,
socioeconomic vulnerability, health outcomes, and pollution levels. It
showed the power of geospatial analysis for equitable and effective
public policy.

This post demonstrated how to use Python for geospatial analysis in
public policy, providing a practical, data-driven approach for
location-based decisions.
::::::::[View original.](https://medium.com/p/153eb5dd25eb)

Exported from [Medium](https://medium.com) on November 10, 2025.
