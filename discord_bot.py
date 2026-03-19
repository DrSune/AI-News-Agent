"""
discord_bot.py – Discord bot with slash commands, on-message handler,
and webhook alert delivery for the AI News Monitor.
"""

import logging
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import commands

from database import Database
from benchmarks import fetch_arena_leaderboard, fetch_aa_models, fetch_aa_model_detail
from scrapers import scrape_all_blogs
from reddit_tracker import fetch_reddit_posts
from formatter import (
    build_alert_embed, build_status_embed, build_prices_embed,
    build_detailed_model_embeds, build_digest_embeds,
)
from charts import (
    chart_arena_top_n, chart_price_comparison, chart_speed_comparison,
    chart_intelligence_vs_price, chart_model_radar, chart_reddit_sentiment,
    chart_arena_elo_changes,
)
from config import DISCORD_BOT_TOKEN, DISCORD_WEBHOOK_URL, DISCORD_CHANNEL_ID

log = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════════════════════
#  Bot Setup
# ═══════════════════════════════════════════════════════════════════════════

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)
db = Database()


# NOTE: on_ready is defined in main.py (starts scheduler + syncs commands)


# ═══════════════════════════════════════════════════════════════════════════
#  Slash Commands
# ═══════════════════════════════════════════════════════════════════════════

@bot.tree.command(name="status", description="Current top models from Arena and Artificial Analysis")
async def cmd_status(interaction: discord.Interaction):
    await interaction.response.defer()
    arena = db.get_latest_arena_snapshot()
    aa = db.get_latest_aa_snapshot()

    embed = build_status_embed(arena, aa)
    files = []

    # Attach Arena chart
    try:
        chart_path = chart_arena_top_n(arena)
        files.append(discord.File(str(chart_path), filename="arena_top.png"))
        embed.set_image(url="attachment://arena_top.png")
    except Exception as e:
        log.warning("Chart generation failed: %s", e)

    await interaction.followup.send(embed=embed, files=files)


@bot.tree.command(name="detailed", description="Full details for a specific model")
@app_commands.describe(model="Model name to look up")
async def cmd_detailed(interaction: discord.Interaction, model: str):
    await interaction.response.defer()

    # Find in Arena
    arena_models = db.get_latest_arena_snapshot()
    arena_data = None
    for m in arena_models:
        if model.lower() in m["model_name"].lower():
            arena_data = m
            break

    arena_history = db.get_arena_history(model) if arena_data else []

    # Find in AA
    aa_data = db.get_aa_model(model)
    aa_detail = None
    if aa_data and aa_data.get("model_id"):
        aa_detail = fetch_aa_model_detail(aa_data["model_id"])

    # Blog mentions
    all_blogs = db.get_recent_blog_posts(limit=50)
    blog_mentions = [b for b in all_blogs if model.lower() in (b.get("title", "") + b.get("body_text", "")).lower()][:5]

    # Reddit mentions
    all_reddit = db.get_recent_reddit(limit=50)
    reddit_mentions = [r for r in all_reddit if model.lower() in r.get("title", "").lower()][:5]

    embeds = build_detailed_model_embeds(
        model, arena_data, arena_history, aa_data, aa_detail,
        blog_mentions, reddit_mentions,
    )

    if not embeds or (not arena_data and not aa_data):
        await interaction.followup.send(
            f"❓ No data found for **{model}**. Try checking the exact name with `/status`."
        )
        return

    files = []
    # Attach radar chart if we have benchmark data
    if aa_detail and aa_detail.get("benchmarks"):
        try:
            radar_path = chart_model_radar(aa_detail)
            files.append(discord.File(str(radar_path), filename="model_radar.png"))
            # Attach to last benchmark embed
            for e in embeds:
                if "Benchmark" in (e.title or ""):
                    e.set_image(url="attachment://model_radar.png")
                    break
        except Exception as ex:
            log.warning("Radar chart failed: %s", ex)

    await interaction.followup.send(embeds=embeds, files=files)


@bot.tree.command(name="blogs", description="Latest blog posts from tracked AI sources")
async def cmd_blogs(interaction: discord.Interaction):
    await interaction.response.defer()
    posts = db.get_recent_blog_posts(limit=8)

    if not posts:
        await interaction.followup.send("📰 No blog posts tracked yet. Data will appear after the first scrape cycle.")
        return

    embed = discord.Embed(
        title="📰 Latest AI Blog Posts",
        colour=discord.Colour.from_rgb(6, 214, 160),
        timestamp=__import__("datetime").datetime.utcnow(),
    )

    from formatter import SOURCE_ICONS
    for p in posts:
        icon = SOURCE_ICONS.get(p["source"], "📰")
        body = p.get("body_text", p.get("summary", ""))
        val = f"*\"{body[:150]}...\"*\n[Read more]({p['url']})" if body else f"[Read more]({p['url']})"
        embed.add_field(
            name=f"{icon} {p['source'].upper()}: {p['title'][:60]}",
            value=val,
            inline=False,
        )

    embed.set_footer(text="Source: Company blogs")
    await interaction.followup.send(embed=embed)


