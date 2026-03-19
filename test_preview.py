"""
test_preview.py – Generate a full preview of all Discord outputs.
Populates a temporary DB with realistic sample data, generates all charts,
and prints what each Discord embed would look like.

Run:  python test_preview.py
"""

import os
import sys
from pathlib import Path
from datetime import datetime

# Ensure we can import from the project
sys.path.insert(0, str(Path(__file__).parent))

from database import Database
from charts import (
    chart_arena_top_n, chart_arena_elo_changes, chart_price_comparison,
    chart_speed_comparison, chart_intelligence_vs_price, chart_model_radar,
    chart_reddit_sentiment,
)
from config import CHARTS_DIR

# ═══════════════════════════════════════════════════════════════════════════
#  Realistic Sample Data (March 2026)
# ═══════════════════════════════════════════════════════════════════════════

ARENA_CURRENT = [
    {"model_name": "Gemini-2.5-Pro",       "elo": 1385, "rank": 1, "ci_lower": 3, "ci_upper": 4, "votes": 182400},
    {"model_name": "GPT-5",                "elo": 1372, "rank": 2, "ci_lower": 4, "ci_upper": 5, "votes": 156800},
    {"model_name": "Claude Opus 4",        "elo": 1358, "rank": 3, "ci_lower": 3, "ci_upper": 4, "votes": 134200},
    {"model_name": "Grok-4",               "elo": 1341, "rank": 4, "ci_lower": 5, "ci_upper": 6, "votes": 98500},
    {"model_name": "Gemini-2.5-Flash",     "elo": 1325, "rank": 5, "ci_lower": 3, "ci_upper": 4, "votes": 112300},
    {"model_name": "Claude Sonnet 4",      "elo": 1312, "rank": 6, "ci_lower": 4, "ci_upper": 5, "votes": 145600},
    {"model_name": "GPT-5-mini",           "elo": 1298, "rank": 7, "ci_lower": 3, "ci_upper": 4, "votes": 89700},
    {"model_name": "Llama-4-405B",         "elo": 1275, "rank": 8, "ci_lower": 5, "ci_upper": 6, "votes": 67800},
    {"model_name": "DeepSeek-R2",          "elo": 1268, "rank": 9, "ci_lower": 4, "ci_upper": 5, "votes": 58900},
    {"model_name": "Mistral-Large-3",      "elo": 1245, "rank": 10,"ci_lower": 5, "ci_upper": 6, "votes": 45300},
]

ARENA_PREVIOUS = [
    {"model_name": "GPT-5",                "elo": 1368, "rank": 1, "ci_lower": 4, "ci_upper": 5, "votes": 150200},
    {"model_name": "Gemini-2.5-Pro",       "elo": 1362, "rank": 2, "ci_lower": 3, "ci_upper": 4, "votes": 175800},
    {"model_name": "Claude Opus 4",        "elo": 1355, "rank": 3, "ci_lower": 3, "ci_upper": 4, "votes": 130100},
    {"model_name": "Grok-4",               "elo": 1338, "rank": 4, "ci_lower": 5, "ci_upper": 6, "votes": 92400},
    {"model_name": "Claude Sonnet 4",      "elo": 1318, "rank": 5, "ci_lower": 4, "ci_upper": 5, "votes": 140200},
    {"model_name": "Gemini-2.5-Flash",     "elo": 1310, "rank": 6, "ci_lower": 3, "ci_upper": 4, "votes": 108900},
    {"model_name": "GPT-5-mini",           "elo": 1295, "rank": 7, "ci_lower": 3, "ci_upper": 4, "votes": 85600},
    {"model_name": "Llama-4-405B",         "elo": 1272, "rank": 8, "ci_lower": 5, "ci_upper": 6, "votes": 64300},
    {"model_name": "DeepSeek-R2",          "elo": 1260, "rank": 9, "ci_lower": 4, "ci_upper": 5, "votes": 55200},
    {"model_name": "Mistral-Large-3",      "elo": 1240, "rank": 10,"ci_lower": 5, "ci_upper": 6, "votes": 42100},
]

