"""RQ2 deep dive: homophily and degree structure in the Facebook WFO-to-WFO follow network.

Run analysis.py first (it builds the two inputs below), then:  python homophily_analysis.py

Inputs : output/tables/wfo_master_table.csv          one row per WFO (state, region, audience, posts)
         output/tables/facebook_wfo_follow_edges.csv  src follows dst  (2,187 directed ties)
Outputs: output/homophily/tables/*.csv, output/homophily/figures/*.png, output/homophily/numbers.txt
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE / "output" / "homophily"
TAB, FIG = OUT / "tables", OUT / "figures"
TAB.mkdir(parents=True, exist_ok=True)
FIG.mkdir(parents=True, exist_ok=True)

LOG = []
def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    LOG.append(s)

def spearman(a, b):
    m = a.notna() & b.notna()
    return a[m].rank().corr(b[m].rank())

d = pd.read_csv(HERE / "output/tables/wfo_master_table.csv", index_col="wfo")
E = pd.read_csv(HERE / "output/tables/facebook_wfo_follow_edges.csv")
N = len(d)
HIDDEN = ["ARX", "BGM"]                     # following lists hidden on Facebook (see analysis.py)
senders = [w for w in d.index if w not in HIDDEN]

# Shared land borders between states/territories present in the data (AK, HI, GU, PR have none)
ADJ = {
    "Alabama": ["Florida", "Georgia", "Mississippi", "Tennessee"],
    "Arizona": ["California", "Colorado", "Nevada", "New Mexico", "Utah"],
    "Arkansas": ["Louisiana", "Mississippi", "Missouri", "Oklahoma", "Tennessee", "Texas"],
    "California": ["Arizona", "Nevada", "Oregon"],
    "Colorado": ["Arizona", "Kansas", "Nebraska", "New Mexico", "Oklahoma", "Utah", "Wyoming"],
    "Florida": ["Alabama", "Georgia"],
    "Georgia": ["Alabama", "Florida", "North Carolina", "South Carolina", "Tennessee"],
    "Idaho": ["Montana", "Nevada", "Oregon", "Utah", "Washington", "Wyoming"],
    "Illinois": ["Indiana", "Iowa", "Kentucky", "Missouri", "Wisconsin"],
    "Indiana": ["Illinois", "Kentucky", "Michigan", "Ohio"],
    "Iowa": ["Illinois", "Minnesota", "Missouri", "Nebraska", "South Dakota", "Wisconsin"],
    "Kansas": ["Colorado", "Missouri", "Nebraska", "Oklahoma"],
    "Kentucky": ["Illinois", "Indiana", "Missouri", "Ohio", "Tennessee", "Virginia", "West Virginia"],
    "Louisiana": ["Arkansas", "Mississippi", "Texas"],
    "Maine": ["New Hampshire"],
    "Massachusetts": ["Connecticut", "New Hampshire", "New York", "Rhode Island", "Vermont"],
    "Michigan": ["Indiana", "Ohio", "Wisconsin"],
    "Minnesota": ["Iowa", "North Dakota", "South Dakota", "Wisconsin"],
    "Mississippi": ["Alabama", "Arkansas", "Louisiana", "Tennessee"],
    "Missouri": ["Arkansas", "Illinois", "Iowa", "Kansas", "Kentucky", "Nebraska", "Oklahoma", "Tennessee"],
    "Montana": ["Idaho", "North Dakota", "South Dakota", "Wyoming"],
    "Nebraska": ["Colorado", "Iowa", "Kansas", "Missouri", "South Dakota", "Wyoming"],
    "Nevada": ["Arizona", "California", "Idaho", "Oregon", "Utah"],
    "New Jersey": ["Delaware", "New York", "Pennsylvania"],
    "New Mexico": ["Arizona", "Colorado", "Oklahoma", "Texas", "Utah"],
    "New York": ["Connecticut", "Massachusetts", "New Jersey", "Pennsylvania", "Vermont"],
    "North Carolina": ["Georgia", "South Carolina", "Tennessee", "Virginia"],
    "North Dakota": ["Minnesota", "Montana", "South Dakota"],
    "Ohio": ["Indiana", "Kentucky", "Michigan", "Pennsylvania", "West Virginia"],
    "Oklahoma": ["Arkansas", "Colorado", "Kansas", "Missouri", "New Mexico", "Texas"],
    "Oregon": ["California", "Idaho", "Nevada", "Washington"],
    "Pennsylvania": ["Delaware", "Maryland", "New Jersey", "New York", "Ohio", "West Virginia"],
    "South Carolina": ["Georgia", "North Carolina"],
    "South Dakota": ["Iowa", "Minnesota", "Montana", "Nebraska", "North Dakota", "Wyoming"],
    "Tennessee": ["Alabama", "Arkansas", "Georgia", "Kentucky", "Mississippi", "Missouri",
                  "North Carolina", "Virginia"],
    "Texas": ["Arkansas", "Louisiana", "New Mexico", "Oklahoma"],
    "Utah": ["Arizona", "Colorado", "Idaho", "Nevada", "New Mexico", "Wyoming"],
    "Vermont": ["Massachusetts", "New Hampshire", "New York"],
    "Virginia": ["Kentucky", "Maryland", "North Carolina", "Tennessee", "West Virginia"],
    "Washington": ["Idaho", "Oregon"],
    "West Virginia": ["Kentucky", "Maryland", "Ohio", "Pennsylvania", "Virginia"],
    "Wisconsin": ["Illinois", "Iowa", "Michigan", "Minnesota"],
    "Wyoming": ["Colorado", "Idaho", "Montana", "Nebraska", "South Dakota", "Utah"],
}
for a, bs in ADJ.items():                     # sanity: adjacency must be symmetric within the data
    for b in bs:
        if b in ADJ:
            assert a in ADJ[b], (a, b)

st, rg = d.state, d.region
def proximity(a, b):
    if st[a] == st[b]:
        return "Same state"
    if st[b] in ADJ.get(st[a], []):
        return "Neighboring state"
    if rg[a] == rg[b]:
        return "Same region, farther"
    return "Other region"
LEVELS = ["Same state", "Neighboring state", "Same region, farther", "Other region"]
E["tie"] = [proximity(a, b) for a, b in zip(E.src, E.dst)]
E["same_region"] = E.src.map(rg) == E.dst.map(rg)
eset = set(zip(E.src, E.dst))
E["reciprocated"] = [(b, a) in eset for a, b in zip(E.src, E.dst)]

outdeg = E.groupby("src").size().reindex(senders, fill_value=0)
indeg = E.groupby("dst").size().reindex(d.index, fill_value=0)
recv_eligible = E[E.dst.isin(senders)]

# ---------------------------------------------------------------- baseline: what random following would give
def expected_shares(ws):
    """For each sender, the share of the other 121 WFOs in each proximity class; averaged over ties."""
    rows = []
    for a in ws:
        others = [b for b in d.index if b != a]
        c = pd.Series([proximity(a, b) for b in others]).value_counts(normalize=True)
        rows.append(c.reindex(LEVELS, fill_value=0))
    return pd.DataFrame(rows, index=ws)
EXP = expected_shares(senders)
exp_tie = EXP.loc[E.src].mean()               # tie-weighted expectation
obs_tie = E.tie.value_counts(normalize=True).reindex(LEVELS, fill_value=0)
t1 = pd.DataFrame({"Ties": E.tie.value_counts().reindex(LEVELS, fill_value=0),
                   "Observed %": (100 * obs_tie).round(1), "Expected % if random": (100 * exp_tie).round(1)})
t1["Ratio obs/exp"] = (t1["Observed %"] / t1["Expected % if random"]).round(2)
t1.loc["All"] = [len(E), 100.0, 100.0, np.nan]
t1.to_csv(TAB / "h1_ties_by_proximity.csv")
say("TABLE H1 - follow ties by geographic proximity\n" + t1.to_string())

# Permutation test: shuffle region labels across WFOs (keeps every office's degree), recount same-region ties
rng = np.random.default_rng(401)
obs_same = int(E.same_region.sum())
src_i = E.src.map({w: i for i, w in enumerate(d.index)}).values
dst_i = E.dst.map({w: i for i, w in enumerate(d.index)}).values
labels = rg.values.copy()
sims = []
for _ in range(5000):
    p = rng.permutation(labels)
    sims.append(int((p[src_i] == p[dst_i]).sum()))
sims = np.array(sims)
say(f"\nPermutation test (5,000 shuffles of region labels): observed same-region ties={obs_same}; "
    f"simulated mean={sims.mean():.0f} (95% range {np.percentile(sims,2.5):.0f}-{np.percentile(sims,97.5):.0f}); "
    f"max simulated={sims.max()}; p < {max(1, (sims >= obs_same).sum())/len(sims):.4f}")

# ---------------------------------------------------------------- per-office profile
prof = pd.DataFrame(index=d.index)
prof["state"], prof["region"] = st, rg
prof["in_degree"] = indeg
prof["out_degree"] = outdeg.reindex(d.index)            # NaN for hidden lists
inn = E.groupby("dst")
prof["in_%_same_region"] = (100 * inn.same_region.mean()).round(1)
prof["in_%_same_or_neighbor_state"] = (100 * inn.tie.apply(lambda s: s.isin(LEVELS[:2]).mean())).round(1)
out = E.groupby("src")
prof["out_%_same_region"] = (100 * out.same_region.mean()).round(1)
prof["out_%_same_or_neighbor_state"] = (100 * out.tie.apply(lambda s: s.isin(LEVELS[:2]).mean())).round(1)
prof["exp_%_same_region"] = (100 * (rg.map(rg.value_counts()) - 1) / (N - 1)).round(1)
prof["mutual_ties"] = E[E.reciprocated].groupby("src").size().reindex(d.index, fill_value=0)
prof["fb_followers"] = d.fb_followers
prof["fb_posts"] = d.fb_posts_sep14_oct14
prof["x_followers"] = d.x_followers
prof["fb_following_total"] = d.fb_following
prof.to_csv(TAB / "h_office_degree_profile.csv")

cols_in = ["state", "region", "in_degree", "out_degree", "in_%_same_region", "in_%_same_or_neighbor_state",
           "exp_%_same_region", "mutual_ties", "fb_followers", "fb_posts"]
top_in = prof.sort_values(["in_degree", "fb_followers"], ascending=False).head(10)[cols_in]
top_in.to_csv(TAB / "h2_top10_in_degree.csv")
say("\nTABLE H2 - 10 most-followed offices (in-degree)\n" + top_in.to_string())
cols_out = ["state", "region", "out_degree", "in_degree", "out_%_same_region", "out_%_same_or_neighbor_state",
            "exp_%_same_region", "mutual_ties", "fb_followers", "fb_following_total"]
top_out = prof.dropna(subset=["out_degree"]).sort_values(["out_degree", "fb_followers"], ascending=False).head(10)[cols_out]
top_out.to_csv(TAB / "h3_top10_out_degree.csv")
say("\nTABLE H3 - 10 offices following the most WFOs (out-degree)\n" + top_out.to_string())
low_in = prof.sort_values(["in_degree", "fb_followers"]).head(5)[["state", "region", "in_degree", "out_degree", "fb_followers"]]
say("\nLeast-followed offices:\n" + low_in.to_string())
zero_out = prof.index[prof.out_degree == 0].tolist()
say(f"Offices following no other WFO: {zero_out}")

# ---------------------------------------------------------------- degree distributions & who the "follow-everyone" offices are
say(f"\nIn-degree: median={indeg.median():.0f}, IQR {indeg.quantile(.25):.0f}-{indeg.quantile(.75):.0f}, "
    f"range {indeg.min()}-{indeg.max()}. Out-degree: median={outdeg.median():.0f}, IQR "
    f"{outdeg.quantile(.25):.0f}-{outdeg.quantile(.75):.0f}, range {outdeg.min()}-{outdeg.max()}")
BIG = 70
hubs = outdeg[outdeg >= BIG].sort_values(ascending=False)
say(f"'Follow-everyone' offices (out-degree >= {BIG}): {len(hubs)} -> {dict(hubs)}; "
    f"they send {int(hubs.sum())} of {len(E)} ties ({100*hubs.sum()/len(E):.1f}%)")
sel = E[~E.src.isin(hubs.index)]
sel_exp = (100 * EXP.loc[sel.src].mean()).round(1)
say(f"Selective followers only (excluding those {len(hubs)}): {len(sel)} ties from {len(senders)-len(hubs)} offices; "
    f"same-region {100*sel.same_region.mean():.1f}% (expected {100 - sel_exp['Other region']:.1f}%); "
    f"same or neighboring state {100*sel.tie.isin(LEVELS[:2]).mean():.1f}% "
    f"(expected {sel_exp['Same state'] + sel_exp['Neighboring state']:.1f}%)")
# In-degree counting only selective followers: every office gets ~10 "free" follows from the hubs,
# so this is the cleaner measure of which offices other WFOs *choose* to follow.
prof["in_from_hubs"] = E[E.src.isin(hubs.index)].groupby("dst").size().reindex(d.index, fill_value=0)
prof["in_selective"] = prof.in_degree - prof.in_from_hubs
sel_in = sel.groupby("dst")
prof["sel_in_%_same_region"] = (100 * sel_in.same_region.mean()).round(1)
prof.to_csv(TAB / "h_office_degree_profile.csv")
say(f"In-degree from the {len(hubs)} hubs: median {prof.in_from_hubs.median():.0f}, range "
    f"{prof.in_from_hubs.min()}-{prof.in_from_hubs.max()}; selective in-degree: median {prof.in_selective.median():.0f}, "
    f"range {prof.in_selective.min()}-{prof.in_selective.max()}; offices with 0 selective followers: "
    f"{prof.index[prof.in_selective == 0].tolist()}")
top_sel = prof.sort_values(["in_selective", "in_degree"], ascending=False).head(10)[
    ["state", "region", "in_selective", "in_from_hubs", "in_degree", "sel_in_%_same_region", "fb_followers", "fb_posts"]]
top_sel.to_csv(TAB / "h2b_top10_selective_in_degree.csv")
say("\nTABLE H2b - 10 most-followed offices, counting only selective followers\n" + top_sel.to_string())
hub_e = E[E.src.isin(hubs.index)]
say(f"Follow-everyone offices: same-region {100*hub_e.same_region.mean():.1f}% "
    f"(expected {100 - 100*EXP.loc[hub_e.src].mean()['Other region']:.1f}%)")

# homophily by out-degree band
bands = pd.cut(outdeg, [-1, 5, 10, 20, 69, 200], labels=["0-5", "6-10", "11-20", "21-69", "70+"])
rows = []
for b in bands.cat.categories:
    ws = bands.index[bands == b]
    sub = E[E.src.isin(ws)]
    ex = EXP.loc[sub.src].mean() if len(sub) else pd.Series(0, index=LEVELS)
    rows.append({"Out-degree band": b, "Offices": len(ws), "Ties": len(sub),
                 "% same or neighboring state": round(100 * sub.tie.isin(LEVELS[:2]).mean(), 1) if len(sub) else None,
                 "expected %": round(100 * (ex["Same state"] + ex["Neighboring state"]), 1),
                 "% same region": round(100 * sub.same_region.mean(), 1) if len(sub) else None,
                 "expected % (region)": round(100 * (1 - ex["Other region"]), 1)})
t4 = pd.DataFrame(rows)
t4.to_csv(TAB / "h4_homophily_by_out_degree.csv", index=False)
say("\nTABLE H4 - homophily by how many WFOs an office follows\n" + t4.to_string(index=False))

# ---------------------------------------------------------------- region mixing matrix
REG = ["Western", "Central", "Southern", "Eastern", "Alaska", "Pacific"]
M = pd.crosstab(E.src.map(rg), E.dst.map(rg)).reindex(index=REG, columns=REG, fill_value=0)
M.to_csv(TAB / "h5_region_mixing_counts.csv")
rowpct = (100 * M.div(M.sum(axis=1), axis=0)).round(1)
rowpct.to_csv(TAB / "h5_region_mixing_row_pct.csv")
say("\nTABLE H5 - region mixing (row = follower's region, column = followed office's region, % of row)\n"
    + rowpct.to_string())
# E-I index per region: (external - internal)/(external + internal); -1 = all internal, +1 = all external
ei = ((M.sum(axis=1) - np.diag(M)) - np.diag(M)) / M.sum(axis=1)
say("E-I index by region (-1 all in-region ... +1 all out-of-region): " +
    ", ".join(f"{r} {v:+.2f}" for r, v in ei.items()))

# ---------------------------------------------------------------- reciprocity by tie type
rr = recv_eligible.groupby("tie").reciprocated.agg(["sum", "count"]).reindex(LEVELS)
rr["% reciprocated"] = (100 * rr["sum"] / rr["count"]).round(1)
rr.columns = ["Reciprocated", "Eligible ties", "% reciprocated"]
rr.to_csv(TAB / "h6_reciprocity_by_proximity.csv")
say("\nTABLE H6 - reciprocity by proximity\n" + rr.to_string())
mutual_pairs = int(E.reciprocated.sum() / 2)
say(f"Mutual pairs: {mutual_pairs}")

# ---------------------------------------------------------------- does degree track audience / activity?
say("\nSpearman correlations:")
for lab, a, b in [("in-degree vs Facebook followers", indeg, d.fb_followers),
                  ("in-degree vs X followers", indeg, d.x_followers),
                  ("in-degree vs Facebook posts", indeg, d.fb_posts_sep14_oct14),
                  ("out-degree vs Facebook followers", outdeg.reindex(d.index), d.fb_followers),
                  ("out-degree vs total Facebook 'following'", outdeg.reindex(d.index), d.fb_following),
                  ("in-degree vs out-degree", indeg, outdeg.reindex(d.index))]:
    say(f"  {lab}: rho = {spearman(a, b):.2f}")
# audience assortativity across ties: do big offices follow big offices?
lf = np.log10(d.fb_followers)
say(f"  audience assortativity (corr of log FB followers, follower vs followed, across ties): "
    f"r = {np.corrcoef(E.src.map(lf), E.dst.map(lf))[0,1]:.2f}")
reg_in = prof.groupby("region").in_degree.agg(["count", "median", "mean"]).reindex(REG).round(1)
reg_in.to_csv(TAB / "h7_in_degree_by_region.csv")
say("In-degree by region:\n" + reg_in.to_string())

# ---------------------------------------------------------------- figures
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
PROX = {"Same state": "#0d366b", "Neighboring state": "#2a78d6", "Same region, farther": "#86b6ef",
        "Other region": "#cfcec8"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": INK2,
                     "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "figure.facecolor": SURF, "axes.facecolor": SURF, "axes.spines.top": False,
                     "axes.spines.right": False})

def stacked(ax, wfos, col, title, xlab):
    sub = E[E[col].isin(wfos)]
    ct = pd.crosstab(sub[col], sub.tie).reindex(index=wfos, columns=LEVELS, fill_value=0)
    y = np.arange(len(wfos))[::-1]
    left = np.zeros(len(wfos))
    for lv in LEVELS:
        ax.barh(y, ct[lv], left=left, color=PROX[lv], height=0.68, edgecolor=SURF, linewidth=1, label=lv)
        left += ct[lv].values
    for yi, w, tot in zip(y, wfos, left):
        ax.text(tot + 0.8, yi, f"{int(tot)}", va="center", fontsize=8, color=INK)
    ax.set_yticks(y, [f"{w}  ({st[w] if len(st[w]) < 12 else st[w][:11]+'.'})" for w in wfos], fontsize=8.5)
    ax.set_title(title, loc="left", color=INK, fontsize=11)
    ax.set_xlabel(xlab)
    ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True)

fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 6.2))
stacked(a1, top_in.index.tolist() + prof.sort_values(["in_degree", "fb_followers"], ascending=False).index[10:15].tolist(),
        "dst", "A. 15 most-followed offices (in-degree)", "WFOs following this office, by where they are")
stacked(a2, prof.dropna(subset=["out_degree"]).sort_values(["out_degree", "fb_followers"], ascending=False).index[:15].tolist(),
        "src", "B. 15 offices following the most WFOs (out-degree)", "WFOs this office follows, by where they are")
h, l = a1.get_legend_handles_labels()
fig.legend(h, l, ncol=4, frameon=False, loc="lower center", fontsize=9)
fig.tight_layout(rect=(0, 0.05, 1, 1))
fig.savefig(FIG / "h_fig1_top_in_out_degree.png", dpi=200)
plt.close(fig)

# Figure: homophily vs out-degree (each dot = one office)
fig, ax = plt.subplots(figsize=(8, 5))
pp = prof.dropna(subset=["out_degree"])
pp = pp[pp.out_degree > 0]
ax.scatter(pp.out_degree, pp["out_%_same_region"], s=30, color="#2a78d6", alpha=0.8, edgecolors=SURF, linewidths=0.8,
           label="Observed: % of the office's follows in its own region")
ax.scatter(pp.out_degree, pp["exp_%_same_region"], s=14, color="#9a998f", marker="_", linewidths=1.6,
           label="Expected if it followed at random")
ax.annotate(f"{len(hubs)} 'follow-everyone' offices\n(GJT, ICT, LKN, LOT, BTV ...)", (100, 33), xytext=(72, 50),
            textcoords="data", ha="center", fontsize=8, color=INK2,
            arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
ax.set_xscale("symlog", linthresh=10)
ax.set_xticks([1, 2, 5, 10, 20, 50, 100], ["1", "2", "5", "10", "20", "50", "100"])
ax.set_ylim(-3, 103)
ax.set_xlabel("Number of WFOs the office follows (out-degree)")
ax.set_ylabel("% of follows to a WFO in the same NWS region")
ax.set_title("Offices that follow few WFOs follow mostly their own region", loc="left", color=INK, fontsize=11)
ax.legend(frameon=False, fontsize=8.5, loc="lower left")
ax.grid(True, color=GRID); ax.set_axisbelow(True)
fig.tight_layout()
fig.savefig(FIG / "h_fig2_homophily_vs_out_degree.png", dpi=200)
plt.close(fig)

# Figure: region mixing heatmap (row %)
REG6 = REG
fig, ax = plt.subplots(figsize=(7.2, 5.4))
R = rowpct.values
im = ax.imshow(R, cmap=matplotlib.colors.LinearSegmentedColormap.from_list(
    "b", ["#f4f8fd", "#9ec5f4", "#2a78d6", "#0d366b"]), vmin=0, vmax=100)
for i in range(len(REG6)):
    for j in range(len(REG6)):
        v = R[i, j]
        ax.text(j, i, f"{v:.0f}%\n({M.values[i, j]})", ha="center", va="center", fontsize=8,
                color="#ffffff" if v > 45 else INK)
ax.set_xticks(range(len(REG6)), REG6, rotation=30, ha="right")
ax.set_yticks(range(len(REG6)), REG6)
ax.set_xlabel("Region of the office being followed")
ax.set_ylabel("Region of the following office")
ax.set_title("Where each region's follows go (row %, tie count)", loc="left", color=INK, fontsize=11)
for s in ax.spines.values():
    s.set_visible(False)
fig.colorbar(im, ax=ax, fraction=0.04, pad=0.03, label="% of the row's ties")
fig.tight_layout()
fig.savefig(FIG / "h_fig3_region_mixing.png", dpi=200)
plt.close(fig)

(OUT / "numbers.txt").write_text("\n".join(LOG), encoding="utf-8")
say("\nwrote", OUT)
