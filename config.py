"""
config.py – Centralised configuration for the AI News Monitor.
Loads secrets from .env and defines all tuneable constants.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# ── Load .env ──────────────────────────────────────────────────────────────
load_dotenv(Path(__file__).parent / ".env")

# ── Discord ────────────────────────────────────────────────────────────────
DISCORD_BOT_TOKEN: str = os.getenv("DISCORD_BOT_TOKEN", "")
DISCORD_WEBHOOK_URL: str = os.getenv("DISCORD_WEBHOOK_URL", "")
DISCORD_CHANNEL_ID: int = int(os.getenv("DISCORD_CHANNEL_ID", "0"))
DISCORD_DETAILED_CHANNEL_ID: int = int(os.getenv("DISCORD_DETAILED_CHANNEL_ID", "0"))

# ── Reddit ─────────────────────────────────────────────────────────────────
REDDIT_CLIENT_ID: str = os.getenv("REDDIT_CLIENT_ID", "")
REDDIT_CLIENT_SECRET: str = os.getenv("REDDIT_CLIENT_SECRET", "")
REDDIT_USER_AGENT: str = os.getenv("REDDIT_USER_AGENT", "ai-news-monitor/1.0")

# ── Artificial Analysis ───────────────────────────────────────────────────
AA_API_KEY: str = os.getenv("AA_API_KEY", "")

# ── Scraping Targets ──────────────────────────────────────────────────────
BLOG_SOURCES = {
    "lmsys":     "https://lmsys.org/blog/",
    "openai":    "https://openai.com/news/",
    "anthropic": "https://anthropic.com/news",
    "google":    "https://blog.google/technology/ai/",
}

# Google blog RSS (Atom feed)
GOOGLE_BLOG_RSS = "https://blog.google/technology/ai/rss/"

# ── Benchmark Sources ─────────────────────────────────────────────────────
ARENA_LEADERBOARD_URL = (
    "https://huggingface.co/spaces/lmsys/chatbot-arena-leaderboard"
)

AA_API_BASE = "https://artificialanalysis.ai/api/v2/data"

# ── Reddit Tracking ──────────────────────────────────────────────────────
TRACKED_SUBREDDITS = ["MachineLearning", "LocalLLaMA"]
TRACKED_KEYWORDS = ["GPT-5", "Claude 4", "Gemini 3", "Llama 4", "Grok"]
MIN_UPVOTES = 100

# ── Scheduler ─────────────────────────────────────────────────────────────
CHECK_INTERVAL_MINUTES = 30

# Digest times (hour, minute) in local Pi time
DIGEST_TIMES = {
    "morning": (8, 0),
    "midday":  (13, 0),
    "evening": (18, 0),
}

# ── Paths ─────────────────────────────────────────────────────────────────
DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "ai_news.db"
CHARTS_DIR = DATA_DIR / "charts"
CHARTS_DIR.mkdir(exist_ok=True)

# ── Misc ──────────────────────────────────────────────────────────────────
REQUEST_TIMEOUT = 30  # seconds (generous for Pi / slow connections)
MAX_BLOG_SUMMARY_CHARS = 500
ARENA_TOP_N = 10       # track top N models
ALERT_ON_TOP_N = 3     # alert if new model enters top N
