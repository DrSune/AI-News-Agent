"""
formatter.py – Discord embed & message builder for the AI News Monitor.
Builds richly-formatted embeds with clear source attribution.
"""

import discord
from datetime import datetime
from typing import Optional


# ── Colours ────────────────────────────────────────────────────────────────

COL_ALERT   = discord.Colour.from_rgb(233, 69, 96)   # red-pink
COL_ARENA   = discord.Colour.from_rgb(15, 52, 96)     # navy
COL_AA      = discord.Colour.from_rgb(0, 180, 216)     # cyan
COL_BLOG    = discord.Colour.from_rgb(6, 214, 160)     # mint
COL_REDDIT  = discord.Colour.from_rgb(255, 69, 0)     # reddit orange
COL_MORNING = discord.Colour.from_rgb(255, 209, 102)  # golden
COL_MIDDAY  = discord.Colour.from_rgb(17, 138, 178)   # teal
COL_EVENING = discord.Colour.from_rgb(83, 52, 131)   # purple

SOURCE_ICONS = {
    "arena":    "📊",
    "aa":       "⚡",
    "openai":   "🟢",
    "anthropic":"🟠",
    "google":   "🔵",
    "lmsys":    "🏟️",
    "reddit":   "💬",
}


# ═══════════════════════════════════════════════════════════════════════════
#  Alert Embeds
# ═══════════════════════════════════════════════════════════════════════════

def build_alert_embed(data: dict) -> discord.Embed:
    """Build an alert embed for a new top-3 Arena entry or new blog post."""
    alert_type = data.get("type", "unknown")

    if alert_type == "arena_top3":
        return _arena_alert_embed(data)
    elif alert_type == "new_blog":
        return _blog_alert_embed(data)
    else:
        return _generic_alert_embed(data)


def _arena_alert_embed(data: dict) -> discord.Embed:
    model = data.get("model_name", "Unknown")
    elo = data.get("elo", "?")
    rank = data.get("rank", "?")
    elo_change = data.get("elo_change")
    speed = data.get("tokens_per_sec")
    api_status = "✅ Available" if data.get("api_available") else "❌ Not available"

    change_str = f" ({elo_change:+.0f})" if elo_change else ""

    embed = discord.Embed(
        title=f"🚀 New Arena Top {rank}: {model}",
        description=f"**{model}** has entered the Chatbot Arena Top 3!",
        colour=COL_ALERT,
        timestamp=datetime.utcnow(),
    )
    embed.add_field(name="📊 Arena Elo", value=f"`{elo}{change_str}`", inline=True)
    embed.add_field(name="🏆 Rank", value=f"`#{rank}`", inline=True)
    if speed:
        embed.add_field(name="⚡ Speed", value=f"`{speed:.0f} tok/s`", inline=True)
    embed.add_field(name="🔌 API Status", value=api_status, inline=True)

    # Price info if available
    price_in = data.get("price_input")
    price_out = data.get("price_output")
    if price_in or price_out:
        price_str = f"In: ${price_in:.2f} / Out: ${price_out:.2f} per 1M tokens" if price_in and price_out else "See /detailed"
        embed.add_field(name="💰 Pricing", value=price_str, inline=False)

    embed.set_footer(text="📊 Arena · ⚡ Artificial Analysis")
    return embed


def _blog_alert_embed(data: dict) -> discord.Embed:
    source = data.get("source", "unknown")
    icon = SOURCE_ICONS.get(source, "📰")

    embed = discord.Embed(
        title=f"{icon} New Post: {data.get('title', 'Untitled')[:100]}",
        url=data.get("url", ""),
        description=data.get("summary", "")[:300],
        colour=COL_BLOG,
        timestamp=datetime.utcnow(),
    )
    embed.add_field(
        name="📰 Source",
        value=f"`{source.upper()}`",
        inline=True,
    )
    if data.get("published"):
        embed.add_field(name="📅 Published", value=data["published"], inline=True)

    # Publisher statement excerpt
    body = data.get("body_text", "")
    if body and len(body) > 50:
        embed.add_field(
            name="📝 Publisher Statement",
            value=f"*\"{body[:250]}...\"*",
            inline=False,
        )

    embed.set_footer(text=f"Source: {source}")
    return embed


def _generic_alert_embed(data: dict) -> discord.Embed:
    return discord.Embed(
        title="🔔 AI News Alert",
        description=str(data),
        colour=COL_ALERT,
        timestamp=datetime.utcnow(),
    )


# ═══════════════════════════════════════════════════════════════════════════
#  Digest Embeds
# ═══════════════════════════════════════════════════════════════════════════

