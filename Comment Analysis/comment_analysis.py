"""Analysis of comments (replies and quote posts) on the Bluesky NWS bot posts.

Inputs (repo root, github.com/TayCat21/CS401R):
  bluesky_posts.xlsx          posts with engagement refreshed 2026-11-30 (refresh_engagement.py)
  bluesky_posts_coded.xlsx    message type / hazard coding (code_posts.py)
  bluesky_replies.xlsx        readable direct replies (refresh_engagement.py)
  bluesky_quotes.xlsx         quote posts (fetch_quotes.py)
In this folder:
  comment_codes.csv           one hand-assigned category per comment (see CATEGORIES)

Outputs: output/tables/*.csv, output/figures/*.png, output/numbers.txt
Run:  python comment_analysis.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "output"
TAB, FIG = OUT / "tables", OUT / "figures"
TAB.mkdir(parents=True, exist_ok=True)
FIG.mkdir(parents=True, exist_ok=True)

LOG = []
def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    LOG.append(s)

# code -> label, in the order used in tables and charts
CATEGORIES = {
    "REACT": "Reaction to the weather",
    "HUMOR": "Humor / cultural reference",
    "SHARE": "Relaying the alert or safety advice",
    "CLIM": "Unusual weather / records",
    "OBS": "Local observation",
    "ABOUT": "About the product, account or NWS",
    "QUES": "Question",
    "POL": "Political",
    "MIN": "Minimal (emoji, one word, link or no text)",
    "AUTO": "Automated, spam or off-topic",
}

# ---------------------------------------------------------------- load
posts = pd.read_excel(ROOT / "bluesky_posts.xlsx")
coded = pd.read_excel(ROOT / "bluesky_posts_coded.xlsx", sheet_name="coded_posts",
                      usecols=["post_id", "station", "message_type", "broad_group", "hazard_type"])
posts = posts.merge(coded, on="post_id", how="left")
posts["post_time"] = pd.to_datetime(posts["post_time"], utc=True, format="ISO8601")
posts["comments"] = posts["replies"] + posts["quotes"]

rep = pd.read_excel(ROOT / "bluesky_replies.xlsx").rename(columns={
    "reply_id": "comment_id", "reply_time": "time", "reply_author": "author",
    "reply_text": "text", "reply_likes": "likes"})
quo = pd.read_excel(ROOT / "bluesky_quotes.xlsx").rename(columns={
    "quote_id": "comment_id", "quote_time": "time", "quote_author": "author",
    "quote_text": "text", "quote_likes": "likes"})
rep["source"], quo["source"] = "reply", "quote"
cols = ["comment_id", "source", "parent_post_id", "time", "author", "text", "likes"]
com = pd.concat([rep[cols], quo[cols]], ignore_index=True)

codes = pd.read_csv(HERE / "comment_codes.csv", usecols=["comment_id", "code"])
assert not codes["comment_id"].duplicated().any(), "comment_codes.csv lists a comment twice"
com = com.merge(codes, on="comment_id", how="left")
missing = com["code"].isna().sum()
assert missing == 0, f"{missing} comments have no code in comment_codes.csv"
com["category"] = com["code"].map(CATEGORIES)
com = com.merge(posts[["post_id", "account", "station", "message_type", "hazard_type", "post_time", "text"]]
                .rename(columns={"post_id": "parent_post_id", "text": "parent_text"}),
                on="parent_post_id", how="left")
com["time"] = pd.to_datetime(com["time"], utc=True, format="ISO8601")
com["hours_after_post"] = (com["time"] - com["post_time"]).dt.total_seconds() / 3600
human = com[com["code"] != "AUTO"]

# ---------------------------------------------------------------- volume
say("== Comment volume ==")
n_posts = len(posts)
with_c = (posts["comments"] > 0).sum()
t1 = pd.DataFrame([
    ["Posts collected", n_posts],
    ["Replies (counted by Bluesky)", posts["replies"].sum()],
    ["Replies (readable text)", (com["source"] == "reply").sum()],
    ["Quote posts (counted by Bluesky)", posts["quotes"].sum()],
    ["Quote posts (readable)", (com["source"] == "quote").sum()],
    ["Posts with at least one reply or quote", with_c],
    ["Comments per 1,000 posts", round(posts["comments"].sum() / n_posts * 1000, 2)],
    ["Distinct commenters", com["author"].nunique()],
    ["Comments coded automated/spam/off-topic", (com["code"] == "AUTO").sum()],
    ["Comments from people (all other codes)", len(human)],
    ["Distinct commenters excluding automated", human["author"].nunique()],
], columns=["Measure", "Value"], dtype=object)
t1.to_csv(TAB / "table1_comment_volume.csv", index=False)
for m, v in t1.values:
    say(f"{m}: {v:,}")
say(f"Share of posts with any comment: {with_c / n_posts * 100:.2f}%")
say(f"Likes/reposts for comparison: {posts['likes'].sum():,} likes, {posts['reposts'].sum():,} reposts")

top_authors = com["author"].value_counts()
say("Most frequent commenters:", ", ".join(f"{a} ({n})" for a, n in top_authors.head(5).items()))

# ---------------------------------------------------------------- categories
say("\n== Comment categories ==")
t2 = pd.crosstab(com["category"], com["source"]).reindex(CATEGORIES.values(), fill_value=0)
t2 = t2.reindex(columns=["reply", "quote"], fill_value=0)
t2.columns = ["Replies", "Quote posts"]
t2["Total"] = t2.sum(axis=1)
t2["% of all"] = (t2["Total"] / t2["Total"].sum() * 100).round(1)
people = t2.drop(index=CATEGORIES["AUTO"])
t2["% of people's comments"] = (people["Total"] / people["Total"].sum() * 100).round(1)
t2.index.name = "Category"
t2.to_csv(TAB / "table2_comment_categories.csv")
say(t2.to_string())

# ---------------------------------------------------------------- what draws comments
say("\n== Comments by message type (counts from Bluesky, all comments) ==")
def rate_table(by):
    g = posts.groupby(by).agg(posts=("post_id", "size"),
                              posts_with_comment=("comments", lambda s: (s > 0).sum()),
                              replies=("replies", "sum"), quotes=("quotes", "sum"),
                              likes=("likes", "sum"))
    g["comments"] = g["replies"] + g["quotes"]
    g["comments_per_1000_posts"] = (g["comments"] / g["posts"] * 1000).round(1)
    g["likes_per_1000_posts"] = (g["likes"] / g["posts"] * 1000).round(1)
    return g.sort_values("comments_per_1000_posts", ascending=False)

t3 = rate_table("message_type")
t3.to_csv(TAB / "table3_comments_by_message_type.csv")
say(t3.to_string())

posts["hazard_type"] = posts["hazard_type"].fillna("").replace("", "(none)")
t4 = rate_table("hazard_type")
t4.to_csv(TAB / "table4_comments_by_hazard.csv")
say("\n== Comments by hazard ==")
say(t4.to_string())

say("\n== Comment categories by message type of the post (readable comments) ==")
t5 = pd.crosstab(com["message_type"], com["code"]).reindex(columns=list(CATEGORIES), fill_value=0)
t5.columns = [CATEGORIES[c] for c in t5.columns]
t5.to_csv(TAB / "table5_category_by_message_type.csv")
say(t5.to_string())

# ---------------------------------------------------------------- concentration
say("\n== Concentration ==")
top_posts = posts.nlargest(10, "comments")[["account", "post_time", "message_type", "replies", "quotes",
                                            "likes", "reposts", "text"]]
top_posts["text"] = top_posts["text"].str.replace(r"\s+", " ", regex=True).str[:120]
top_posts.to_csv(TAB / "table6_most_commented_posts.csv", index=False)
say(top_posts.drop(columns="text").to_string(index=False))
top1 = posts.loc[posts["comments"].idxmax()]
say(f"Most-commented post: {top1['account']} {top1['message_type']} on {top1['post_time']:%Y-%m-%d}, "
    f"{top1['comments']} comments = {top1['comments'] / posts['comments'].sum() * 100:.1f}% of all comments")
sorted_c = posts["comments"].sort_values(ascending=False)
say(f"Top 10 posts hold {sorted_c.head(10).sum() / sorted_c.sum() * 100:.1f}% of all comments")
w = posts[(posts["message_type"] == top1["message_type"]) & (posts["post_id"] != top1["post_id"])]
say(f"{top1['message_type']} comments per 1,000 posts without that post: "
    f"{w['comments'].sum() / len(w) * 1000:.1f}")

t7 = posts.groupby("account").agg(posts=("post_id", "size"), replies=("replies", "sum"),
                                  quotes=("quotes", "sum"), likes=("likes", "sum"))
t7["comments"] = t7["replies"] + t7["quotes"]
t7 = t7.sort_values("comments", ascending=False)
t7.to_csv(TAB / "table7_comments_by_account.csv")
say(f"Accounts with any comment: {(t7['comments'] > 0).sum()} of {len(t7)}")
say("Top accounts by comments:", ", ".join(f"{a} ({n})" for a, n in t7["comments"].head(5).items()))

# ---------------------------------------------------------------- timing and reach
say("\n== Timing and reach (readable comments from people) ==")
h = human["hours_after_post"]
say(f"Hours from post to comment: median {h.median():.1f}, within 1 h {(h <= 1).mean() * 100:.0f}%, "
    f"within 24 h {(h <= 24).mean() * 100:.0f}%")
say(f"Likes on comments: total {human['likes'].sum():,}, median {human['likes'].median():.0f}, "
    f"max {human['likes'].max():,}")
best = human.nlargest(5, "likes")[["author", "source", "category", "likes", "text"]]
best["text"] = best["text"].astype(str).str.replace(r"\s+", " ", regex=True).str[:90]
say(best.to_string(index=False))
com.drop(columns=["code"]).to_csv(TAB / "all_comments_coded.csv", index=False)

# ---------------------------------------------------------------- figures
COLORS = {"Replies": "#4f81bd", "Quote posts": "#f0a030"}

fig, ax = plt.subplots(figsize=(8, 4.8))
t = t2[["Replies", "Quote posts"]].iloc[::-1]
left = 0
for col in t.columns:
    ax.barh(t.index, t[col], left=left, color=COLORS[col], label=col)
    left = left + t[col]
for i, v in enumerate(t.sum(axis=1)):
    ax.text(v + 0.5, i, str(v), va="center", fontsize=8)
ax.set_xlabel("Comments")
ax.set_title(f"What people said: {len(com)} readable comments, hand-coded")
ax.legend(frameon=False, loc="lower right")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(FIG / "fig1_comment_categories.png", dpi=200)
plt.close(fig)

fig, ax = plt.subplots(figsize=(8, 4))
t = t3["comments_per_1000_posts"].iloc[::-1]
ax.barh(t.index, t.values, color="#4f81bd")
for i, (v, n) in enumerate(zip(t.values, t3["comments"].iloc[::-1])):
    ax.text(v + 0.05, i, f"{v:.1f}  ({n} comments)", va="center", fontsize=8)
ax.set_xlim(0, t.max() * 1.45)
ax.set_xlabel("Replies + quote posts per 1,000 posts")
ax.set_title("Which kinds of posts drew comments")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(FIG / "fig2_comments_by_message_type.png", dpi=200)
plt.close(fig)

(OUT / "numbers.txt").write_text("\n".join(LOG), encoding="utf-8")