@bot.tree.command(name="reddit", description="Trending Reddit posts about AI models")
async def cmd_reddit(interaction: discord.Interaction):
    await interaction.response.defer()
    posts = db.get_recent_reddit(limit=10)

    if not posts:
        await interaction.followup.send("💬 No Reddit posts tracked yet.")
        return

    embed = discord.Embed(
        title="💬 Reddit — AI Model Sentiment",
        colour=discord.Colour.from_rgb(255, 69, 0),
        timestamp=__import__("datetime").datetime.utcnow(),
    )

    for p in posts[:8]:
        embed.add_field(
            name=f"🔺 {p['score']} | r/{p['subreddit']}",
            value=f"[{p['title'][:60]}]({p['url']}) · {p.get('num_comments', 0)} 💬 · `{p.get('keyword', '')}`",
            inline=False,
        )

    # Attach sentiment chart
    files = []
    try:
        chart_path = chart_reddit_sentiment(posts)
        files.append(discord.File(str(chart_path), filename="reddit_sentiment.png"))
        embed.set_image(url="attachment://reddit_sentiment.png")
    except Exception:
        pass

    embed.set_footer(text="Source: Reddit (r/MachineLearning, r/LocalLLaMA)")
    await interaction.followup.send(embed=embed, files=files)


@bot.tree.command(name="prices", description="Price comparison across top models")
async def cmd_prices(interaction: discord.Interaction):
    await interaction.response.defer()
    aa = db.get_latest_aa_snapshot()

    if not aa:
        await interaction.followup.send("💰 No pricing data yet.")
        return

    embed = build_prices_embed(aa)
    files = []

    try:
        chart_path = chart_price_comparison(aa)
        files.append(discord.File(str(chart_path), filename="price_comparison.png"))
        embed.set_image(url="attachment://price_comparison.png")
    except Exception:
        pass

    await interaction.followup.send(embed=embed, files=files)


@bot.tree.command(name="speed", description="Speed comparison across top models")
async def cmd_speed(interaction: discord.Interaction):
    await interaction.response.defer()
    aa = db.get_latest_aa_snapshot()
    if not aa:
        await interaction.followup.send("⚡ No speed data yet.")
        return

    embed = discord.Embed(
        title="⚡ Model Speed Comparison",
        colour=discord.Colour.from_rgb(0, 180, 216),
    )
    files = []
    try:
        chart_path = chart_speed_comparison(aa)
        files.append(discord.File(str(chart_path), filename="speed_comparison.png"))
        embed.set_image(url="attachment://speed_comparison.png")
    except Exception:
        pass

    await interaction.followup.send(embed=embed, files=files)


@bot.tree.command(name="value", description="Intelligence vs Price scatter plot")
async def cmd_value(interaction: discord.Interaction):
    await interaction.response.defer()
    aa = db.get_latest_aa_snapshot()
    if not aa:
        await interaction.followup.send("🧠 No data yet.")
        return

    embed = discord.Embed(
        title="🧠 Intelligence vs Price — Value Map",
        description="Models in the top-left offer the best value.",
        colour=discord.Colour.from_rgb(83, 52, 131),
    )
    files = []
    try:
        chart_path = chart_intelligence_vs_price(aa)
        files.append(discord.File(str(chart_path), filename="intel_vs_price.png"))
        embed.set_image(url="attachment://intel_vs_price.png")
    except Exception:
        pass

    await interaction.followup.send(embed=embed, files=files)


@bot.tree.command(name="digest", description="Force-send a digest at a given detail level")
@app_commands.describe(level="Detail level: morning, midday, or evening")
@app_commands.choices(level=[
    app_commands.Choice(name="🌅 Morning (quick)", value="morning"),
    app_commands.Choice(name="☀️ Midday (medium)", value="midday"),
    app_commands.Choice(name="🌙 Evening (full)", value="evening"),
])
async def cmd_digest(interaction: discord.Interaction, level: str = "evening"):
    await interaction.response.defer()
    await _send_digest(interaction.channel, level)


