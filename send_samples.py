"""Send sample messages to Discord to preview all embed types."""
import requests
import time

WEBHOOK = "https://discord.com/api/webhooks/1479236277172703433/avLrDxTbx0p0Pcy_ooI7Gu_WZmQY19wdLs0abxno_OvWPIefPqIHKbRsowDwJ7py7OPK"
BOT_NAME = "AI News Monitor"
AVATAR = "https://cdn-icons-png.flaticon.com/512/4712/4712027.png"


def send(embeds):
    r = requests.post(WEBHOOK, json={
        "username": BOT_NAME,
        "avatar_url": AVATAR,
        "embeds": embeds,
    }, timeout=10)
    print(f"  Status: {r.status_code} {'OK' if r.status_code == 204 else r.text}")
    time.sleep(1.5)


# ── Blog Alert ──
print("Sending blog alert...")
send([{
    "title": "\U0001f7e2 New Post: GPT-5 System Card",
    "description": "New blog post from **OPENAI**",
    "color": 0x06D6A0,
    "fields": [
        {"name": "\U0001f4c5 Published", "value": "2026-03-04", "inline": True},
        {"name": "\U0001f4f0 Source", "value": "openai.com", "inline": True},
        {"name": "\U0001f4dd Publisher Statement", "value":
            '*"GPT-5 represents a significant leap in reasoning '
            'capabilities, achieving state-of-the-art results on '
            'GPQA, MATH-500, and SWE-bench. The model demonstrates '
            'substantially improved instruction following and '
            'reduced hallucination rates..."*', "inline": False},
        {"name": "\U0001f517 Link", "value": "[Read full post](https://openai.com/news/gpt-5-system-card)", "inline": False},
    ],
    "footer": {"text": "\U0001f4f0 Blog Monitor \u00b7 SAMPLE"},
}])

# ── Morning Digest ──
print("Sending morning digest...")
send([{
    "title": "\U0001f305 Morning AI Briefing",
    "description": "Quick overnight summary of the AI landscape.",
    "color": 0xFF6B6B,
    "fields": [
        {"name": "\U0001f4ca Arena Top 3", "value":
            "**#1** Gemini-2.5-Pro \u2014 `1385 (+23)`\n"
            "**#2** GPT-5 \u2014 `1372 (+4)`\n"
            "**#3** Claude Opus 4 \u2014 `1358 (+3)`", "inline": False},
        {"name": "\U0001f4f0 Latest Blogs", "value":
            "\U0001f7e2 GPT-5 System Card: Advancing Reasoning\n"
            "\U0001f7e0 Claude Opus 4: Setting New Standards\n"
            "\U0001f535 Gemini 2.5 Pro and Flash: Most Efficient\n"
            "\U0001f3df\ufe0f Arena Update: Gemini Takes Lead", "inline": False},
        {"name": "\U0001f4b0 Prices (per 1M tokens)", "value":
            "**Gemini-2.5-Pro** \u2014 $1.25 / $5.00\n"
            "**GPT-5** \u2014 $5.00 / $15.00\n"
            "**Claude Opus 4** \u2014 $15.00 / $75.00", "inline": False},
    ],
    "footer": {"text": "\U0001f4ca Arena \u00b7 \u26a1 Artificial Analysis \u00b7 SAMPLE"},
}])

# ── Evening Deep Dive ──
print("Sending evening digest...")
table = (
    "```\n"
    "Model                Intel Tok/s    In     Out\n"
    "\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\n"
    "Gemini-2.5-Pro       83.1   195  $1.25  $5.00\n"
    "GPT-5                82.3   148  $5.00 $15.00\n"
    "Claude Opus 4        80.7    92 $15.00 $75.00\n"
    "Claude Sonnet 4      77.2   165  $3.00 $15.00\n"
    "Grok-4               76.8   210  $3.00  $9.00\n"
    "DeepSeek-R2          74.1   135  $0.55  $2.19\n"
    "Gemini-2.5-Flash     72.5   420  $0.15  $0.60\n"
    "GPT-5-mini           71.4   310  $0.40  $1.60\n"
    "```"
)
send([{
    "title": "\U0001f319 Evening Deep Dive",
    "description": "Full analysis with publisher claims vs benchmarks.",
    "color": 0x7B2D8E,
    "fields": [
        {"name": "\u26a1 Model Comparison", "value": table, "inline": False},
        {"name": "\U0001f7e2 OPENAI Statement", "value":
            '*"GPT-5 represents a significant leap in reasoning, '
            'achieving SOTA on GPQA, MATH-500, SWE-bench..."*', "inline": False},
        {"name": "\U0001f7e0 ANTHROPIC Statement", "value":
            '*"Claude Opus 4 scores 89.4% on GPQA Diamond, '
            '96.2% on MATH-500, remarkable agentic coding..."*', "inline": False},
    ],
    "footer": {"text": "\U0001f4ca Arena \u00b7 \u26a1 AA \u00b7 \U0001f4f0 Publishers \u00b7 SAMPLE"},
}])

