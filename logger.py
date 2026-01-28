"""
Logging module for the Daily Status Telegram Bot.
Provides structured logging for different event types.
"""

import logging
import sys
from datetime import datetime
from pathlib import Path

# Create logs directory
LOGS_DIR = Path(__file__).parent / "logs"
LOGS_DIR.mkdir(exist_ok=True)

# Log file paths
MAIN_LOG = LOGS_DIR / "bot.log"
ERROR_LOG = LOGS_DIR / "errors.log"
ACCESS_LOG = LOGS_DIR / "access.log"


def setup_logging() -> None:
    """Configure logging for the application."""

    # Main logger format
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.INFO)
    root_logger.addHandler(console_handler)

    # Main file handler (all logs)
    main_handler = logging.FileHandler(MAIN_LOG, encoding="utf-8")
    main_handler.setFormatter(formatter)
    main_handler.setLevel(logging.INFO)
    root_logger.addHandler(main_handler)

    # Error file handler (errors only)
    error_handler = logging.FileHandler(ERROR_LOG, encoding="utf-8")
    error_handler.setFormatter(formatter)
    error_handler.setLevel(logging.ERROR)
    root_logger.addHandler(error_handler)


# === Event Loggers ===

logger = logging.getLogger("bot")
access_logger = logging.getLogger("access")


def log_startup() -> None:
    """Log bot startup event."""
    logger.info("=" * 50)
    logger.info("BOT STARTED")
    logger.info("=" * 50)


def log_shutdown() -> None:
    """Log bot shutdown event."""
    logger.info("=" * 50)
    logger.info("BOT STOPPED")
    logger.info("=" * 50)


def log_startup_error(error: Exception) -> None:
    """Log startup error."""
    logger.error(f"STARTUP FAILED: {type(error).__name__}: {error}")


def log_config_error(message: str) -> None:
    """Log configuration error."""
    logger.error(f"CONFIG ERROR: {message}")


def log_google_sheets_error(error: Exception, context: str = "") -> None:
    """Log Google Sheets API error."""
    ctx = f" [{context}]" if context else ""
    logger.error(f"GOOGLE SHEETS ERROR{ctx}: {type(error).__name__}: {error}")


def log_telegram_error(error: Exception, context: str = "") -> None:
    """Log Telegram API error."""
    ctx = f" [{context}]" if context else ""
    logger.error(f"TELEGRAM ERROR{ctx}: {type(error).__name__}: {error}")


def log_unauthorized_access(
    chat_id: int | None,
    user_id: int | None,
    username: str | None,
    chat_type: str | None,
    reason: str
) -> None:
    """Log unauthorized access attempt."""
    timestamp = datetime.now().isoformat()

    log_entry = (
        f"UNAUTHORIZED ACCESS | "
        f"chat_id={chat_id} | "
        f"user_id={user_id} | "
        f"username={username} | "
        f"chat_type={chat_type} | "
        f"reason={reason}"
    )

    access_logger.warning(log_entry)

    # Also write to dedicated access log file
    with open(ACCESS_LOG, "a", encoding="utf-8") as f:
        f.write(f"{timestamp} | {log_entry}\n")


def log_command(
    command: str,
    chat_id: int | None,
    user_id: int | None,
    username: str | None
) -> None:
    """Log successful command execution."""
    logger.info(
        f"COMMAND /{command} | "
        f"chat_id={chat_id} | "
        f"user_id={user_id} | "
        f"username={username}"
    )


def log_scheduled_report(chat_id: int, success: bool, error: Exception | None = None) -> None:
    """Log scheduled report execution."""
    if success:
        logger.info(f"SCHEDULED REPORT sent to chat_id={chat_id}")
    else:
        logger.error(f"SCHEDULED REPORT FAILED for chat_id={chat_id}: {error}")


def log_sheets_read(sheet_name: str, task_count: int) -> None:
    """Log successful sheet read."""
    logger.info(f"SHEETS READ | sheet={sheet_name} | tasks={task_count}")


def log_report_generated(
    deadline_today: int,
    in_progress: int,
    overdue: int
) -> None:
    """Log report generation stats."""
    logger.info(
        f"REPORT GENERATED | "
        f"deadline_today={deadline_today} | "
        f"in_progress={in_progress} | "
        f"overdue={overdue}"
    )
