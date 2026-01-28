"""
Telegram bot module.
Handles bot commands and message formatting.
"""

from datetime import date, datetime

import json
import os

from telegram import Update, ReplyKeyboardMarkup, KeyboardButton, BotCommand, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import Application, CommandHandler, ContextTypes, ConversationHandler, MessageHandler, CallbackQueryHandler, filters

from access_control import is_access_allowed
from config import get_config
from google_sheets import GoogleSheetsClient, ClassifiedTasks, Task
from logger import (
    log_command,
    log_telegram_error,
    log_scheduled_report,
    log_report_generated,
    logger,
)


# Persistent keyboard with main commands
MAIN_KEYBOARD = ReplyKeyboardMarkup(
    [
        [KeyboardButton("Report"), KeyboardButton("Status")],
        [KeyboardButton("Settings"), KeyboardButton("My ID")],
    ],
    resize_keyboard=True,
    is_persistent=True
)

# Button text to command mapping
BUTTON_COMMANDS = {
    "Report": "dailystatus",
    "Status": "servicestatus",
    "Settings": "setup",
    "My ID": "myid",
}


def format_task_line_deadline(task: Task, sheets_client: GoogleSheetsClient) -> str:
    """Format a single task line for deadline today section."""
    executors = sheets_client.format_executors(task.executors)
    return f"• <a href=\"{task.cell_link}\">{task.name}</a> — {executors}. {task.status}"


def format_task_line_in_progress(task: Task, sheets_client: GoogleSheetsClient) -> str:
    """Format a single task line for in progress section."""
    executors = sheets_client.format_executors(task.executors)
    return f"• <a href=\"{task.cell_link}\">{task.name}</a> — {executors}"


def format_task_line_overdue(task: Task, sheets_client: GoogleSheetsClient) -> str:
    """Format a single task line for overdue section."""
    executors = sheets_client.format_executors(task.executors)
    return f"• <a href=\"{task.cell_link}\">{task.name}</a> — {executors}. {task.status}"


def format_report(classified: ClassifiedTasks, today: date, sheets_client: GoogleSheetsClient) -> str:
    """Format the daily status report message."""
    today_str = today.strftime("%d.%m.%Y")

    lines = [f"Task status for {today_str}:", ""]

    # Deadline today section
    lines.append("Due today:")
    if classified.deadline_today:
        for task in classified.deadline_today:
            lines.append(format_task_line_deadline(task, sheets_client))
    else:
        lines.append("— no tasks —")
    lines.append("")

    # In progress section
    lines.append("In progress:")
    if classified.in_progress:
        for task in classified.in_progress:
            lines.append(format_task_line_in_progress(task, sheets_client))
    else:
        lines.append("— no tasks —")
    lines.append("")

    # Overdue section
    lines.append("Overdue:")
    if classified.overdue:
        for task in classified.overdue:
            lines.append(format_task_line_overdue(task, sheets_client))
    else:
        lines.append("— no tasks —")

    # Summary section for missing dates
    lines.append("")
    lines.append("Spreadsheet errors:")
    lines.append(f"• Tasks without deadline: {classified.no_deadline_count}")
    lines.append(f"• Tasks without start date: {classified.no_start_date_count}")

    return "\n".join(lines)


