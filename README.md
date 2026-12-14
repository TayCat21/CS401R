# CS401R — One Forecast, Many Feeds

## Project Overview

This repository contains the data, analysis code, and figures for our CS 401R final project on how National Weather Service Weather Forecast Offices (WFOs) communicate across a fragmented social media environment.

The project studies all 122 WFOs and examines:

- platform presence and audience size across Facebook, X, YouTube, Instagram, and Bluesky
- WFO-to-WFO following relationships
- geographic patterns in the Facebook following network
- posting behavior from an unofficial Bluesky bot network
- message types, hazards, engagement, and user responses on Bluesky

## Repository Structure

The repository contains the data, scripts, and generated figures used in our analysis.

- `bluesky_posts.xlsx` — collected Bluesky posts
- `bluesky_posts_coded.xlsx` — coded Bluesky posts and per-station summary tables
- `charts/` — figures generated from the Bluesky analysis
- `[manual census file]` — manually collected platform and account data for all 122 WFOs
- `[network analysis file/script]` — WFO following-network analysis
- `[geographic analysis file/script]` — geographic and population analysis
- `[comment analysis file/script]` — Bluesky reply and quote-post analysis

The bracketed filenames above should be replaced with the actual filenames used in the repository.

## Data Sources

### Manual WFO Account Census

We manually reviewed all 122 National Weather Service Weather Forecast Offices and recorded available account and audience information across Facebook, X, YouTube, Instagram, and Bluesky.

The manual dataset also contains Facebook WFO-to-WFO following relationships used for the network analysis.

### Bluesky Data

The Bluesky dataset contains posts from an unofficial network of 122 bot accounts that mirror National Weather Service information.

The final dataset contains:

- **71,543 posts**
- **122 bot accounts**
- posts dated **September 11, 2026 through November 11, 2026**

The initial collection run retrieved only the most recent 50 posts from each account. Because of this, the earliest dates are incomplete. Analyses of posting frequency therefore use only days with complete collection coverage.

### Geographic and Population Data

Geographic analyses use National Weather Service forecast-area boundary data and U.S. Census population data.

[Add the exact NOAA/NWS and Census data files or sources used by the team.]

## Reproducing the Analysis

The filenames below should match the actual scripts and files in this repository.

### 1. Bluesky Data Collection

Run:

`[collector script name]`

The collector retrieves recent posts from the 122 unofficial Bluesky WFO bot accounts and stores unique posts in:

`bluesky_posts.xlsx`

Duplicate posts are identified using their post IDs.

### 2. Bluesky Classification and Summary

Run:

`code_posts.py`

This script classifies posts into the message categories used in our analysis and generates summary statistics and figures.

Outputs include:

- `bluesky_posts_coded.xlsx`
- message-type counts
- daily posting counts
- hazard counts
- station-level message distributions
- figures stored in `charts/`

### 3. Cross-Platform WFO Census

The cross-platform account census is stored in:

`[manual census filename]`

This dataset contains account presence and audience information used to analyze the 122 WFOs across platforms.

[Add the script used to calculate results from this dataset, if applicable.]

### 4. Network and Geographic Analysis

Run:

`[network/geographic analysis script]`

This analysis uses WFO-to-WFO Facebook following relationships together with geographic information to examine:

- following relationships between WFOs
- regional homophily
- neighboring forecast areas
- distance between offices
- geographic patterns in the network
- population-normalized audience measures

### 5. Bluesky Response Analysis

The Bluesky response analysis is stored in:

`[comment analysis file/script]`

This analysis examines readable replies and quote posts associated with Bluesky weather posts and is used to study how users respond to different types of weather information.

## Reproducing Results Reported in the Paper

The following files and scripts produce the major results reported in the final paper.

| Paper Result | Source / Script |
|---|---|
| Number of WFOs on each platform | `[manual census file/script]` |
| Facebook vs. X audience comparison | `[manual census analysis file/script]` |
| Median Facebook vs. X audience | `[manual census analysis file/script]` |
| WFO following-network results | `[network analysis script]` |
| Regional and geographic following patterns | `[network/geographic script]` |
| Distance analysis | `[network/geographic script]` |
| Population-normalized audience results | `[population analysis script]` |
| 71,543 Bluesky posts | `bluesky_posts.xlsx` |
| Bluesky message-type distribution | `code_posts.py` |
| Bluesky hazard distribution | `code_posts.py` |
| Bluesky reply and quote-post analysis | `[comment analysis file/script]` |

## Dependencies

The project uses Python for data collection and analysis.

Packages used may include:

- Python 3
- pandas
- openpyxl
- matplotlib
- numpy
- scipy
- networkx
- geopandas

If a `requirements.txt` file is included, dependencies can be installed using:

`pip install -r requirements.txt`

## AI-Assisted Code

Generative AI tools were used throughout the project to assist with drafting, debugging, refining, and explaining portions of the code and analysis workflow.

AI assistance was used across multiple scripts rather than being limited to a single file. All code used in the final analysis was reviewed, run, and validated by team members before its outputs were included in the paper.

## Known Limitations

- The earliest Bluesky dates are incomplete because the initial collection run retrieved only each account's most recent 50 posts.
- The Bluesky accounts are unofficial mirrors and are not operated by the National Weather Service.
- Facebook following relationships were collected manually and may be affected by platform display limitations.
- Audience and follower counts represent potential audience size rather than confirmed exposure to individual posts.
- Additional limitations are discussed in the final paper.

---

<!-- SUMMARY:START (generated by code_posts.py, do not edit by hand) -->

## Coding Summary

> **Last updated 2026-12-07 19:34 UTC** (refreshed automatically each time `bluesky_posts.xlsx` is pushed)

- **71,543** posts from **122** accounts
- Posts dated **2026-09-11** to **2026-11-11**
- Multi-part follow-up posts (2/3, 3/3...): **2,574**

### Message Types

| Message Type | Posts | Share |
|---|---:|---:|
| Forecast discussion | 24,070 | 33.6% |
| Climate / records summary | 16,901 | 23.6% |
| Warning / watch / advisory | 15,157 | 21.2% |
| Outlook / situational awareness | 5,191 | 7.3% |
| Alert update or cancellation | 4,692 | 6.6% |
| Statement / short-term forecast | 3,167 | 4.4% |
| Storm report / public information | 2,332 | 3.3% |
| Other / uncoded | 33 | 0.0% |

![Message types](charts/message_types_202612071934.png)

### Posting Over Time

Only days fully covered by the daily collection are shown. Posts go back to September 11, but the first collection run reached only each account's latest 50 posts, so days before full daily collection began are incomplete.

![Posts per day](charts/daily_posts_202612071934.png)

### Hazards in Alerts

![Alert hazards](charts/alert_hazards_202612071934.png)

### Differences Between Stations

![Station mix](charts/station_mix_202612071934.png)

Full per-station tables are available in the `station_by_type` and `station_by_group_pct` sheets of `bluesky_posts_coded.xlsx`.

---

<sub>Last updated 2026-12-07 19:34 UTC from 71,543 coded posts.</sub>

<!-- SUMMARY:END -->
