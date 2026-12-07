# Comment Analysis: Replies and Quote Posts on the Bluesky NWS Bot Accounts

## Data sources

| Source | What it holds | Coverage |
|---|---|---|
| `bluesky_posts.xlsx` | 71,543 posts from the 122 unofficial `*.nws-bot.us` accounts, with likes, reposts, replies and quotes refreshed on 2026-11-30 (`refresh_engagement.py`) | Posts dated Sept 11 – Nov 11, 2026 |
| `bluesky_posts_coded.xlsx` | Message type and hazard for each post (`code_posts.py`) | Same posts |
| `bluesky_replies.xlsx` | Text of every direct reply the API returns (`refresh_engagement.py`) | 33 of the 49 replies Bluesky counts |
| `bluesky_quotes.xlsx` | Text of every quote post, i.e. someone re-sharing a post with their own comment (`fetch_quotes.py`) | All 175 quote posts |
| `comment_codes.csv` | One hand-assigned category per comment | 208 comments |

A **comment** here is a reply or a quote post. Quote posts make up most of the comments: on Bluesky, people mostly talked about these posts to their own followers rather than replying to the bot. The other 16 replies Bluesky counts can't be read, most likely because they were deleted or their authors limit who can see them.

**Reproducibility.** Every number in this document is printed by `python comment_analysis.py` and saved in `output/numbers.txt`. Tables are in `output/tables/`, and `output/tables/all_comments_coded.csv` lists each comment with its category, the post it responds to, and that post's message type.

---

## 1. How much commenting was there?

### Table 1. Comment volume

| Measure | Value |
|---|---:|
| Posts collected | 71,543 |
| Replies (counted by Bluesky) | 49 |
| Replies (readable) | 33 |
| Quote posts | 175 |
| Posts with at least one reply or quote | 197 (0.28%) |
| Comments per 1,000 posts | 3.1 |
| Distinct commenters | 162 |
| Comments coded automated / spam / off-topic | 24 |
| Comments from people | 184, by 158 accounts |

*Source: `output/tables/table1_comment_volume.csv`.*

**What it shows.** Commenting is rare: about 3 comments per 1,000 posts, and 99.7% of posts got none. That is far below the other kinds of engagement over the same posts (5,163 likes and 1,438 reposts). The low count is not a collection problem: the counts were refreshed nearly three weeks after collection ended, and they barely changed from what the collector recorded about a day after each post.

Comments also come from many different people: 158 people wrote 184 comments, so this is not a few regulars. Two accounts account for most of the automated comments:
- `boston-4castbot` quote-posted 11 Boston severe-thunderstorm alerts with no text. It is another weather bot.
- `advantage87` wrote 10 short, generic replies like "kalamazoo's a chilly one" and "seaweed forecast always gets tangled up". They look machine-generated, so I coded them as automated. That is a judgment call, worth checking.

---

## 2. What did people say?

Each comment was read and given one main category. The codebook is below; the assignments are in `comment_codes.csv`, and changing a code there and rerunning the script updates every table.

| Category | What goes in it | Example |
|---|---|---|
| Reaction to the weather | Feelings or plans about the weather itself | "Sweater weather!", "I want off this ride" |
| Humor / cultural reference | Jokes, wordplay, songs, memes | "gales? in november? this early?" |
| Relaying the alert or safety advice | Passing the alert on to followers, usually with local framing or advice | "Mind your plants, Pittsburgh! It'll get down into the mid-30s early Sunday morning." |
| Unusual weather / records | Comments on records, extremes or out-of-season weather | "93° in October wtf is going on" |
| Local observation | What the commenter is seeing where they are | "Foggy in McHenry county this morning 6:39am", "Had 2inches over night at the house" |
| About the product, account or NWS | Comments on the alert's wording, the account or the agency | "Appreciate the alt text 🫡", "Love this. A 5-minute heat advisory." |
| Question | Asking for information | "Are river levels expected to stay high enough to disrupt local roads before the weekend?" |
| Political | Party politics or government | "God is a democrat." |
| Minimal | Emoji, one word, a link, a hashtag, or no text | "👀", "nice" |
| Automated, spam or off-topic | Bots, templated replies, unrelated requests | "Hi Alerts, Can you support my children?🙏" |

### Table 2. Comment categories

| Category | Replies | Quote posts | Total | % of all | % of people's comments |
|---|---:|---:|---:|---:|---:|
| Reaction to the weather | 3 | 36 | 39 | 18.8 | 21.2 |
| Humor / cultural reference | 3 | 28 | 31 | 14.9 | 16.8 |
| Relaying the alert or safety advice | 2 | 27 | 29 | 13.9 | 15.8 |
| Unusual weather / records | 0 | 26 | 26 | 12.5 | 14.1 |
| Local observation | 5 | 9 | 14 | 6.7 | 7.6 |
| About the product, account or NWS | 1 | 6 | 7 | 3.4 | 3.8 |
| Political | 1 | 3 | 4 | 1.9 | 2.2 |
| Question | 1 | 1 | 2 | 1.0 | 1.1 |
| Minimal | 5 | 27 | 32 | 15.4 | 17.4 |
| Automated, spam or off-topic | 12 | 12 | 24 | 11.5 | – |