async def generate_daily_report() -> tuple[str, ClassifiedTasks]:
    """Generate the daily status report."""
    sheets_client = GoogleSheetsClient()
    today = date.today()

    tasks = sheets_client.get_all_tasks()
    classified = sheets_client.classify_tasks(tasks, today)

    report = format_report(classified, today, sheets_client)
    return report, classified


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /start command - show keyboard."""
    if not is_access_allowed(update):
        return

    await update.message.reply_text(
        "Bot started. Use the buttons below.",
        reply_markup=MAIN_KEYBOARD
    )


async def daily_status_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /dailyStatus command."""
    if not is_access_allowed(update):
        return

    chat_id = update.effective_chat.id if update.effective_chat else None
    user_id = update.effective_user.id if update.effective_user else None
    username = update.effective_user.username if update.effective_user else None

    log_command("dailystatus", chat_id, user_id, username)

    try:
        report, classified = await generate_daily_report()

        log_report_generated(
            deadline_today=len(classified.deadline_today),
            in_progress=len(classified.in_progress),
            overdue=len(classified.overdue)
        )

        await update.message.reply_text(
            report,
            parse_mode="HTML",
            disable_web_page_preview=True,
            reply_markup=MAIN_KEYBOARD
        )

    except Exception as e:
        log_telegram_error(e, context="dailystatus command")
        await update.message.reply_text(
            "An error occurred while generating the report. Please try again later.",
            reply_markup=MAIN_KEYBOARD
        )


async def service_status_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /serviceStatus command - check bot and Google Sheets connection."""
    if not is_access_allowed(update):
        return

    chat_id = update.effective_chat.id if update.effective_chat else None
    user_id = update.effective_user.id if update.effective_user else None
    username = update.effective_user.username if update.effective_user else None

    log_command("servicestatus", chat_id, user_id, username)

    config = get_config()
    lines = ["Service status:", ""]

    # Bot status
    lines.append("Telegram bot: running")

    # Check Google Sheets connection
    try:
        sheets_client = GoogleSheetsClient()
        sheets = sheets_client.get_task_sheets()
        lines.append(f"Google Sheets: connected")
        lines.append(f"   Found g_* sheets: {len(sheets)}")
        if sheets:
            for sheet in sheets:
                lines.append(f"   • {sheet}")

        # Load executor map
        executor_map = sheets_client._load_executor_map()
        lines.append(f"   Executors in tech: {len(executor_map)}")

    except Exception as e:
        lines.append(f"Google Sheets: error")
        lines.append(f"   {type(e).__name__}: {e}")
        logger.error(f"Service status check failed: {e}")

    lines.append("")
    lines.append(f"Auto-report: daily at 10:00 (GMT+3)")

    # Target chat info
    try:
        target_chat = await context.bot.get_chat(config.target_chat_id)
        target_name = target_chat.title or target_chat.username or "Private"
        lines.append(f"Target chat: {target_name} ({config.target_chat_id})")
    except Exception:
        lines.append(f"Target chat: {config.target_chat_id}")

    # Whitelist chats info
    if config.allowed_chat_ids:
        lines.append("")
        lines.append("Whitelist chats:")
        for wl_chat_id in config.allowed_chat_ids:
            try:
                wl_chat = await context.bot.get_chat(wl_chat_id)
                wl_name = wl_chat.title or wl_chat.username or "Private"
                lines.append(f"   • {wl_name} ({wl_chat_id})")
            except Exception:
                lines.append(f"   • {wl_chat_id}")

    lines.append("")
    lines.append(f"Checked at: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}")

    await update.message.reply_text(
        "\n".join(lines),
        reply_markup=MAIN_KEYBOARD
    )


# Setup conversation states
SETUP_MENU, SETUP_WAITING_INPUT = range(2)

ENV_FILE_PATH = ".env"


def update_env_file(key: str, value: str) -> bool:
    """Update a value in .env file."""
    try:
        lines = []
        found = False

        if os.path.exists(ENV_FILE_PATH):
            with open(ENV_FILE_PATH, "r", encoding="utf-8") as f:
                lines = f.readlines()

        new_lines = []
        for line in lines:
            if line.strip().startswith(f"{key}=") or line.strip() == key:
                new_lines.append(f"{key}={value}\n")
                found = True
            else:
                new_lines.append(line)

        if not found:
            new_lines.append(f"{key}={value}\n")

        with open(ENV_FILE_PATH, "w", encoding="utf-8") as f:
            f.writelines(new_lines)

        return True
    except Exception as e:
        logger.error(f"Failed to update .env: {e}")
        return False


def get_setup_keyboard() -> InlineKeyboardMarkup:
    """Get inline keyboard for setup menu."""
    keyboard = [
        [InlineKeyboardButton("Google Spreadsheet ID", callback_data="setup_spreadsheet")],
        [InlineKeyboardButton("Allowed Chats", callback_data="setup_chats")],
        [InlineKeyboardButton("Allowed Users", callback_data="setup_users")],
        [InlineKeyboardButton("Target Chat for Reports", callback_data="setup_target")],
        [InlineKeyboardButton("Close", callback_data="setup_close")],
    ]
    return InlineKeyboardMarkup(keyboard)


async def setup_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle /setup command - show settings menu."""
    if not is_access_allowed(update):
        return ConversationHandler.END

    config = get_config()

    lines = [
        "Bot Settings",
        "",
        f"Spreadsheet: {config.google_spreadsheet_id[:20]}...",
        f"Chats: {list(config.allowed_chat_ids)}",
        f"Users: {list(config.allowed_user_ids)}",
        f"Target chat: {config.target_chat_id}",
        "",
        "Select parameter to change:"
    ]

    await update.message.reply_text(
        "\n".join(lines),
        reply_markup=get_setup_keyboard()
    )
    return SETUP_MENU


