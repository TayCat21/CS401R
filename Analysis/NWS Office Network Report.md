# Neighbors follow neighbors: how NWS forecast offices connect on Facebook
## Best Format to view this file: https://claude.ai/artifact/Nn61nhq4sLuHEV42gmmjUa

Weather Forecast Offices mostly follow the offices whose forecast areas border their own. Sharing a forecast border predicts a follow better than state, region or distance. Facebook audiences grow with the population an office serves, but much more slowly than population, so rural offices reach a far larger share of their residents.

**1,008**follows sent by the 109 selective offices (2,187 in all)

**85% vs 4%**of office pairs follow when their forecast areas border vs when they don't

**71%**of selective follows stay in the office's NWS region (26% expected by chance)

**64**Facebook followers per 1,000 residents served, median office

[1 Network](#network)[2 Followers and population](#maps)[3 Bordering areas](#borders)[4 Distance](#distance)[5 Region mixing](#mixing)[6 What didn't pan out](#null)[7 Data and methods](#data)

## Section 1The selective network is a mesh of regional neighbors

Eleven offices follow 77 or more of the other 121 WFOs (GJT, ICT, LKN, LOT, BTV, TBW, MAF, PHI, MPX, KEY, CTP). Because they follow almost everyone, their 1,179 follows say nothing about preference. This section shows the other **109 "selective" offices** and the **1,008 follows** they send.

![Directed network graph of the 109 selective offices' follows, clustered by region](figs/r0_network_selective.png)

**Figure 1.** Directed follow network, selective offices only. Arrows point from the follower to the office it follows; edges are colored by the follower's region. Node size is the number of WFOs following the office, and black rings mark the 11 follow-everyone offices, which still appear because others follow them. Offices that follow each other are placed close together; geography is not used in the layout, yet the offices separate into Eastern (top), Southern (right), Central (left) and Western (bottom right) clusters. Source: project CSV only.

### Network at a glance

| Measure | Value |
| --- | --- |
| Offices sending selective follows | 109 |
| Follows sent | 1,008 |
| Follows per office, median (mean) | 7 (9.2) |
| Density (share of possible follows that exist) | 0.076 |
| Follows returned (excluding ARX, BGM: lists hidden) | 520 of 985 = 52.8% |
| Mutual pairs, both offices selective | 209 |
| Follows to the same NWS region | 71.2% (26.2% expected) |
| Follows to the same or a neighboring state | 60.1% (11.6% expected) |

### Most followed by selective offices

| Office | Selective followers | From own region | FB followers |
| --- | --- | --- | --- |
| LOT Chicago | 19 | 68% | 300,000 |
| FWD Fort Worth | 15 | 73% | 303,000 |
| OUN Norman | 15 | 40% | 335,000 |
| BYZ Billings | 14 | 50% | 62,000 |
| EAX Kansas City | 14 | 71% | 10,000\* |
| LZK Little Rock | 13 | 62% | 192,000 |
| FFC Peachtree City | 13 | 54% | 190,000 |
| PSR Phoenix | 13 | 69% | 89,000 |

Range across all offices: 2 to 19 selective followers (median 8). OUN, which shares a building with the Storm Prediction Center, is the only top office drawing most of its followers from outside its region. \*EAX's count is suspect; see Section 7.

### Offices that follow the most WFOs, and those that bridge regions

Among selective offices, the most WFOs are followed by **MFR** Medford (51), **ABR** Aberdeen (46), **MEG** Memphis (34), **DMX** Des Moines (33), **HUN** Huntsville (32) and **PSR** Phoenix (27). These same offices are the network's bridges: they have the highest betweenness centrality, which measures how often an office lies on the shortest path between two others: MFR 0.153, ABR 0.117, DMX 0.075, MEG 0.055, PSR 0.048. Their long cross-country follows link the regional clusters.

### The fewer offices an office follows, the more local its choices

| WFOs followed | Offices | Follows | % same or neighboring state | Expected | % same region | Expected |
| --- | --- | --- | --- | --- | --- | --- |
| 0–5 | 35 | 115 | 73.0 | 9.0 | 77.4 | 22.0 |
| 6–10 | 50 | 385 | 76.1 | 11.4 | 76.9 | 27.3 |
| 11–20 | 14 | 198 | 63.1 | 13.2 | 62.6 | 27.0 |
| 21–69 | 10 | 310 | 33.5 | 11.9 | 67.4 | 25.9 |
| 70+ (follow-everyone) | 11 | 1,179 | 10.6 | 9.8 | 26.3 | 25.8 |

![Scatter of share of same-region follows against number of WFOs followed](figs/r9_homophily_vs_outdegree.png)

**Figure 2.** Each dot is one office. Offices that follow 1–10 WFOs sit far above the random-follow expectation (gray dashes), and many follow only their own region. The 11 follow-everyone offices (bottom right) sit exactly at the random baseline. Source: project CSV.

Follows between neighbors are also returned far more often: 75% of same-state follows and 64% of neighboring-state follows are mutual, against 13% of follows that cross regions (all offices).

## Section 2Facebook audiences follow population, but only partly

The two maps below use the same forecast-area outlines, so they can be compared directly. The left map shows each office's Facebook followers; the right map shows how many people live in its forecast area. Where the left map is darker than the right, the office reaches more people than its population would suggest; where it is lighter, it reaches fewer.

![Heat map of Facebook followers by forecast area](figs/r1_heatmap_facebook_followers.png)

**Figure 3a.** Facebook followers per office, shaded across its forecast area. Followers: project CSV. Outlines: NWS forecast-area shapefile external.

![Heat map of Census population served by forecast area](figs/r2_heatmap_population_served.png)

**Figure 3b.** Residents in each forecast area, July 1, 2025. Census Vintage 2025 county estimates assigned to offices with the NWS county file external. Guam has no Census estimate (hatched).

![Diverging heat map of followers per 1,000 residents](figs/r3_heatmap_followers_per_1000.png)

**Figure 4.** The two maps combined: followers per 1,000 residents served. Blue offices are above the median office (64 per 1,000) and orange offices are below. The sparsely populated Plains, northern Rockies and Alaska are deep blue; the big coastal metros (Los Angeles, San Francisco Bay, New York, Washington–Baltimore, Miami, Detroit) are deep orange. Followers: project CSV. Population: Census external.

### How strongly audience tracks population

These are Spearman rank correlations between residents served and audience size, across offices. Permutation p-values are all 0.0002.

| Audience | ρ with population | Offices |
| --- | --- | --- |
| Facebook followers | 0.61 | 121 |
| X followers | 0.70 | 120 |
| Bluesky bot followers | 0.78 | 121 |

Fitted on a log scale, Facebook followers grow roughly as population0.25: ten times the residents brings only about 1.8 times the followers. That is why per-resident reach is highest in rural areas. Offices that reach many residents on Facebook also tend to on X (ρ = 0.71 between the two per-resident rates).

Total population served: 338.6 million. The median office serves 1.70 million residents, ranging from 52,360 (GGW, Glasgow MT) to 19.5 million (OKX, New York).

![Scatter of Facebook followers against population served, log scales](figs/r8_population_scatter.png)

**Figure 5.** Facebook followers against residents served, both on log scales, with the fitted trend dashed. GJT and EAX sit far from every other office. Population external.

### Offices furthest from what their population predicts

The last column compares each office to the trend in Figure 5 (1.00× = exactly as predicted).

|  | Office | Residents served | FB followers | Per 1,000 residents | vs predicted |
| --- | --- | --- | --- | --- | --- |
| High | GJT Grand Junction\* | 600,511 | 1,200,000 | 1,998 | 15.1× |
|  | KEY Key West | 80,328 | 98,000 | 1,220 | 2.1× |
|  | GGW Glasgow | 52,360 | 35,000 | 668 | 0.8× |
|  | GLD Goodland | 74,291 | 38,000 | 512 | 0.8× |
| Low | EAX Kansas City\* | 2,770,162 | 10,000 | 3.6 | 0.09× |
|  | LOX Los Angeles | 11,250,217 | 65,000 | 5.8 | 0.39× |
|  | OKX New York | 19,468,100 | 128,000 | 6.6 | 0.67× |
|  | MTR San Francisco Bay | 7,926,488 | 94,000 | 11.9 | 0.62× |

**\*GJT and EAX look like data-entry errors.** GJT would have two followers for every resident it serves; EAX would reach one resident in 280 despite being one of the most-followed offices among its peers. Both values should be re-checked in the source sheet. KEY is a real outlier: the Florida Keys draw tourists and boaters who live elsewhere.

## Section 3Bordering forecast areas are the strongest predictor of a follow

Every WFO is responsible for a forecast area (County Warning Area). Two offices "border" when their forecast areas touch on the NWS boundary map external. There are 295 bordering pairs; the median office borders 5 others (range 0–8), and the island offices GUM, HFO and SJU border none. All results below use the 109 selective offices (13,189 possible pairs, 1,008 follows).

| Pair type | Pairs | Follows | % follow |
| --- | --- | --- | --- |
| Forecast areas border | 525 | 445 | 84.8% |
| Do not border | 12,664 | 563 | 4.4% |

Bordering pairs are only **4.0%** of possible pairs but carry **44.1%** of all selective follows. Of the 106 selective offices that have a bordering office, the median follows **100%** of its bordering offices; 72 follow every one and only 4 follow none.

![Bar chart of follow rates by state relationship and forecast-area border](figs/r4_bordering_areas.png)

**Figure 6.** Follow rate by state relationship, split by whether the forecast areas border. Within every state group, bordering offices follow each other far more. Two offices in neighboring states follow 86% of the time if their areas touch, but only 17% if they don't.

### Which geographic measure explains following best?

Each row is a logistic regression of whether office A follows office B. Higher McFadden R² and lower AIC mean a better fit.

| Model | McFadden R² | AIC |
| --- | --- | --- |
| Same NWS region | 0.161 | 5,978 |
| Same or neighboring state | 0.249 | 5,355 |
| Distance (log miles) external | 0.271 | 5,195 |
| Forecast areas border external | 0.290 | 5,058 |
| All of the above | 0.367 | 4,517 |

| Combined model | Odds ratio | 95% CI |
| --- | --- | --- |
| Forecast areas border | 19.0 | 10.1–35.8 |
| Same state | 4.1 | 1.9–9.0 |
| Same NWS region | 3.1 | 2.0–4.8 |
| Neighboring state | 2.6 | 1.8–3.8 |
| Distance (per log mile) | 0.71 | 0.42–1.19 |

With everything else held constant, a shared forecast border multiplies the odds of a follow by about 19. Same state and same region still add smaller effects, which suggests institutional ties on top of shared weather. Confidence intervals are cluster-robust by sending office.

![Map of mutual follows between selective offices, colored by whether forecast areas border](figs/r7_map_mutual_ties.png)

**Figure 7.** Every pair of selective offices that follow each other, drawn between forecast-area centers. Blue lines join offices whose forecast areas border; orange lines join offices whose areas don't touch. The network is mostly a mesh of neighbors; the non-neighbor links cluster in the Southwest, around Phoenix and in California. Outlines and points external.

## Section 4The chance of a follow falls off sharply within about 450 miles

Distance is measured in miles between the center points of the two offices' forecast areas, from the NWS boundary file external. These are not the office buildings: for example, HFO's point is on Maui.

![Line chart of follow probability by distance band](figs/r5_distance_decay.png)

**Figure 8.** Share of office pairs where A follows B, by distance. For selective offices (blue), it falls from 92% under 150 miles to about 2% beyond 900 miles. Follow-everyone offices (gray) stay near 90–100% at any distance out to 1,800 miles.

| Miles apart | Pairs | Follows | % follow |
| --- | --- | --- | --- |
| 0–150 | 128 | 118 | 92.2 |
| 150–300 | 704 | 383 | 54.4 |
| 300–450 | 965 | 160 | 16.6 |
| 450–600 | 1,171 | 71 | 6.1 |
| 600–900 | 2,503 | 104 | 4.2 |
| 900–1,200 | 2,243 | 42 | 1.9 |
| 1,200–1,800 | 2,832 | 51 | 1.8 |
| 1,800+ | 2,459 | 70 | 2.8 |

### How concentrated follows are

- The median selective follow spans **302 miles**, against 1,046 miles for all possible pairs.
- **49.7%** of selective follows are within 300 miles, although only 6.3% of pairs are.
- **72.6%** are within 600 miles, against 22.5% of pairs.
- Distance and borders overlap: once borders are in the model, distance alone is no longer significant (odds ratio 0.71, CI 0.42–1.19). Among pairs whose areas don't border, though, the follow rate still drops from 21.6% at 150–300 miles to under 3% beyond 900 miles.

## Section 5Every main region sends more follows to itself than anywhere else

![Region-to-region mixing matrix heat map](figs/r6_region_mixing.png)

**Figure 9.** Region mixing matrix, all 2,187 follows. Each row is the following office's region and each column is the region of the office it follows. Cells show the share of the row's follows, with the count in brackets. Source: project CSV; regions match the official NWS region field for all 122 offices.

The diagonal is the largest cell in every main region: Western **52%**, Central **48%**, Southern **47%**, Eastern **40%**. If offices followed at random, the diagonal would be 18–31%.

Eastern offices look outward the most, sending 24% of their follows to Central and 23% to Southern offices. Alaska (10 follows) and Pacific (6 follows) are too small to read much into.

The E–I index runs from −1 (all follows within the region) to +1 (all outside it). It is near zero for every region (Western −0.05, Central +0.03, Southern +0.05, Eastern +0.21), but only because the 11 follow-everyone offices add hundreds of cross-region follows. For selective offices alone, the overall index is **−0.42**.

A permutation test that shuffles region labels 5,000 times never produces more than 624 same-region follows. The observed count is 1,028 (p \< 0.0002).

## Section 6What didn't pan out

These questions were tested and showed no meaningful relationship, or only a weak one.

- **Shared hazards.** Offices with similar alert-hazard mixes (from the GitHub Bluesky data, Oct 1 – Nov 9) do follow each other more, but only because neighbors share weather. With geography controlled, hazard similarity is not significant (odds ratio 1.44, CI 0.82–2.51), and model fit barely changes.
- **Hazard load vs posting.** Offices that issued more alerts did not post more on Facebook (ρ = −0.04, p = 0.62), and the same held within every region.
- **Hazard load vs audience.** Alert counts are unrelated to Facebook followers (ρ = −0.12) and Bluesky bot followers (ρ = 0.13). Of 16 correlations tested, only severe-storm, flood and tropical alerts vs X followers stood out (ρ = 0.25, p = 0.004), which is borderline after correcting for multiple tests.
- **Instagram adoption.** The 13 Instagram offices are not clustered by region (p = 0.09) or by state (p = 0.83). Adopters' peers are no more likely to use Instagram, whether peers are offices they follow, mutual follows or bordering offices (p = 0.56–0.76).
- **YouTube peer effect.** YouTube users do follow other YouTube users more, but this disappears once region is controlled for (within-region p = 0.36–0.56). It reflects the Eastern Region's low adoption (11 of 23 offices), not offices copying peers. YouTube adoption by region itself *is* significant (p = 0.0001).
- **Size-based homophily.** Large-audience offices don't preferentially follow other large-audience offices (r = 0.04).
- **Network position vs activity.** How many peers follow an office is unrelated to how much it posts (ρ = 0.07). How many offices it follows is unrelated to its audience (ρ = 0.09), and following and being followed are nearly independent (ρ = 0.11).
- **Posting vs Bluesky bot activity.** Official Facebook posts barely track bot post volume (ρ = 0.16).

## Section 7Data and methods

### Project data

- **`Track B_ Data Collection - Sheet1.csv`**: 122 WFOs with Facebook follow lists, followers on each platform, and Facebook posts for Sept 14 – Oct 14, 2026. Following lists for ARX and BGM are hidden.
- **GitHub repo TayCat21/CS401R** (`bluesky_posts_coded.xlsx`): coded posts from the unofficial Bluesky bot accounts, used only for the hazard tests in Section 6.

### External data external

All external files were downloaded on 2026-12-05 and are stored unchanged in `external_data/`, with full URLs in `external_data/SOURCES.md`.

| Source | Used for |
| --- | --- |
| NWS County Warning Area shapefile `w_16ap26` | Forecast-area outlines, borders, and center points for distances |
| NWS Counties shapefile `c_16ap26` | Which counties each office serves |
| Census Vintage 2025 county estimates (`co-est2025-alldata.csv`), plus the Puerto Rico municipio file | Residents served (July 1, 2025) |
| Census 2020 tract population centers (`CenPop2020_Mean_TR.txt`) | Splitting the 72 counties that are divided between offices, and allocating Connecticut |

### Notes

- **Selective vs follow-everyone.** An office counts as follow-everyone if it follows 70 or more WFOs; the 11 such offices actually follow 77–119.
- **Significance.** Tests are permutation tests (5,000–10,000 shuffles) or logistic regressions with standard errors clustered by sending office.
- **Values to verify.** GJT (1.2M Facebook followers) and EAX (10,000) look like data-entry errors.
- **Reproducing.** Run `analysis.py`, `homophily_analysis.py`, `extended_analysis.py`, `final_visuals.py` and `report_figures.py` in that order. Every number in this report is printed to the scripts' `numbers.txt` files.

CS 401R preliminary analysis of National Weather Service Weather Forecast Office social media accounts, 2026.
