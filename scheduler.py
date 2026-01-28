"""
Scheduler module for automatic daily reports.
Runs the daily status report at 10:00 GMT+3.
"""

import logging
from datetime import time

from telegram.ext import Application
import pytz

from telegram_bot import send_scheduled_report

logger = logging.getLogger(__name__)

# Timezone for scheduling (GMT+3)
TIMEZONE = pytz.timezone("Europe/Moscow")

# Schedule time: 10:00 GMT+3 (with timezone info)
SCHEDULE_TIME = time(hour=10, minute=0, second=0, tzinfo=TIMEZONE)


def setup_scheduler(application: Application) -> None:
    """
    Set up the daily scheduler for automatic reports.
    Uses python-telegram-bot's built-in job queue.
    """
    job_queue = application.job_queue

    # Schedule daily job at 10:00 GMT+3
    job_queue.run_daily(
        callback=_scheduled_job_callback,
        time=SCHEDULE_TIME,
        days=(0, 1, 2, 3, 4, 5, 6),  # Every day
        name="daily_status_report",
    )

    logger.info(f"Scheduled daily report at {SCHEDULE_TIME} (Europe/Moscow timezone)")


async def _scheduled_job_callback(context) -> None:
    """Callback for the scheduled job."""
    logger.info("Executing scheduled daily status report")
    await send_scheduled_report(context.application)