# ═══════════════════════════════════════════════════════════════════════════
#  Natural Language Handler
# ═══════════════════════════════════════════════════════════════════════════

NL_MAPPINGS = {
    "detailed info":  "detailed",
    "detail":         "detailed",
    "full info":      "detailed",
    "prices":         "prices",
    "pricing":        "prices",
    "cost":           "prices",
    "what's new":     "blogs",
    "whats new":      "blogs",
    "news":           "blogs",
    "blog":           "blogs",
    "status":         "status",
    "overview":       "status",
    "speed":          "speed",
    "fast":           "speed",
    "reddit":         "reddit",
    "sentiment":      "reddit",
    "community":      "reddit",
    "value":          "value",
    "digest":         "digest",
    "morning":        "digest_morning",
    "midday":         "digest_midday",
    "evening":        "digest_evening",
}


@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return

    # Only respond in the configured channel (or DMs)
    if message.guild and message.channel.id != DISCORD_CHANNEL_ID:
        # Process prefix commands everywhere
        await bot.process_commands(message)
        return

    content = message.content.strip().lower()

    # Check for natural language triggers
    matched_cmd = None
    for trigger, cmd in NL_MAPPINGS.items():
        if trigger in content:
            matched_cmd = cmd
            break

    if matched_cmd:
        async with message.channel.typing():
            if matched_cmd == "status":
                arena = db.get_latest_arena_snapshot()
                aa = db.get_latest_aa_snapshot()
                embed = build_status_embed(arena, aa)
                files = []
                try:
                    chart_path = chart_arena_top_n(arena)
                    files.append(discord.File(str(chart_path), filename="arena_top.png"))
                    embed.set_image(url="attachment://arena_top.png")
                except Exception:
                    pass
                await message.channel.send(embed=embed, files=files)

            elif matched_cmd == "prices":
                aa = db.get_latest_aa_snapshot()
                embed = build_prices_embed(aa)
                files = []
                try:
                    chart_path = chart_price_comparison(aa)
                    files.append(discord.File(str(chart_path), filename="price_comparison.png"))
                    embed.set_image(url="attachment://price_comparison.png")
                except Exception:
                    pass
                await message.channel.send(embed=embed, files=files)

            elif matched_cmd == "speed":
                aa = db.get_latest_aa_snapshot()
                embed = discord.Embed(title="⚡ Speed Comparison", colour=discord.Colour.from_rgb(0, 180, 216))
                files = []
                try:
                    chart_path = chart_speed_comparison(aa)
                    files.append(discord.File(str(chart_path), filename="speed_comparison.png"))
                    embed.set_image(url="attachment://speed_comparison.png")
                except Exception:
                    pass
                await message.channel.send(embed=embed, files=files)

            elif matched_cmd == "blogs":
                posts = db.get_recent_blog_posts(limit=5)
                if posts:
                    from formatter import SOURCE_ICONS
                    embed = discord.Embed(title="📰 Latest AI News", colour=discord.Colour.from_rgb(6, 214, 160))
                    for p in posts:
                        icon = SOURCE_ICONS.get(p["source"], "📰")
                        embed.add_field(
                            name=f"{icon} {p['source'].upper()}: {p['title'][:50]}",
                            value=f"[Read more]({p['url']})",
                            inline=False,
                        )
                    await message.channel.send(embed=embed)
                else:
                    await message.channel.send("📰 No blog posts tracked yet.")

            elif matched_cmd == "reddit":
                posts = db.get_recent_reddit(limit=8)
                if posts:
                    embed = discord.Embed(title="💬 Reddit Trending", colour=discord.Colour.from_rgb(255, 69, 0))
                    for p in posts[:5]:
                        embed.add_field(
                            name=f"🔺 {p['score']} | r/{p['subreddit']}",
                            value=f"[{p['title'][:50]}]({p['url']})",
                            inline=False,
                        )
                    files = []
                    try:
                        chart_path = chart_reddit_sentiment(posts)
                        files.append(discord.File(str(chart_path), filename="reddit_sentiment.png"))
                        embed.set_image(url="attachment://reddit_sentiment.png")
                    except Exception:
                        pass
                    await message.channel.send(embed=embed, files=files)
                else:
                    await message.channel.send("💬 No Reddit posts tracked yet.")

            elif matched_cmd == "value":
                aa = db.get_latest_aa_snapshot()
                embed = discord.Embed(title="🧠 Value Map", colour=discord.Colour.from_rgb(83, 52, 131))
                files = []
                try:
                    chart_path = chart_intelligence_vs_price(aa)
                    files.append(discord.File(str(chart_path), filename="intel_vs_price.png"))
                    embed.set_image(url="attachment://intel_vs_price.png")
                except Exception:
                    pass
                await message.channel.send(embed=embed, files=files)

            elif matched_cmd.startswith("digest"):
                level = matched_cmd.split("_")[1] if "_" in matched_cmd else "evening"
                await _send_digest(message.channel, level)

            elif matched_cmd == "detailed":
                # Try to extract a model name from the message
                # Remove the trigger phrase and use the rest as model name
                model_query = content
                for trigger in NL_MAPPINGS:
                    model_query = model_query.replace(trigger, "").strip()

                if not model_query or len(model_query) < 2:
                    # Show top model
                    arena = db.get_latest_arena_snapshot()
                    if arena:
                        model_query = arena[0]["model_name"]
                    else:
                        await message.channel.send("❓ Please specify a model name, e.g. 'detailed info GPT-5'")
                        return

                # Re-use the /detailed logic
                arena_models = db.get_latest_arena_snapshot()
                arena_data = None
                for m in arena_models:
                    if model_query.lower() in m["model_name"].lower():
                        arena_data = m
                        break

                arena_history = db.get_arena_history(model_query) if arena_data else []
                aa_data = db.get_aa_model(model_query)
                aa_detail = None
                if aa_data and aa_data.get("model_id"):
                    aa_detail = fetch_aa_model_detail(aa_data["model_id"])

                all_blogs = db.get_recent_blog_posts(limit=50)
                blog_mentions = [b for b in all_blogs if model_query.lower() in (b.get("title", "") + b.get("body_text", "")).lower()][:5]
                all_reddit = db.get_recent_reddit(limit=50)
                reddit_mentions = [r for r in all_reddit if model_query.lower() in r.get("title", "").lower()][:5]

                embeds = build_detailed_model_embeds(
                    model_query, arena_data, arena_history, aa_data, aa_detail,
                    blog_mentions, reddit_mentions,
                )

                if embeds:
                    await message.channel.send(embeds=embeds)
                else:
                    await message.channel.send(f"❓ No data found for **{model_query}**.")

    await bot.process_commands(message)


