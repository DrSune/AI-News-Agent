"""
scheduler.py – APScheduler wiring for the AI News Monitor.
Runs 30-minute data collection cycles and 3x daily digest messages.
"""

import asyncio
import logging
from datetime import datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger

from config import CHECK_INTERVAL_MINUTES, DIGEST_TIMES, ALERT_ON_TOP_N
from database import Database
from scrapers import scrape_all_blogs
from benchmarks import fetch_arena_leaderboard, fetch_aa_models
from reddit_tracker import fetch_reddit_posts

log = logging.getLogger(__name__)


class MonitorScheduler:
    """Manages periodic scraping and digest delivery."""

    def __init__(self, db: Database, bot):
        self.db = db
        self.bot = bot
        self.scheduler = AsyncIOScheduler()
        self._setup_jobs()

    def _setup_jobs(self):
        """Register all scheduled jobs."""

        # ── Every 30 minutes: scrape + check for alerts ──
        self.scheduler.add_job(
            self._run_check_cycle,
            trigger=IntervalTrigger(minutes=CHECK_INTERVAL_MINUTES),
            id="check_cycle",
            name="30-min data collection",
            next_run_time=datetime.now(),  # run immediately on start
        )

        # ── 3x daily digests ──
        for level, (hour, minute) in DIGEST_TIMES.items():
            self.scheduler.add_job(
                self._send_scheduled_digest,
                trigger=CronTrigger(hour=hour, minute=minute),
                args=[level],
                id=f"digest_{level}",
                name=f"{level} digest",
            )

        log.info("Scheduler configured: %d jobs", len(self.scheduler.get_jobs()))

    def start(self):
        """Start the scheduler."""
        self.scheduler.start()
        log.info("Scheduler started")

    def shutdown(self):
        """Gracefully shutdown."""
        self.scheduler.shutdown(wait=False)

    # ── Check Cycle ────────────────────────────────────────────────────────

    async def _run_check_cycle(self):
        """Run all scrapers, store data, and send alerts if needed."""
        log.info("═══ Starting check cycle ═══")

        # 1. Blog scraping
        try:
            new_blogs = await asyncio.to_thread(scrape_all_blogs)
            new_blog_alerts = []
            for post in new_blogs:
                is_new = self.db.insert_blog_post(
                    source=post["source"],
                    url=post["url"],
                    title=post["title"],
                    summary=post.get("summary", ""),
                    body_text=post.get("body_text", ""),
                    published=post.get("published", ""),
                )
                if is_new:
                    new_blog_alerts.append(post)
            log.info("Blog scrape: %d total, %d new", len(new_blogs), len(new_blog_alerts))
        except Exception as e:
            log.error("Blog scrape failed: %s", e, exc_info=True)
            new_blog_alerts = []

        # 2. Arena leaderboard
        arena_alerts = []
        try:
            arena_models = await asyncio.to_thread(fetch_arena_leaderboard)
            if arena_models:
                prev_snapshot = self.db.get_latest_arena_snapshot()
                prev_names = {m["model_name"] for m in prev_snapshot}

                self.db.insert_arena_snapshot(arena_models)

                # Check for new Top N entries
                for m in arena_models[:ALERT_ON_TOP_N]:
                    if m["model_name"] not in prev_names:
                        arena_alerts.append(m)
                        log.info("NEW Arena Top %d: %s", ALERT_ON_TOP_N, m["model_name"])

            log.info("Arena scrape: %d models", len(arena_models))
        except Exception as e:
            log.error("Arena scrape failed: %s", e, exc_info=True)

        # 3. Artificial Analysis
        try:
            aa_models = await asyncio.to_thread(fetch_aa_models)
            if aa_models:
                self.db.insert_aa_snapshot(aa_models)
                # Store benchmark history for trend tracking
                self.db.insert_benchmark_snapshot(aa_models, arena_models)
            log.info("AA fetch: %d models", len(aa_models))
        except Exception as e:
            log.error("AA fetch failed: %s", e, exc_info=True)
            aa_models = []

        # 4. Reddit
        try:
            reddit_posts = await asyncio.to_thread(fetch_reddit_posts)
            new_reddit = 0
            for post in reddit_posts:
                if self.db.insert_reddit_post(
                    post["post_id"], post["subreddit"], post["title"],
                    post["score"], post["num_comments"], post["url"],
                    post["keyword"],
                ):
                    new_reddit += 1
            log.info("Reddit: %d total, %d new", len(reddit_posts), new_reddit)
        except Exception as e:
            log.error("Reddit fetch failed: %s", e, exc_info=True)

        # ── Send alerts ──
        await self._process_alerts(arena_alerts, new_blog_alerts, aa_models)

        # ── Post full detail to detailed-news channel ──
        await self._post_detailed_update(arena_models, aa_models, new_blog_alerts)

        log.info("═══ Check cycle complete ═══")

    async def _process_alerts(self, arena_alerts, blog_alerts, aa_models):
        """Send Discord webhook alerts for new findings."""
        from discord_bot import send_webhook_alert

        aa_map = {m["model_name"].lower(): m for m in (aa_models or [])}

        for m in arena_alerts:
            detail = f"arena_top3:{m['model_name']}"
            if self.db.is_alert_sent("arena_top3", detail):
                continue

            # Enrich with AA data
            aa = aa_map.get(m["model_name"].lower(), {})
            alert_data = {
                "type": "arena_top3",
                "model_name": m["model_name"],
                "elo": m.get("elo"),
                "rank": m.get("rank"),
                "tokens_per_sec": aa.get("tokens_per_sec"),
                "price_input": aa.get("price_input"),
                "price_output": aa.get("price_output"),
                "api_available": aa.get("api_available"),
            }

            # Calculate Elo change
            history = self.db.get_arena_history(m["model_name"], limit=2)
            if len(history) >= 2 and history[0].get("elo") and history[1].get("elo"):
                alert_data["elo_change"] = history[0]["elo"] - history[1]["elo"]

            try:
                await send_webhook_alert(alert_data)
                self.db.mark_alert_sent("arena_top3", detail)
            except Exception as e:
                log.error("Failed to send arena alert: %s", e)

        for blog in blog_alerts:
            detail = f"new_blog:{blog['url']}"
            if self.db.is_alert_sent("new_blog", detail):
                continue

            alert_data = {
                "type": "new_blog",
                "source": blog["source"],
                "title": blog["title"],
                "url": blog["url"],
                "summary": blog.get("summary", ""),
                "body_text": blog.get("body_text", ""),
                "published": blog.get("published", ""),
            }

            try:
                await send_webhook_alert(alert_data)
                self.db.mark_alert_sent("new_blog", detail)
            except Exception as e:
                log.error("Failed to send blog alert: %s", e)

    # ── Digests ────────────────────────────────────────────────────────────

    async def _send_scheduled_digest(self, level: str):
        """Send a scheduled digest to the configured Discord channel."""
        from discord_bot import _send_digest
        from config import DISCORD_CHANNEL_ID, DISCORD_DETAILED_CHANNEL_ID

        log.info("Sending %s digest", level)

        # Main channel – gets the requested digest level
        channel = self.bot.get_channel(DISCORD_CHANNEL_ID)
        if channel:
            try:
                await _send_digest(channel, level)
                log.info("%s digest sent to main channel", level.capitalize())
            except Exception as e:
                log.error("Failed to send %s digest: %s", level, e, exc_info=True)
        else:
            log.warning("Main channel %d not found", DISCORD_CHANNEL_ID)

        # Detailed channel – always gets full evening-level content
        if DISCORD_DETAILED_CHANNEL_ID and DISCORD_DETAILED_CHANNEL_ID != DISCORD_CHANNEL_ID:
            detail_channel = self.bot.get_channel(DISCORD_DETAILED_CHANNEL_ID)
            if detail_channel:
                try:
                    await _send_digest(detail_channel, "evening")
                    log.info("Full detail digest sent to detailed channel")
                except Exception as e:
                    log.error("Failed to send detailed digest: %s", e, exc_info=True)

    async def _post_detailed_update(self, arena_models, aa_models, new_blog_alerts):
        """Post comprehensive info to the detailed-news channel after each scrape."""
        from config import DISCORD_DETAILED_CHANNEL_ID
        from formatter import build_status_embed, build_prices_embed
        from charts import chart_arena_top_n, chart_price_comparison, chart_speed_comparison
        import discord

        if not DISCORD_DETAILED_CHANNEL_ID:
            return

        channel = self.bot.get_channel(DISCORD_DETAILED_CHANNEL_ID)
        if not channel:
            return

        # Only send if we have meaningful new data
        if not arena_models and not aa_models and not new_blog_alerts:
            return

        try:
            # Status overview embed
            arena = self.db.get_latest_arena_snapshot()
            aa = self.db.get_latest_aa_snapshot()

            if arena or aa:
                embed = build_status_embed(arena, aa)
                files = []
                try:
                    chart_path = chart_arena_top_n(arena)
                    files.append(discord.File(str(chart_path), filename="arena_top.png"))
                    embed.set_image(url="attachment://arena_top.png")
                except Exception:
                    pass
                await channel.send(embed=embed, files=files)

            # Pricing + speed charts if we have AA data
            if aa:
                price_embed = build_prices_embed(aa)
                files = []
                try:
                    chart_path = chart_price_comparison(aa)
                    files.append(discord.File(str(chart_path), filename="price_comparison.png"))
                    price_embed.set_image(url="attachment://price_comparison.png")
                except Exception:
                    pass
                await channel.send(embed=price_embed, files=files)

            log.info("Detailed update posted to detailed-news channel")

        except Exception as e:
            log.error("Failed to post detailed update: %s", e, exc_info=True)
