"""Send detailed sample messages to the detailed-news channel."""
import requests
import time

# Detailed-news channel webhook - need to create one or use bot
# For now, using the existing webhook but posting to detailed channel via bot
# We'll send directly via webhook to show the format

WEBHOOK = "https://discord.com/api/webhooks/1479236277172703433/avLrDxTbx0p0Pcy_ooI7Gu_WZmQY19wdLs0abxno_OvWPIefPqIHKbRsowDwJ7py7OPK"
BOT_NAME = "AI News Monitor"
AVATAR = "https://cdn-icons-png.flaticon.com/512/4712/4712027.png"

# We need a webhook in the detailed channel. For now, let's use the bot token
# to send directly to the detailed channel.

import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from dotenv import load_dotenv
load_dotenv()

BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")
DETAILED_CHANNEL_ID = 1479236204183425336
HEADERS = {"Authorization": f"Bot {BOT_TOKEN}", "Content-Type": "application/json"}
API_BASE = "https://discord.com/api/v10"

import json


def send_to_channel(channel_id, content=None, embeds=None):
    """Send a message to a channel using the bot token."""
    payload = {}
    if content:
        payload["content"] = content
    if embeds:
        payload["embeds"] = embeds
    r = requests.post(
        f"{API_BASE}/channels/{channel_id}/messages",
        headers=HEADERS,
        json=payload,
        timeout=10,
    )
    print(f"  Status: {r.status_code} {'OK' if r.status_code == 200 else r.text[:200]}")
    time.sleep(1.5)
    return r


# ── Full Status Overview ──
print("Sending full status to detailed-news...")
table = (
    "```\n"
    "Model                Intel Tok/s    In     Out   API\n"
    "\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\n"
    "Gemini-2.5-Pro       83.1   195  $1.25  $5.00  \u2705\n"
    "GPT-5                82.3   148  $5.00 $15.00  \u2705\n"
    "Claude Opus 4        80.7    92 $15.00 $75.00  \u2705\n"
    "Claude Sonnet 4      77.2   165  $3.00 $15.00  \u2705\n"
    "Grok-4               76.8   210  $3.00  $9.00  \u2705\n"
    "DeepSeek-R2          74.1   135  $0.55  $2.19  \u2705\n"
    "Gemini-2.5-Flash     72.5   420  $0.15  $0.60  \u2705\n"
    "GPT-5-mini           71.4   310  $0.40  $1.60  \u2705\n"
    "Llama-4-405B         69.8    85  $2.00  $6.00  \u2705\n"
    "Mistral-Large-3      66.2   175  $2.00  $6.00  \u2705\n"
    "```"
)
send_to_channel(DETAILED_CHANNEL_ID, embeds=[{
    "title": "\U0001f4ca Full Model Overview \u2014 March 5, 2026",
    "description": table,
    "color": 0x4ECDC4,
    "footer": {"text": "\u26a1 Artificial Analysis \u00b7 Updated every 30 min"},
}])

# ── Detailed Model Card: GPT-5 ──
print("Sending GPT-5 detail card...")
send_to_channel(DETAILED_CHANNEL_ID, embeds=[
    {
        "title": "\U0001f50d GPT-5 \u2014 Full Profile",
        "color": 0x4ECDC4,
        "fields": [
            {"name": "\U0001f4ca Arena (LMSYS)", "value":
                "**Rank:** #2\n**Elo:** 1372 (+4)\n**Votes:** 156,800", "inline": True},
            {"name": "\u26a1 Performance", "value":
                "**Intelligence:** 82.3\n**Speed:** 148 tok/s\n"
                "**In:** $5.00/1M \u00b7 **Out:** $15.00/1M\n"
                "**Context:** 256K \u00b7 **API:** \u2705", "inline": True},
        ],
    },
    {
        "title": "\U0001f4c8 Benchmark Scores",
        "description": "Compared to previous snapshot (\u0394 = change)",
        "color": 0x4ECDC4,
        "fields": [
            {"name": "\U0001f4bb Coding",    "value": "`85.2` (\u25b2 +1.3)", "inline": True},
            {"name": "\U0001f9ee Math",      "value": "`88.7` (\u25b2 +0.8)", "inline": True},
            {"name": "\U0001f9e0 Reasoning", "value": "`79.4` (\u25b2 +2.1)", "inline": True},
            {"name": "\U0001f4da Knowledge", "value": "`83.1` (\u25b2 +0.5)", "inline": True},
            {"name": "\U0001f4cb Instruct",  "value": "`76.8` (\u25bc -0.2)", "inline": True},
            {"name": "\u270d\ufe0f Writing", "value": "`72.3` (\u25b2 +1.0)", "inline": True},
        ],
        "footer": {"text": "Source: Artificial Analysis \u00b7 \u0394 vs 7 days ago"},
    },
    {
        "title": "\U0001f3e2 Provider Comparison \u2014 GPT-5",
        "color": 0x4ECDC4,
        "description": (
            "```\n"
            "Provider           Tok/s  TTFT    In      Out\n"
            "\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\n"
            "OpenAI Direct       148   320ms  $5.00  $15.00\n"
            "Azure OpenAI        142   380ms  $5.00  $15.00\n"
            "Amazon Bedrock      135   450ms  $5.50  $16.50\n"
            "```"
        ),
        "footer": {"text": "Source: Artificial Analysis"},
    },
])

