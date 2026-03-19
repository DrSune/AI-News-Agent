"""
send_live_test.py – Scrape REAL data from AA API, generate overview chart,
send properly formatted messages to BOTH channels.

Overview channel: concise overview + key metrics chart
Detailed channel: full tables + all charts + blog excerpts
"""

import os, sys, time, json, requests
sys.path.insert(0, os.path.dirname(__file__))

from dotenv import load_dotenv
load_dotenv()

from benchmarks import fetch_aa_models
from scrapers import scrape_all_blogs
from charts import chart_arena_top_n, chart_price_comparison, chart_speed_comparison

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")
OVERVIEW_CH = int(os.getenv("DISCORD_CHANNEL_ID", "0"))
DETAILED_CH = int(os.getenv("DISCORD_DETAILED_CHANNEL_ID", "0"))
API = "https://discord.com/api/v10"
HEADERS = {"Authorization": f"Bot {BOT_TOKEN}"}
CHARTS_DIR = Path(__file__).parent / "data" / "charts"
CHARTS_DIR.mkdir(parents=True, exist_ok=True)


def send_msg(channel_id, embeds, files_to_attach=None):
    """Send message with optional file attachments via multipart."""
    if files_to_attach:
        payload = {"payload_json": json.dumps({"embeds": embeds})}
        files = {}
        for i, (fname, fpath) in enumerate(files_to_attach):
            files[f"files[{i}]"] = (fname, open(fpath, "rb"), "image/png")
        r = requests.post(
            f"{API}/channels/{channel_id}/messages",
            headers=HEADERS, data=payload, files=files, timeout=15,
        )
        for f in files.values():
            f[1].close()
    else:
        r = requests.post(
            f"{API}/channels/{channel_id}/messages",
            headers={**HEADERS, "Content-Type": "application/json"},
            json={"embeds": embeds}, timeout=15,
        )
    ok = "OK" if r.status_code == 200 else r.text[:150]
    print(f"  -> {r.status_code} {ok}")
    time.sleep(1.5)
    return r


