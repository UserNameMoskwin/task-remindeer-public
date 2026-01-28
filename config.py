"""
Configuration module for the Daily Status Telegram Bot.
Loads settings from environment variables.
"""

import os
import json
from dataclasses import dataclass
from typing import Set


@dataclass
class Config:
    """Application configuration loaded from environment variables."""

    # Telegram Bot Token
    telegram_bot_token: str

    # Google Sheets
    google_spreadsheet_id: str
    google_credentials_file: str

    # Whitelist
    allowed_chat_ids: Set[int]
    allowed_user_ids: Set[int]

    # Target chat for automatic reports
    target_chat_id: int

    @classmethod
    def from_env(cls) -> "Config":
        """Load configuration from environment variables."""

        telegram_bot_token = os.environ.get("TELEGRAM_BOT_TOKEN")
        if not telegram_bot_token:
            raise ValueError("TELEGRAM_BOT_TOKEN environment variable is required")

        google_spreadsheet_id = os.environ.get("GOOGLE_SPREADSHEET_ID")
        if not google_spreadsheet_id:
            raise ValueError("GOOGLE_SPREADSHEET_ID environment variable is required")

        google_credentials_file = os.environ.get(
            "GOOGLE_CREDENTIALS_FILE",
            "service_account.json"
        )

        # Parse whitelist from JSON arrays
        allowed_chat_ids_str = os.environ.get("ALLOWED_CHAT_IDS", "[]")
        allowed_user_ids_str = os.environ.get("ALLOWED_USER_IDS", "[]")

        try:
            allowed_chat_ids = set(json.loads(allowed_chat_ids_str))
        except json.JSONDecodeError:
            allowed_chat_ids = set()

        try:
            allowed_user_ids = set(json.loads(allowed_user_ids_str))
        except json.JSONDecodeError:
            allowed_user_ids = set()

        target_chat_id_str = os.environ.get("TARGET_CHAT_ID")
        if not target_chat_id_str:
            raise ValueError("TARGET_CHAT_ID environment variable is required")

        target_chat_id = int(target_chat_id_str)

        return cls(
            telegram_bot_token=telegram_bot_token,
            google_spreadsheet_id=google_spreadsheet_id,
            google_credentials_file=google_credentials_file,
            allowed_chat_ids=allowed_chat_ids,
            allowed_user_ids=allowed_user_ids,
            target_chat_id=target_chat_id,
        )


# Global config instance
_config: Config | None = None


def get_config() -> Config:
    """Get the global configuration instance."""
    global _config
    if _config is None:
        _config = Config.from_env()
    return _config
