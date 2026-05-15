import argparse
import glob
import json
import os
import sys
import time
import random

import yt_dlp
import pandas as pd


OUTPUT_DIR = "output_yt"


def parse_args():
    p = argparse.ArgumentParser(description="Fetch YouTube comments + descriptions for videos found by search_yt.py")
    p.add_argument("--input", default=None,
                   help="Input CSV from search_yt.py (defaults to newest youtube_*.csv in output_yt/)")
    p.add_argument("--max-comments", type=int, default=100, help="Max comments per video (default: 100)")
    p.add_argument("--min-length", type=int, default=0, help="Min comment character length (default: 0)")
    p.add_argument("--min-score", type=int, default=0, help="Min comment likes (default: 0)")
    p.add_argument("--output-json", default=None,
                   help="Output JSON (defaults to matching youtube_<timestamp>.json)")
    return p.parse_args()


def newest_input():
    candidates = sorted(glob.glob(os.path.join(OUTPUT_DIR, "youtube_*.csv")))
    if not candidates:
        return None
    return candidates[-1]


def fetch_video_info(url, max_comments):
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "getcomments": True,
        "extractor_args": {
            "youtube": {
                "max_comments": [str(max_comments)],
                "comment_sort": ["top"],
            }
        },
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        return ydl.extract_info(url, download=False)


def filter_comments(comments, min_length, min_score):
    out = []
    for c in comments:
        text = c.get("text") or ""
        likes = c.get("like_count") or 0
        if len(text) >= min_length and likes >= min_score:
            out.append(c)
    return out


def main():
    args = parse_args()
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    input_csv = args.input or newest_input()
    if not input_csv or not os.path.exists(input_csv):
        print("Error: no input CSV found. Run search_yt.py first.")
        sys.exit(1)

    if args.output_json:
        output_json = args.output_json
    else:
        base = os.path.basename(input_csv).replace(".csv", ".json")
        output_json = os.path.join(OUTPUT_DIR, base)

    df = pd.read_csv(input_csv)
    df.drop_duplicates(subset="video_id", keep="first", inplace=True)
    print(f"Loaded {len(df)} unique videos from '{input_csv}'")

    all_data = []
    video_rows = []

    for i, row in df.iterrows():
        url = str(row["url"])
        title_preview = str(row.get("title", ""))[:50]
        print(f"[{i+1}/{len(df)}] Fetching: {title_preview}...")

        description = ""
        try:
            info = fetch_video_info(url, args.max_comments)
            raw_comments = info.get("comments") or []

            if not raw_comments:
                print("  No comments found (disabled or unavailable)")

            comments = filter_comments(raw_comments, args.min_length, args.min_score)
            description = info.get("description") or ""

            meta = {
                "keyword": row.get("keyword", ""),
                "video_id": row.get("video_id", ""),
                "title": info.get("title") or row.get("title", ""),
                "channel": info.get("channel") or row.get("channel", ""),
                "view_count": info.get("view_count") or row.get("view_count"),
                "like_count": info.get("like_count"),
                "upload_date": info.get("upload_date") or row.get("upload_date", ""),
                "url": url,
                "description": description,
            }

            comment_objects = [
                {
                    "text": c.get("text", ""),
                    "author": c.get("author", ""),
                    "likes": c.get("like_count") or 0,
                    "timestamp": c.get("timestamp"),
                    "is_reply": c.get("parent") != "root",
                    "parent_id": c.get("parent") if c.get("parent") != "root" else None,
                }
                for c in comments
            ]

            all_data.append({"meta": meta, "comments": comment_objects})
            video_rows.append(meta)

            print(f"  {len(comment_objects)} comments kept (filtered from {len(raw_comments)} raw)")
            time.sleep(random.uniform(3, 7))

        except Exception as e:
            print(f"  Error: {e}")

    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(all_data, f, indent=4, ensure_ascii=False)

    if video_rows:
        videos_df = pd.DataFrame(video_rows).drop_duplicates(subset="video_id", keep="first")
        videos_df.to_csv(input_csv, index=False)

    total = sum(len(d["comments"]) for d in all_data)
    print(f"\nDone! {len(all_data)} videos, {total} total comments.")
    print(f"JSON:  {output_json}")
    print(f"CSV:   {input_csv} (unique videos + description, no comments)")


if __name__ == "__main__":
    main()
