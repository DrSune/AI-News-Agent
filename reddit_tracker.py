"""
reddit_tracker.py – Reddit sentiment tracking via PRAW.
Monitors r/MachineLearning and r/LocalLLaMA for mentions of key AI models.
"""

import logging
from typing import Optional

import praw
from praw.exceptions import PRAWException

from config import (
    REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET, REDDIT_USER_AGENT,
    TRACKED_SUBREDDITS, TRACKED_KEYWORDS, MIN_UPVOTES,
)

log = logging.getLogger(__name__)


def _get_reddit() -> Optional[praw.Reddit]:
    """Create a PRAW Reddit instance (read-only)."""
    if not REDDIT_CLIENT_ID or not REDDIT_CLIENT_SECRET:
        log.warning("Reddit credentials not configured – skipping")
        return None
    try:
        return praw.Reddit(
            client_id=REDDIT_CLIENT_ID,
            client_secret=REDDIT_CLIENT_SECRET,
            user_agent=REDDIT_USER_AGENT,
        )
    except PRAWException as e:
        log.error("Failed to create Reddit instance: %s", e)
        return None


def fetch_reddit_posts() -> list[dict]:
    """
    Search tracked subreddits for tracked keywords.
    Returns posts with ≥MIN_UPVOTES, deduplicated by post ID.
    """
    reddit = _get_reddit()
    if not reddit:
        return []

    posts = []
    seen_ids = set()

    for sub_name in TRACKED_SUBREDDITS:
        try:
            subreddit = reddit.subreddit(sub_name)
        except Exception as e:
            log.warning("Cannot access r/%s: %s", sub_name, e)
            continue

        for keyword in TRACKED_KEYWORDS:
            try:
                # Search recent posts (hot + new, last week)
                results = subreddit.search(
                    keyword, sort="hot", time_filter="week", limit=25
                )
                for post in results:
                    if post.score < MIN_UPVOTES:
                        continue
                    if post.id in seen_ids:
                        continue
                    seen_ids.add(post.id)

                    posts.append({
                        "post_id": post.id,
                        "subreddit": sub_name,
                        "title": post.title,
                        "score": post.score,
                        "num_comments": post.num_comments,
                        "url": f"https://reddit.com{post.permalink}",
                        "keyword": keyword,
                    })
            except PRAWException as e:
                log.warning("Reddit search failed for '%s' in r/%s: %s",
                            keyword, sub_name, e)
            except Exception as e:
                log.warning("Reddit search error for '%s' in r/%s: %s",
                            keyword, sub_name, e)

    # Sort by score descending
    posts.sort(key=lambda p: p["score"], reverse=True)
    log.info("Reddit tracker: found %d posts (≥%d upvotes)",
             len(posts), MIN_UPVOTES)
    return posts