async def setup_button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle setup menu button clicks."""
    query = update.callback_query
    await query.answer()

    if query.data == "setup_close":
        await query.edit_message_text("Settings closed.")
        return ConversationHandler.END

    prompts = {
        "setup_spreadsheet": (
            "GOOGLE_SPREADSHEET_ID",
            "Enter Google Spreadsheet ID:\n(from URL: docs.google.com/spreadsheets/d/<b>ID</b>/edit)"
        ),
        "setup_chats": (
            "ALLOWED_CHAT_IDS",
            "Enter allowed chat IDs separated by comma:\n"
            "Example: -1001234567890, -1009876543210\n\n"
            "To find chat ID, add the bot to the chat and send /myid"
        ),
        "setup_users": (
            "ALLOWED_USER_IDS",
            "Enter user IDs separated by comma:\n"
            "Example: 123456789, 987654321\n\n"
            "To find your ID, send /myid"
        ),
        "setup_target": (
            "TARGET_CHAT_ID",
            "Enter chat ID for automatic reports:\n"
            "Example: -1001234567890"
        ),
    }

    if query.data in prompts:
        key, prompt = prompts[query.data]
        context.user_data["setup_key"] = key
        await query.edit_message_text(prompt, parse_mode="HTML")
        return SETUP_WAITING_INPUT

    return SETUP_MENU


async def setup_input_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle user input for setup."""
    key = context.user_data.get("setup_key")
    value = update.message.text.strip()

    if not key:
        await update.message.reply_text("Error: unknown parameter.", reply_markup=MAIN_KEYBOARD)
        return ConversationHandler.END

    # Process value based on key
    if key == "ALLOWED_CHAT_IDS" or key == "ALLOWED_USER_IDS":
        # Parse comma-separated values
        ids = []
        for item in value.split(","):
            item = item.strip()
            if item.startswith("@"):
                await update.message.reply_text(
                    f"@username cannot be automatically converted to ID.\n"
                    f"Use numeric ID. Send /myid to find your ID.",
                    reply_markup=MAIN_KEYBOARD
                )
                return ConversationHandler.END
            try:
                ids.append(int(item))
            except ValueError:
                await update.message.reply_text(
                    f"Invalid format: '{item}'. Use numeric IDs.",
                    reply_markup=MAIN_KEYBOARD
                )
                return ConversationHandler.END
        value = json.dumps(ids)

    elif key == "TARGET_CHAT_ID":
        try:
            int(value)
        except ValueError:
            await update.message.reply_text(
                "Invalid format. Enter numeric chat ID.",
                reply_markup=MAIN_KEYBOARD
            )
            return ConversationHandler.END

    # Update .env file
    if update_env_file(key, value):
        await update.message.reply_text(
            f"{key} updated!\n\n"
            f"Restart the bot to apply changes.",
            reply_markup=MAIN_KEYBOARD
        )
    else:
        await update.message.reply_text(
            "Error saving settings.",
            reply_markup=MAIN_KEYBOARD
        )

    return ConversationHandler.END


