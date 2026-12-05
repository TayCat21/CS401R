"""Final visuals: directed follow network + maps of Facebook followers and posts by office (plotted at forecast-area center).

Run after analysis.py, homophily_analysis.py and extended_analysis.py:  python final_visuals.py

Data:
  Project CSV (via output/tables/): follow edges, Facebook followers, Facebook posts (Sep 14 - Oct 14, 2026)
  [EXTERNAL] external_data/nws/cwa/w_16ap26.* : forecast-area center points (LAT/LON fields) and outlines (map base)
             (NWS County Warning Area shapefile, see external_data/SOURCES.md, source E1)
Outputs: output/final/figures/*.png, output/final/numbers.txt
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import networkx as nx
import numpy as np
import pandas as pd
import shapefile
from shapely.geometry import shape
from shapely.validation import make_valid

HERE = Path(__file__).resolve().parent
OUT = HERE / "output" / "final"
FIG = OUT / "figures"
FIG.mkdir(parents=True, exist_ok=True)
LOG = []
def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    LOG.append(s)

d = pd.read_csv(HERE / "output/tables/wfo_master_table.csv", index_col="wfo")
E = pd.read_csv(HERE / "output/tables/facebook_wfo_follow_edges.csv")
WFO = d.index.tolist()
HIDDEN = ["ARX", "BGM"]
outdeg = E.groupby("src").size().reindex(WFO, fill_value=0)
indeg = E.groupby("dst").size().reindex(WFO, fill_value=0)
HUBS = outdeg[outdeg >= 70].index.tolist()
eset = set(zip(E.src, E.dst))

INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
REGC = {"Western": "#2a78d6", "Central": "#eb6834", "Southern": "#1baf7a", "Eastern": "#e87ba4",
        "Alaska": "#6250d6", "Pacific": "#eda100"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "figure.facecolor": SURF,
                     "axes.facecolor": SURF, "text.color": INK})

# ======================================================================= 1. directed network graph
G = nx.DiGraph()
G.add_nodes_from(WFO)
G.add_edges_from(zip(E.src, E.dst))
say(f"Directed network: {G.number_of_nodes()} offices, {G.number_of_edges()} follow edges, "
    f"{sum(1 for a, b in eset if (b, a) in eset) // 2} mutual pairs; hidden lists: {HIDDEN}")

# Layout: the 11 follow-everyone offices connect to nearly everyone and would collapse a force layout into a
# ball, so the layout is computed from the selective offices' ties (weight 1, mutual ties weight 2) plus
# a weak pull (0.05) from hub ties. All edges are then drawn.
U = nx.Graph()
U.add_nodes_from(WFO)
for a, b in eset:
    w = 0.05 if (a in HUBS or b in HUBS) else (1.0 if (b, a) not in eset else 2.0)
    if U.has_edge(a, b):
        U[a][b]["weight"] = max(U[a][b]["weight"], w)
    else:
        U.add_edge(a, b, weight=w)
pos = nx.spring_layout(U, weight="weight", seed=401, k=0.33, iterations=500)

def draw_network(ax, edges, title, show_hub_edges=True):
    for a, b in edges:
        hub = a in HUBS
        if hub and not show_hub_edges:
            continue
        mutual = (b, a) in eset
        col = "#8f8e86" if hub else REGC[d.region[a]]
        ax.annotate("", xy=pos[b], xytext=pos[a],
                    arrowprops=dict(arrowstyle="-|>", color=col, lw=0.35 if hub else 0.8,
                                    alpha=0.22 if hub else 0.75, mutation_scale=6 if hub else 8,
                                    shrinkA=4, shrinkB=6, connectionstyle="arc3,rad=0.12"),
                    zorder=1 if hub else 2)
    for w in WFO:
        x, y = pos[w]
        size = 30 + 14 * indeg[w]
        ax.scatter(x, y, s=size, color=REGC[d.region[w]], edgecolors=INK if w in HUBS else SURF,
                   linewidths=2.0 if w in HUBS else 0.8, zorder=3)
        ax.text(x, y, w, ha="center", va="center", fontsize=5.5, color="#ffffff" if indeg[w] >= 14 else INK,
                fontweight="bold", zorder=4)
    ax.set_title(title, loc="left", fontsize=12, color=INK)
    ax.axis("off")

handles = [Line2D([], [], marker="o", ls="", color=c, ms=8, label=r) for r, c in REGC.items()]
handles += [Line2D([], [], marker="o", ls="", mfc="#ffffff", mec=INK, mew=2, ms=8,
                   label="Follow-everyone office (follows 77+ WFOs)"),
            Line2D([], [], color="#9a998f", lw=1, label="Follow from a follow-everyone office"),
            Line2D([], [], color=INK2, lw=1.2, label="Follow from a selective office (colored by follower's region)"),
            Line2D([], [], marker="o", ls="", color="#9a998f", ms=4, label="Node size = number of WFOs following it")]

fig, ax = plt.subplots(figsize=(16, 14))
draw_network(ax, list(eset), f"Who follows whom: all {len(eset):,} Facebook follows among the 122 WFOs "
             "(arrow points from follower to followed)")
ax.legend(handles=handles, frameon=False, loc="lower left", fontsize=9, ncol=2)
fig.tight_layout()
fig.savefig(FIG / "f1_directed_network_all.png", dpi=200)
plt.close(fig)

sel_edges = [(a, b) for a, b in eset if a not in HUBS]
fig, ax = plt.subplots(figsize=(16, 14))
draw_network(ax, sel_edges, f"Selective offices only: {len(sel_edges):,} follows "
             "(follows sent by the 11 follow-everyone offices hidden)", show_hub_edges=False)
ax.legend(handles=[h for h in handles if "from a follow-everyone" not in h.get_label()],
          frameon=False, loc="lower left", fontsize=9, ncol=2)
fig.tight_layout()
fig.savefig(FIG / "f2_directed_network_selective.png", dpi=200)
plt.close(fig)

# network summary numbers for the report
comp = nx.number_weakly_connected_components(G)
say(f"Weakly connected components: {comp}; strongly connected components: {nx.number_strongly_connected_components(G)}")
Gs = nx.DiGraph(); Gs.add_nodes_from(WFO); Gs.add_edges_from(sel_edges)
say(f"Selective-only network: {Gs.number_of_edges()} edges; weakly connected components: "
    f"{nx.number_weakly_connected_components(Gs)}; largest has {len(max(nx.weakly_connected_components(Gs), key=len))} offices")
btw = pd.Series(nx.betweenness_centrality(Gs.to_undirected())).sort_values(ascending=False)
say("Top bridging offices in the selective network (betweenness): " +
    ", ".join(f"{w} {v:.3f}" for w, v in btw.head(8).items()))
small = [sorted(c) for c in nx.weakly_connected_components(Gs) if len(c) < 10]
say(f"Small separate groups in the selective network: {small}")

# ======================================================================= 2-3. maps  [EXTERNAL locations + outlines]
r = shapefile.Reader(str(HERE / "external_data/nws/cwa/w_16ap26"))
geo, polys = {}, {}
for sr in r.shapeRecords():
    rec = sr.record.as_dict()
    if rec["CWA"] in WFO:
        geo[rec["CWA"]] = (float(rec["LON"]), float(rec["LAT"]))
        polys[rec["CWA"]] = make_valid(shape(sr.shape.__geo_interface__)).simplify(0.01)
lon = pd.Series({w: geo[w][0] for w in WFO}); lat = pd.Series({w: geo[w][1] for w in WFO})

def draw_base(ax, box):
    x0, x1, y0, y1 = box
    for w, p in polys.items():
        for part in getattr(p, "geoms", [p]):
            if part.geom_type != "Polygon":
                continue
            bx = part.bounds
            if bx[2] < x0 or bx[0] > x1 or bx[3] < y0 or bx[1] > y1:
                continue
            x, y = part.exterior.xy
            ax.fill(x, y, color="#f1f0ec", ec="#c9c8c2", lw=0.5, zorder=1)
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)
    ax.set_aspect(1 / np.cos(np.radians((y0 + y1) / 2)))
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color("#c9c8c2")

BOXES = {"main": (-125.5, -66.5, 24, 50), "Alaska": (-170, -129, 52, 72), "Hawaii": (-161, -154, 18.5, 22.8),
         "Puerto Rico": (-67.5, -65, 17.7, 18.8), "Guam": (144.4, 146.0, 13.1, 15.4)}

def bubble_map(col, label, color, refs, scale, fname, title, note, missing_note=""):
    vals = d[col]
    fig = plt.figure(figsize=(15, 9.6))
    ax = fig.add_axes([0.02, 0.2, 0.96, 0.72])
    draw_base(ax, BOXES["main"])
    insets = {"Alaska": [0.03, 0.03, 0.17, 0.17], "Hawaii": [0.22, 0.03, 0.12, 0.12],
              "Puerto Rico": [0.36, 0.03, 0.1, 0.1], "Guam": [0.48, 0.03, 0.08, 0.13]}
    axes = {"main": ax}
    for name, rect in insets.items():
        a = fig.add_axes(rect)
        draw_base(a, BOXES[name])
        a.set_title(name if name != "Guam" else "Guam / N. Marianas", fontsize=8, color=INK2, loc="left")
        axes[name] = a
    order = vals.sort_values(ascending=False).index          # big bubbles first so small stay visible
    for w in order:
        for name, a in axes.items():
            x0, x1, y0, y1 = BOXES[name]
            if x0 <= lon[w] <= x1 and y0 <= lat[w] <= y1:
                v = vals[w]
                if pd.isna(v):
                    a.scatter(lon[w], lat[w], s=40, facecolors="none", edgecolors=INK2, linewidths=1.2,
                              marker="o", zorder=3)
                    a.text(lon[w], lat[w] - 0.9, f"{w}\n(no data)", ha="center", va="top", fontsize=6.5, color=INK2)
                else:
                    a.scatter(lon[w], lat[w], s=v * scale, color=color, alpha=0.55, edgecolors=SURF,
                              linewidths=0.8, zorder=3)
                    a.scatter(lon[w], lat[w], s=4, color=INK, zorder=4)
                break
    top = vals.sort_values(ascending=False).head(10)
    for w in top.index:
        for name, a in axes.items():
            x0, x1, y0, y1 = BOXES[name]
            if x0 <= lon[w] <= x1 and y0 <= lat[w] <= y1:
                a.annotate(f"{w}  {label(vals[w])}", (lon[w], lat[w]), xytext=(6, 6), textcoords="offset points",
                           fontsize=8, color=INK, fontweight="bold", zorder=5,
                           bbox=dict(boxstyle="round,pad=0.15", fc=SURF, ec="none", alpha=0.8))
                break
    # size legend
    lg = fig.add_axes([0.62, 0.03, 0.36, 0.13]); lg.axis("off")
    lg.set_xlim(0, len(refs) + 0.6); lg.set_ylim(0, 1)
    for i, rv in enumerate(refs):
        lg.scatter(i + 0.6, 0.55, s=rv * scale, color=color, alpha=0.55, edgecolors=SURF)
        lg.text(i + 0.6, 0.02, label(rv), ha="center", fontsize=8.5, color=INK2)
    lg.set_title("Bubble area is proportional to the value", fontsize=9, color=INK2, loc="left")
    fig.text(0.02, 0.955, title, fontsize=14, color=INK)
    fig.text(0.02, 0.925, note, fontsize=9, color=INK2)
    if missing_note:
        fig.text(0.62, 0.005, missing_note, fontsize=8, color=INK2)
    fig.savefig(FIG / fname, dpi=200)
    plt.close(fig)

fmt_k = lambda v: f"{v/1e6:.1f}M" if v >= 1e6 else f"{v/1e3:.0f}k"
bubble_map("fb_followers", fmt_k, "#2a78d6", [25_000, 100_000, 300_000, 1_000_000], 0.0022,
           "f3_map_facebook_followers.png",
           "Facebook followers of each Weather Forecast Office",
           "Bubble at the center of the office's forecast area. Followers: project CSV. Forecast-area centers and outlines: "
           "NWS CWA shapefile w_16ap26 [external, see external_data/SOURCES.md]. GJT (1.2M) and EAX (10k) should be verified.")
bubble_map("fb_posts_sep14_oct14", lambda v: f"{v:.0f}", "#eb6834", [10, 50, 150, 300], 7.5,
           "f4_map_facebook_posts.png",
           "Facebook posts by each Weather Forecast Office, Sept 14 - Oct 14, 2026",
           "Bubble at the center of the office's forecast area. Posts: project CSV. Forecast-area centers and outlines: "
           "NWS CWA shapefile w_16ap26 [external, see external_data/SOURCES.md].",
           missing_note="Hollow circle = no post count recorded (BUF).")

for col in ["fb_followers", "fb_posts_sep14_oct14"]:
    v = d[col]
    say(f"{col}: top 10 = " + ", ".join(f"{w} {v[w]:,.0f}" for w in v.sort_values(ascending=False).head(10).index))
    say(f"  bottom 5 = " + ", ".join(f"{w} {v[w]:,.0f}" for w in v.dropna().sort_values().head(5).index))
    reg = d.groupby("region")[col].agg(["median", "sum"]).round(0)
    say("  by region (median, total): " + "; ".join(f"{r_} {m:,.0f} / {s:,.0f}" for r_, (m, s) in reg.iterrows()))

(OUT / "numbers.txt").write_text("\n".join(LOG), encoding="utf-8")
say("wrote", OUT)
