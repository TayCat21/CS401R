"""Extended analysis: geography, hazards, population, platform adoption, hazard load.

Run order:  python analysis.py ; python homophily_analysis.py ; python extended_analysis.py

DATA USED (see external_data/SOURCES.md for full citations):
  Project data (CSV + GitHub repo):
    output/tables/wfo_master_table.csv, output/tables/facebook_wfo_follow_edges.csv   (built from the CSV)
    bluesky_data/bluesky_posts_coded.xlsx                                            (GitHub repo)
  EXTERNAL data, used only where marked [EXTERNAL]:
    external_data/nws/cwa/w_16ap26.*          NWS County Warning Area boundaries + forecast-area center points (LAT/LON fields)
    external_data/nws/counties/c_16ap26.*     NWS county-to-CWA assignment
    external_data/census/co-est2025-alldata.csv        Census Vintage 2025 county population
    external_data/census/cc-est2025-agesex-72.csv      Census Vintage 2025 Puerto Rico municipio population
Outputs: output/extended/tables/*.csv, output/extended/figures/*.png, output/extended/numbers.txt
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shapefile                       # pyshp
from shapely.geometry import shape
from shapely.strtree import STRtree
from shapely.validation import make_valid

HERE = Path(__file__).resolve().parent
OUT = HERE / "output" / "extended"
TAB, FIG = OUT / "tables", OUT / "figures"
TAB.mkdir(parents=True, exist_ok=True)
FIG.mkdir(parents=True, exist_ok=True)
EXT = HERE / "external_data"
rng = np.random.default_rng(401)

LOG = []
def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    LOG.append(s)

def spearman(a, b):
    m = a.notna() & b.notna()
    return a[m].rank().corr(b[m].rank())

def perm_p_spearman(a, b, n=5000):
    """Two-sided permutation p-value for a Spearman correlation."""
    m = a.notna() & b.notna()
    x, y = a[m].rank().values, b[m].rank().values
    obs = np.corrcoef(x, y)[0, 1]
    sims = np.array([np.corrcoef(x, rng.permutation(y))[0, 1] for _ in range(n)])
    return obs, (1 + (np.abs(sims) >= abs(obs)).sum()) / (n + 1), int(m.sum())

def logit(X, y, groups):
    """Logistic regression by IRLS with cluster-robust (by sending office) standard errors."""
    b = np.zeros(X.shape[1])
    for _ in range(50):
        p = 1 / (1 + np.exp(-X @ b))
        W = p * (1 - p)
        H = X.T @ (X * W[:, None])
        step = np.linalg.solve(H, X.T @ (y - p))
        b += step
        if np.abs(step).max() < 1e-9:
            break
    p = 1 / (1 + np.exp(-X @ b))
    Hinv = np.linalg.inv(X.T @ (X * (p * (1 - p))[:, None]))
    meat = np.zeros_like(Hinv)
    for g in np.unique(groups):
        s = X[groups == g].T @ (y[groups == g] - p[groups == g])
        meat += np.outer(s, s)
    se = np.sqrt(np.diag(Hinv @ meat @ Hinv))
    ll = np.sum(y * np.log(p) + (1 - y) * np.log(1 - p))
    ybar = y.mean()
    ll0 = len(y) * (ybar * np.log(ybar) + (1 - ybar) * np.log(1 - ybar))
    return b, se, 1 - ll / ll0, -2 * ll + 2 * X.shape[1]

BSKY2WFO = {
    "ACV": "EKA", "ANC": "AFC", "ATL": "FFC", "BHM": "BMX", "BNA": "OHX", "BOS": "BOX", "CHI": "LOT",
    "CRW": "RLX", "DAY": "ILN", "DTW": "DTX", "ELP": "EPZ", "EYW": "KEY", "FAI": "AFG", "JNU": "AJK",
    "LAS": "VEF", "LAX": "LOX", "LIT": "LZK", "MEM": "MEG", "MIA": "MFL", "MKE": "MKX", "MSY": "LIX",
    "ORF": "AKQ", "PDX": "PQR", "PHL": "PHI", "PHX": "PSR", "PIT": "PBZ", "RDU": "RAH", "SAN": "SGX",
    "SDF": "LMK", "SEA": "SEW", "SFO": "MTR", "TLH": "TAE", "TPA": "TBW", "TUS": "TWC", "TYS": "MRX",
    "WAS": "LWX",
}

# ======================================================================= project data
d = pd.read_csv(HERE / "output/tables/wfo_master_table.csv", index_col="wfo")
E = pd.read_csv(HERE / "output/tables/facebook_wfo_follow_edges.csv")
WFO = d.index.tolist()
N = len(WFO)
HIDDEN = ["ARX", "BGM"]
senders = [w for w in WFO if w not in HIDDEN]
outdeg = E.groupby("src").size().reindex(senders, fill_value=0)
indeg = E.groupby("dst").size().reindex(WFO, fill_value=0)
HUBS = outdeg[outdeg >= 70].index.tolist()          # same rule as homophily_analysis.py
selective = [w for w in senders if w not in HUBS]
eset = set(zip(E.src, E.dst))

posts = pd.read_excel(HERE / "bluesky_data/bluesky_posts_coded.xlsx", sheet_name="coded_posts",
                      usecols=["station", "post_time", "message_type", "hazard_type", "alert_level",
                               "is_followup_part"])
posts["wfo"] = posts.station.map(lambda s: BSKY2WFO.get(s, s))
posts["t"] = pd.to_datetime(posts.post_time, utc=True)
# "new alert" = a Warning/watch/advisory post that is not a 2/3, 3/3 ... continuation
alerts = posts[(posts.message_type == "Warning / watch / advisory") & (~posts.is_followup_part)]
say(f"Bluesky new-alert posts (all dates): {len(alerts):,}")

# ======================================================================= [EXTERNAL] NWS geography
cwa_r = shapefile.Reader(str(EXT / "nws/cwa/w_16ap26"))
geo = {}
for sr in cwa_r.shapeRecords():
    rec = sr.record.as_dict()
    geo[rec["CWA"]] = {"lat": rec["LAT"], "lon": rec["LON"], "nws_region": rec["REGION"],
                       "geom": make_valid(shape(sr.shape.__geo_interface__))}
missing = [w for w in WFO if w not in geo]
extra = sorted(set(geo) - set(WFO))
say(f"\n[EXTERNAL] NWS CWA shapefile w_16ap26: {len(geo)} CWAs; project WFOs missing from it: {missing}; "
    f"CWAs not in project (not WFOs in the CSV): {extra}")
g = pd.DataFrame({w: {k: v for k, v in geo[w].items() if k != "geom"} for w in WFO}).T
g[["lat", "lon"]] = g[["lat", "lon"]].astype(float)
# check our state-based region against the official REGION code
code = {"Western": "WR", "Central": "CR", "Southern": "SR", "Eastern": "ER", "Alaska": "AR", "Pacific": "PR"}
mism = [(w, d.region[w], g.nws_region[w]) for w in WFO if code[d.region[w]] != g.nws_region[w]]
say(f"Region check vs official NWS REGION field: {N - len(mism)}/{N} match; mismatches: {mism}")
g.to_csv(TAB / "wfo_office_locations_EXTERNAL.csv")

# CWA adjacency: polygons that touch (0.02 deg ~ 2 km tolerance for digitizing gaps)
polys = {w: geo[w]["geom"].simplify(0.005) for w in WFO}
buf = {w: p.buffer(0.02) for w, p in polys.items()}
tree = STRtree([polys[w] for w in WFO])
adj = {w: set() for w in WFO}
for w in WFO:
    for j in tree.query(buf[w]):
        o = WFO[j]
        if o != w and buf[w].intersects(polys[o]):
            adj[w].add(o)
            adj[o].add(w)
ndeg = pd.Series({w: len(adj[w]) for w in WFO})
say(f"[EXTERNAL] CWA adjacency: {int(ndeg.sum() / 2)} bordering CWA pairs; neighbours per office median "
    f"{ndeg.median():.0f} (range {ndeg.min()}-{ndeg.max()}); offices with no land neighbour: "
    f"{ndeg.index[ndeg == 0].tolist()}")
pd.DataFrame([(a, b) for a in WFO for b in sorted(adj[a]) if a < b], columns=["wfo_a", "wfo_b"]).to_csv(
    TAB / "cwa_adjacent_pairs_EXTERNAL.csv", index=False)

def hav_miles(la1, lo1, la2, lo2):
    la1, lo1, la2, lo2 = map(np.radians, (la1, lo1, la2, lo2))
    h = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
    return 2 * 3958.8 * np.arcsin(np.sqrt(h))

# ======================================================================= directed dyad table
ADJST = None
try:  # reuse the state-border list from homophily_analysis.py without re-running it
    src = (HERE / "homophily_analysis.py").read_text(encoding="utf-8")
    ns = {}
    exec(src[src.index("ADJ = {"):src.index("for a, bs in ADJ.items()")], ns)
    ADJST = ns["ADJ"]
except Exception as e:  # pragma: no cover
    raise SystemExit(f"could not read state adjacency: {e}")

rows = []
for a in senders:
    for b in WFO:
        if a == b:
            continue
        rows.append((a, b))
D = pd.DataFrame(rows, columns=["src", "dst"])
D["tie"] = [int((a, b) in eset) for a, b in rows]
D["dist_mi"] = hav_miles(g.lat[D.src].values, g.lon[D.src].values, g.lat[D.dst].values, g.lon[D.dst].values)
D["cwa_adjacent"] = [int(b in adj[a]) for a, b in rows]
D["same_state"] = (d.state[D.src].values == d.state[D.dst].values).astype(int)
D["neighbor_state"] = [int(d.state[b] in ADJST.get(d.state[a], [])) for a, b in rows]
D["same_region"] = (d.region[D.src].values == d.region[D.dst].values).astype(int)
D["hub_sender"] = D.src.isin(HUBS).astype(int)
say(f"\nDirected dyads: {len(D):,} (120 visible senders x 121 others); ties {D.tie.sum():,}")
say(f"Tie distance: median {D[D.tie == 1].dist_mi.median():.0f} mi vs {D.dist_mi.median():.0f} mi for all pairs; "
    f"selective senders' ties median {D[(D.tie == 1) & (D.hub_sender == 0)].dist_mi.median():.0f} mi")

# ======================================================================= Q1 CWA adjacency
S = D[D.hub_sender == 0].copy()
say(f"\n=== Q1: forecast-area (CWA) adjacency [EXTERNAL boundaries] - selective senders ({len(selective)} offices, "
    f"{len(S):,} dyads, {S.tie.sum():,} ties)")
q1 = S.groupby(["cwa_adjacent"]).tie.agg(["sum", "count"])
q1["% followed"] = (100 * q1["sum"] / q1["count"]).round(1)
q1.index = q1.index.map({1: "Forecast areas border", 0: "Forecast areas do not border"})
say(q1.rename(columns={"sum": "ties", "count": "pairs"}).to_string())
cross = S.assign(state_rel=np.where(S.same_state == 1, "Same state",
                                    np.where(S.neighbor_state == 1, "Neighboring state", "Not same/neighboring state")))
q1b = cross.groupby(["state_rel", "cwa_adjacent"]).tie.agg(["sum", "count"])
q1b["% followed"] = (100 * q1b["sum"] / q1b["count"]).round(1)
q1b = q1b.rename(columns={"sum": "ties", "count": "pairs"}).reset_index()
q1b["cwa_adjacent"] = q1b.cwa_adjacent.map({1: "CWAs border", 0: "CWAs do not border"})
q1b.to_csv(TAB / "q1_tie_rate_by_state_and_cwa_adjacency.csv", index=False)
say("Tie rate by state relationship x CWA adjacency:\n" + q1b.to_string(index=False))
cwa_cov = S[S.cwa_adjacent == 1].tie.mean()
nb_share = S[(S.tie == 1)].cwa_adjacent.mean()
say(f"Share of selective ties that go to a bordering CWA: {100*nb_share:.1f}% "
    f"(bordering CWAs are {100*S.cwa_adjacent.mean():.1f}% of possible pairs)")
# per office: how many of its bordering offices does it follow?
cov = S[S.cwa_adjacent == 1].groupby("src").tie.agg(["sum", "count"])
cov["share"] = cov["sum"] / cov["count"]
say(f"Per selective office: follows a median {100*cov.share.median():.0f}% of its bordering offices; "
    f"of {len(cov)} offices, {(cov.share == 1).sum()} follow all of them, {(cov.share == 0).sum()} follow none")

# logistic models (selective senders)
S["log_dist"] = np.log(S.dist_mi)
models = {
    "M1 same region": ["same_region"],
    "M2 same + neighboring state": ["same_state", "neighbor_state"],
    "M3 CWA adjacency": ["cwa_adjacent"],
    "M4 log distance": ["log_dist"],
    "M5 all geography": ["cwa_adjacent", "same_state", "neighbor_state", "same_region", "log_dist"],
}
mrows, coef_rows = [], []
y = S.tie.values.astype(float)
grp = S.src.values
for name, cols in models.items():
    X = np.column_stack([np.ones(len(S))] + [S[c].values.astype(float) for c in cols])
    b, se, r2, aic = logit(X, y, grp)
    mrows.append({"Model": name, "McFadden R2": round(r2, 3), "AIC": round(aic, 1)})
    if name.startswith("M5"):
        for c, bi, si in zip(["const"] + cols, b, se):
            coef_rows.append({"Predictor": c, "Odds ratio": round(np.exp(bi), 2),
                              "95% CI low": round(np.exp(bi - 1.96 * si), 2),
                              "95% CI high": round(np.exp(bi + 1.96 * si), 2), "z": round(bi / si, 1)})
mt = pd.DataFrame(mrows)
ct = pd.DataFrame(coef_rows)
mt.to_csv(TAB / "q1_model_comparison.csv", index=False)
ct.to_csv(TAB / "q1_full_model_odds_ratios.csv", index=False)
say("Logistic models of 'A follows B' (selective senders; higher R2 / lower AIC = better):\n" + mt.to_string(index=False))
say("Full geography model, odds ratios (cluster-robust by sender):\n" + ct.to_string(index=False))

# ======================================================================= Q2 distance decay
say("\n=== Q2: follow probability vs distance [EXTERNAL forecast-area center points]")
BINS = [0, 150, 300, 450, 600, 900, 1200, 1800, 6000]
LABS = ["0-150", "150-300", "300-450", "450-600", "600-900", "900-1200", "1200-1800", "1800+"]
D["dist_band"] = pd.cut(D.dist_mi, BINS, labels=LABS, include_lowest=True)
q2 = D.groupby(["dist_band", "hub_sender"], observed=False).tie.agg(["sum", "count"]).reset_index()
q2["% followed"] = (100 * q2["sum"] / q2["count"]).round(1)
q2["sender type"] = q2.hub_sender.map({0: "Selective (109 offices)", 1: "Follow-everyone (11 offices)"})
q2 = q2.rename(columns={"sum": "ties", "count": "pairs", "dist_band": "Distance (miles)"})
q2[["Distance (miles)", "sender type", "pairs", "ties", "% followed"]].to_csv(TAB / "q2_tie_rate_by_distance.csv", index=False)
say(q2[q2.hub_sender == 0][["Distance (miles)", "pairs", "ties", "% followed"]].to_string(index=False))
sel_t = D[(D.hub_sender == 0) & (D.tie == 1)]
for m in [150, 300, 600]:
    say(f"  selective ties within {m} mi: {100*(sel_t.dist_mi <= m).mean():.1f}%  "
        f"(share of all possible pairs within {m} mi: {100*(D[D.hub_sender == 0].dist_mi <= m).mean():.1f}%)")
# Does distance matter beyond adjacency? tie rate among NON-bordering pairs by distance
nb = D[(D.hub_sender == 0) & (D.cwa_adjacent == 0)].groupby("dist_band", observed=False).tie.mean() * 100
say("  non-bordering pairs only, % followed by distance: " + ", ".join(f"{k}: {v:.1f}" for k, v in nb.items()))

# ======================================================================= Q3 hazard similarity
say("\n=== Q3: shared hazards (Bluesky alert hazard mix, GitHub data; Oct 1 - Nov 9, 2026)")
H0, H1 = pd.Timestamp("2026-10-01", tz="UTC"), pd.Timestamp("2026-11-10", tz="UTC")
ah = alerts[(alerts.t >= H0) & (alerts.t < H1) & alerts.hazard_type.notna()]
HM = pd.crosstab(ah.wfo, ah.hazard_type).reindex(WFO, fill_value=0)
HM.to_csv(TAB / "q3_hazard_alert_counts_by_wfo.csv")
say(f"New alerts with a hazard code: {len(ah):,}; offices with >=1: {(HM.sum(axis=1) > 0).sum()}; "
    f"median per office {HM.sum(axis=1).median():.0f}")
prof = HM.div(HM.sum(axis=1).replace(0, np.nan), axis=0).fillna(0)
dom = prof.idxmax(axis=1).where(HM.sum(axis=1) > 0, "none")
say("Dominant hazard by office (count of offices): " + dom.value_counts().to_dict().__repr__())
V = prof.values
nrm = np.linalg.norm(V, axis=1)
COS = (V @ V.T) / np.outer(np.where(nrm == 0, 1, nrm), np.where(nrm == 0, 1, nrm))
idx = {w: i for i, w in enumerate(WFO)}
D["hazard_sim"] = COS[D.src.map(idx).values, D.dst.map(idx).values]
D["dominant_same"] = (dom[D.src].values == dom[D.dst].values).astype(int)
S = D[D.hub_sender == 0].copy()
S["log_dist"] = np.log(S.dist_mi)
say(f"Mean hazard similarity (cosine, 0-1): followed pairs {S[S.tie == 1].hazard_sim.mean():.2f} vs "
    f"not-followed {S[S.tie == 0].hazard_sim.mean():.2f} (selective senders)")
S["sim_q"] = pd.qcut(S.hazard_sim, 4, labels=["Q1 least similar", "Q2", "Q3", "Q4 most similar"])
q3 = S.groupby(["dist_band", "sim_q"], observed=False).tie.agg(["sum", "count"]).reset_index()
q3["% followed"] = (100 * q3["sum"] / q3["count"]).round(1)
q3.rename(columns={"sum": "ties", "count": "pairs"}).to_csv(TAB / "q3_tie_rate_by_distance_and_hazard_similarity.csv", index=False)
piv = q3.pivot(index="dist_band", columns="sim_q", values="% followed")
say("% followed by distance band (rows) x hazard-similarity quartile (cols):\n" + piv.to_string())
y = S.tie.values.astype(float)
grp = S.src.values
rows3 = []
for name, cols in {"Geography only": ["cwa_adjacent", "same_state", "neighbor_state", "same_region", "log_dist"],
                   "Geography + hazard similarity": ["cwa_adjacent", "same_state", "neighbor_state", "same_region",
                                                     "log_dist", "hazard_sim"]}.items():
    X = np.column_stack([np.ones(len(S))] + [S[c].values.astype(float) for c in cols])
    b, se, r2, aic = logit(X, y, grp)
    r = {"Model": name, "McFadden R2": round(r2, 3), "AIC": round(aic, 1)}
    if "hazard_sim" in cols:
        r["Hazard-similarity odds ratio (0 -> 1)"] = round(np.exp(b[-1]), 2)
        r["95% CI"] = f"{np.exp(b[-1] - 1.96 * se[-1]):.2f}-{np.exp(b[-1] + 1.96 * se[-1]):.2f}"
        r["z"] = round(b[-1] / se[-1], 1)
    rows3.append(r)
q3m = pd.DataFrame(rows3)
q3m.to_csv(TAB / "q3_model_hazard_similarity.csv", index=False)
say(q3m.to_string(index=False))
# cross-region ties: are they hazard-matched?
xr = S[S.same_region == 0]
say(f"Cross-region pairs only: hazard similarity of followed {xr[xr.tie == 1].hazard_sim.mean():.2f} vs "
    f"not followed {xr[xr.tie == 0].hazard_sim.mean():.2f}; same dominant hazard: "
    f"{100*xr[xr.tie == 1].dominant_same.mean():.1f}% of followed vs {100*xr[xr.tie == 0].dominant_same.mean():.1f}%")

# ======================================================================= Q4 population served
say("\n=== Q4: audience per person served [EXTERNAL: NWS county file + Census Vintage 2025]")
cr = shapefile.Reader(str(EXT / "nws/counties/c_16ap26"))
cty, geoms = [], []
for sr in cr.shapeRecords():
    r = sr.record.as_dict()
    if r["CWA"] not in WFO:
        continue
    gm = make_valid(shape(sr.shape.__geo_interface__))
    cty.append({"st": r["STATE"], "cwa": r["CWA"], "fips": r["FIPS"], "name": r["COUNTYNAME"], "area": gm.area})
    geoms.append(gm)
cty = pd.DataFrame(cty)
# A county split between CWAs appears once per CWA. Split its population using Census 2020 tract
# population centroids [EXTERNAL: CenPop2020_Mean_TR.txt]: each tract goes to the piece containing its centroid.
tr = pd.read_csv(EXT / "census/CenPop2020_Mean_TR.txt", encoding="utf-8-sig", dtype={"STATEFP": str, "COUNTYFP": str})
tr["fips"] = tr.STATEFP + tr.COUNTYFP
cty["tract_pop2020"] = np.nan
multi = cty.fips.value_counts()
multi = set(multi[multi > 1].index) | set(cty.fips[cty.st == "CT"])     # CT handled below too
from shapely.geometry import Point
for f in multi:
    pcs = cty.index[cty.fips == f].tolist()
    tt = tr[tr.fips == f]
    tot = {i: 0.0 for i in pcs}
    for _, t in tt.iterrows():
        pt = Point(t.LONGITUDE, t.LATITUDE)
        hit = [i for i in pcs if geoms[i].contains(pt)]
        i = hit[0] if hit else min(pcs, key=lambda k: geoms[k].distance(pt))
        tot[i] += t.POPULATION
    for i in pcs:
        cty.loc[i, "tract_pop2020"] = tot[i]
cty["share"] = 1.0
grp_t = cty.groupby("fips").tract_pop2020.transform("sum")
m = cty.fips.isin(multi) & (grp_t > 0)
cty.loc[m, "share"] = cty.tract_pop2020[m] / grp_t[m]
nsplit = cty[cty.fips.duplicated(keep=False)].fips.nunique()
say(f"Counties split between CWAs: {nsplit}; population divided with 2020 tract centroids")
co = pd.read_csv(EXT / "census/co-est2025-alldata.csv", encoding="latin-1",
                 dtype={"STATE": str, "COUNTY": str})
co["fips"] = co.STATE.str.zfill(2) + co.COUNTY.str.zfill(3)
cpop = co[co.SUMLEV == 50].set_index("fips").POPESTIMATE2025
spop = co[co.SUMLEV == 40].set_index("STATE").POPESTIMATE2025
pr = pd.read_csv(EXT / "census/cc-est2025-agesex-72.csv", encoding="latin-1")
pr = pr[pr.YEAR == pr.YEAR.max()]                      # YEAR 7 = July 1, 2025 estimate
pr_pop = pd.Series(pr.POPESTIMATE.values, index="72" + pr.MUNICIPIO.astype(str).str.zfill(3))
allpop = pd.concat([cpop, pr_pop])
cty["pop"] = cty.fips.map(allpop) * cty.share
unm = cty[cty["pop"].isna()]
say(f"NWS county records in project CWAs: {len(cty):,}; matched to Census FIPS: {cty['pop'].notna().sum():,}; "
    f"unmatched: {len(unm)} in {sorted(unm.st.unique())}")
# Unmatched pieces (Connecticut: NWS uses the old 8 counties, Census 2025 uses planning regions):
# give the state's 2025 population to them in proportion to their 2020 tract population.
fill_notes = []
for st_, grp_ in unm.groupby("st"):
    stfips = cty[cty.st == st_].fips.str[:2].iloc[0]
    if stfips in spop.index:
        rem = spop[stfips] - cty[(cty.st == st_) & cty["pop"].notna()]["pop"].sum()
        cty.loc[grp_.index, "pop"] = rem * grp_.tract_pop2020 / grp_.tract_pop2020.sum()
        fill_notes.append(f"{st_}: {len(grp_)} pieces given {rem:,.0f} residents by 2020 tract population")
    else:
        fill_notes.append(f"{st_}: no Census estimate available ({len(grp_)} pieces left blank)")
say("  filled: " + "; ".join(fill_notes))
popw = cty.groupby("cwa")["pop"].sum(min_count=1).reindex(WFO)
popw[popw == 0] = np.nan
say(f"Population served: total {popw.sum():,.0f}; median CWA {popw.median():,.0f}; "
    f"largest {popw.idxmax()} {popw.max():,.0f}; smallest {popw.idxmin()} {popw.min():,.0f}; "
    f"no estimate: {popw.index[popw.isna()].tolist()}")
P = pd.DataFrame({"state": d.state, "region": d.region, "population_served": popw.round(0),
                  "fb_followers": d.fb_followers, "x_followers": d.x_followers,
                  "bsky_bot_followers": d.bsky_bot_followers})
for c in ["fb_followers", "x_followers", "bsky_bot_followers"]:
    P[c.replace("_followers", "_per_1000_residents")] = (1000 * P[c] / P.population_served).round(1)
for c in ["fb_followers", "x_followers", "bsky_bot_followers"]:
    rho, pv, n = perm_p_spearman(P.population_served, P[c])
    say(f"  population served vs {c}: Spearman rho = {rho:.2f} (permutation p = {pv:.4f}, n = {n})")
ok = P.dropna(subset=["population_served", "fb_followers"])
slope, icpt = np.polyfit(np.log10(ok.population_served), np.log10(ok.fb_followers), 1)
P["fb_expected_from_pop"] = 10 ** (icpt + slope * np.log10(P.population_served))
P["fb_vs_expected"] = (P.fb_followers / P.fb_expected_from_pop).round(2)
say(f"  log-log fit: FB followers ~ population^{slope:.2f}; median FB per 1,000 residents "
    f"{P.fb_per_1000_residents.median():.0f}")
P.to_csv(TAB / "q4_audience_per_capita.csv")
cols = ["state", "population_served", "fb_followers", "fb_per_1000_residents", "x_per_1000_residents", "fb_vs_expected"]
say("Highest FB followers per 1,000 residents:\n" + P.sort_values("fb_per_1000_residents", ascending=False).head(10)[cols].to_string())
say("Lowest FB followers per 1,000 residents:\n" + P.sort_values("fb_per_1000_residents").head(10)[cols].to_string())
for w in ["GJT", "EAX"]:
    say(f"  {w}: population served {P.population_served[w]:,.0f}; FB {P.fb_followers[w]:,.0f} = "
        f"{P.fb_per_1000_residents[w]:.0f} per 1,000 residents; {P.fb_vs_expected[w]:.2f}x what population predicts")
rho, pv, n = perm_p_spearman(P.fb_per_1000_residents, d.x_followers / P.population_served * 1000)
say(f"  FB per capita vs X per capita: rho = {rho:.2f} (p = {pv:.4f})")

# ======================================================================= Platform adoption (project data only)
say("\n=== Platform adoption by region and network peers (project data only)")
d["has_yt"] = d.yt_subscribers.notna().astype(int)
d["has_ig"] = d.ig_followers.notna().astype(int)
REG = ["Western", "Central", "Southern", "Eastern", "Alaska", "Pacific"]
ad = d.groupby("region").agg(WFOs=("has_yt", "size"), YouTube=("has_yt", "sum"), Instagram=("has_ig", "sum")).reindex(REG)
ad["% YouTube"] = (100 * ad.YouTube / ad.WFOs).round(1)
ad["% Instagram"] = (100 * ad.Instagram / ad.WFOs).round(1)
ad.loc["All"] = [N, d.has_yt.sum(), d.has_ig.sum(), round(100 * d.has_yt.mean(), 1), round(100 * d.has_ig.mean(), 1)]
ad.to_csv(TAB / "a1_adoption_by_region.csv")
say(ad.to_string())
say("Instagram offices: " + ", ".join(f"{w} ({d.region[w]})" for w in d.index[d.has_ig == 1]))
say("Offices without YouTube: " + ", ".join(f"{w} ({d.region[w]})" for w in d.index[d.has_yt == 0]))

REG_I = pd.Categorical(d.region, categories=REG).codes
ST_I = pd.Categorical(d.state).codes
def chi2(lbl, gi, ng):
    t = np.zeros((ng, 2))
    np.add.at(t, (gi, lbl), 1)
    t = t[t.sum(1) > 0]
    e = t.sum(1, keepdims=True) * t.sum(0, keepdims=True) / t.sum()
    return ((t - e) ** 2 / np.where(e == 0, 1, e)).sum()
def same_group_pairs(lbl, gi):
    c = np.bincount(gi, weights=lbl)
    return int((c * (c - 1)).sum() // 2)
for col, name in [("has_yt", "YouTube"), ("has_ig", "Instagram")]:
    lv = d[col].values
    obs = chi2(lv, REG_I, len(REG))
    sims = np.array([chi2(rng.permutation(lv), REG_I, len(REG)) for _ in range(10000)])
    say(f"  {name} adoption differs by region? chi-square = {obs:.2f}, permutation p = "
        f"{(1 + (sims >= obs).sum()) / 10001:.4f}")
    o2 = same_group_pairs(lv, ST_I)
    sims2 = np.array([same_group_pairs(rng.permutation(lv), ST_I) for _ in range(10000)])
    say(f"    pairs of adopters in the same state: observed {o2}, expected {sims2.mean():.1f}, "
        f"p = {(1 + (sims2 >= o2).sum()) / 10001:.4f}")

# Peer effect: do adopters follow (or border) other adopters more than non-adopters do?
widx = {w: i for i, w in enumerate(WFO)}
def nbr_matrix(nbrs):
    A = np.zeros((N, N))
    for w, ns_ in nbrs.items():
        for o in ns_:
            A[widx[w], widx[o]] = 1
    return A
follows = {w: set(E[E.src == w].dst) for w in selective}
mutual = {w: {b for b in follows[w] if (b, w) in eset} for w in selective}
def peer_diff(lv, A):
    has = A.sum(1) > 0
    share = (A @ lv)[has] / A.sum(1)[has]
    l_ = lv[has]
    return share[l_ == 1].mean(), share[l_ == 0].mean()
peer_rows = []
for col, name in [("has_ig", "Instagram"), ("has_yt", "YouTube")]:
    lv = d[col].values.astype(float)
    for nb_name, nb in [("Offices it follows (selective senders)", follows),
                        ("Mutual follows (selective senders)", mutual),
                        ("Bordering forecast areas [EXTERNAL boundaries]", {w: adj[w] for w in WFO})]:
        A = nbr_matrix(nb)
        a1_, a0_ = peer_diff(lv, A)
        sims = np.array([np.subtract(*peer_diff(rng.permutation(lv), A)) for _ in range(10000)])
        pv = (1 + (np.abs(sims) >= abs(a1_ - a0_)).sum()) / 10001
        # stricter test: shuffle adoption only WITHIN each NWS region (removes the regional pattern)
        def within(lv_):
            out = lv_.copy()
            for r_ in np.unique(REG_I):
                ix = np.where(REG_I == r_)[0]
                out[ix] = rng.permutation(lv_[ix])
            return out
        sims_w = np.array([np.subtract(*peer_diff(within(lv), A)) for _ in range(5000)])
        pv_w = (1 + (np.abs(sims_w) >= abs(a1_ - a0_)).sum()) / 5001
        peer_rows.append({"Platform": name, "Peer set": nb_name, "% of adopters' peers who adopt": round(100 * a1_, 1),
                          "% of non-adopters' peers who adopt": round(100 * a0_, 1),
                          "Difference (pts)": round(100 * (a1_ - a0_), 1), "permutation p": round(pv, 4),
                          "p, shuffling within region": round(pv_w, 4)})
        say(f"  {name}: share of peers ({nb_name}) using {name}: adopters {100*a1_:.1f}% vs non-adopters "
            f"{100*a0_:.1f}% (diff {100*(a1_-a0_):+.1f} pts, permutation p = {pv:.4f}; within-region p = {pv_w:.4f})")
pd.DataFrame(peer_rows).to_csv(TAB / "a2_adoption_peer_effects.csv", index=False)
# Do multi-platform offices sit differently in the network?
d["n_off"] = d[["fb_followers", "x_followers", "yt_subscribers", "ig_followers"]].notna().sum(axis=1)
for col, name in [("has_ig", "Instagram"), ("has_yt", "YouTube")]:
    say(f"  median in-degree: {name} users {indeg[d[col] == 1].median():.0f} vs non-users {indeg[d[col] == 0].median():.0f}; "
        f"median FB followers {d.fb_followers[d[col] == 1].median():,.0f} vs {d.fb_followers[d[col] == 0].median():,.0f}")

# ======================================================================= Hazard load (project data only)
say("\n=== Official activity & audience vs hazard load (project data only)")
W0 = pd.Timestamp("2026-09-30", tz="UTC")
hz = pd.DataFrame(index=WFO)
hz["alerts_sep30_oct14"] = alerts[(alerts.t >= W0) & (alerts.t < pd.Timestamp("2026-10-15", tz="UTC"))].groupby("wfo").size()
hz["alerts_oct1_nov9"] = alerts[(alerts.t >= H0) & (alerts.t < H1)].groupby("wfo").size()
hz["warnings_oct1_nov9"] = alerts[(alerts.t >= H0) & (alerts.t < H1) &
                                  alerts.alert_level.isin(["Warning", "Emergency"])].groupby("wfo").size()
hz["severe_conv_flood_oct1_nov9"] = alerts[(alerts.t >= H0) & (alerts.t < H1) & alerts.hazard_type.isin(
    ["Severe thunderstorm", "Tornado", "Flood / heavy rain", "Tropical"])].groupby("wfo").size()
hz = hz.fillna(0).astype(int)
hz["fb_posts_sep14_oct14"] = d.fb_posts_sep14_oct14
hz["fb_followers"] = d.fb_followers
hz["x_followers"] = d.x_followers
hz["bsky_bot_followers"] = d.bsky_bot_followers
hz["region"] = d.region
hz.to_csv(TAB / "h11_hazard_load_by_wfo.csv")
say(f"New alerts Sep 30-Oct 14 (overlaps the FB post window): total {hz.alerts_sep30_oct14.sum():,}, "
    f"median {hz.alerts_sep30_oct14.median():.0f}, max {hz.alerts_sep30_oct14.idxmax()} {hz.alerts_sep30_oct14.max()}")
say(f"New alerts Oct 1-Nov 9: total {hz.alerts_oct1_nov9.sum():,}, median {hz.alerts_oct1_nov9.median():.0f}; "
    f"warning-level {hz.warnings_oct1_nov9.sum():,}")
cr_rows = []
for hcol, hlab in [("alerts_sep30_oct14", "New alerts, Sep 30-Oct 14"),
                   ("alerts_oct1_nov9", "New alerts, Oct 1-Nov 9"),
                   ("warnings_oct1_nov9", "Warning-level alerts, Oct 1-Nov 9"),
                   ("severe_conv_flood_oct1_nov9", "Severe storm/tornado/flood/tropical alerts, Oct 1-Nov 9")]:
    for ocol, olab in [("fb_posts_sep14_oct14", "FB posts (Sep 14-Oct 14)"), ("fb_followers", "FB followers"),
                       ("x_followers", "X followers"), ("bsky_bot_followers", "Bluesky bot followers")]:
        rho, pv, n = perm_p_spearman(hz[hcol], hz[ocol])
        cr_rows.append({"Hazard-load measure": hlab, "Outcome": olab, "n": n, "Spearman rho": round(rho, 2),
                        "permutation p": round(pv, 4)})
h11 = pd.DataFrame(cr_rows)
h11.to_csv(TAB / "h11_correlations.csv", index=False)
say(h11.to_string(index=False))
# within-region check for the main pair
for r_ in ["Western", "Central", "Southern", "Eastern"]:
    m = hz.region == r_
    say(f"  {r_}: FB posts vs alerts Sep 30-Oct 14 rho = {spearman(hz.alerts_sep30_oct14[m], hz.fb_posts_sep14_oct14[m]):.2f}; "
        f"FB followers vs alerts Oct 1-Nov 9 rho = {spearman(hz.alerts_oct1_nov9[m], hz.fb_followers[m]):.2f} (n={m.sum()})")
hz["alert_tercile"] = pd.qcut(hz.alerts_sep30_oct14.rank(method="first"), 3, labels=["Low", "Middle", "High"])
ter = hz.groupby("alert_tercile", observed=False).agg(
    offices=("fb_posts_sep14_oct14", "size"), alert_range_min=("alerts_sep30_oct14", "min"),
    alert_range_max=("alerts_sep30_oct14", "max"), median_fb_posts=("fb_posts_sep14_oct14", "median"),
    median_fb_followers=("fb_followers", "median"), median_bsky_bot_followers=("bsky_bot_followers", "median"))
ter.to_csv(TAB / "h11_by_alert_tercile.csv")
say("By alert-load tercile (Sep 30-Oct 14):\n" + ter.to_string())

# ======================================================================= figures
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
BLUE, ORANGE, AQUA, YELLOW, MAGENTA = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"
SEQ = ["#cde2fb", "#86b6ef", "#2a78d6", "#0d366b"]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": INK2,
                     "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "figure.facecolor": SURF, "axes.facecolor": SURF, "axes.spines.top": False,
                     "axes.spines.right": False})

# X1 map: CWA boundaries + mutual follow ties among selective offices (lower 48)
fig, ax = plt.subplots(figsize=(12, 7))
for w in WFO:
    p = polys[w]
    if not (-126 < g.lon[w] < -66 and 24 < g.lat[w] < 50):
        continue
    for part in getattr(p, "geoms", [p]):
        if part.geom_type == "Polygon":
            x, y_ = part.exterior.xy
            ax.fill(x, y_, color="#f1f0ec", ec="#b9b8b2", lw=0.5, zorder=1)
mut = [(a, b) for a, b in eset if (b, a) in eset and a < b and a not in HUBS and b not in HUBS]
for a, b in mut:
    if all(-126 < g.lon[w] < -66 and 24 < g.lat[w] < 50 for w in (a, b)):
        col = BLUE if b in adj[a] else ORANGE
        ax.plot([g.lon[a], g.lon[b]], [g.lat[a], g.lat[b]], color=col, lw=1.1 if col == BLUE else 0.9,
                alpha=0.85 if col == BLUE else 0.7, zorder=2 if col == ORANGE else 3)
l48 = [w for w in WFO if -126 < g.lon[w] < -66 and 24 < g.lat[w] < 50]
ax.scatter(g.lon[l48], g.lat[l48], s=12, color=INK, zorder=4)
ax.plot([], [], color=BLUE, lw=2, label="Mutual follow, forecast areas border")
ax.plot([], [], color=ORANGE, lw=2, label="Mutual follow, forecast areas do not border")
ax.legend(frameon=False, loc="lower left", fontsize=9)
ax.set_xlim(-125.5, -66.5); ax.set_ylim(24, 50); ax.set_aspect(1.25)
ax.axis("off")
ax.set_title("Mutual Facebook follows between selective WFOs (lower 48). Boundaries: NWS CWA shapefile [external]",
             loc="left", color=INK, fontsize=11)
fig.tight_layout(); fig.savefig(FIG / "x1_map_mutual_ties.png", dpi=200); plt.close(fig)

# X2 distance decay + CWA adjacency
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4.6), gridspec_kw={"width_ratios": [1.35, 1]})
for hs, col, lab in [(0, BLUE, "Selective offices (109)"), (1, "#9a998f", "Follow-everyone offices (11)")]:
    s_ = q2[q2.hub_sender == hs]
    a1.plot(range(len(LABS)), s_["% followed"], marker="o", color=col, lw=2, ms=6, label=lab)
    for i, v in enumerate(s_["% followed"]):
        if hs == 0:
            a1.text(i, v + 3, f"{v:.0f}%", ha="center", fontsize=8, color=INK)
a1.set_xticks(range(len(LABS)), LABS, rotation=25, ha="right")
a1.set_xlabel("Distance between forecast-area centers (miles) [external]")
a1.set_ylabel("% of office pairs where A follows B")
a1.set_ylim(0, 105)
a1.set_title("A. Follow probability falls off with distance", loc="left", color=INK, fontsize=11)
a1.legend(frameon=False, fontsize=9)
a1.yaxis.grid(True, color=GRID); a1.set_axisbelow(True)
pv_ = q1b.pivot(index="state_rel", columns="cwa_adjacent", values="% followed").reindex(
    ["Same state", "Neighboring state", "Not same/neighboring state"])
yy = np.arange(3)[::-1]
a2.barh(yy + 0.18, pv_["CWAs border"], height=0.34, color=BLUE, label="Forecast areas border")
a2.barh(yy - 0.18, pv_["CWAs do not border"], height=0.34, color="#b9b8b2", label="Do not border")
for yi, v1, v0 in zip(yy, pv_["CWAs border"], pv_["CWAs do not border"]):
    a2.text(v1 + 1, yi + 0.18, f"{v1:.0f}%", va="center", fontsize=8)
    a2.text(v0 + 1, yi - 0.18, f"{v0:.0f}%", va="center", fontsize=8, color=INK2)
a2.set_yticks(yy, pv_.index)
a2.set_xlim(0, 100)
a2.set_xlabel("% of pairs where A follows B (selective offices)")
a2.set_title("B. Bordering forecast areas, within state groups", loc="left", color=INK, fontsize=11)
a2.legend(frameon=False, fontsize=9, loc="lower right")
a2.xaxis.grid(True, color=GRID); a2.set_axisbelow(True)
fig.tight_layout(); fig.savefig(FIG / "x2_distance_and_cwa_adjacency.png", dpi=200); plt.close(fig)

# X3 hazard similarity within distance bands
fig, ax = plt.subplots(figsize=(9, 4.8))
w_ = 0.2
for k, q in enumerate(["Q1 least similar", "Q2", "Q3", "Q4 most similar"]):
    ax.bar(np.arange(len(LABS)) + (k - 1.5) * w_, piv[q].values, width=w_ - 0.02, color=SEQ[k], label=q)
ax.set_xticks(range(len(LABS)), LABS)
ax.set_xlabel("Distance between forecast-area centers (miles) [external]")
ax.set_ylabel("% of pairs where A follows B")
ax.set_title("Within each distance band, do offices with similar hazard mixes follow each other more?",
             loc="left", color=INK, fontsize=10.5)
ax.legend(title="Hazard-mix similarity quartile", frameon=False, fontsize=8.5, title_fontsize=8.5)
ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
fig.tight_layout(); fig.savefig(FIG / "x3_hazard_similarity.png", dpi=200); plt.close(fig)

# X4 population vs FB followers
fig, ax = plt.subplots(figsize=(8.5, 5.6))
ok = P.dropna(subset=["population_served", "fb_followers"])
ax.scatter(ok.population_served, ok.fb_followers, s=26, color=BLUE, alpha=0.85, edgecolors=SURF, linewidths=0.8)
xs = np.logspace(np.log10(ok.population_served.min()), np.log10(ok.population_served.max()), 50)
ax.plot(xs, 10 ** (icpt + slope * np.log10(xs)), color=INK2, lw=1, ls="--")
lab = set(ok.fb_vs_expected.sort_values().index[:4]) | set(ok.fb_vs_expected.sort_values().index[-5:]) | {"OKX", "LOX"}
for w in lab:
    if w in ok.index:
        ax.annotate(w, (ok.population_served[w], ok.fb_followers[w]), xytext=(4, 3), textcoords="offset points",
                    fontsize=8, color=INK2)
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xlabel("Residents in the office's forecast area, 2025 [external: Census + NWS counties]")
ax.set_ylabel("Facebook followers (project CSV)")
ax.set_title(f"Facebook audience vs population served (rho = {spearman(P.population_served, P.fb_followers):.2f})",
             loc="left", color=INK, fontsize=11)
ax.grid(True, color=GRID, which="major"); ax.set_axisbelow(True)
fig.tight_layout(); fig.savefig(FIG / "x4_population_vs_followers.png", dpi=200); plt.close(fig)

# X5 adoption by region
fig, ax = plt.subplots(figsize=(8.5, 4.2))
a_ = ad.drop("All")
yy = np.arange(len(a_))[::-1]
ax.barh(yy + 0.18, a_["% YouTube"], height=0.34, color=AQUA, label="YouTube")
ax.barh(yy - 0.18, a_["% Instagram"], height=0.34, color=YELLOW, label="Instagram")
for yi, (r_, row) in zip(yy, a_.iterrows()):
    ax.text(row["% YouTube"] + 1, yi + 0.18, f"{int(row.YouTube)}/{int(row.WFOs)}", va="center", fontsize=8)
    ax.text(row["% Instagram"] + 1, yi - 0.18, f"{int(row.Instagram)}/{int(row.WFOs)}", va="center", fontsize=8)
ax.set_yticks(yy, a_.index)
ax.set_xlim(0, 110)
ax.set_xlabel("% of the region's WFOs with an account")
ax.set_title("Platform adoption by NWS region", loc="left", color=INK, fontsize=11)
ax.legend(frameon=False, fontsize=9, loc="lower right")
ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True)
fig.tight_layout(); fig.savefig(FIG / "x5_adoption_by_region.png", dpi=200); plt.close(fig)

# X6 hazard load
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.6))
a1.scatter(hz.alerts_sep30_oct14, hz.fb_posts_sep14_oct14, s=24, color=BLUE, alpha=0.85, edgecolors=SURF)
for w in hz.fb_posts_sep14_oct14.sort_values().index[-3:].tolist() + hz.alerts_sep30_oct14.sort_values().index[-3:].tolist():
    a1.annotate(w, (hz.alerts_sep30_oct14[w], hz.fb_posts_sep14_oct14[w]), xytext=(4, 3), textcoords="offset points",
                fontsize=8, color=INK2)
r_ = h11.query("`Hazard-load measure`=='New alerts, Sep 30-Oct 14' and Outcome=='FB posts (Sep 14-Oct 14)'").iloc[0]
a1.set_title(f"A. Facebook posts vs alert load (rho = {r_['Spearman rho']:.2f})", loc="left", color=INK, fontsize=11)
a1.set_xlabel("New alerts issued, Sep 30-Oct 14 (Bluesky bot data)")
a1.set_ylabel("Facebook posts, Sep 14-Oct 14 (CSV)")
a1.grid(True, color=GRID); a1.set_axisbelow(True)
a2.scatter(hz.alerts_oct1_nov9, hz.fb_followers, s=24, color=BLUE, alpha=0.85, edgecolors=SURF, label="Facebook")
a2.scatter(hz.alerts_oct1_nov9, hz.bsky_bot_followers, s=24, color=MAGENTA, alpha=0.85, edgecolors=SURF, label="Bluesky bot")
a2.set_yscale("log")
r1 = h11.query("`Hazard-load measure`=='New alerts, Oct 1-Nov 9' and Outcome=='FB followers'").iloc[0]["Spearman rho"]
r2 = h11.query("`Hazard-load measure`=='New alerts, Oct 1-Nov 9' and Outcome=='Bluesky bot followers'").iloc[0]["Spearman rho"]
a2.set_title(f"B. Followers vs alert load (rho FB {r1:.2f}, Bluesky bot {r2:.2f})", loc="left", color=INK, fontsize=11)
a2.set_xlabel("New alerts issued, Oct 1-Nov 9 (Bluesky bot data)")
a2.set_ylabel("Followers (log)")
a2.legend(frameon=False, fontsize=9)
a2.grid(True, color=GRID, which="major"); a2.set_axisbelow(True)
fig.tight_layout(); fig.savefig(FIG / "x6_hazard_load.png", dpi=200); plt.close(fig)

(OUT / "numbers.txt").write_text("\n".join(LOG), encoding="utf-8")
say("\nwrote", OUT)
