"""
Access control module for the Telegram bot.
Handles whitelist-based permissions for chats and users.
"""

from enum import Enum

from telegram import Update

from config import get_config
from logger import log_unauthorized_access


class AccessResult(Enum):
    """Result of access check."""
    ALLOWED = "allowed"
    DENIED_CHAT = "denied_chat"
    DENIED_USER = "denied_user"


def check_access(update: Update) -> AccessResult:
    """
    Check if the incoming update is from an allowed source.

    Rules:
    - In whitelisted chats: commands allowed only from whitelisted users.
    - In private messages: commands allowed only from whitelisted users.
    - Any interaction outside whitelist: deny access.
    """
    config = get_config()

    chat_id = update.effective_chat.id if update.effective_chat else None
    user_id = update.effective_user.id if update.effective_user else None
    chat_type = update.effective_chat.type if update.effective_chat else None

    # Group chats: check if chat_id AND user_id are in whitelist
    if chat_type in ("group", "supergroup"):
        if chat_id not in config.allowed_chat_ids:
            return AccessResult.DENIED_CHAT
        if user_id not in config.allowed_user_ids:
            return AccessResult.DENIED_USER
        return AccessResult.ALLOWED

    # Private chats: check if user_id is in whitelist
    if chat_type == "private":
        if user_id in config.allowed_user_ids:
            return AccessResult.ALLOWED
        return AccessResult.DENIED_USER

    # Unknown chat type - deny
    return AccessResult.DENIED_CHAT


def is_access_allowed(update: Update) -> bool:
    """
    Check access and log if denied.
    Returns True if access is allowed, False otherwise.
    """
    result = check_access(update)

    if result == AccessResult.ALLOWED:
        return True

    # Log unauthorized access
    chat_id = update.effective_chat.id if update.effective_chat else None
    user_id = update.effective_user.id if update.effective_user else None
    username = update.effective_user.username if update.effective_user else None
    chat_type = update.effective_chat.type if update.effective_chat else None

    log_unauthorized_access(
        chat_id=chat_id,
        user_id=user_id,
        username=username,
        chat_type=chat_type,
        reason=result.value
    )

    return False
