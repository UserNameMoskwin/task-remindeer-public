# Daily Status Telegram Bot

Telegram bot for daily task reports from Google Sheets.

## Features

- Read tasks from Google Sheets spreadsheet
- Classify tasks by status and dates (due today, in progress, overdue)
- Send reports to Telegram (manually by command or on schedule)
- Access control via whitelist (chat_id and user_id)
- Automatic report delivery at 10:00 AM (GMT+3)
- Convert executor names to @mentions

## Project Structure

```
├── main.py              # Entry point
├── config.py            # Configuration loading from .env
├── telegram_bot.py      # Telegram bot (commands, handlers)
├── google_sheets.py     # Google Sheets API client
├── scheduler.py         # Automatic reports scheduler
├── access_control.py    # Whitelist access control
├── logger.py            # Logging system
├── requirements.txt     # Python dependencies
├── .env.example         # Environment variables template
├── restart.bat          # Restart script (Windows)
└── techspec.md          # Technical specification
```

## Requirements

- Python 3.10+
- Telegram Bot Token (from [@BotFather](https://t.me/BotFather))
- Google Cloud project with Google Sheets API enabled
- Service Account with access to the spreadsheet

## Installation

```bash
# Clone the repository
git clone <repo-url>
cd reminder-bot

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt
```

## Configuration

### 1. Telegram Bot

1. Open [@BotFather](https://t.me/BotFather) in Telegram
2. Create a bot: `/newbot`
3. Copy the token

### 2. Google Sheets API

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a project or select an existing one
3. Enable **Google Sheets API** (APIs & Services → Enable APIs)
4. Create Service Account (APIs & Services → Credentials → Create Credentials → Service Account)
5. Create a key for the Service Account (Keys → Add Key → Create new key → JSON)
6. Download JSON key → save as `service_account.json` in the project folder
7. Open Google Spreadsheet → Share → add the service account email (from JSON) with Viewer permissions

### 3. Environment Variables

Create `.env` file based on `.env.example`:

```bash
cp .env.example .env
```

Fill in the values:

| Variable | Description |
|----------|-------------|
| `TELEGRAM_BOT_TOKEN` | Token from @BotFather |
| `GOOGLE_SPREADSHEET_ID` | Spreadsheet ID from URL: `docs.google.com/spreadsheets/d/{ID}/edit` |
| `GOOGLE_CREDENTIALS_FILE` | Path to service account JSON (default: `service_account.json`) |
| `ALLOWED_CHAT_IDS` | JSON array of allowed group chat_ids, e.g. `[-1001234567890]` |
| `ALLOWED_USER_IDS` | JSON array of allowed user_ids for private messages, e.g. `[123456789]` |
| `TARGET_CHAT_ID` | Chat ID for automatic reports |

**How to find chat_id:** add the bot to a group, send `/myid`, or use [@userinfobot](https://t.me/userinfobot).

## Running

```bash
python main.py
```

The bot will start and:
- Respond to commands via keyboard
- Automatically send reports at 10:00 AM (GMT+3)

## Google Spreadsheet Structure

### Task Sheets (prefix `g_`)

Task sheets must start with `g_`, e.g.: `g_Project1`, `g_Development`.

| Column | Description |
|--------|-------------|
| Task | Task name |
| DDL | Deadline (format: DD.MM.YYYY) |
| Start Date | Work start date |
| Status | Current task status (use "In Progress" or "Review") |
| Executors | Executor names, comma-separated |

### `tech` Sheet (executor mapping)

| Name | Telegram |
|------|----------|
| John | john_doe |
| Jane | jane_smith |

Names from the "Executors" column are converted to @mentions using this mapping.

## Bot Commands

| Command/Button | Description |
|----------------|-------------|
| `/start` | Show main menu |
| `/dailyStatus` | Generate report |
| `/serviceStatus` | Check service status |
| `/setup` | Settings (configuration changes) |
| `/myid` | Show your user_id and chat_id |

## Report Format

```
Task status for 17.01.2026:

⚠️ Due today:
• Task 1 (link). @ivanov @petrov. In progress

✅ Tasks in progress:
• Task 2 (link). @sidorov

❌ Overdue tasks:
— no tasks —

⚠️ Spreadsheet errors:
• Tasks without deadline: 0
• Tasks without start date: 1
```

## Task Classification Logic

| Category | Condition |
|----------|-----------|
| Due today | DDL == TODAY |
| In progress | Start Date ≤ TODAY ≤ DDL |
| Overdue | TODAY > DDL and status is "In Progress" or "Review" |

## Logs

Logs are saved to `logs/` directory:
- `bot.log` — all events
- `errors.log` — errors only
- `access.log` — unauthorized access attempts

## License

MIT License
