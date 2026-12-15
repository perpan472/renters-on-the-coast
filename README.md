# Renters on the Coast

Where along the U.S. coastline are census tracts both **low-lying** and getting **wetter**, and how have renters, incomes and populations changed in those tracts since 2000?

The project is a Python/GeoPandas pipeline in Google Colab with a Google Earth Engine companion script. It was piloted on Pinellas County, Florida, and is being scaled to the full outer U.S. coastline.

## Research framing

1. **Find the hotspots.** Identify coastal census tracts that are both low-elevation and high-precipitation, as a proxy for flood-risk exposure.
2. **Follow the people.** Within those hotspots, track renter share, household income, educational attainment and population from 2000 onward.

The [literature review](docs/literature-review.md) shows why this matters. Research on coastal climate gentrification has mostly followed homeowners. What happens to the renter/owner split in a tract after gentrification is still an open question.

## Method

- **Coastline:** 2025 shoreline, outer U.S. coast only (Great Lakes excluded)
- **Coastal tracts:** 2020 census tracts within 1,500 m of the coast, with false positives from the buffer method filtered out
- **Low-lying:** elevation bands of **<2 m, 2–5 m and 5–10 m** (after McGranahan et al. 2007 LECZ; Kummu et al. 2016; Hooijer & Vernimmen 2021). Tracts that are at least 50% low-lying become targets.
- **Precipitation and hurricanes:** flags tracts with stronger 2023–2024 rainfall, and compares a tract hit by a major pre-2020 hurricane flood against one that wasn't
- **Change over time:** renter share, income, education and population from 2000 onward, harmonized to 2020 tract boundaries with crosswalks, plus state-level z-scores and hot/cold clusters

## Notebooks

| Notebook | What it does |
|---|---|
| [`00_coastline_and_pinellas_pilot`](notebooks/00_coastline_and_pinellas_pilot.ipynb) | Where it started: processes the national coastline (components, geodesic length, threshold sensitivity), then pilots the coastal-tract selection on Pinellas County, FL |
| [`01_coastal_tracts_demographic_regression`](notebooks/01_coastal_tracts_demographic_regression.ipynb) | Income, education and population trends, 2000–present: a per-tract regression that classifies each tract's trend, with plots and a map |
| [`02_coastal_gentrification`](notebooks/02_coastal_gentrification.ipynb) | National coastal-tract selection and the low-lying target tracts |
| [`03_national_lowlying_tract_tenure`](notebooks/03_national_lowlying_tract_tenure.ipynb) | Full national pipeline: NHGIS/ACS downloads, harmonization to 2020 tracts, state z-scores, clusters across 6 coastal regions, pre- vs. post-COVID, education, income and hurricane paths |

## Repository layout

```
notebooks/   Colab notebooks (GeoPandas pipeline)
data/        target_tracts.csv, the low-lying tract shapefile (zipped), and
             US_Coastal_Elevation_Precipitation_Samples_2025.csv: 2,764 coastal sample
             points with elevation (m) and 2025 annual precipitation, exported from Earth Engine
scripts/     Helper for rebuilding a 2011 ACS geography file from the Census PDF
docs/        Literature review
```

## Running it

1. Open a notebook in Google Colab (the free tier is enough) and mount Google Drive. Outputs go to `MyDrive/US_lowlying_tract_tenure/`.
2. Get free API keys from the [Census Bureau](https://api.census.gov/data/key_signup.html) and [IPUMS NHGIS](https://account.ipums.org/api_keys).
3. Save each key in a file next to the notebook, `census_api.txt` and `ipums_api.txt`, as one line: `CENSUS_API_KEY=your_key_here`. These files are git-ignored, so keys never get committed.

## Data sources

U.S. Census Bureau ACS and 2020 TIGER tracts, IPUMS NHGIS time series and crosswalks, 2025 shoreline data, plus elevation and precipitation from the Earth Engine catalog.

## Acknowledgments

This project was developed as part of research at Georgia Tech's Center for Urban Resilience and Analytics (CURA). Thanks to Patty and the research group for guidance on framing and scope.

---
Parnika Jain · B.S. Urban Planning and Spatial Analytics, Georgia Tech
