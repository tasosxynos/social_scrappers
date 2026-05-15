"""Batch runner for the 5 Reddit + 5 YouTube scrape sessions.

Replays the exact keyword sets used to validate the scrapers. By default it
runs both the discovery scripts and their matching fetch scripts.

Usage examples:
    python batch_runs.py                       # full pipeline (reddit + yt)
    python batch_runs.py --only reddit         # reddit side only
    python batch_runs.py --only yt --no-fetch  # yt search runs only
    python batch_runs.py --yt-parallel         # run yt comment fetches in parallel
    python batch_runs.py --max-posts 30        # cap reddit fetch_comments scope
"""

import argparse
import glob
import os
import subprocess
import sys
import time


REDDIT_KEYWORD_SETS = [
    ["salary", "shortage", "career", "union"],
    ["training", "checkride", "simulator", "type rating"],
    ["lifestyle", "schedule", "commute", "fatigue"],
    ["regionals", "majors", "interview", "hiring"],
    ["autopilot", "boeing", "airbus", "weather"],
]

YT_KEYWORD_SETS = [
    ["pilot salary", "airline career", "flight school", "pilot shortage"],
    ["boeing 737", "airbus a320", "pilot training", "checkride"],
    ["aviation industry", "pilot life", "airline pilot", "commercial pilot"],
    ["private pilot license", "flight simulator", "type rating", "pilot interview"],
    ["regional airline", "major airline", "pilot pay", "captain upgrade"],
]

REDDIT_DIR = "output_reddit"
YT_DIR = "output_yt"


def parse_args():
    p = argparse.ArgumentParser(description="Batch runner for the 5 Reddit + 5 YouTube sessions")
    p.add_argument("--only", choices=["reddit", "yt", "both"], default="both",
                   help="Which side to run (default: both)")
    p.add_argument("--no-fetch", action="store_true",
                   help="Skip the comment-fetch step on both sides")
    p.add_argument("--reddit-limit", type=int, default=10,
                   help="Reddit posts per search (default: 10)")
    p.add_argument("--yt-max-videos", type=int, default=5,
                   help="YouTube videos per keyword (default: 5)")
    p.add_argument("--max-posts", type=int, default=50,
                   help="Cap each Reddit fetch_comments run at N posts (default: 50; 0 = no cap)")
    p.add_argument("--yt-max-comments", type=int, default=100,
                   help="YouTube comments per video (default: 100)")
    p.add_argument("--yt-parallel", action="store_true",
                   help="Run the 5 YouTube comment fetches in parallel instead of serially")
    return p.parse_args()


def run(cmd, log_path=None, background=False):
    print(">>>", " ".join(cmd))
    if log_path:
        f = open(log_path, "w")
        proc = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT)
        if background:
            return proc, f
        proc.wait()
        f.close()
        return proc, None
    return subprocess.run(cmd, check=False), None


def newest_csv(folder, prefix):
    files = sorted(glob.glob(os.path.join(folder, f"{prefix}_*.csv")))
    return files[-1] if files else None


def run_reddit(args):
    before = set(glob.glob(os.path.join(REDDIT_DIR, "reddit_*.csv")))

    for i, kws in enumerate(REDDIT_KEYWORD_SETS, 1):
        print(f"\n=== Reddit search {i}/5 — keywords: {kws} ===")
        run([sys.executable, "scrape_pilots_no_api.py",
             "--keywords", *kws,
             "--limit", str(args.reddit_limit)])
        time.sleep(3)

    if args.no_fetch:
        return

    after = sorted(set(glob.glob(os.path.join(REDDIT_DIR, "reddit_*.csv"))) - before)
    print(f"\nRunning fetch_comments on {len(after)} new CSVs (serial, --max-posts={args.max_posts})...")
    for csv_path in after:
        cmd = [sys.executable, "fetch_comments.py", "--input", csv_path]
        if args.max_posts:
            cmd += ["--max-posts", str(args.max_posts)]
        run(cmd)


def run_yt(args):
    before = set(glob.glob(os.path.join(YT_DIR, "youtube_*.csv")))

    for i, kws in enumerate(YT_KEYWORD_SETS, 1):
        print(f"\n=== YouTube search {i}/5 — keywords: {kws} ===")
        run([sys.executable, "search_yt.py",
             "--keywords", *kws,
             "--max-videos", str(args.yt_max_videos)])
        time.sleep(2)

    if args.no_fetch:
        return

    after = sorted(set(glob.glob(os.path.join(YT_DIR, "youtube_*.csv"))) - before)
    print(f"\nRunning fetch_yt_comments on {len(after)} new CSVs "
          f"({'parallel' if args.yt_parallel else 'serial'}, --max-comments={args.yt_max_comments})...")

    if args.yt_parallel:
        procs = []
        for csv_path in after:
            cmd = [sys.executable, "fetch_yt_comments.py",
                   "--input", csv_path,
                   "--max-comments", str(args.yt_max_comments)]
            log_path = csv_path.replace(".csv", ".log")
            proc, fh = run(cmd, log_path=log_path, background=True)
            procs.append((proc, fh, log_path))
        for proc, fh, log_path in procs:
            proc.wait()
            if fh:
                fh.close()
            print(f"  done: {log_path}")
    else:
        for csv_path in after:
            run([sys.executable, "fetch_yt_comments.py",
                 "--input", csv_path,
                 "--max-comments", str(args.yt_max_comments)])


def main():
    args = parse_args()
    os.makedirs(REDDIT_DIR, exist_ok=True)
    os.makedirs(YT_DIR, exist_ok=True)

    if args.only in ("reddit", "both"):
        run_reddit(args)
    if args.only in ("yt", "both"):
        run_yt(args)

    print("\nBatch complete.")


if __name__ == "__main__":
    main()