# ── Benchmark History Comparison ──
print("Sending benchmark history comparison...")
send_to_channel(DETAILED_CHANNEL_ID, embeds=[{
    "title": "\U0001f4c9 Benchmark History \u2014 Top 5 Models (7-day trend)",
    "color": 0xFF6B6B,
    "description": (
        "```\n"
        "Model             Intel   7d   Tok/s   7d    In$    7d\n"
        "\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\n"
        "Gemini-2.5-Pro    83.1  +1.2   195  +12  $1.25    \u2014\n"
        "GPT-5             82.3  +0.8   148   +5  $5.00    \u2014\n"
        "Claude Opus 4     80.7  +0.3    92   +3 $15.00    \u2014\n"
        "Grok-4            76.8  +2.4   210  +25  $3.00  -$1\n"
        "DeepSeek-R2       74.1    \u2014    135    \u2014  $0.55    \u2014\n"
        "```"
    ),
    "footer": {"text": "\u0394 = change vs 7 days ago \u00b7 Stored in local SQLite"},
}])

# ── Publisher Statements vs Reality ──
print("Sending publisher vs benchmark comparison...")
send_to_channel(DETAILED_CHANNEL_ID, embeds=[{
    "title": "\U0001f4dd Publisher Claims vs Benchmarks",
    "color": 0x06D6A0,
    "fields": [
        {"name": "\U0001f7e2 OPENAI says:", "value":
            '*"GPT-5 represents a significant leap in reasoning '
            'capabilities, achieving state-of-the-art results on '
            'GPQA, MATH-500, and SWE-bench."*', "inline": False},
        {"name": "\U0001f4ca Reality check:", "value":
            "\u2705 **Math:** 88.7 (ranked #1)\n"
            "\u2705 **Coding:** 85.2 (ranked #1 on SWE-bench)\n"
            "\u26a0\ufe0f **Overall Arena:** #2 (behind Gemini-2.5-Pro)\n"
            "\u274c **Speed:** 148 tok/s (4th fastest)", "inline": False},
        {"name": "\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500", "value": "\u200b", "inline": False},
        {"name": "\U0001f7e0 ANTHROPIC says:", "value":
            '*"Claude Opus 4 scores 89.4% on GPQA Diamond, '
            '96.2% on MATH-500, remarkable ability in agentic '
            'coding tasks."*', "inline": False},
        {"name": "\U0001f4ca Reality check:", "value":
            "\u2705 **Intelligence:** 80.7 (ranked #3)\n"
            "\u26a0\ufe0f **Speed:** 92 tok/s (slowest frontier model)\n"
            "\u274c **Price:** $75/M output (6x more than GPT-5)\n"
            "\u26a0\ufe0f **Arena:** #3 (behind GPT-5 and Gemini)", "inline": False},
    ],
    "footer": {"text": "\U0001f4dd Publishers \u00b7 \U0001f4ca Artificial Analysis + Arena"},
}])

# ── Reddit Deep Dive ──
print("Sending Reddit deep dive...")
send_to_channel(DETAILED_CHANNEL_ID, embeds=[{
    "title": "\U0001f4ac Reddit Deep Dive \u2014 Community Insights",
    "color": 0xFF4500,
    "fields": [
        {"name": "\U0001f525 Most Discussed: GPT-5 (2 posts, avg 2385 upvotes)", "value":
            "\U0001f53a **2847** [GPT-5 vs Claude Opus 4 vs Gemini comparison](https://reddit.com/) (r/ML, 634 comments)\n"
            "\U0001f53a **1923** [Llama 4 405B competitive with GPT-5 in coding](https://reddit.com/) (r/LocalLLaMA, 412 comments)", "inline": False},
        {"name": "\U0001f4b0 Pricing Controversy", "value":
            "\U0001f53a **1456** [Claude 4 Opus pricing \u2014 $75/M output tokens, worth it?](https://reddit.com/) (r/ML, 389 comments)\n"
            "Community consensus: *\"Too expensive for most production use cases\"*", "inline": False},
        {"name": "\u26a1 Speed Winner", "value":
            "\U0001f53a **987** [Grok-4 at 210 tok/s \u2014 fastest frontier model](https://reddit.com/) (r/ML, 198 comments)\n"
            "\U0001f53a **1234** [Gemini Flash at $0.15/M is a game changer](https://reddit.com/) (r/LocalLLaMA, 287 comments)", "inline": False},
    ],
    "footer": {"text": "\U0001f4ac Reddit (r/MachineLearning, r/LocalLLaMA) \u00b7 \u2265100 upvotes"},
}])

print("\nAll detailed messages sent to #detailed-news!")
