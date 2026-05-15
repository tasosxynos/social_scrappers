# social_scrappers

No-API scrapers for Reddit posts and YouTube comments. No accounts required, no API keys needed.

All outputs land in `output_reddit/` and `output_yt/` with timestamped filenames so multiple runs don't overwrite each other. Reddit image posts are downloaded alongside their CSV.

---

## Reddit

Two-step pipeline: discover posts by keyword, then fetch their comments.

### Scripts

| Script | Purpose |
|---|---|
| `scrape_pilots_no_api.py` | Search subreddits for posts matching keywords → CSV (+ images) |
| `fetch_comments.py` | Fetch full comment threads for each post → JSON |

### Usage

**Step 1 — find posts:**

```bash
python scrape_pilots_no_api.py \
  --keywords salary shortage career union \
  --subreddits AirlinePilots flying aviation \
  --limit 25
# Output: output_reddit/reddit_<timestamp>.csv  (+ image files alongside)
```

**Step 2 — fetch comments:**

```bash
python fetch_comments.py --max-posts 50
# Input:  output_reddit/reddit_<latest>.csv  (defaults to newest)
# Output: output_reddit/reddit_<latest>.json
```

### CLI Reference

**`scrape_pilots_no_api.py`**

| Flag | Default | Description |
|---|---|---|
| `--keywords` | `industry salary union shortage` | Search keywords |
| `--subreddits` | `AirlinePilots flying aviation` | Subreddits to scan |
| `--limit` | `25` | Max posts per search |
| `--time-filter` | `year` | `hour`, `day`, `week`, `month`, `year`, `all` |
| `--no-images` | off | Skip image downloads |

**`fetch_comments.py`**

| Flag | Default | Description |
|---|---|---|
| `--input` | newest `reddit_*.csv` | CSV from the search step |
| `--output` | matches input timestamp | JSON output path |
| `--max-posts` | unlimited | Process at most N posts |

### Output

**`output_reddit/reddit_<timestamp>.csv`** — one row per post:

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
| `Image_File` | Filename of downloaded image (empty if none) |

**`output_reddit/<post_id>.{jpg,png,gif,webp}`** — raw image files for image posts.

**`output_reddit/reddit_<timestamp>.json`** — one object per post, with `meta`, `post_text`, `comments`.

---

## YouTube

Two-step pipeline: discover videos by keyword, then fetch comments + description per video.

### Scripts

| Script | Purpose |
|---|---|
| `search_yt.py` | Search YouTube for videos matching keywords → CSV (basic metadata) |
| `fetch_yt_comments.py` | Fetch comments + descriptions → JSON, enrich CSV with `description` |

### Usage

**Step 1 — find videos:**

```bash
python search_yt.py \
  --keywords "aviation salary" "pilot career" "airline shortage" \
  --max-videos 15
# Output: output_yt/youtube_<timestamp>.csv
```

**Step 2 — fetch comments + descriptions:**

```bash
python fetch_yt_comments.py --max-comments 100
# Input:  output_yt/youtube_<latest>.csv
# Output: output_yt/youtube_<latest>.json   (full comments)
#         output_yt/youtube_<latest>.csv    (rewritten: unique videos + description, no comment rows)
```

### CLI Reference

**`search_yt.py`**

| Flag | Default | Description |
|---|---|---|
| `--keywords` | required | One or more search terms |
| `--max-videos` | `10` | Max videos returned per keyword |
| `--output` | `output_yt/youtube_<timestamp>.csv` | Output CSV path |

**`fetch_yt_comments.py`**

| Flag | Default | Description |
|---|---|---|
| `--input` | newest `youtube_*.csv` | CSV from `search_yt.py` |
| `--max-comments` | `100` | Max comments fetched per video |
| `--min-length` | `0` | Drop comments shorter than N chars |
| `--min-score` | `0` | Drop comments with fewer than N likes |
| `--output-json` | matches input timestamp | JSON output path |

### Output

**`output_yt/youtube_<timestamp>.csv`** — one row per unique video, **with description, no comments**:

| Column | Description |
|---|---|
| `keyword` | Search term that found this video |
| `video_id` | YouTube video ID |
| `title` | Video title |
| `channel` | Channel name |
| `view_count` | View count |
| `like_count` | Like count |
| `upload_date` | Upload date (YYYYMMDD) |
| `url` | Full video URL |
| `description` | Full video description |

**`output_yt/youtube_<timestamp>.json`** — one object per video with `meta` (incl. `description`) and `comments` (full list of `{text, author, likes, timestamp, is_reply, parent_id}`).

---

## Batch runner

`batch_runs.py` replays the exact 5 + 5 keyword sets used to validate the scrapers, in one command.

```bash
python batch_runs.py                       # full pipeline (reddit + yt, all fetches)
python batch_runs.py --only reddit         # reddit side only
python batch_runs.py --only yt --no-fetch  # yt search runs only
python batch_runs.py --yt-parallel         # parallelize the 5 yt comment fetches
python batch_runs.py --max-posts 30        # cap each reddit fetch_comments run
```

The keyword sets are declared at the top of `batch_runs.py` — edit them there to change what gets scraped.

| Flag | Default | Description |
|---|---|---|
| `--only` | `both` | `reddit`, `yt`, or `both` |
| `--no-fetch` | off | Skip the comment-fetch step on both sides |
| `--reddit-limit` | `10` | Reddit posts per search |
| `--yt-max-videos` | `5` | YouTube videos per keyword |
| `--max-posts` | `50` | Cap each Reddit fetch_comments run (0 = no cap) |
| `--yt-max-comments` | `100` | YouTube comments per video |
| `--yt-parallel` | off | Run the 5 YouTube fetches concurrently |

---

## Install

```bash
pip install -r requirements.txt
```

## Notes

- Reddit: uses the public `.json` endpoint — no OAuth, no account. Same-IP rate limit (HTTP 429) makes the Reddit fetch loop best left serial.
- YouTube: uses `yt-dlp` in anonymous mode — no Google account, no cookies. The 5 fetches can be run in parallel safely.
- Both scripts use randomised delays between requests to avoid rate limiting.