def make_overview_chart(models, arena_data=None):
    """Generate a compact key-metrics overview table as an image."""
    # Filter to top frontier models by intelligence
    top = sorted(models, key=lambda x: x.get("intelligence_index") or 0, reverse=True)[:12]

    # Create a simple name-matching helper for Arena Elo
    def get_elo(model_name):
        if not arena_data: return None
        # Normalize the name for searching
        search_name = model_name.lower().replace(" ", "").replace("-", "").replace(".", "")
        if "gpt4" in search_name and "omini" not in search_name: search_name = "gpt4o"
        elif "gpt4omini" in search_name: search_name = "gpt4omini"
        elif "claude35sonnet" in search_name: search_name = "claude35sonnet"
        elif "claude35haiku" in search_name: search_name = "claude35haiku"
        elif "gemini15pro" in search_name: search_name = "gemini15pro"
        elif "gemini15flash" in search_name: search_name = "gemini15flash"
        
        for am in arena_data:
            a_name = am["model_name"].lower().replace("-", "").replace(".", "")
            # Return the first match
            if search_name in a_name or (search_name.replace("35", "3.5") in am["model_name"].lower()):
                # Fallback fuzzy matching approach
                pass
                
            # more direct simple subset matching
            parts = model_name.lower().replace(".", "").split()
            # if the main identifying parts are all in the arena name
            if all(p in a_name for p in parts[:2]): 
                return am.get("elo")
                
        # Hardcodes for popular models if basic splitting fails due to naming differences
        name_lower = model_name.lower()
        if "3.1 pro preview" in name_lower or "3.1-pro-preview" in name_lower:
            match = next((m for m in arena_data if "gemini-3.1-pro-preview" in m["model_name"].lower()), None)
            return match["elo"] if match else None
        if "5.2" in name_lower and "high" in name_lower:
            match = next((m for m in arena_data if "gpt-5.2" in m["model_name"].lower()), None)
            return match["elo"] if match else None
        if "opus 4.6" in name_lower:
            match = next((m for m in arena_data if "opus-4-6" in m["model_name"].lower()), None)
            return match["elo"] if match else None
        if "sonnet 4.6" in name_lower:
            match = next((m for m in arena_data if "sonnet-4-6" in m["model_name"].lower()), None)
            return match["elo"] if match else None
            
        return None

    fig, ax = plt.subplots(figsize=(14, 6))
    fig.patch.set_facecolor("#1a1a2e")
    ax.set_facecolor("#1a1a2e")
    ax.axis("off")

    # Column headers
    cols = ["Model", "IQ", "Code", "Math", "Tok/s", "In $/M", "Out $/M", "TTFT", "Arena Elo"]
    col_x = [0.01, 0.20, 0.28, 0.36, 0.44, 0.54, 0.65, 0.76, 0.86]

    # Header
    for j, (col, x) in enumerate(zip(cols, col_x)):
        # Color the Arena Elo header differently to denote different source
        header_color = "#E94560" if j == 8 else "#FFFFFF" 
        
        ax.text(x, 0.95, col, transform=ax.transAxes, fontsize=13,
                fontweight="heavy", color=header_color, fontfamily="monospace",
                verticalalignment="top")

    # Separator line
    ax.plot([0.01, 0.99], [0.92, 0.92], color="#FFFFFF", linewidth=1.0,
            transform=ax.transAxes)

    # Pre-calculate Elo for all top models and find the best
    top_elos = [get_elo(m["model_name"]) for m in top]
    best_elo = max((e for e in top_elos if e is not None), default=0)

    # Find "best" values in each column
    best_iq = max((m.get("intelligence_index") or 0 for m in top), default=0)
    best_code = max((m.get("coding_index") or 0 for m in top), default=0)
    best_math = max((m.get("math_index") or 0 for m in top), default=0)
    best_toks = max((m.get("tokens_per_sec") or 0 for m in top), default=0)
    
    # For price and time, lower is better (ignore 0 or None)
    valid_pi = [m.get("price_input") for m in top if m.get("price_input")]
    best_pi = min(valid_pi) if valid_pi else -1
    
    valid_po = [m.get("price_output") for m in top if m.get("price_output")]
    best_po = min(valid_po) if valid_po else -1
    
    valid_ttft = [m.get("ttft") for m in top if m.get("ttft") and m.get("ttft") < 100]
    best_ttft = min(valid_ttft) if valid_ttft else -1

    # Rows
    for i, m in enumerate(top):
        y = 0.88 - i * 0.07
        if y < 0.02:
            break

        iq = m.get("intelligence_index")
        code = m.get("coding_index")
        math = m.get("math_index")
        speed = m.get("tokens_per_sec")
        pi = m.get("price_input")
        po = m.get("price_output")
        ttft = m.get("ttft")
        elo = top_elos[i]

        row = [
            m["model_name"][:18],
            f"{iq:.1f}" if iq else "-",
            f"{code:.1f}" if code else "-",
            f"{math:.1f}" if math else "-",
            f"{speed:.0f}" if speed else "-",
            f"${pi:.2f}" if pi else "-",
            f"${po:.2f}" if po else "-",
            f"{ttft:.1f}s" if ttft and ttft < 100 else ("slow" if ttft else "-"),
            f"{elo}" if elo else "-",
        ]

        # Is this the best in category?
        is_best = [
            False,
            iq == best_iq,
            code == best_code,
            math == best_math,
            speed == best_toks,
            pi == best_pi,
            po == best_po,
            ttft == best_ttft,
            elo == best_elo and elo is not None
        ]

        # Color-code IQ (top = green, low = dim)
        iq_val = iq or 0
        if iq_val >= 45:
            color = "#06D6A0"     # bright green
        elif iq_val >= 30:
            color = "#118AB2"     # bright blue
        elif iq_val >= 15:
            color = "#FFD166"     # yellow
        else:
            color = "#B7B7A4"     # light gray

        for j, (val, x) in enumerate(zip(row, col_x)):
            c = color if j > 0 else "#FFFFFF"
            fw = "bold" if is_best[j] else "normal"
            c = "#FFFCF2" if is_best[j] else c # Highlight best even more with off-white

            ax.text(x, y, val, transform=ax.transAxes, fontsize=12,
                    fontweight=fw, color=c, fontfamily="monospace", verticalalignment="top")

        # Add a subtle horizontal line under each row
        ax.plot([0.01, 0.99], [y - 0.05, y - 0.05], color="#FFFFFF", alpha=0.15, linewidth=0.5,
                transform=ax.transAxes)

    ax.set_title("AI Model Overview (artificialanalysis.ai)",
                 color="#FFFFFF", fontsize=16, fontweight="bold", pad=15)

    path = CHARTS_DIR / "overview_table.png"
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor="#1a1a2e")
    plt.close(fig)
    print(f"  Overview chart saved: {path}")
    return str(path)


# ═══════════════════════════════════════════════════════════════════════════
#  SCRAPE REAL DATA
# ═══════════════════════════════════════════════════════════════════════════

print("=" * 60)
print("  SCRAPING REAL DATA")
print("=" * 60)