# ── Detailed Model View ──
print("Sending detailed model view...")
send([
    {
        "title": "\U0001f50d Detailed: GPT-5",
        "color": 0x4ECDC4,
        "fields": [
            {"name": "\U0001f4ca Arena", "value":
                "**Rank:** #2\n**Elo:** 1372 (+4)\n**Votes:** 156,800", "inline": True},
            {"name": "\u26a1 Performance", "value":
                "**Intelligence:** 82.3\n**Speed:** 148 tok/s\n"
                "**In:** $5.00/1M\n**Out:** $15.00/1M\n"
                "**Context:** 256K\n**API:** \u2705", "inline": True},
        ],
    },
    {
        "title": "\U0001f4c8 Benchmarks \u2014 GPT-5",
        "color": 0x4ECDC4,
        "fields": [
            {"name": "\U0001f4bb Coding",    "value": "`\u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2003 85.2`", "inline": True},
            {"name": "\U0001f9ee Math",      "value": "`\u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2588 88.7`", "inline": True},
            {"name": "\U0001f9e0 Reasoning", "value": "`\u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2003\u2003 79.4`", "inline": True},
            {"name": "\U0001f4da Knowledge", "value": "`\u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2003 83.1`", "inline": True},
            {"name": "\U0001f4cb Instruct",  "value": "`\u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2003\u2003 76.8`", "inline": True},
            {"name": "\u270d\ufe0f Writing", "value": "`\u2588\u2588\u2588\u2588\u2588\u2588\u2003\u2003\u2003 72.3`", "inline": True},
            {"name": "\U0001f3e2 Providers", "value":
                "**OpenAI Direct** \u2014 148 tok/s \u00b7 320ms\n"
                "**Azure OpenAI** \u2014 142 tok/s \u00b7 380ms\n"
                "**Amazon Bedrock** \u2014 135 tok/s \u00b7 450ms", "inline": False},
        ],
        "footer": {"text": "Source: Artificial Analysis \u00b7 SAMPLE"},
    },
])

# ── Reddit Sentiment ──
print("Sending Reddit sentiment...")
send([{
    "title": "\U0001f4ac Reddit \u2014 AI Model Sentiment",
    "color": 0xFF4500,
    "fields": [
        {"name": "\U0001f53a 2847 | r/MachineLearning", "value":
            "[GPT-5 vs Claude Opus 4 vs Gemini \u2014 benchmark comparison]"
            "(https://reddit.com/) \u00b7 634 \U0001f4ac \u00b7 `GPT-5`", "inline": False},
        {"name": "\U0001f53a 1923 | r/LocalLLaMA", "value":
            "[Llama 4 405B competitive with GPT-5 in coding]"
            "(https://reddit.com/) \u00b7 412 \U0001f4ac \u00b7 `GPT-5`", "inline": False},
        {"name": "\U0001f53a 1456 | r/MachineLearning", "value":
            "[Claude 4 Opus pricing \u2014 $75/M output, worth it?]"
            "(https://reddit.com/) \u00b7 389 \U0001f4ac \u00b7 `Claude 4`", "inline": False},
        {"name": "\U0001f53a 1234 | r/LocalLLaMA", "value":
            "[Gemini 2.5 Flash at $0.15/M is a game changer]"
            "(https://reddit.com/) \u00b7 287 \U0001f4ac \u00b7 `Gemini 3`", "inline": False},
    ],
    "footer": {"text": "\U0001f4ac Reddit (r/MachineLearning, r/LocalLLaMA) \u00b7 SAMPLE"},
}])

print("\nAll sample messages sent! Check your Discord channel.")
