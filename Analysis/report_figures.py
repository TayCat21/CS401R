"""Figures for the final report (report/index.html).

Run after analysis.py, homophily_analysis.py, extended_analysis.py and final_visuals.py:
    python report_figures.py
Inputs : output/extended/tables/q4_audience_per_capita.csv  (FB followers from project CSV; population [EXTERNAL] Census)
         output/extended/tables/q1_tie_rate_by_state_and_cwa_adjacency.csv, q2_tie_rate_by_distance.csv
         external_data/nws/cwa/w_16ap26.*  [EXTERNAL] forecast-area outlines
Outputs: report/figs/*.png  (plus copies of earlier figures used by the report)
"""
import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
import pandas as pd
import shapefile
from shapely.geometry import shape
from shapely.validation import make_valid

HERE = Path(__file__).resolve().parent
FIG = HERE / "report" / "figs"
FIG.mkdir(parents=True, exist_ok=True)
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#ffffff"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "figure.facecolor": SURF,
                     "axes.facecolor": SURF, "text.color": INK, "axes.edgecolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
                     "axes.spines.right": False})

P = pd.read_csv(HERE / "output/extended/tables/q4_audience_per_capita.csv", index_col=0)
r = shapefile.Reader(str(HERE / "external_data/nws/cwa/w_16ap26"))
polys = {}
for sr in r.shapeRecords():
    w = sr.record.as_dict()["CWA"]
    if w in P.index:
        polys[w] = make_valid(shape(sr.shape.__geo_interface__)).simplify(0.01)

BOXES = {"main": (-125.5, -66.5, 24, 50), "Alaska": (-170, -129, 52, 72), "Hawaii": (-161, -154, 18.5, 22.8),
         "Puerto Rico": (-67.5, -65, 17.7, 18.8), "Guam / N. Marianas": (144.4, 146.0, 13.1, 15.4)}
INSETS = {"Alaska": [0.02, 0.02, 0.17, 0.2], "Hawaii": [0.2, 0.02, 0.12, 0.13],
          "Puerto Rico": [0.33, 0.02, 0.1, 0.1], "Guam / N. Marianas": [0.44, 0.02, 0.07, 0.14]}

def choropleth(values, bins, colors, labels, fname, title, subtitle, legend_title, nodata_label="No data"):
    cls = pd.Series(np.digitize(values.values, bins[1:-1]), index=values.index).where(values.notna())
    fig = plt.figure(figsize=(14, 9))
    ax = fig.add_axes([0.01, 0.2, 0.98, 0.68])
    axes = {"main": ax}
    for name, rect in INSETS.items():
        a = fig.add_axes(rect)
        a.set_title(name, fontsize=8.5, color=INK2, loc="left")
        axes[name] = a
    for name, a in axes.items():
        x0, x1, y0, y1 = BOXES[name]
        for w, p in polys.items():
            c = colors[int(cls[w])] if pd.notna(cls[w]) else "#ffffff"
            for part in getattr(p, "geoms", [p]):
                if part.geom_type != "Polygon":
                    continue
                b = part.bounds
                if b[2] < x0 or b[0] > x1 or b[3] < y0 or b[1] > y1:
                    continue
                x, y = part.exterior.xy
                a.fill(x, y, fc=c, ec="#ffffff" if pd.notna(cls[w]) else "#8f8e86", lw=0.6, hatch=None if pd.notna(cls[w]) else "////")
        a.set_xlim(x0, x1); a.set_ylim(y0, y1)
        a.set_aspect(1 / np.cos(np.radians((y0 + y1) / 2)))
        a.set_xticks([]); a.set_yticks([])
        for s in a.spines.values():
            s.set_visible(name != "main"); s.set_color("#d6d5cf")
    handles = [Patch(fc=c, ec="none", label=l) for c, l in zip(colors, labels)]
    if values.isna().any():
        handles.append(Patch(fc="#ffffff", ec=INK2, hatch="////", label=nodata_label))
    fig.legend(handles=handles, title=legend_title, loc="lower right", bbox_to_anchor=(0.985, 0.03),
               ncol=2, frameon=False, fontsize=9.5, title_fontsize=10, alignment="left")
    fig.text(0.015, 0.955, title, fontsize=15, color=INK, fontweight="bold")
    fig.text(0.015, 0.92, subtitle, fontsize=9.5, color=INK2)
    fig.savefig(FIG / fname, dpi=170)
    plt.close(fig)
    return cls.value_counts().sort_index()

BLUES = ["#dbe9fb", "#b7d3f6", "#86b6ef", "#3987e5", "#1c5cab", "#0d366b"]
PURPLES = ["#efecfb", "#d3cbf5", "#ab9eec", "#8170dc", "#5b49c0", "#35298a"]
DIVERGE = ["#c94f1c", "#ec835a", "#f7c9b0", "#b7d3f6", "#3987e5", "#0d366b"]

fb = P.fb_followers
c1 = choropleth(fb, [0, 40e3, 70e3, 100e3, 150e3, 250e3, 1e12], BLUES,
                ["Under 40k", "40k to 70k", "70k to 100k", "100k to 150k", "150k to 250k", "250k or more"],
                "r1_heatmap_facebook_followers.png", "Facebook followers by forecast office",
                "Each office's forecast area is shaded by its page's follower count. Followers: project CSV. "
                "Outlines: NWS CWA shapefile [external]. GJT (1.2M) and EAX (10k) should be verified.",
                "Facebook followers")
