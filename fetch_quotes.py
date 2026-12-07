"""
Save the text of every quote post of the collected posts to bluesky_quotes.xlsx.

A quote post is someone re-sharing a post with their own comment added, so
together with bluesky_replies.xlsx (from refresh_engagement.py) it holds the
comments people made on the posts. Uses the quotes column that
refresh_engagement.py adds to bluesky_posts.xlsx, so run that first.

Setup:  pip install requests pandas openpyxl
Run:    python fetch_quotes.py
"""
import time

import pandas as pd

from refresh_engagement import INFILE, get

OUTFILE = "bluesky_quotes.xlsx"
COLUMNS = ["parent_post_id", "quote_id", "quote_time", "quote_author", "quote_text",
           "quote_likes", "quote_replies", "quote_reposts"]


def fetch_quotes(uri):
    rows, cursor = [], None
    while True:
        params = {"uri": uri, "limit": 100}
        if cursor:
            params["cursor"] = cursor
        data = get("app.bsky.feed.getQuotes", params)
        for post in data.get("posts", []):
            rows.append({
                "parent_post_id": uri,
                "quote_id": post["uri"],
                "quote_time": post["record"].get("createdAt", ""),
                "quote_author": post["author"]["handle"],
                "quote_text": post["record"].get("text", ""),
                "quote_likes": post.get("likeCount", 0),
                "quote_replies": post.get("replyCount", 0),
                "quote_reposts": post.get("repostCount", 0),
            })
        cursor = data.get("cursor")
        if not cursor or not data.get("posts"):
            return rows
        time.sleep(0.1)


def main():
    posts = pd.read_excel(INFILE)
    quoted = posts.loc[posts["quotes"] > 0, "post_id"].tolist()
    print(f"Collecting quote posts for {len(quoted):,} posts")
    rows = []
    for n, uri in enumerate(quoted, 1):
        rows += fetch_quotes(uri)
        if n % 50 == 0:
            print(f"  {n:,} / {len(quoted):,}")
        time.sleep(0.1)
    quotes = pd.DataFrame(rows, columns=COLUMNS).merge(
        posts[["post_id", "account", "text"]].rename(
            columns={"post_id": "parent_post_id", "text": "parent_text"}),
        on="parent_post_id", how="left").drop_duplicates("quote_id")  # the API can list a quote twice
    quotes.to_excel(OUTFILE, sheet_name="quotes", index=False)
    print(f"Saved {OUTFILE}: {len(quotes):,} quote posts "
          f"(quotes column total {posts['quotes'].sum():,})")


if __name__ == "__main__":
    main()
