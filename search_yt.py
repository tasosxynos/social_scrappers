import argparse
import os
import sys
import time
import random

import yt_dlp
import pandas as pd


OUTPUT_DIR = "output_yt"


def parse_args():
    p = argparse.ArgumentParser(description="Search YouTube for videos by keyword")
    p.add_argument("--keywords", nargs="+", required=True, help="Search keywords")
    p.add_argument("--max-videos", type=int, default=10, help="Max videos per keyword (default: 10)")
    p.add_argument("--output", default=None,
                   help="Output CSV (defaults to output_yt/youtube_<timestamp>.csv)")
    return p.parse_args()


def search_videos(keyword, max_videos):
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": True,
        "skip_download": True,
    }
    results = []
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        try:
            info = ydl.extract_info(f"ytsearch{max_videos}:{keyword}", download=False)
            for entry in info.get("entries") or []:
                if not entry or not entry.get("id"):
                    continue
                results.append({
                    "keyword": keyword,
                    "video_id": entry.get("id"),
                    "title": entry.get("title", ""),
                    "channel": entry.get("channel") or entry.get("uploader", ""),
                    "duration_s": entry.get("duration"),
                    "view_count": entry.get("view_count"),
                    "upload_date": entry.get("upload_date", ""),
                    "url": f"https://www.youtube.com/watch?v={entry.get('id')}",
                })
        except Exception as e:
            print(f"  Error searching '{keyword}': {e}")
    return results


def main():
    args = parse_args()
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    timestamp = time.strftime("%Y%m%d_%H%M%S")
    output = args.output or os.path.join(OUTPUT_DIR, f"youtube_{timestamp}.csv")

    all_results = []
    for kw in args.keywords:
        print(f"Searching: '{kw}'...")
        results = search_videos(kw, args.max_videos)
        all_results.extend(results)
        print(f"  Found {len(results)} videos")
        time.sleep(random.uniform(2, 5))

    if not all_results:
        print("No results found.")
        sys.exit(1)

    df = pd.DataFrame(all_results)
    before = len(df)
    df.drop_duplicates(subset="video_id", keep="first", inplace=True)
    dupes = before - len(df)
    if dupes:
        print(f"  Dropped {dupes} duplicate video(s) across keywords")

    df.to_csv(output, index=False)
    print(f"\nSaved {len(df)} unique videos to '{output}'")


if __name__ == "__main__":
    main()
