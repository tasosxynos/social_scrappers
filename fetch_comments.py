import pandas as pd
import requests
import json
import time
import random

# --- CONFIGURATION ---
INPUT_CSV = "pilot_data_no_api.csv"
OUTPUT_JSON = "pilot_conversations.json"

# User-Agent must mimic a real browser
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}

def extract_comments(comment_list):
    """
    Recursively extracts text from a nested list of comments.
    """
    texts = []
    for item in comment_list:
        # data -> children -> data -> body
        if 'data' in item and 'body' in item['data']:
            texts.append(item['data']['body'])
            
            # If there are replies to this comment, fetch them too (optional)
            # Reddit nests replies under "replies" -> "data" -> "children"
            replies = item['data'].get('replies', "")
            if replies and isinstance(replies, dict):
                children = replies.get('data', {}).get('children', [])
                texts.extend(extract_comments(children))
    return texts

# 1. Load the posts we found in the previous step
try:
    df = pd.read_csv(INPUT_CSV)
    print(f"Loaded {len(df)} posts from {INPUT_CSV}")
except FileNotFoundError:
    print(f"Error: Could not find {INPUT_CSV}. Run the first script again.")
    exit()

all_data = []

# 2. Iterate through each URL
print("Starting comment extraction (Press Ctrl+C to stop early)...")

for index, row in df.iterrows():
    original_url = row['URL']
    # Ensure URL ends with trailing slash before adding .json
    clean_url = original_url.rstrip("/") + ".json"
    
    print(f"[{index + 1}/{len(df)}] Fetching: {row['Title'][:40]}...")

    try:
        response = requests.get(clean_url, headers=HEADERS)
        
        # Handle Rate Limiting
        if response.status_code == 429:
            print("  ! Rate limit hit. Sleeping for 30 seconds...")
            time.sleep(30)
            # Retry once
            response = requests.get(clean_url, headers=HEADERS)

        if response.status_code != 200:
            print(f"  ! Failed (Status: {response.status_code})")
            continue

        json_data = response.json()
        
        # Reddit JSON structure:
        # [0] -> The Post details
        # [1] -> The Comments
        if len(json_data) > 1:
            comment_tree = json_data[1]['data']['children']
            extracted_comments = extract_comments(comment_tree)
        else:
            extracted_comments = []

        # Structure the final data object
        post_object = {
            "meta": {
                "subreddit": row['Subreddit'],
                "title": row['Title'],
                "url": original_url,
                "score": int(row['Score']) if pd.notna(row['Score']) else 0,
                "date": row['Date']
            },
            "post_text": row['Post_Text'],
            "comments": extracted_comments # List of strings
        }
        
        all_data.append(post_object)

        # IMPORTANT: Random sleep to act like a human
        time.sleep(random.randint(2, 6))

    except Exception as e:
        print(f"  ! Error parsing {original_url}: {e}")

# 3. Save to JSON
with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
    json.dump(all_data, f, indent=4, ensure_ascii=False)

print(f"\nDone! Scraped comments for {len(all_data)} posts.")
print(f"Data saved to: {OUTPUT_JSON}")