AA_MODELS = [
    {"model_name": "GPT-5",           "model_id": "gpt-5",           "intelligence_index": 82.3, "tokens_per_sec": 148, "price_input": 5.00, "price_output": 15.00, "context_window": 256000, "api_available": 1, "provider": "OpenAI"},
    {"model_name": "Claude Opus 4",   "model_id": "claude-opus-4",   "intelligence_index": 80.7, "tokens_per_sec": 92,  "price_input": 15.00,"price_output": 75.00, "context_window": 200000, "api_available": 1, "provider": "Anthropic"},
    {"model_name": "Gemini-2.5-Pro",  "model_id": "gemini-2.5-pro",  "intelligence_index": 83.1, "tokens_per_sec": 195, "price_input": 1.25, "price_output": 5.00,  "context_window": 1000000,"api_available": 1, "provider": "Google"},
    {"model_name": "Grok-4",          "model_id": "grok-4",          "intelligence_index": 76.8, "tokens_per_sec": 210, "price_input": 3.00, "price_output": 9.00,  "context_window": 131072, "api_available": 1, "provider": "xAI"},
    {"model_name": "Gemini-2.5-Flash","model_id": "gemini-2.5-flash","intelligence_index": 72.5, "tokens_per_sec": 420, "price_input": 0.15, "price_output": 0.60,  "context_window": 1000000,"api_available": 1, "provider": "Google"},
    {"model_name": "Claude Sonnet 4", "model_id": "claude-sonnet-4", "intelligence_index": 77.2, "tokens_per_sec": 165, "price_input": 3.00, "price_output": 15.00, "context_window": 200000, "api_available": 1, "provider": "Anthropic"},
    {"model_name": "GPT-5-mini",      "model_id": "gpt-5-mini",      "intelligence_index": 71.4, "tokens_per_sec": 310, "price_input": 0.40, "price_output": 1.60,  "context_window": 128000, "api_available": 1, "provider": "OpenAI"},
    {"model_name": "Llama-4-405B",    "model_id": "llama-4-405b",    "intelligence_index": 69.8, "tokens_per_sec": 85,  "price_input": 2.00, "price_output": 6.00,  "context_window": 131072, "api_available": 1, "provider": "Meta"},
    {"model_name": "DeepSeek-R2",     "model_id": "deepseek-r2",     "intelligence_index": 74.1, "tokens_per_sec": 135, "price_input": 0.55, "price_output": 2.19,  "context_window": 65536,  "api_available": 1, "provider": "DeepSeek"},
    {"model_name": "Mistral-Large-3", "model_id": "mistral-large-3", "intelligence_index": 66.2, "tokens_per_sec": 175, "price_input": 2.00, "price_output": 6.00,  "context_window": 128000, "api_available": 1, "provider": "Mistral"},
]

