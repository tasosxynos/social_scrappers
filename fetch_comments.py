import argparse
import glob
import json
import os
import time
import random

import pandas as pd
import requests


OUTPUT_DIR = "output_reddit"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}


def parse_args():
    p = argparse.ArgumentParser(description="Fetch comments for posts discovered by scrape_pilots_no_api.py")
    p.add_argument("--input", default=None,
                   help="Input CSV (defaults to newest reddit_*.csv in output_reddit/)")
    p.add_argument("--output", default=None,
                   help="Output JSON (defaults to matching reddit_<timestamp>.json)")
    p.add_argument("--max-posts", type=int, default=None,
                   help="Limit number of posts to process")
    return p.parse_args()


def newest_input():
    candidates = sorted(glob.glob(os.path.join(OUTPUT_DIR, "reddit_*.csv")))
    if not candidates:
        return None
    return candidates[-1]


def extract_comments(comment_list):
    texts = []
    for item in comment_list:
        if 'data' in item and 'body' in item['data']:
            texts.append(item['data']['body'])
            replies = item['data'].get('replies', "")
            if replies and isinstance(replies, dict):
                children = replies.get('data', {}).get('children', [])
                texts.extend(extract_comments(children))
    return texts


def main():
    args = parse_args()
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    input_csv = args.input or newest_input()
    if not input_csv or not os.path.exists(input_csv):
        print(f"Error: no input CSV found. Run scrape_pilots_no_api.py first.")
        return

    if args.output:
        output_json = args.output
    else:
        base = os.path.basename(input_csv).replace(".csv", ".json")
        output_json = os.path.join(OUTPUT_DIR, base)

    df = pd.read_csv(input_csv)
    if args.max_posts:
        df = df.head(args.max_posts)
    print(f"Loaded {len(df)} posts from {input_csv}")

    all_data = []
    print("Starting comment extraction (Press Ctrl+C to stop early)...")

    for index, row in df.iterrows():
        original_url = row['URL']
        clean_url = original_url.rstrip("/") + ".json"

        title_preview = str(row['Title'])[:40] if pd.notna(row['Title']) else ""
        print(f"[{index + 1}/{len(df)}] Fetching: {title_preview}...")

        try:
            response = requests.get(clean_url, headers=HEADERS, timeout=20)

            if response.status_code == 429:
                print("  ! Rate limit hit. Sleeping for 30 seconds...")
                time.sleep(30)
                response = requests.get(clean_url, headers=HEADERS, timeout=20)

            if response.status_code != 200:
                print(f"  ! Failed (Status: {response.status_code})")
                continue

            json_data = response.json()

            if len(json_data) > 1:
                comment_tree = json_data[1]['data']['children']
                extracted_comments = extract_comments(comment_tree)
            else:
                extracted_comments = []

            post_object = {
                "meta": {
                    "subreddit": row['Subreddit'],
                    "title": row['Title'],
                    "url": original_url,
                    "score": int(row['Score']) if pd.notna(row['Score']) else 0,
                    "date": row['Date'],
                    "image_file": row.get('Image_File', "") if pd.notna(row.get('Image_File', "")) else "",
                },
                "post_text": row['Post_Text'] if pd.notna(row['Post_Text']) else "",
                "comments": extracted_comments,
            }

            all_data.append(post_object)
            time.sleep(random.randint(2, 6))

        except Exception as e:
            print(f"  ! Error parsing {original_url}: {e}")

    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(all_data, f, indent=4, ensure_ascii=False)

    print(f"\nDone! Scraped comments for {len(all_data)} posts.")
    print(f"Data saved to: {output_json}")


if __name__ == "__main__":
    main()
