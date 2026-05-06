import requests
import pandas as pd
import time
import random

# --- CONFIGURATION ---
# Target specific subreddits
target_subreddits = ["AirlinePilots", "flying", "aviation"]

# Keywords to search
search_queries = ["industry", "salary", "union", "shortage", "career", "schedule"]

# User-Agent is CRITICAL. We must look like a browser or a unique script.
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}

data_list = []

print("Starting scrape (No API Key Mode)...")

for sub_name in target_subreddits:
    print(f"Scanning r/{sub_name}...")
    
    for query in search_queries:
        print(f"  - Searching for '{query}'...")
        
        # Construct the Search JSON URL
        # We limit to 25 posts per search to stay safe
        url = f"https://www.reddit.com/r/{sub_name}/search.json?q={query}&restrict_sr=1&sort=relevance&t=year&limit=25"
        
        try:
            response = requests.get(url, headers=HEADERS)
            
            # Handle "Too Many Requests" (Rate Limiting)
            if response.status_code == 429:
                print("    ! Rate limited. Sleeping for 10 seconds...")
                time.sleep(10)
                continue
            
            if response.status_code != 200:
                print(f"    ! Error {response.status_code}: {response.reason}")
                continue
            
            # Parse JSON Data
            json_data = response.json()
            posts = json_data.get("data", {}).get("children", [])
            
            for post in posts:
                post_data = post.get("data", {})
                
                data_list.append({
                    "Subreddit": sub_name,
                    "Query": query,
                    "Title": post_data.get("title"),
                    "Post_Text": post_data.get("selftext", "")[:500],
                    "Score": post_data.get("score"),
                    "Comments_Count": post_data.get("num_comments"),
                    "URL": f"https://www.reddit.com{post_data.get('permalink')}",
                    "Date": time.strftime('%Y-%m-%d', time.localtime(post_data.get("created_utc", 0)))
                })
            
            # Sleep randomly between 2-5 seconds to avoid IP ban
            time.sleep(random.randint(2, 5))
            
        except Exception as e:
            print(f"    ! Failed to fetch: {e}")

# Save to CSV
if data_list:
    df = pd.DataFrame(data_list)
    df.to_csv("pilot_data_no_api.csv", index=False)
    print(f"\nSuccess! Scraped {len(df)} posts. Saved to 'pilot_data_no_api.csv'.")
else:
    print("\nNo data found. Try changing your search terms or subreddits.")