pop = P.population_served
c2 = choropleth(pop, [0, 250e3, 750e3, 1.5e6, 3e6, 6e6, 1e12], PURPLES,
                ["Under 250k", "250k to 750k", "750k to 1.5M", "1.5M to 3M", "3M to 6M", "6M or more"],
                "r2_heatmap_population_served.png", "Census population each office serves",
                "Residents in each forecast area, July 1, 2025. Census Vintage 2025 county estimates assigned to "
                "offices with the NWS county file [external]. Guam has no Census estimate.",
                "Residents served", nodata_label="No Census estimate")
pc = P.fb_per_1000_residents
med = pc.median()
c3 = choropleth(pc, [0, 15, 35, med, 120, 300, 1e9], DIVERGE,
                ["Under 15", "15 to 35", f"35 to {med:.0f}", f"{med:.0f} to 120", "120 to 300", "300 or more"],
                "r3_heatmap_followers_per_1000.png", "Facebook followers per 1,000 residents served",
                f"Followers (project CSV) divided by Census 2025 population [external]. Orange = below the median "
                f"office ({med:.0f} per 1,000); blue = above.", "Followers per 1,000 residents")
print("followers classes", c1.to_dict(), "\npopulation classes", c2.to_dict(), "\nper-capita classes", c3.to_dict(),
      "\nmedian per 1000:", round(med, 1))

# --- bordering forecast areas (selective offices), standalone
q1 = pd.read_csv(HERE / "output/extended/tables/q1_tie_rate_by_state_and_cwa_adjacency.csv")
order = ["Same state", "Neighboring state", "Not same/neighboring state"]
pv = q1.pivot(index="state_rel", columns="cwa_adjacent", values="% followed").reindex(order)
np_ = q1.pivot(index="state_rel", columns="cwa_adjacent", values="pairs").reindex(order)
fig, ax = plt.subplots(figsize=(9, 4.2))
y = np.arange(3)[::-1]
ax.barh(y + 0.19, pv["CWAs border"], height=0.36, color="#1c5cab", label="Forecast areas share a border")
ax.barh(y - 0.19, pv["CWAs do not border"], height=0.36, color="#c9c8c2", label="Forecast areas do not touch")
for yi, k in zip(y, order):
    ax.text(pv.loc[k, "CWAs border"] + 1, yi + 0.19, f"{pv.loc[k, 'CWAs border']:.0f}%  ({int(np_.loc[k, 'CWAs border'])} pairs)",
            va="center", fontsize=9)
    ax.text(pv.loc[k, "CWAs do not border"] + 1, yi - 0.19,
            f"{pv.loc[k, 'CWAs do not border']:.0f}%  ({int(np_.loc[k, 'CWAs do not border']):,} pairs)", va="center",
            fontsize=9, color=INK2)
ax.set_yticks(y, ["Same state", "Neighboring states", "Other states"])
ax.set_xlim(0, 115); ax.set_xticks([0, 20, 40, 60, 80, 100])
ax.set_xlabel("% of office pairs where A follows B (109 selective offices)")
ax.legend(frameon=False, loc="lower right", fontsize=9)
ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True)
fig.tight_layout(); fig.savefig(FIG / "r4_bordering_areas.png", dpi=170); plt.close(fig)

# --- distance decay, standalone
q2 = pd.read_csv(HERE / "output/extended/tables/q2_tie_rate_by_distance.csv")
fig, ax = plt.subplots(figsize=(9, 4.4))
for st, col, lab in [("Selective (109 offices)", "#1c5cab", "Selective offices (109)"),
                     ("Follow-everyone (11 offices)", "#9a998f", "Follow-everyone offices (11)")]:
    s = q2[q2["sender type"] == st]
    ax.plot(range(len(s)), s["% followed"], marker="o", lw=2.2, ms=6, color=col, label=lab)
    if st.startswith("Selective"):
        for i, v in enumerate(s["% followed"]):
            ax.text(i, v + 4, f"{v:.0f}%", ha="center", fontsize=9, color=INK)
labs = q2[q2["sender type"].str.startswith("Selective")]["Distance (miles)"].tolist()
ax.set_xticks(range(len(labs)), [l.replace("-", "–") for l in labs])
ax.set_ylim(0, 108)
ax.set_xlabel("Distance between the two forecast-area centers (miles) [external]")
ax.set_ylabel("% of pairs where A follows B")
ax.legend(frameon=False, fontsize=9, loc="center right")
ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
fig.tight_layout(); fig.savefig(FIG / "r5_distance_decay.png", dpi=170); plt.close(fig)

# --- copy earlier figures the report uses
for src, dst in [("output/final/figures/f2_directed_network_selective.png", "r0_network_selective.png"),
                 ("output/homophily/figures/h_fig3_region_mixing.png", "r6_region_mixing.png"),
                 ("output/extended/figures/x1_map_mutual_ties.png", "r7_map_mutual_ties.png"),
                 ("output/extended/figures/x4_population_vs_followers.png", "r8_population_scatter.png"),
                 ("output/homophily/figures/h_fig2_homophily_vs_out_degree.png", "r9_homophily_vs_outdegree.png")]:
    shutil.copy(HERE / src, FIG / dst)
print("wrote", FIG)
