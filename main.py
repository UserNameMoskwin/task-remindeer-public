"""
Main entry point for the Daily Status Telegram Bot.
"""

import sys

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from logger import setup_logging, log_startup, log_shutdown, log_startup_error
from telegram_bot import create_application
from scheduler import setup_scheduler

# Configure logging
setup_logging()


def main() -> None:
    """Start the bot."""
    try:
        log_startup()

        # Create application
        application = create_application()

        # Setup scheduler for automatic daily reports
        setup_scheduler(application)

        # Start polling
        application.run_polling(drop_pending_updates=True)

    except KeyboardInterrupt:
        log_shutdown()
    except Exception as e:
        log_startup_error(e)
        sys.exit(1)


if __name__ == "__main__":
    main()