def build_digest_embeds(
    level: str,
    arena_models: list[dict],
    arena_prev: list[dict],
    aa_models: list[dict],
    blog_posts: list[dict],
    reddit_posts: list[dict],
) -> list[discord.Embed]:
    """
    Build digest embeds. Level is 'morning', 'midday', or 'evening'.
    Returns a list of embeds (Discord limits fields per embed).
    """
    embeds = []

    if level == "morning":
        embeds.append(_morning_digest(arena_models, arena_prev, blog_posts, aa_models))
    elif level == "midday":
        embeds.append(_morning_digest(arena_models, arena_prev, blog_posts, aa_models))
        embeds.append(_midday_extra(aa_models, reddit_posts))
    else:  # evening – full detail
        embeds.append(_morning_digest(arena_models, arena_prev, blog_posts, aa_models))
        embeds.append(_midday_extra(aa_models, reddit_posts))
        embeds.append(_evening_detail(arena_models, aa_models, blog_posts))

    return embeds


def _morning_digest(arena: list, prev: list, blogs: list, aa: list) -> discord.Embed:
    """🌅 Morning – Quick overview."""
    embed = discord.Embed(
        title="🌅 Morning AI Briefing",
        description="Quick overnight summary of the AI landscape.",
        colour=COL_MORNING,
        timestamp=datetime.utcnow(),
    )

    # Arena Top 3
    if arena:
        prev_map = {m["model_name"]: m.get("elo", 0) for m in prev}
        top3 = arena[:3]
        lines = []
        for m in top3:
            elo = m.get("elo", "?")
            prev_elo = prev_map.get(m["model_name"])
            change = f" ({elo - prev_elo:+.0f})" if prev_elo and elo else ""
            lines.append(f"**#{m.get('rank', '?')}** {m['model_name']} — `{elo}{change}`")
        embed.add_field(
            name="📊 Arena Top 3",
            value="\n".join(lines),
            inline=False,
        )

    # New blog posts (last 24h worth)
    if blogs:
        blog_lines = [f"{SOURCE_ICONS.get(b['source'], '📰')} [{b['title'][:60]}]({b['url']})"
                      for b in blogs[:5]]
        embed.add_field(
            name="📰 Latest Blog Posts",
            value="\n".join(blog_lines),
            inline=False,
        )

    # Price snapshot (top 3)
    if aa:
        price_lines = []
        for m in aa[:3]:
            pi = m.get("price_input")
            po = m.get("price_output")
            if pi and po:
                price_lines.append(
                    f"**{m['model_name'][:20]}** — In: ${pi:.2f} / Out: ${po:.2f}"
                )
        if price_lines:
            embed.add_field(
                name="💰 Top Model Prices ($/1M tokens)",
                value="\n".join(price_lines),
                inline=False,
            )

    embed.set_footer(text="📊 Arena · ⚡ Artificial Analysis · 📰 Blogs")
    return embed


def _midday_extra(aa: list, reddit: list) -> discord.Embed:
    """☀️ Midday – adds speed comparison and Reddit sentiment."""
    embed = discord.Embed(
        title="☀️ Midday Update — Speed & Community",
        colour=COL_MIDDAY,
        timestamp=datetime.utcnow(),
    )

    # Top 5 speed comparison
    if aa:
        speed_sorted = sorted(
            [m for m in aa if m.get("tokens_per_sec")],
            key=lambda m: m["tokens_per_sec"], reverse=True
        )[:5]
        lines = []
        for m in speed_sorted:
            api = "✅" if m.get("api_available") else "❌"
            lines.append(
                f"{api} **{m['model_name'][:22]}** — "
                f"`{m['tokens_per_sec']:.0f} tok/s`"
            )
        if lines:
            embed.add_field(
                name="⚡ Fastest Models",
                value="\n".join(lines),
                inline=False,
            )

    # Reddit highlights
    if reddit:
        reddit_lines = []
        for p in reddit[:5]:
            reddit_lines.append(
                f"🔺 **{p['score']}** | [{p['title'][:55]}]({p['url']}) "
                f"(`r/{p['subreddit']}` · {p.get('num_comments', 0)} comments)"
            )
        embed.add_field(
            name="💬 Reddit Trending",
            value="\n".join(reddit_lines),
            inline=False,
        )

    embed.set_footer(text="⚡ Artificial Analysis · 💬 Reddit")
    return embed