BLOG_POSTS = [
    {
        "source": "openai", "url": "https://openai.com/news/gpt-5-system-card",
        "title": "GPT-5 System Card: Advancing Reasoning and Safety",
        "summary": "Today we release the GPT-5 system card detailing our most capable model to date...",
        "body_text": "GPT-5 represents a significant leap in reasoning capabilities, achieving state-of-the-art results on GPQA, MATH-500, and SWE-bench. The model demonstrates substantially improved instruction following and reduced hallucination rates compared to GPT-4o. We have implemented enhanced safety measures including improved refusal training and a new Constitutional AI approach.",
        "published": "2026-03-04",
    },
    {
        "source": "anthropic", "url": "https://anthropic.com/news/claude-opus-4-benchmarks",
        "title": "Claude Opus 4: Setting New Standards in AI Safety and Capability",
        "summary": "Claude Opus 4 achieves breakthrough performance while maintaining Anthropic's commitment to safety...",
        "body_text": "With Claude Opus 4, we've pushed the frontier of what's possible with responsible AI development. The model scores 89.4% on GPQA Diamond, 96.2% on MATH-500, and demonstrates remarkable ability in agentic coding tasks. Pricing starts at $15/M input tokens and $75/M output tokens, reflecting the model's premium capabilities.",
        "published": "2026-03-03",
    },
    {
        "source": "google", "url": "https://blog.google/technology/ai/gemini-25-pro-flash",
        "title": "Gemini 2.5 Pro and Flash: Our Most Efficient Models Yet",
        "summary": "Introducing Gemini 2.5 with 1M token context window and breakthrough efficiency...",
        "body_text": "Gemini 2.5 Pro leads the Chatbot Arena leaderboard while offering the most competitive pricing in its class at $1.25/M input tokens. Gemini 2.5 Flash delivers 420 tokens/second at just $0.15/M input — making it ideal for production workloads. Both models support up to 1 million tokens of context.",
        "published": "2026-03-02",
    },
    {
        "source": "lmsys", "url": "https://lmsys.org/blog/2026-03-01-arena-update",
        "title": "Chatbot Arena Update: Gemini 2.5 Pro Takes the Lead",
        "summary": "Monthly update on the Chatbot Arena leaderboard rankings...",
        "body_text": "In our latest arena update, Gemini 2.5 Pro has overtaken GPT-5 for the #1 position with an Elo of 1385. The margin remains tight with GPT-5 at 1372 and Claude Opus 4 at 1358. Notable movers include Gemini 2.5 Flash which jumped from #6 to #5.",
        "published": "2026-03-01",
    },
]

REDDIT_POSTS = [
    {"post_id": "abc123", "subreddit": "MachineLearning", "title": "[R] GPT-5 vs Claude Opus 4 vs Gemini 2.5 Pro — comprehensive benchmark comparison", "score": 2847, "num_comments": 634, "url": "https://reddit.com/r/MachineLearning/abc123", "keyword": "GPT-5"},
    {"post_id": "def456", "subreddit": "LocalLLaMA", "title": "Llama 4 405B is surprisingly competitive with GPT-5 in coding benchmarks", "score": 1923, "num_comments": 412, "url": "https://reddit.com/r/LocalLLaMA/def456", "keyword": "GPT-5"},
    {"post_id": "ghi789", "subreddit": "MachineLearning", "title": "[D] Claude 4 Opus pricing is insane — $75/M output tokens, is it worth it?", "score": 1456, "num_comments": 389, "url": "https://reddit.com/r/MachineLearning/ghi789", "keyword": "Claude 4"},
    {"post_id": "jkl012", "subreddit": "LocalLLaMA", "title": "Gemini 2.5 Flash at $0.15/M input is a game changer for production apps", "score": 1234, "num_comments": 287, "url": "https://reddit.com/r/LocalLLaMA/jkl012", "keyword": "Gemini 3"},
    {"post_id": "mno345", "subreddit": "MachineLearning", "title": "[N] Grok-4 released with 210 tok/s — fastest frontier model yet", "score": 987, "num_comments": 198, "url": "https://reddit.com/r/MachineLearning/mno345", "keyword": "Grok"},
]

DETAILED_MODEL = {
    "model_name": "GPT-5",
    "model_id": "gpt-5",
    "intelligence_index": 82.3,
    "tokens_per_sec": 148,
    "price_input": 5.00,
    "price_output": 15.00,
    "context_window": 256000,
    "api_available": 1,
    "provider": "OpenAI",
    "benchmarks": {
        "coding_index": 85.2,
        "math_index": 88.7,
        "reasoning_index": 79.4,
        "knowledge_index": 83.1,
        "instruction_following_index": 76.8,
        "creative_writing_index": 72.3,
    },
    "providers": [
        {"provider": "OpenAI Direct",  "tokens_per_sec": 148, "ttft_ms": 320,  "price_input": 5.00,  "price_output": 15.00},
        {"provider": "Azure OpenAI",   "tokens_per_sec": 142, "ttft_ms": 380,  "price_input": 5.00,  "price_output": 15.00},
        {"provider": "Amazon Bedrock", "tokens_per_sec": 135, "ttft_ms": 450,  "price_input": 5.50,  "price_output": 16.50},
    ],
    "median_output_speed": 148,
    "p5_output_speed": 89,
    "p95_output_speed": 195,
}