async def setup_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Cancel setup conversation."""
    await update.message.reply_text("Setup cancelled.", reply_markup=MAIN_KEYBOARD)
    return ConversationHandler.END


async def myid_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /myid command - show user and chat IDs."""
    user_id = update.effective_user.id if update.effective_user else None
    username = update.effective_user.username if update.effective_user else None
    chat_id = update.effective_chat.id if update.effective_chat else None
    chat_title = update.effective_chat.title if update.effective_chat else None

    lines = ["ID Information:", ""]

    if user_id:
        lines.append(f"Your user_id: <code>{user_id}</code>")
    if username:
        lines.append(f"   Username: @{username}")
    if chat_id:
        lines.append(f"Chat ID: <code>{chat_id}</code>")
    if chat_title:
        lines.append(f"   Title: {chat_title}")

    await update.message.reply_text("\n".join(lines), parse_mode="HTML")


async def button_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle keyboard button text messages."""
    text = update.message.text

    if text not in BUTTON_COMMANDS:
        return

    command = BUTTON_COMMANDS[text]

    if command == "dailystatus":
        await daily_status_command(update, context)
    elif command == "servicestatus":
        await service_status_command(update, context)
    elif command == "myid":
        await myid_command(update, context)


async def send_scheduled_report(application: Application) -> None:
    """Send scheduled daily report to target chat."""
    config = get_config()

    try:
        report, classified = await generate_daily_report()

        log_report_generated(
            deadline_today=len(classified.deadline_today),
            in_progress=len(classified.in_progress),
            overdue=len(classified.overdue)
        )

        await application.bot.send_message(
            chat_id=config.target_chat_id,
            text=report,
            parse_mode="HTML",
            disable_web_page_preview=True
        )

        log_scheduled_report(config.target_chat_id, success=True)

    except Exception as e:
        log_scheduled_report(config.target_chat_id, success=False, error=e)


async def post_init(application: Application) -> None:
    """Set bot commands after initialization."""
    commands = [
        BotCommand("dailystatus", "Task report"),
        BotCommand("servicestatus", "Service status"),
        BotCommand("setup", "Bot settings"),
        BotCommand("myid", "Show ID"),
        BotCommand("start", "Show menu"),
    ]
    await application.bot.set_my_commands(commands)
    logger.info("Bot commands registered")


def create_application() -> Application:
    """Create and configure the Telegram bot application."""
    config = get_config()

    application = Application.builder().token(config.telegram_bot_token).post_init(post_init).build()

    # Filter for setup button text
    setup_button_filter = filters.Text(["Settings"])

    # Setup conversation handler
    setup_handler = ConversationHandler(
        entry_points=[
            CommandHandler("setup", setup_command),
            MessageHandler(setup_button_filter, setup_command),
        ],
        states={
            SETUP_MENU: [CallbackQueryHandler(setup_button_handler, pattern="^setup_")],
            SETUP_WAITING_INPUT: [MessageHandler(filters.TEXT & ~filters.COMMAND & ~setup_button_filter, setup_input_handler)],
        },
        fallbacks=[CommandHandler("cancel", setup_cancel)],
        per_message=False,
    )

    # Filter for other button texts (excluding setup which is handled by ConversationHandler)
    other_buttons_filter = filters.Text(["Report", "Status", "My ID"])

    # Register handlers
    application.add_handler(setup_handler)
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("dailystatus", daily_status_command))
    application.add_handler(CommandHandler("servicestatus", service_status_command))
    application.add_handler(CommandHandler("myid", myid_command))
    application.add_handler(MessageHandler(other_buttons_filter, button_text_handler))

    return application