*Source: `output/tables/table2_comment_categories.csv`.*

![Comment categories](output/figures/fig1_comment_categories.png)

**What it shows.**
- **People talk about the weather, not to the account.** The four largest categories (reaction, humor, relaying, unusual weather) are 68% of people's comments. Only 2 comments ask a question, and only 7 are about the alert, account or NWS.
- **Quote posts spread the alerts.** 29 comments pass an alert on to the commenter's own followers, often adding local framing or advice ("Be careful if you're heading to the beach", "Local friends: Don't forget to bring in your garden hose"). Some of this comes from people who look like local weather sharers (`nowcowan` relayed 4 Los Angeles-area alerts) and what appears to be a local journalist (`cwilliams.ksl.com`).
- **Unusual weather draws comment.** 26 comments are about records or out-of-season weather, mostly October heat followed by sudden freezes ("From 85° to 🥶", "IT WAS 93F ON TUESDAY"). Nearly half of them (11 of 26) respond to climate reports and record-event reports (`table5_category_by_message_type.csv`).
- **Commenters act as ground truth.** 14 comments report what people saw where they are, a small amount of crowd-sourced confirmation of the alerts.
- **Replies are mostly noise.** 12 of the 33 readable replies are automated or off-topic, and 5 more are minimal. Quote posts carry most of the substantive comments.

---

## 3. Which posts drew comments?

### Table 3. Comments by message type

| Message type | Posts | Posts with a comment | Comments | Per 1,000 posts | Likes per 1,000 posts |
|---|---:|---:|---:|---:|---:|
| Warning / watch / advisory | 15,157 | 102 | 129 | 8.5 | 106.2 |
| Statement / short-term forecast | 3,167 | 13 | 13 | 4.1 | 84.3 |
| Alert update or cancellation | 4,692 | 19 | 19 | 4.0 | 73.1 |
| Storm report / public information | 2,332 | 8 | 8 | 3.4 | 65.2 |
| Climate / records summary | 16,901 | 35 | 35 | 2.1 | 74.0 |
| Outlook / situational awareness | 5,191 | 10 | 10 | 1.9 | 54.5 |
| Forecast discussion | 24,070 | 10 | 10 | 0.4 | 52.2 |

*Source: `output/tables/table3_comments_by_message_type.csv` (counts from Bluesky, including the unreadable replies). The 33 uncoded posts had no comments.*

![Comments by message type](output/figures/fig2_comments_by_message_type.png)

**What it shows.** New warnings, watches and advisories draw comments at about twice the rate of any other type: 8.5 per 1,000 posts, or 7.3 without the single most-commented post (Section 4). Forecast discussions are a third of all posts but draw almost no comments (0.4 per 1,000). The ranking for comments matches the ranking for likes: posts that announce a hazard get attention, and routine products don't.

**By hazard** (`table4_comments_by_hazard.csv`): heat (28 per 1,000 posts), tornado (20) and cold / frost / freeze (17) draw the most comments. Posts with no hazard draw 1.2 per 1,000. Most hazards have fewer than 10 comments in total, so treat these rates as rough.

---

## 4. Concentration and timing

- **One post drew 19 comments (8.5% of all comments):** DTW's Gale Warning for the Great Lakes on Nov 8, 2026. Its 18 quote posts are nearly all references to Gordon Lightfoot's "The Wreck of the Edmund Fitzgerald" ("the gales of November came early"), two days before the 51st anniversary of the sinking on Nov 10. The most-liked comment in the data is one of them: "gales? in november? this early?" got 295 likes. Earlier Lake Superior gale warnings from DLH and MQT drew the same reference.
- **Apart from that post, comments are spread thin:** no other post has more than 2 comments, and the top 10 posts hold 16.5% of all comments. 75 of the 122 accounts got at least one comment. The most-commented accounts are DTW (21), BOS (14, mostly the bot), SEA (13), LAX (10) and MKE (8). See `table6_most_commented_posts.csv` and `table7_comments_by_account.csv`.
- **Comments come right away:** the median comment came 12 minutes after the post, 77% within an hour and 98% within a day. People comment as alerts appear in their feeds, not later.
- **Comments get little reach of their own:** people's comments got 723 likes in total, a median of 1. Humor did best: 3 of the 5 most-liked comments are jokes.

---

## Limitations

- **Small numbers.** There are 208 readable comments. Percentages by category and rates by hazard rest on a few comments each and should be reported as descriptive, not tested for differences.
- **One coder, one code.** Each comment has one category, assigned by a single reader. Some comments fit two (a joke that also relays an alert); those got the category that seemed primary. A second coder working from the codebook on `comment_codes.csv` would allow an agreement check.
- **Unreadable replies.** 16 of the 49 counted replies could not be read and are missing from the categories, though they are included in the counts in Tables 1 and 3.
- **Unofficial accounts.** All 122 accounts are unofficial bots that repost NWS products. Comment behavior on official NWS accounts on other platforms may differ.
