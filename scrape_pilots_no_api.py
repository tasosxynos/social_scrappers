import argparse
import os
import time
import random
from urllib.parse import urlparse

import requests
import pandas as pd


OUTPUT_DIR = "output_reddit"
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".gif", ".webp")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}


def parse_args():
    p = argparse.ArgumentParser(description="Search Reddit for posts by keyword (no API key)")
    p.add_argument("--keywords", nargs="+",
                   default=["industry", "salary", "union", "shortage"],
                   help="Search keywords")
    p.add_argument("--subreddits", nargs="+",
                   default=["AirlinePilots", "flying", "aviation"],
                   help="Subreddits to search")
    p.add_argument("--limit", type=int, default=25,
                   help="Max posts per search (default: 25)")
    p.add_argument("--time-filter", default="year",
                   help="Reddit time filter: hour, day, week, month, year, all (default: year)")
    p.add_argument("--no-images", action="store_true",
                   help="Skip image downloads")
    return p.parse_args()


def is_image_post(post_data):
    if post_data.get("post_hint") == "image":
        return True
    url = post_data.get("url_overridden_by_dest") or post_data.get("url") or ""
    return url.lower().split("?")[0].endswith(IMAGE_EXTS)


def download_image(post_data, dest_dir):
    url = post_data.get("url_overridden_by_dest") or post_data.get("url")
    if not url:
        return None
    parsed = urlparse(url)
    ext = os.path.splitext(parsed.path)[1].lower().split("?")[0]
    if ext not in IMAGE_EXTS:
        ext = ".jpg"
    post_id = post_data.get("id") or str(abs(hash(url)))
    fname = f"{post_id}{ext}"
    fpath = os.path.join(dest_dir, fname)
    try:
        r = requests.get(url, headers=HEADERS, timeout=15, stream=True)
        if r.status_code != 200:
            return None
        with open(fpath, "wb") as f:
            for chunk in r.iter_content(8192):
                f.write(chunk)
        return fname
    except Exception as e:
        print(f"    ! Image download failed for {url}: {e}")
        return None


def main():
    args = parse_args()
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    timestamp = time.strftime("%Y%m%d_%H%M%S")
    csv_path = os.path.join(OUTPUT_DIR, f"reddit_{timestamp}.csv")

    data_list = []
    print("Starting scrape (No API Key Mode)...")

    for sub_name in args.subreddits:
        print(f"Scanning r/{sub_name}...")

        for query in args.keywords:
            print(f"  - Searching for '{query}'...")
            url = (f"https://www.reddit.com/r/{sub_name}/search.json"
                   f"?q={query}&restrict_sr=1&sort=relevance"
                   f"&t={args.time_filter}&limit={args.limit}")

            try:
                response = requests.get(url, headers=HEADERS, timeout=15)

                if response.status_code == 429:
                    print("    ! Rate limited. Sleeping for 10 seconds...")
                    time.sleep(10)
                    continue

                if response.status_code != 200:
                    print(f"    ! Error {response.status_code}: {response.reason}")
                    continue

                json_data = response.json()
                posts = json_data.get("data", {}).get("children", [])

                for post in posts:
                    post_data = post.get("data", {})

                    image_file = None
                    if not args.no_images and is_image_post(post_data):
                        image_file = download_image(post_data, OUTPUT_DIR)
                        if image_file:
                            print(f"    + saved image {image_file}")

                    data_list.append({
                        "Subreddit": sub_name,
                        "Query": query,
                        "Title": post_data.get("title"),
                        "Post_Text": post_data.get("selftext", "")[:500],
                        "Score": post_data.get("score"),
                        "Comments_Count": post_data.get("num_comments"),
                        "URL": f"https://www.reddit.com{post_data.get('permalink')}",
                        "Date": time.strftime('%Y-%m-%d', time.localtime(post_data.get("created_utc", 0))),
                        "Image_File": image_file or "",
                    })

                time.sleep(random.randint(2, 5))

            except Exception as e:
                print(f"    ! Failed to fetch: {e}")

    if data_list:
        df = pd.DataFrame(data_list)
        df.to_csv(csv_path, index=False)
        print(f"\nSuccess! Scraped {len(df)} posts. Saved to '{csv_path}'.")
    else:
        print("\nNo data found. Try changing your search terms or subreddits.")


if __name__ == "__main__":
    main()