def _evening_detail(arena: list, aa: list, blogs: list) -> discord.Embed:
    """🌙 Evening – full detail with publisher statements and price tables."""
    embed = discord.Embed(
        title="🌙 Evening Deep Dive",
        description="Full analysis with publisher claims vs benchmarks.",
        colour=COL_EVENING,
        timestamp=datetime.utcnow(),
    )

    # Detailed price/speed table for top models
    if aa:
        table_lines = ["```"]
        table_lines.append(f"{'Model':<22} {'Intel':>5} {'Tok/s':>6} {'In$':>6} {'Out$':>7} {'API':>3}")
        table_lines.append("─" * 55)
        for m in aa[:8]:
            intel = f"{m.get('intelligence_index', 0):.1f}" if m.get('intelligence_index') else "  —"
            speed = f"{m.get('tokens_per_sec', 0):.0f}" if m.get('tokens_per_sec') else "  —"
            pi = f"${m['price_input']:.2f}" if m.get('price_input') else "   —"
            po = f"${m['price_output']:.2f}" if m.get('price_output') else "    —"
            api = "✅" if m.get('api_available') else "❌"
            table_lines.append(
                f"{m['model_name'][:22]:<22} {intel:>5} {speed:>6} {pi:>6} {po:>7} {api:>3}"
            )
        table_lines.append("```")
        embed.add_field(
            name="📊 Model Comparison Table (⚡ Artificial Analysis)",
            value="\n".join(table_lines),
            inline=False,
        )

    # Publisher statements (what companies claim)
    if blogs:
        for b in blogs[:3]:
            body = b.get("body_text", "")
            if body and len(body) > 30:
                icon = SOURCE_ICONS.get(b["source"], "📰")
                embed.add_field(
                    name=f"{icon} {b['source'].upper()}: {b['title'][:50]}",
                    value=f"*\"{body[:200]}...\"*\n[Read more]({b['url']})",
                    inline=False,
                )

    embed.set_footer(text="📊 Arena · ⚡ Artificial Analysis · 📰 Publishers")
    return embed


# ═══════════════════════════════════════════════════════════════════════════
#  Detailed Model Embed (for /detailed command)
# ═══════════════════════════════════════════════════════════════════════════

def build_detailed_model_embeds(
    model_name: str,
    arena_data: Optional[dict],
    arena_history: list[dict],
    aa_data: Optional[dict],
    aa_detail: Optional[dict],
    blog_mentions: list[dict],
    reddit_mentions: list[dict],
) -> list[discord.Embed]:
    """Build detailed multi-embed view for a specific model."""
    embeds = []

    # ── Main overview embed ──
    main = discord.Embed(
        title=f"🔍 Detailed: {model_name}",
        colour=COL_AA,
        timestamp=datetime.utcnow(),
    )

    # Arena info
    if arena_data:
        main.add_field(
            name="📊 Arena (LMSYS Chatbot Arena)",
            value=(
                f"**Rank:** #{arena_data.get('rank', '?')}\n"
                f"**Elo:** {arena_data.get('elo', '?')}\n"
                f"**Votes:** {arena_data.get('votes', '?')}"
            ),
            inline=True,
        )

    # AA overview
    if aa_data or aa_detail:
        d = aa_detail or aa_data
        fields = []
        if d.get("intelligence_index"):
            fields.append(f"**Intelligence:** {d['intelligence_index']:.1f}")
        if d.get("tokens_per_sec"):
            fields.append(f"**Speed:** {d['tokens_per_sec']:.0f} tok/s")
        if d.get("price_input"):
            fields.append(f"**Input:** ${d['price_input']:.2f}/1M")
        if d.get("price_output"):
            fields.append(f"**Output:** ${d['price_output']:.2f}/1M")
        if d.get("context_window"):
            fields.append(f"**Context:** {d['context_window']:,} tokens")
        api = "✅ Yes" if d.get("api_available") else "❌ No"
        fields.append(f"**API:** {api}")

        main.add_field(
            name="⚡ Performance (Artificial Analysis)",
            value="\n".join(fields),
            inline=True,
        )

    embeds.append(main)

    # ── Benchmark breakdown embed ──
    if aa_detail and aa_detail.get("benchmarks"):
        bench = discord.Embed(
            title=f"📈 Benchmark Breakdown — {model_name}",
            colour=COL_AA,
        )
        for key, val in aa_detail["benchmarks"].items():
            if val is not None:
                label = key.replace("_index", "").replace("_", " ").title()
                bench.add_field(name=label, value=f"`{val:.1f}`", inline=True)

        # Provider-specific performance
        if aa_detail.get("providers"):
            prov_lines = []
            for p in aa_detail["providers"][:5]:
                speed = f"{p['tokens_per_sec']:.0f} tok/s" if p.get("tokens_per_sec") else "—"
                ttft = f"{p['ttft_ms']:.0f}ms" if p.get("ttft_ms") else "—"
                prov_lines.append(
                    f"**{p.get('provider', '?')}** — {speed} · TTFT: {ttft}"
                )
            if prov_lines:
                bench.add_field(
                    name="🏢 Provider Performance",
                    value="\n".join(prov_lines),
                    inline=False,
                )

        # Speed percentiles
        speed_fields = []
        for key in ["median_output_speed", "p5_output_speed", "p95_output_speed"]:
            if aa_detail.get(key):
                label = key.replace("_", " ").title()
                speed_fields.append(f"**{label}:** {aa_detail[key]:.0f} tok/s")
        if speed_fields:
            bench.add_field(
                name="⚡ Speed Distribution",
                value="\n".join(speed_fields),
                inline=False,
            )

        bench.set_footer(text="Source: Artificial Analysis (artificialanalysis.ai)")
        embeds.append(bench)

    # ── Elo history embed ──
    if arena_history and len(arena_history) > 1:
        history = discord.Embed(
            title=f"📊 Elo History — {model_name}",
            colour=COL_ARENA,
        )
        lines = []
        for h in arena_history[:10]:
            lines.append(
                f"`{h.get('snapshot_at', '?')[:10]}` — "
                f"Elo: **{h.get('elo', '?')}** · Rank: #{h.get('rank', '?')}"
            )
        history.add_field(name="Recent Snapshots", value="\n".join(lines), inline=False)
        history.set_footer(text="Source: LMSYS Chatbot Arena")
        embeds.append(history)

    # ── Blog mentions embed ──
    if blog_mentions:
        blog_embed = discord.Embed(
            title=f"📰 Publisher Mentions — {model_name}",
            colour=COL_BLOG,
        )
        for b in blog_mentions[:3]:
            icon = SOURCE_ICONS.get(b["source"], "📰")
            body = b.get("body_text", b.get("summary", ""))
            blog_embed.add_field(
                name=f"{icon} {b['source'].upper()}: {b['title'][:50]}",
                value=f"*\"{body[:200]}\"*\n[Read more]({b['url']})",
                inline=False,
            )
        blog_embed.set_footer(text="Source: Company blogs")
        embeds.append(blog_embed)

    # ── Reddit mentions embed ──
    if reddit_mentions:
        reddit_embed = discord.Embed(
            title=f"💬 Community Sentiment — {model_name}",
            colour=COL_REDDIT,
        )
        lines = []
        for p in reddit_mentions[:5]:
            lines.append(
                f"🔺 **{p['score']}** | [{p['title'][:50]}]({p['url']}) "
                f"(`r/{p['subreddit']}` · {p.get('num_comments', 0)} 💬)"
            )
        reddit_embed.add_field(name="Top Posts", value="\n".join(lines), inline=False)
        reddit_embed.set_footer(text="Source: Reddit (r/MachineLearning, r/LocalLLaMA)")
        embeds.append(reddit_embed)

    return embeds


