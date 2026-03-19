# AI News Monitor 🤖📊

A Python service for Raspberry Pi that monitors AI model releases, benchmarks, pricing, and community sentiment — delivering formatted updates to Discord with interactive commands and rich visualizations.

## What It Tracks

| Source | Data | Frequency |
|---|---|---|
| **LMSYS Chatbot Arena** | Top 10 models, Elo scores, rank changes | Every 30 min |
| **Artificial Analysis** | Speed (tok/s), pricing, intelligence index, benchmarks | Every 30 min |
| **OpenAI / Anthropic / Google / LMSYS blogs** | New posts, publisher statements | Every 30 min |
| **Reddit** (r/MachineLearning, r/LocalLLaMA) | Posts with ≥100 upvotes about GPT-5, Claude 4, etc. | Every 30 min |

## Discord Commands

| Command | Description |
|---|---|
| `/status` | Top 5 Arena + Top 5 AA models with chart |
| `/detailed <model>` | Full model breakdown: Elo, speed, pricing, benchmarks, blog mentions, Reddit sentiment |
| `/blogs` | Latest blog posts with publisher statements |
| `/reddit` | Trending Reddit posts with sentiment chart |
| `/prices` | Price comparison table + chart |
| `/speed` | Speed comparison across models |
| `/value` | Intelligence vs Price scatter plot |
| `/digest morning/midday/evening` | Force-send a digest |

You can also type natural language: `"detailed info"`, `"prices"`, `"what's new"`, `"community"`, etc.

## Automated Digests

- 🌅 **08:00 Morning** – Quick: Top 3 changes, new blogs, prices
- ☀️ **13:00 Midday** – Medium: Adds speed rankings, Reddit highlights
- 🌙 **18:00 Evening** – Full: Publisher statements vs benchmarks, detailed tables, charts

## Setup

### 1. Prerequisites

```bash
sudo apt update && sudo apt install python3 python3-pip python3-venv
```

### 2. Clone & Install

```bash
cd /home/pi
git clone <your-repo-url> ai-news-monitor
cd ai-news-monitor
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Configure Credentials

```bash
cp .env.example .env
nano .env
```

Fill in:
- **DISCORD_BOT_TOKEN** – From [discord.com/developers](https://discord.com/developers/applications)
- **DISCORD_WEBHOOK_URL** – Right-click channel → Edit → Integrations → Webhooks
- **DISCORD_CHANNEL_ID** – Enable Developer Mode → Right-click channel → Copy ID
- **REDDIT_CLIENT_ID / SECRET** – From [reddit.com/prefs/apps](https://www.reddit.com/prefs/apps)
- **AA_API_KEY** – From [artificialanalysis.ai](https://artificialanalysis.ai) (free, 1000 req/day)

### 4. Discord Bot Setup

1. Go to [discord.com/developers](https://discord.com/developers/applications)
2. Create New Application → Bot → Copy Token
3. Enable **Message Content Intent** under Bot settings
4. Generate invite URL: OAuth2 → URL Generator → Select `bot` + `applications.commands`
5. Required permissions: Send Messages, Embed Links, Attach Files, Read Message History
6. Invite bot to your server using the generated URL

### 5. Test Locally

```bash
python main.py
```

### 6. Deploy as Service (Raspberry Pi)

```bash
sudo cp ai-news-monitor.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable ai-news-monitor
sudo systemctl start ai-news-monitor

# Check status
sudo systemctl status ai-news-monitor
sudo journalctl -u ai-news-monitor -f
```

## Project Structure

```
├── main.py              # Entry point
├── config.py            # Configuration & .env loading
├── database.py          # SQLite persistence layer
├── scrapers.py          # Blog scrapers (4 sources)
├── benchmarks.py        # Arena + Artificial Analysis
├── reddit_tracker.py    # PRAW Reddit sentiment
├── discord_bot.py       # Discord bot + webhook alerts
├── formatter.py         # Discord embed builder
├── charts.py            # Matplotlib visualizations
├── scheduler.py         # APScheduler wiring
├── requirements.txt     # Python dependencies
├── .env.example         # Credentials template
├── ai-news-monitor.service  # systemd unit
└── data/
    ├── ai_news.db       # SQLite database
    ├── ai_news.log      # Application log
    └── charts/          # Generated chart PNGs
```

## Data Sources & Attribution

- 📊 **LMSYS Chatbot Arena** – huggingface.co/spaces/lmsys/chatbot-arena-leaderboard
- ⚡ **Artificial Analysis** – artificialanalysis.ai (free API)
- 📰 **Company Blogs** – openai.com, anthropic.com, blog.google, lmsys.org
- 💬 **Reddit** – r/MachineLearning, r/LocalLLaMA via PRAW
