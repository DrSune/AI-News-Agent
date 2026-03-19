"""
scrapers.py – Blog scrapers for AI company news.
Monitors LMSYS, OpenAI, Anthropic, and Google AI blogs for new posts.
"""

import logging
import re
from datetime import datetime
from typing import Optional

import requests
from bs4 import BeautifulSoup
import feedparser

from config import (
    BLOG_SOURCES, GOOGLE_BLOG_RSS, REQUEST_TIMEOUT, MAX_BLOG_SUMMARY_CHARS,
)

log = logging.getLogger(__name__)

# ── Shared helpers ─────────────────────────────────────────────────────────

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux aarch64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}


def _clean_text(text: str) -> str:
    """Collapse whitespace and strip."""
    return re.sub(r"\s+", " ", text).strip()


def _fetch(url: str) -> Optional[str]:
    """GET a URL and return HTML text, or None on error."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        return resp.text
    except Exception as e:
        log.warning("Failed to fetch %s: %s", url, e)
        return None


def _get_body_text(url: str) -> str:
    """Fetch a blog post page and extract body text (first N chars)."""
    html = _fetch(url)
    if not html:
        return ""
    soup = BeautifulSoup(html, "html.parser")
    # Remove nav, footer, scripts
    for tag in soup(["nav", "footer", "script", "style", "header"]):
        tag.decompose()
    text = _clean_text(soup.get_text(separator=" "))
    return text[:MAX_BLOG_SUMMARY_CHARS]


# ── LMSYS Blog ─────────────────────────────────────────────────────────────

def scrape_lmsys_blog() -> list[dict]:
    """Scrape blog posts from lmsys.org/blog."""
    url = BLOG_SOURCES["lmsys"]
    html = _fetch(url)
    if not html:
        return []

    soup = BeautifulSoup(html, "html.parser")
    posts = []

    # LMSYS blog typically lists posts as links in a post list / article cards
    for link in soup.find_all("a", href=True):
        href = link["href"]
        # Blog post links typically contain /blog/ and a date or slug
        if "/blog/" not in href or href.rstrip("/") == url.rstrip("/"):
            continue
        title = _clean_text(link.get_text())
        if not title or len(title) < 5:
            continue

        # Normalise URL
        if href.startswith("/"):
            href = "https://lmsys.org" + href
        elif not href.startswith("http"):
            href = "https://lmsys.org/" + href

        # Avoid duplicates within this scrape
        if any(p["url"] == href for p in posts):
            continue

        posts.append({
            "source": "lmsys",
            "url": href,
            "title": title,
            "summary": "",
            "body_text": "",
            "published": "",
        })

    # Fetch body text for the first few new posts (limit to avoid slowness)
    for p in posts[:5]:
        p["body_text"] = _get_body_text(p["url"])
        if not p["summary"]:
            p["summary"] = p["body_text"][:200]

    log.info("LMSYS blog: found %d posts", len(posts))
    return posts


# ── OpenAI News ────────────────────────────────────────────────────────────

def scrape_openai_news() -> list[dict]:
    """Scrape news posts from openai.com/news."""
    url = BLOG_SOURCES["openai"]
    html = _fetch(url)
    if not html:
        return []

    soup = BeautifulSoup(html, "html.parser")
    posts = []

    # OpenAI news page uses cards/links. Look for article-like elements.
    for card in soup.find_all("a", href=True):
        href = card["href"]
        # Filter for actual news article links
        if not href.startswith("/index/") and not href.startswith("/news/"):
            continue

        title = _clean_text(card.get_text())
        if not title or len(title) < 5:
            continue

        full_url = "https://openai.com" + href if href.startswith("/") else href

        if any(p["url"] == full_url for p in posts):
            continue

        # Look for a date near the card
        date_el = card.find(string=re.compile(r"\d{4}|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"))
        published = _clean_text(date_el) if date_el else ""

        posts.append({
            "source": "openai",
            "url": full_url,
            "title": title[:200],
            "summary": "",
            "body_text": "",
            "published": published,
        })

    for p in posts[:5]:
        p["body_text"] = _get_body_text(p["url"])
        if not p["summary"]:
            p["summary"] = p["body_text"][:200]

    log.info("OpenAI news: found %d posts", len(posts))
    return posts


# ── Anthropic News ─────────────────────────────────────────────────────────

def scrape_anthropic_news() -> list[dict]:
    """Scrape news posts from anthropic.com/news."""
    url = BLOG_SOURCES["anthropic"]
    html = _fetch(url)
    if not html:
        return []

    soup = BeautifulSoup(html, "html.parser")
    posts = []

    for card in soup.find_all("a", href=True):
        href = card["href"]
        if "/news/" not in href or href.rstrip("/") == url.rstrip("/"):
            continue

        title = _clean_text(card.get_text())
        if not title or len(title) < 5:
            continue

        full_url = href
        if href.startswith("/"):
            full_url = "https://anthropic.com" + href

        if any(p["url"] == full_url for p in posts):
            continue

        posts.append({
            "source": "anthropic",
            "url": full_url,
            "title": title[:200],
            "summary": "",
            "body_text": "",
            "published": "",
        })

    for p in posts[:5]:
        p["body_text"] = _get_body_text(p["url"])
        if not p["summary"]:
            p["summary"] = p["body_text"][:200]

    log.info("Anthropic news: found %d posts", len(posts))
    return posts


# ── Google AI Blog ─────────────────────────────────────────────────────────

def scrape_google_blog() -> list[dict]:
    """Parse Google AI blog via RSS feed."""
    try:
        feed = feedparser.parse(GOOGLE_BLOG_RSS)
    except Exception as e:
        log.warning("Failed to parse Google blog RSS: %s", e)
        return []

    posts = []
    for entry in feed.entries[:15]:
        title = entry.get("title", "")
        link = entry.get("link", "")
        published = entry.get("published", "")

        # Extract summary from content or summary field
        summary_html = entry.get("summary", "")
        if summary_html:
            summary_soup = BeautifulSoup(summary_html, "html.parser")
            summary = _clean_text(summary_soup.get_text())[:MAX_BLOG_SUMMARY_CHARS]
        else:
            summary = ""

        posts.append({
            "source": "google",
            "url": link,
            "title": title,
            "summary": summary,
            "body_text": summary,  # RSS gives us the body already
            "published": published,
        })

    log.info("Google AI blog: found %d posts", len(posts))
    return posts


# ── Aggregate ──────────────────────────────────────────────────────────────

def scrape_all_blogs() -> list[dict]:
    """Run all blog scrapers and return combined results."""
    all_posts = []
    scrapers = [
        ("lmsys", scrape_lmsys_blog),
        ("openai", scrape_openai_news),
        ("anthropic", scrape_anthropic_news),
        ("google", scrape_google_blog),
    ]
    for name, func in scrapers:
        try:
            posts = func()
            all_posts.extend(posts)
        except Exception as e:
            log.error("Scraper %s failed: %s", name, e, exc_info=True)
    return all_posts