def print_section(title):
    w = 70
    print(f"\n{'═' * w}")
    print(f"  {title}")
    print(f"{'═' * w}\n")


def preview_embed(embed_dict):
    """Pretty-print a Discord embed as it would appear."""
    title = embed_dict.get("title", "")
    desc = embed_dict.get("description", "")
    fields = embed_dict.get("fields", [])
    footer = embed_dict.get("footer", "")

    print(f"  ┌{'─' * 60}┐")
    if title:
        print(f"  │ {title:<58} │")
    if desc:
        for line in desc.split("\n"):
            print(f"  │ {line[:58]:<58} │")
    print(f"  │{'─' * 60}│")
    for f in fields:
        name = f.get("name", "")
        value = f.get("value", "")
        print(f"  │ {name:<58} │")
        for line in value.split("\n"):
            print(f"  │   {line[:56]:<56} │")
        print(f"  │{'─' * 60}│")
    if footer:
        print(f"  │ {footer:<58} │")
    print(f"  └{'─' * 60}┘")


def main():
    print("\n" + "█" * 70)
    print("  AI NEWS MONITOR — Discord Output Preview")
    print("  Sample data · March 2026")
    print("█" * 70)

    # ── Populate DB ──
    db = Database(":memory:")
    db.insert_arena_snapshot(ARENA_PREVIOUS)
    db.insert_arena_snapshot(ARENA_CURRENT)
    db.insert_aa_snapshot(AA_MODELS)
    for b in BLOG_POSTS:
        db.insert_blog_post(b["source"], b["url"], b["title"], b["summary"], b["body_text"], b["published"])
    for r in REDDIT_POSTS:
        db.insert_reddit_post(r["post_id"], r["subreddit"], r["title"], r["score"], r["num_comments"], r["url"], r["keyword"])

    # ══════════════════════════════════════════════════════════════════
    # 1. ARENA ALERT
    # ══════════════════════════════════════════════════════════════════
    print_section("🚀 ALERT: New Arena Top 3 Entry")
    preview_embed({
        "title": "🚀 New Arena Top 1: Gemini-2.5-Pro",
        "description": "**Gemini-2.5-Pro** has entered the Chatbot Arena Top 3!",
        "fields": [
            {"name": "📊 Arena Elo",   "value": "`1385 (+23)`"},
            {"name": "🏆 Rank",        "value": "`#1`"},
            {"name": "⚡ Speed",       "value": "`195 tok/s`"},
            {"name": "🔌 API Status",  "value": "✅ Available"},
            {"name": "💰 Pricing",     "value": "In: $1.25 / Out: $5.00 per 1M tokens"},
        ],
        "footer": "📊 Arena · ⚡ Artificial Analysis",
    })

    # ══════════════════════════════════════════════════════════════════
    # 2. BLOG ALERT
    # ══════════════════════════════════════════════════════════════════
    print_section("📰 ALERT: New Blog Post")
    preview_embed({
        "title": "🟢 New Post: GPT-5 System Card: Advancing Reasoning and Safety",
        "description": "Today we release the GPT-5 system card detailing our most capable model...",
        "fields": [
            {"name": "📰 Source",     "value": "`OPENAI`"},
            {"name": "📅 Published",  "value": "2026-03-04"},
            {"name": "📝 Publisher Statement", "value": "\"GPT-5 represents a significant leap in reasoning capabilities, achieving\nstate-of-the-art results on GPQA, MATH-500, and SWE-bench. The model\ndemonstrates substantially improved instruction following...\""},
        ],
        "footer": "Source: openai",
    })

    # ══════════════════════════════════════════════════════════════════
    # 3. MORNING DIGEST
    # ══════════════════════════════════════════════════════════════════
    print_section("🌅 MORNING DIGEST (08:00)")
    prev_map = {m["model_name"]: m["elo"] for m in ARENA_PREVIOUS}
    preview_embed({
        "title": "🌅 Morning AI Briefing",
        "description": "Quick overnight summary of the AI landscape.",
        "fields": [
            {"name": "📊 Arena Top 3", "value": "\n".join([
                f"**#{m['rank']}** {m['model_name']} — `{m['elo']} ({m['elo']-prev_map.get(m['model_name'],m['elo']):+.0f})`"
                for m in ARENA_CURRENT[:3]
            ])},
            {"name": "📰 Latest Blog Posts", "value": "\n".join([
                f"{'🟢' if b['source']=='openai' else '🟠' if b['source']=='anthropic' else '🔵' if b['source']=='google' else '🏟️'} {b['title'][:60]}"
                for b in BLOG_POSTS[:4]
            ])},
            {"name": "💰 Top Model Prices ($/1M tokens)", "value": "\n".join([
                f"**{m['model_name']}** — In: ${m['price_input']:.2f} / Out: ${m['price_output']:.2f}"
                for m in sorted(AA_MODELS, key=lambda x: x['intelligence_index'], reverse=True)[:3]
            ])},
        ],
        "footer": "📊 Arena · ⚡ Artificial Analysis · 📰 Blogs",
    })

    # ══════════════════════════════════════════════════════════════════
    # 4. MIDDAY EXTRA
    # ══════════════════════════════════════════════════════════════════
    print_section("☀️ MIDDAY UPDATE (13:00)")
    speed_sorted = sorted(AA_MODELS, key=lambda m: m["tokens_per_sec"], reverse=True)
    preview_embed({
        "title": "☀️ Midday Update — Speed & Community",
        "fields": [
            {"name": "⚡ Fastest Models", "value": "\n".join([
                f"✅ **{m['model_name']}** — `{m['tokens_per_sec']} tok/s`"
                for m in speed_sorted[:5]
            ])},
            {"name": "💬 Reddit Trending", "value": "\n".join([
                f"🔺 **{p['score']}** | {p['title'][:55]}\n    (r/{p['subreddit']} · {p['num_comments']} comments)"
                for p in REDDIT_POSTS[:4]
            ])},
        ],
        "footer": "⚡ Artificial Analysis · 💬 Reddit",
    })

    # ══════════════════════════════════════════════════════════════════
    # 5. EVENING DETAIL
    # ══════════════════════════════════════════════════════════════════
    print_section("🌙 EVENING DEEP DIVE (18:00)")
    table_lines = []
    table_lines.append(f"{'Model':<22} {'Intel':>5} {'Tok/s':>6} {'In$':>6} {'Out$':>7} {'API':>3}")
    table_lines.append("─" * 55)
    for m in sorted(AA_MODELS, key=lambda x: x['intelligence_index'], reverse=True)[:8]:
        table_lines.append(
            f"{m['model_name'][:22]:<22} {m['intelligence_index']:>5.1f} {m['tokens_per_sec']:>6} ${m['price_input']:>5.2f} ${m['price_output']:>6.2f} {'✅':>3}"
        )

    preview_embed({
        "title": "🌙 Evening Deep Dive",
        "description": "Full analysis with publisher claims vs benchmarks.",
        "fields": [
            {"name": "📊 Model Comparison Table (⚡ Artificial Analysis)", "value": "\n".join(table_lines)},
            {"name": "🟢 OPENAI: GPT-5 System Card: Advancing Reasoning",
             "value": "\"GPT-5 represents a significant leap in reasoning\ncapabilities, achieving state-of-the-art results on GPQA,\nMATH-500, and SWE-bench...\"\n→ Read more"},
            {"name": "🟠 ANTHROPIC: Claude Opus 4: Setting New Standards",
             "value": "\"With Claude Opus 4, we've pushed the frontier of\nwhat's possible with responsible AI development. The model\nscores 89.4% on GPQA Diamond, 96.2% on MATH-500...\"\n→ Read more"},
        ],
        "footer": "📊 Arena · ⚡ Artificial Analysis · 📰 Publishers",
    })

    # ══════════════════════════════════════════════════════════════════
    # 6. /detailed GPT-5
    # ══════════════════════════════════════════════════════════════════
    print_section("🔍 /detailed GPT-5")
    preview_embed({
        "title": "🔍 Detailed: GPT-5",
        "fields": [
            {"name": "📊 Arena (LMSYS Chatbot Arena)", "value": "**Rank:** #2\n**Elo:** 1372\n**Votes:** 156,800"},
            {"name": "⚡ Performance (Artificial Analysis)", "value": "**Intelligence:** 82.3\n**Speed:** 148 tok/s\n**Input:** $5.00/1M\n**Output:** $15.00/1M\n**Context:** 256,000 tokens\n**API:** ✅ Yes"},
        ],
    })
    preview_embed({
        "title": "📈 Benchmark Breakdown — GPT-5",
        "fields": [
            {"name": "Coding",                 "value": "`85.2`"},
            {"name": "Math",                   "value": "`88.7`"},
            {"name": "Reasoning",              "value": "`79.4`"},
            {"name": "Knowledge",              "value": "`83.1`"},
            {"name": "Instruction Following",  "value": "`76.8`"},
            {"name": "Creative Writing",       "value": "`72.3`"},
            {"name": "🏢 Provider Performance", "value": "**OpenAI Direct** — 148 tok/s · TTFT: 320ms\n**Azure OpenAI** — 142 tok/s · TTFT: 380ms\n**Amazon Bedrock** — 135 tok/s · TTFT: 450ms"},
            {"name": "⚡ Speed Distribution",   "value": "**Median:** 148 tok/s\n**P5 (slow):** 89 tok/s\n**P95 (fast):** 195 tok/s"},
        ],
        "footer": "Source: Artificial Analysis (artificialanalysis.ai)",
    })

    # ══════════════════════════════════════════════════════════════════
    # 7. /prices
    # ══════════════════════════════════════════════════════════════════
    print_section("💰 /prices")
    price_lines = []
    price_lines.append(f"{'Model':<22} {'Input':>8} {'Output':>8} {'Speed':>7} {'API':>3}")
    price_lines.append("─" * 52)
    for m in sorted(AA_MODELS, key=lambda x: x['intelligence_index'], reverse=True):
        price_lines.append(
            f"{m['model_name'][:22]:<22} ${m['price_input']:>6.2f} ${m['price_output']:>6.2f} {m['tokens_per_sec']:>4}t/s {'✅':>3}"
        )
    preview_embed({
        "title": "💰 API Pricing Comparison",
        "description": "\n".join(price_lines),
        "footer": "Source: Artificial Analysis · $/1M tokens",
    })

    # ══════════════════════════════════════════════════════════════════
    # GENERATE CHARTS
    # ══════════════════════════════════════════════════════════════════
    print_section("📊 GENERATING CHARTS")

    charts = {}
    charts["Arena Top 10"]        = chart_arena_top_n(ARENA_CURRENT, 10)
    charts["Arena Elo Changes"]   = chart_arena_elo_changes(ARENA_CURRENT, ARENA_PREVIOUS)
    charts["Price Comparison"]    = chart_price_comparison(AA_MODELS, 10)
    charts["Speed Comparison"]    = chart_speed_comparison(AA_MODELS, 10)
    charts["Intelligence vs Price"] = chart_intelligence_vs_price(AA_MODELS, 10)
    charts["Model Radar (GPT-5)"] = chart_model_radar(DETAILED_MODEL)
    charts["Reddit Sentiment"]    = chart_reddit_sentiment(REDDIT_POSTS)

    for name, path in charts.items():
        print(f"  ✅ {name:<25} → {path}")

    print(f"\n  All charts saved to: {CHARTS_DIR}")
    print(f"  Open the charts/ folder to preview the visualizations!")

    # ══════════════════════════════════════════════════════════════════
    # SUMMARY
    # ══════════════════════════════════════════════════════════════════
    print_section("PREVIEW COMPLETE")
    print("  The above shows exactly what gets sent to Discord.")
    print("  Charts are attached as images alongside these embeds.")
    print(f"\n  Chart files are in: {CHARTS_DIR}")
    print("  Run 'python main.py' with your .env to go live!\n")


if __name__ == "__main__":
    main()
