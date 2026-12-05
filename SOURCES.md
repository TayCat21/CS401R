# External data sources

Everything in this folder comes from outside the project dataset. The project dataset is the Track B CSV plus the GitHub repo TayCat21/CS401R. All files were downloaded on **2026-12-05** and are stored here unchanged; zip archives were only unzipped. `extended_analysis.py` reads them from these paths.

| # | File(s) here | Publisher | Download URL | What it contains | What we used it for |
|---|---|---|---|---|---|
| E1 | `nws/w_16ap26.zip` → `nws/cwa/w_16ap26.*` | NOAA National Weather Service, AWIPS/GIS "County Warning Areas" shapefile, version effective 16 Apr 2026 (listed at https://www.weather.gov/gis/CWABounds) | https://www.weather.gov/source/gis/Shapefiles/WSOM/w_16ap26.zip | One polygon per Weather Forecast Office forecast area (CWA), plus fields `WFO`, `REGION`, and `LAT`/`LON`. **Note:** `LAT`/`LON` is a center point of the forecast area, not the office building's address; for example, HFO's point is on Maui and GUM's is at sea north of Guam | **Q1** which offices' forecast areas share a border. **Q2** distance between forecast-area centers. **Maps** (Figure X1, and the network and bubble maps in `Network_and_Maps.md`). A check of our state-based region coding: all 122 offices match the official `REGION` field. |
| E2 | `nws/c_16ap26.zip` → `nws/counties/c_16ap26.*` | NOAA National Weather Service, "Counties" shapefile, version effective 16 Apr 2026 (listed at https://www.weather.gov/gis/Counties) | https://www.weather.gov/source/gis/Shapefiles/County/c_16ap26.zip | One polygon per county, or per county piece where a county is split between offices, with its `CWA` (responsible office) and 5-digit `FIPS` code | **Q4** which counties each office serves. |
| E3 | `census/co-est2025-alldata.csv` | U.S. Census Bureau, Population Estimates Program, Vintage 2025 county totals | https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/totals/co-est2025-alldata.csv | July 1, 2025 population (`POPESTIMATE2025`) for every U.S. county and state | **Q4** residents served by each office. |
| E4 | `census/cc-est2025-agesex-72.csv` | U.S. Census Bureau, Vintage 2025 Puerto Rico municipio estimates | https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/puerto-rico/asrh/cc-est2025-agesex-72.csv | July 1, 2025 population (`POPESTIMATE`, `YEAR` = 7) for each Puerto Rico municipio | **Q4** population for SJU (San Juan). |
| E5 | `census/CenPop2020_Mean_TR.txt` | U.S. Census Bureau, 2020 Census centers of population by census tract | https://www2.census.gov/geo/docs/reference/cenpop2020/tract/CenPop2020_Mean_TR.txt | 2020 population and population-weighted center (lat/lon) of every census tract | **Q4** splitting the population of the 72 counties that are divided between two or more offices, and allocating Connecticut (see below). |

## How the external data was processed (Q4)
1. **Assign counties to offices.** Each county, or county piece, belongs to one office according to E2.
2. **Unsplit counties.** The county's full 2025 population (E3, or E4 for Puerto Rico) goes to its office.
3. **Split counties (72).** Each 2020 census tract (E5) is assigned to the county piece that contains its population center. The county's 2025 population is then divided in proportion to the 2020 tract population in each piece.
4. **Connecticut.** E2 uses Connecticut's 8 historical counties, while the 2025 Census estimates use the state's 9 planning regions, so the FIPS codes don't match. Connecticut's 2025 state total (3,688,496, from E3) is split across the NWS county pieces in proportion to their 2020 tract population (E5).
5. **Guam (GUM).** There is no Census 2025 estimate for Guam, so its population is left blank. The Northern Mariana Islands and the U.S. Virgin Islands are also blank, but they are not in any of the 122 project offices' areas used here.

## Not external
- **Hazard and alert data** (Q3 and the hazard-load question) comes from `bluesky_data/bluesky_posts_coded.xlsx` in the GitHub repo, the project dataset.
- **Follow ties, audiences, posts and platform presence** come from the Track B CSV.