# AA
print("\n[1/3] Fetching Artificial Analysis (real API)...")
aa = fetch_aa_models()
print(f"  Got {len(aa)} models total")
for m in aa[:5]:
    iq = m.get("intelligence_index") or "?"
    speed = m.get("tokens_per_sec") or "?"
    pi = m.get("price_input") or "?"
    po = m.get("price_output") or "?"
    prov = m.get("provider") or "?"
    print(f"    {m['model_name'][:30]:30s} IQ={iq:>6} {speed:>6} tok/s  ${pi}/{po}  [{prov}]")

# Arena
print("\n[2/3] Scraping LMSYS Chatbot Arena...")
from benchmarks import fetch_arena_leaderboard
try:
    arena = fetch_arena_leaderboard()
    print(f"  Got {len(arena)} models")
    for m in (arena or [])[:5]:
        print(f"    #{m.get('rank','?')} {m['model_name']} Elo:{m.get('elo','?')}")
except Exception as e:
    print(f"  Arena scrape failed: {e}")
    arena = []

# Blogs
print("\n[3/3] Scraping blogs...")
try:
    blogs = scrape_all_blogs()
    print(f"  Got {len(blogs)} blog posts")
except Exception as e:
    print(f"  Blog scrape failed: {e}")
    blogs = []

# ═══════════════════════════════════════════════════════════════════════════
#  GENERATE CHARTS
# ═══════════════════════════════════════════════════════════════════════════

print("\n" + "=" * 60)
print("  GENERATING CHARTS")
print("=" * 60)

overview_img = make_overview_chart(aa, arena)

charts = {}
if arena:
    try:
        charts["arena"] = str(chart_arena_top_n(arena, 10))
        print(f"  Arena chart: OK")
    except Exception as e:
        print(f"  Arena chart failed: {e}")

try:
    charts["price"] = str(chart_price_comparison(aa, 10))
    print(f"  Price chart: OK")
except Exception as e:
    print(f"  Price chart failed: {e}")

try:
    charts["speed"] = str(chart_speed_comparison(aa, 10))
    print(f"  Speed chart: OK")
except Exception as e:
    print(f"  Speed chart failed: {e}")


# ═══════════════════════════════════════════════════════════════════════════
#  SEND TO #news-overview (CONCISE)
# ═══════════════════════════════════════════════════════════════════════════

print("\n" + "=" * 60)
print("  SENDING TO #news-overview")
print("=" * 60)

# Top 5 by intelligence - one-liner each
top5 = aa[:5]
summary_lines = []
for i, m in enumerate(top5, 1):
    iq = m.get("intelligence_index") or 0
    speed = m.get("tokens_per_sec") or 0
    pi = m.get("price_input") or 0
    prov = (m.get("provider") or "?")[:8]
    summary_lines.append(f"**{i}.** {m['model_name']} — IQ `{iq:.1f}` · `{speed:.0f}` tok/s · ${pi:.2f}/M · {prov}")

# Blog links (readable text, not URLs)
source_icons = {"openai": "\U0001f7e2", "anthropic": "\U0001f7e0", "google": "\U0001f535", "lmsys": "\U0001f3df\ufe0f"}
blog_lines = []
for b in blogs[:4]:
    icon = source_icons.get(b["source"], "\U0001f4f0")
    title = b["title"][:50]
    url = b.get("url", "")
    blog_lines.append(f"{icon} [{title}]({url})")

overview_fields = [
    {"name": "\U0001f9e0 Top 5 Models (artificialanalysis.ai)", "value": "\n".join(summary_lines), "inline": False},
]
if blog_lines:
    overview_fields.append({"name": "\U0001f4f0 Latest Blog Posts", "value": "\n".join(blog_lines), "inline": False})

# Quick highlights
fastest = max(aa, key=lambda x: x.get("tokens_per_sec") or 0)
cheapest = min(aa, key=lambda x: x.get("price_input") or 999)
overview_fields.append({"name": "\u26a1 Highlights:", "value":
    f"**\u26a1 Fastest:** {fastest['model_name']} ({fastest.get('tokens_per_sec',0):.0f} tok/s)\n"
    f"**\U0001f4b5 Cheapest:** {cheapest['model_name']} (${cheapest.get('price_input',0):.3f}/M in)\n"
    f"**\U0001f9e0 Smartest:** {top5[0]['model_name']} (IQ: {top5[0].get('intelligence_index',0):.1f})",
    "inline": False,
})