# ═══════════════════════════════════════════════════════════════════════════
#  Status / Quick Views
# ═══════════════════════════════════════════════════════════════════════════

def build_status_embed(arena: list, aa: list) -> discord.Embed:
    """Quick status overview for /status command."""
    embed = discord.Embed(
        title="📊 AI Model Status",
        description="Current top models from Arena and Artificial Analysis.",
        colour=COL_ARENA,
        timestamp=datetime.utcnow(),
    )

    if arena:
        lines = []
        for m in arena[:5]:
            lines.append(f"**#{m.get('rank', '?')}** {m['model_name']} — `Elo: {m.get('elo', '?')}`")
        embed.add_field(name="🏟️ Arena Top 5", value="\n".join(lines), inline=False)

    if aa:
        lines = []
        for m in aa[:5]:
            speed = f"{m['tokens_per_sec']:.0f} t/s" if m.get("tokens_per_sec") else "—"
            intel = f"IQ: {m['intelligence_index']:.1f}" if m.get("intelligence_index") else ""
            lines.append(f"**{m['model_name'][:22]}** — `{speed}` {intel}")
        embed.add_field(name="⚡ Top 5 (Artificial Analysis)", value="\n".join(lines), inline=False)

    embed.set_footer(text="📊 Arena · ⚡ Artificial Analysis")
    return embed


def build_prices_embed(aa: list) -> discord.Embed:
    """Price comparison table for /prices command."""
    embed = discord.Embed(
        title="💰 API Pricing Comparison",
        colour=COL_AA,
        timestamp=datetime.utcnow(),
    )

    table = ["```"]
    table.append(f"{'Model':<22} {'Input':>8} {'Output':>8} {'Speed':>7} {'API':>3}")
    table.append("─" * 52)
    for m in aa[:12]:
        pi = f"${m['price_input']:.2f}" if m.get('price_input') else "    —"
        po = f"${m['price_output']:.2f}" if m.get('price_output') else "    —"
        sp = f"{m['tokens_per_sec']:.0f}t/s" if m.get("tokens_per_sec") else "  —"
        api = "✅" if m.get("api_available") else "❌"
        table.append(f"{m['model_name'][:22]:<22} {pi:>8} {po:>8} {sp:>7} {api:>3}")
    table.append("```")

    embed.description = "\n".join(table)
    embed.set_footer(text="Source: Artificial Analysis (artificialanalysis.ai) · $/1M tokens")
    return embed
