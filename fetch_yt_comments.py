import argparse
import json
import sys
import time
import random

import yt_dlp
import pandas as pd


def parse_args():
    p = argparse.ArgumentParser(description="Fetch YouTube comments for videos found by search_yt.py")
    p.add_argument("--input", default="yt_videos.csv", help="Input CSV from search_yt.py")
    p.add_argument("--max-comments", type=int, default=100, help="Max comments per video (default: 100)")
    p.add_argument("--min-length", type=int, default=0, help="Min comment character length (default: 0)")
    p.add_argument("--min-score", type=int, default=0, help="Min comment likes (default: 0)")
    p.add_argument("--output-json", default="yt_comments.json", help="Output JSON (default: yt_comments.json)")
    p.add_argument("--output-csv", default="yt_comments.csv", help="Output CSV (default: yt_comments.csv)")
    return p.parse_args()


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

    try:
        df = pd.read_csv(args.input)
        print(f"Loaded {len(df)} videos from '{args.input}'")
    except FileNotFoundError:
        print(f"Error: '{args.input}' not found. Run search_yt.py first.")
        sys.exit(1)

    all_data = []
    csv_rows = []

    for i, row in df.iterrows():
        url = str(row["url"])
        title_preview = str(row.get("title", ""))[:50]
        print(f"[{i+1}/{len(df)}] Fetching: {title_preview}...")

        try:
            info = fetch_video_info(url, args.max_comments)
            raw_comments = info.get("comments") or []

            if not raw_comments:
                print("  No comments found (disabled or unavailable)")

            comments = filter_comments(raw_comments, args.min_length, args.min_score)

            meta = {
                "keyword": row.get("keyword", ""),
                "video_id": row.get("video_id", ""),
                "title": info.get("title") or row.get("title", ""),
                "channel": info.get("channel") or row.get("channel", ""),
                "view_count": info.get("view_count") or row.get("view_count"),
                "like_count": info.get("like_count"),
                "upload_date": info.get("upload_date") or row.get("upload_date", ""),
                "url": url,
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

            for c in comment_objects:
                csv_rows.append({**meta, **c})

            print(f"  {len(comment_objects)} comments kept (filtered from {len(raw_comments)} raw)")
            time.sleep(random.uniform(3, 7))

        except Exception as e:
            print(f"  Error: {e}")

    with open(args.output_json, "w", encoding="utf-8") as f:
        json.dump(all_data, f, indent=4, ensure_ascii=False)

    if csv_rows:
        pd.DataFrame(csv_rows).to_csv(args.output_csv, index=False)

    total = sum(len(d["comments"]) for d in all_data)
    print(f"\nDone! {len(all_data)} videos, {total} total comments.")
    print(f"JSON: {args.output_json}")
    print(f"CSV:  {args.output_csv}")


if __name__ == "__main__":
    main()
