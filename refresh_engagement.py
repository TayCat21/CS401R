"""
Refresh the likes / reposts / replies / quotes on every post in bluesky_posts.xlsx.

The collector records engagement when it first sees a post, which is usually
before anyone has interacted with it. Run this once collection has ended to
replace those numbers with the current totals, looked up by post_id.

Changes to bluesky_posts.xlsx:
  likes, reposts, replies   replaced with the current counts
  quotes                    new: quote-posts of the post
  likes_at_collection, reposts_at_collection, replies_at_collection
                            the original numbers from the collector (kept on reruns)
  engagement_checked_at     when the counts were looked up
  post_found                False if the post has since been deleted
                            (its counts are left as they were)

It also saves bluesky_replies.xlsx: the text of every direct reply to the
collected posts (who replied, when, and what they said).

Setup:  pip install requests pandas openpyxl
Run:    python refresh_engagement.py
"""
import time
from datetime import datetime, timezone

import pandas as pd
import requests

INFILE = "bluesky_posts.xlsx"
REPLIES_FILE = "bluesky_replies.xlsx"
API = "https://public.api.bsky.app/xrpc/"
BATCH = 25  # getPosts accepts at most 25 post IDs per request
COUNTS = {"likes": "likeCount", "reposts": "repostCount",
          "replies": "replyCount", "quotes": "quoteCount"}


def get(method, params, retries=4):
    for attempt in range(retries + 1):
        try:
            resp = requests.get(API + method, params=params, timeout=30)
            if resp.status_code == 429:  # rate limited: wait and retry
                raise requests.RequestException("rate limited")
            if resp.status_code == 400 and method == "app.bsky.feed.getPostThread":
                return None  # post deleted / not found
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException:
            if attempt == retries:
                raise
            time.sleep(2 ** (attempt + 1))


def fetch_counts(post_ids):
    """Return {post_id: {likes, reposts, replies, quotes}} for posts that still exist."""
    found = {}
    for i in range(0, len(post_ids), BATCH):
        batch = post_ids[i:i + BATCH]
        for post in get("app.bsky.feed.getPosts", {"uris": batch}).get("posts", []):
            found[post["uri"]] = {col: post.get(key, 0) for col, key in COUNTS.items()}
        if i // BATCH % 200 == 0:
            print(f"  counts: {min(i + BATCH, len(post_ids)):,} / {len(post_ids):,}")
        time.sleep(0.1)
    return found


def fetch_replies(post_ids):
    """Return one row per direct reply to each post."""
    rows = []
    for n, uri in enumerate(post_ids, 1):
        data = get("app.bsky.feed.getPostThread", {"uri": uri, "depth": 1, "parentHeight": 0})
        for item in (data or {}).get("thread", {}).get("replies", []):
            post = item.get("post")
            if not post:  # blocked or deleted reply
                continue
            rows.append({
                "parent_post_id": uri,
                "reply_id": post["uri"],
                "reply_time": post["record"].get("createdAt", ""),
                "reply_author": post["author"]["handle"],
                "reply_text": post["record"].get("text", ""),
                "reply_likes": post.get("likeCount", 0),
            })
        if n % 100 == 0:
            print(f"  replies: {n:,} / {len(post_ids):,} posts")
        time.sleep(0.1)
    return pd.DataFrame(rows, columns=["parent_post_id", "reply_id", "reply_time",
                                       "reply_author", "reply_text", "reply_likes"])


def main():
    df = pd.read_excel(INFILE)
    for col in ["likes", "reposts", "replies"]:
        if f"{col}_at_collection" not in df:
            df[f"{col}_at_collection"] = df[col]

    print(f"Looking up current engagement for {len(df):,} posts")
    found = fetch_counts(df["post_id"].tolist())
    current = pd.DataFrame.from_dict(found, orient="index")

    df["post_found"] = df["post_id"].isin(current.index)
    for col in COUNTS:
        new = df["post_id"].map(current[col])
        old = df[col] if col in df else 0
        df[col] = new.fillna(old).fillna(0).astype(int)
    df["engagement_checked_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    df.to_excel(INFILE, sheet_name="posts", index=False)

    with_replies = df.loc[df["replies"] > 0, "post_id"].tolist()
    print(f"Collecting reply text for {len(with_replies):,} posts with replies")
    replies = fetch_replies(with_replies)
    replies = replies.merge(df[["post_id", "account", "text"]].rename(
        columns={"post_id": "parent_post_id", "text": "parent_text"}), on="parent_post_id", how="left")
    replies.to_excel(REPLIES_FILE, sheet_name="replies", index=False)

    print(f"\nSaved {INFILE}: {df['post_found'].sum():,} posts updated, "
          f"{(~df['post_found']).sum():,} no longer exist")
    for col in COUNTS:
        print(f"  {col:8s} total {df[col].sum():>8,}   posts with any: {(df[col] > 0).sum():,}")
    print(f"Saved {REPLIES_FILE}: {len(replies):,} replies")


if __name__ == "__main__":
    main()
