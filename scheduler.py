"""
SCHEDULER
Runs orchestrator.py every day at 06:00 EAT (Africa/Nairobi) using APScheduler.

Run: python3 scheduler.py
Stop: Ctrl+C — shuts down cleanly
"""

import logging
from pathlib import Path

from apscheduler.schedulers.blocking import BlockingScheduler
from dotenv import load_dotenv

load_dotenv()

# ------------------------------------------------------------------
# Logging — dedicated scheduler.log, separate from daily agent logs
# ------------------------------------------------------------------

Path("logs").mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("logs/scheduler.log"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)


# ------------------------------------------------------------------
# Scheduled job
# ------------------------------------------------------------------

def daily_run() -> None:
    """Triggered daily at 06:00 EAT. Runs orchestrator (which calls morning_summary internally)."""
    import orchestrator

    logger.info("=== Scheduled daily run triggered ===")
    try:
        orchestrator.run()
        logger.info("=== Scheduled daily run complete ===")
    except Exception as e:
        logger.error(f"Orchestrator raised an unhandled error: {e}")


# ------------------------------------------------------------------
# Scheduler setup
# ------------------------------------------------------------------

scheduler = BlockingScheduler(timezone="Africa/Nairobi")

scheduler.add_job(
    daily_run,
    trigger="cron",
    hour=6,
    minute=0,
    name="Blueskey AI — daily 06:00 EAT",
)

# ------------------------------------------------------------------
# Entry point
# ------------------------------------------------------------------

if __name__ == "__main__":
    logger.info("Scheduler started — daily run at 06:00 EAT (Africa/Nairobi)")
    logger.info("Press Ctrl+C to stop.")
    try:
        scheduler.start()
    except KeyboardInterrupt:
        logger.info("Scheduler stopped by user.")
