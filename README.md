# social_scrappers

No-API scrapers for Reddit posts and YouTube comments. No accounts required, no API keys needed.

---

## Reddit

Two-step pipeline: discover posts by keyword, then fetch their comments.

### Scripts

| Script | Purpose |
|---|---|
| `scrape_pilots_no_api.py` | Search subreddits for posts matching keywords → CSV |
| `fetch_comments.py` | Fetch full comment threads for each post → JSON |

### Usage

**Step 1 — find posts:**

Edit the config block at the top of `scrape_pilots_no_api.py`:

```python
target_subreddits = ["AirlinePilots", "flying", "aviation"]
search_queries    = ["industry", "salary", "union", "shortage", "career", "schedule"]
```

```bash
python scrape_pilots_no_api.py
# Output: pilot_data_no_api.csv
```

**Step 2 — fetch comments:**

```bash
python fetch_comments.py
# Input:  pilot_data_no_api.csv
# Output: pilot_conversations.json
```

### Output

**`pilot_data_no_api.csv`** — one row per post:

| Column | Description |
|---|---|
| `Subreddit` | Source subreddit |
| `Query` | Keyword that found this post |
| `Title` | Post title |
| `Post_Text` | First 500 chars of post body |
| `Score` | Upvote score |
| `Comments_Count` | Number of comments |
| `URL` | Full post URL |
| `Date` | Post date (YYYY-MM-DD) |

**`pilot_conversations.json`** — one object per post:

```json
{
  "meta": {
    "subreddit": "AirlinePilots",
    "title": "...",
    "url": "...",
    "score": 142,
    "date": "2024-11-03"
  },
  "post_text": "...",
  "comments": ["comment text", "reply text", "..."]
}
```

---

## YouTube

Two-step pipeline: discover videos by keyword, then fetch their comments and replies.

### Scripts

| Script | Purpose |
|---|---|
| `search_yt.py` | Search YouTube for videos matching keywords → CSV |
| `fetch_yt_comments.py` | Fetch comments + replies for each video → JSON + CSV |

### Usage

**Step 1 — find videos:**

```bash
python search_yt.py \
  --keywords "aviation salary" "pilot career" "airline shortage" \
  --max-videos 15 \
  --output yt_videos.csv
```

**Step 2 — fetch comments:**

```bash
python fetch_yt_comments.py \
  --input yt_videos.csv \
  --max-comments 200 \
  --min-length 30 \
  --min-score 2 \
  --output-json yt_comments.json \
  --output-csv yt_comments.csv
```

### CLI Reference

**`search_yt.py`**

| Flag | Default | Description |
|---|---|---|
| `--keywords` | required | One or more search terms |
| `--max-videos` | `10` | Max videos returned per keyword |
| `--output` | `yt_videos.csv` | Output CSV path |

**`fetch_yt_comments.py`**

| Flag | Default | Description |
|---|---|---|
| `--input` | `yt_videos.csv` | CSV from `search_yt.py` |
| `--max-comments` | `100` | Max comments fetched per video |
| `--min-length` | `0` | Drop comments shorter than N chars |
| `--min-score` | `0` | Drop comments with fewer than N likes |
| `--output-json` | `yt_comments.json` | JSON output path |
| `--output-csv` | `yt_comments.csv` | CSV output path |

### Output

**`yt_videos.csv`** — one row per video:

| Column | Description |
|---|---|
| `keyword` | Search term that found this video |
| `video_id` | YouTube video ID |
| `title` | Video title |
| `channel` | Channel name |
| `duration_s` | Duration in seconds |
| `view_count` | View count |
| `upload_date` | Upload date (YYYYMMDD) |
| `url` | Full video URL |

**`yt_comments.json`** — one object per video:

```json
{
  "meta": {
    "keyword": "aviation salary",
    "video_id": "abc123",
    "title": "...",
    "channel": "...",
    "view_count": 84200,
    "like_count": 3100,
    "upload_date": "20241015",
    "url": "https://www.youtube.com/watch?v=abc123"
  },
  "comments": [
    {
      "text": "...",
      "author": "...",
      "likes": 47,
      "timestamp": 1728950400,
      "is_reply": false,
      "parent_id": null
    }
  ]
}
```

**`yt_comments.csv`** — one row per comment with video metadata repeated.

---

## Install

```bash
pip install -r requirements.txt
```

## Notes

- Reddit: uses the public `.json` endpoint — no OAuth, no account.
- YouTube: uses `yt-dlp` in anonymous mode — no Google account, no cookies.
- Both scripts use randomised delays between requests to avoid rate limiting.