# ═══════════════════════════════════════════════════════════════════════════
#  Digest Sending (used by scheduler and /digest command)
# ═══════════════════════════════════════════════════════════════════════════

async def _send_digest(channel, level: str = "evening"):
    """Build and send a digest at the given detail level."""
    arena = db.get_latest_arena_snapshot()
    arena_prev = db.get_previous_arena_snapshot()
    aa = db.get_latest_aa_snapshot()
    blogs = db.get_recent_blog_posts(limit=10)
    reddit = db.get_recent_reddit(limit=10)

    embeds = build_digest_embeds(level, arena, arena_prev, aa, blogs, reddit)

    files = []
    # Attach relevant charts based on detail level
    try:
        if arena:
            chart_path = chart_arena_top_n(arena)
            files.append(discord.File(str(chart_path), filename="arena_top.png"))

        if level in ("midday", "evening") and aa:
            chart_path = chart_speed_comparison(aa)
            files.append(discord.File(str(chart_path), filename="speed_comparison.png"))

        if level == "evening":
            if aa:
                chart_path = chart_price_comparison(aa)
                files.append(discord.File(str(chart_path), filename="price_comparison.png"))
            if arena and arena_prev:
                chart_path = chart_arena_elo_changes(arena, arena_prev)
                files.append(discord.File(str(chart_path), filename="arena_changes.png"))
    except Exception as e:
        log.warning("Chart generation for digest failed: %s", e)

    for embed in embeds:
        await channel.send(embed=embed)
    if files:
        await channel.send(files=files)


# ═══════════════════════════════════════════════════════════════════════════
#  Webhook Alerts
# ═══════════════════════════════════════════════════════════════════════════

async def send_webhook_alert(alert_data: dict):
    """Send an alert via Discord webhook."""
    if not DISCORD_WEBHOOK_URL:
        log.warning("No webhook URL configured")
        return

    embed = build_alert_embed(alert_data)

    import aiohttp
    async with aiohttp.ClientSession() as session:
        webhook = discord.Webhook.from_url(DISCORD_WEBHOOK_URL, session=session)
        await webhook.send(
            embed=embed,
            username="AI News Monitor",
            avatar_url="https://cdn-icons-png.flaticon.com/512/4712/4712027.png",
        )
        log.info("Webhook alert sent: %s", alert_data.get("type"))


def run_bot():
    """Start the Discord bot (blocking)."""
    bot.run(DISCORD_BOT_TOKEN, log_handler=None)