# Add Arena top 5 to the overview fields as well
if "arena" in charts:
    arena_top = []
    for i, m in enumerate((arena or [])[:5], 1):
        arena_top.append(f"**{i}.** {m['model_name']} — Elo `{m.get('elo','?')}`")
    
    # Add a blank field for spacing
    overview_fields.append({"name": "\u200b", "value": "\u200b", "inline": False})
    
    overview_fields.append({
        "name": "\U0001f3c6 LMSYS Chatbot Arena Rankings:", 
        "value": "\n".join(arena_top), 
        "inline": False
    })

print("\n  Sending combined overview with charts...")

# Attach ONLY the overview chart to the overview channel, as requested
files_to_attach = [("overview_table.png", overview_img)]

embeds = [{
    "title": "\U0001f4ca AI Model Overview",
    "description": "Scan the key metrics — `/detailed <model>` for deep dive",
    "color": 0x4ECDC4,
    "fields": overview_fields,
    "image": {"url": "attachment://overview_table.png"},
    "footer": {"text": "Data: artificialanalysis.ai & lmsys.org · Blogs: company sites"},
}]

send_msg(OVERVIEW_CH, embeds, files_to_attach)


# ═══════════════════════════════════════════════════════════════════════════
#  SEND TO #detailed-news (FULL DEPTH)
# ═══════════════════════════════════════════════════════════════════════════

print("\n" + "=" * 60)
print("  SENDING TO #detailed-news")
print("=" * 60)

# 1. Full model table as image
print("\n  [1/5] Overview table (AA)...")
send_msg(DETAILED_CH, [{
    "title": "\u26a1 Full Model Comparison (artificialanalysis.ai)",
    "description": "All frontier models ranked by Intelligence Index",
    "color": 0x4ECDC4,
    "image": {"url": "attachment://overview_table.png"},
    "footer": {"text": "Source: artificialanalysis.ai API · IQ = Intelligence Index · Prices per 1M tokens"},
}], [("overview_table.png", overview_img)])

# 2. Arena chart
if "arena" in charts:
    print("  [2/5] Arena leaderboard (lmsys.org)...")
    send_msg(DETAILED_CH, [{
        "title": "\U0001f3c6 LMSYS Chatbot Arena — Full Leaderboard",
        "description": "Human preference Elo rankings from pairwise comparisons",
        "color": 0xE94560,
        "image": {"url": "attachment://arena_top.png"},
        "footer": {"text": "Source: lmsys.org · HuggingFace Spaces · Elo = human preference votes"},
    }], [("arena_top.png", charts["arena"])])

# 3. Price chart
if "price" in charts:
    print("  [3/5] Price comparison chart (AA)...")
    send_msg(DETAILED_CH, [{
        "title": "\U0001f4b0 API Pricing Comparison (artificialanalysis.ai)",
        "color": 0xE94560,
        "image": {"url": "attachment://price_comparison.png"},
        "footer": {"text": "Source: artificialanalysis.ai · Input and Output prices per 1M tokens"},
    }], [("price_comparison.png", charts["price"])])

# 4. Speed chart
if "speed" in charts:
    print("  [4/5] Speed comparison chart (AA)...")
    send_msg(DETAILED_CH, [{
        "title": "\u26a1 Speed Rankings (artificialanalysis.ai)",
        "color": 0x00B4D8,
        "image": {"url": "attachment://speed_comparison.png"},
        "footer": {"text": "Source: artificialanalysis.ai · Median output tokens per second"},
    }], [("speed_comparison.png", charts["speed"])])

# 3. Blog posts with clickable titles + excerpts
if blogs:
    print("  [4] Blog posts with excerpts...")
    blog_fields = []
    for b in blogs[:5]:
        icon = source_icons.get(b["source"], "\U0001f4f0")
        body = b.get("body_text", b.get("summary", ""))[:200]
        url = b.get("url", "")
        if body:
            val = f'*"{body}..."*\n[Read full post \u2192]({url})'
        else:
            val = f"[Read post \u2192]({url})"
        blog_fields.append({
            "name": f"{icon} {b['source'].upper()}: {b['title'][:55]}",
            "value": val, "inline": False,
        })
    send_msg(DETAILED_CH, [{
        "title": "\U0001f4dd Blog Posts — Publisher Statements",
        "description": "What the companies are saying:",
        "color": 0x06D6A0,
        "fields": blog_fields,
        "footer": {"text": "Sources: openai.com · anthropic.com · blog.google · lmsys.org"},
    }])

print("\n" + "=" * 60)
print("  ALL MESSAGES SENT!")
print("  Check both #news-overview and #detailed-news")
print("=" * 60)
