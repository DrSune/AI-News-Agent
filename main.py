"""
main.py – Entry point for the AI News Monitor.
Starts the Discord bot, which in turn starts the scheduler.
"""

import logging
import signal
import sys

# ── Logging ────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(name)-16s │ %(levelname)-7s │ %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("data/ai_news.log", encoding="utf-8"),
    ],
)
log = logging.getLogger("main")

# ── Imports ────────────────────────────────────────────────────────────────

from config import DISCORD_BOT_TOKEN, DATA_DIR
from database import Database
from discord_bot import bot, db as bot_db
from scheduler import MonitorScheduler


def main():
    """Initialise everything and start the bot."""
    log.info("═══════════════════════════════════════════")
    log.info("  AI News Monitor – Starting up")
    log.info("═══════════════════════════════════════════")

    # Ensure data directory exists
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    # Validate essential config
    if not DISCORD_BOT_TOKEN:
        log.critical("DISCORD_BOT_TOKEN is not set. Copy .env.example to .env and fill in your credentials.")
        sys.exit(1)

    # Database is already initialised in discord_bot.py (module-level)
    log.info("Database ready at %s", bot_db.db_path)

    # Set up the scheduler, which starts when the bot is ready
    monitor = MonitorScheduler(db=bot_db, bot=bot)

    @bot.event
    async def on_ready():
        log.info("Bot connected as %s (ID: %s)", bot.user.name, bot.user.id)
        try:
            synced = await bot.tree.sync()
            log.info("Synced %d slash commands", len(synced))
        except Exception as e:
            log.error("Failed to sync commands: %s", e)

        # Start scheduler after bot is ready
        monitor.start()
        log.info("All systems operational ✓")

    # Graceful shutdown
    def _shutdown(sig, frame):
        log.info("Shutdown signal received (%s)", sig)
        monitor.shutdown()
        bot_db.close()
        sys.exit(0)

    signal.signal(signal.SIGTERM, _shutdown)
    signal.signal(signal.SIGINT, _shutdown)

    # Start the bot (blocking)
    log.info("Starting Discord bot...")
    bot.run(DISCORD_BOT_TOKEN, log_handler=None)


if __name__ == "__main__":
    main()
