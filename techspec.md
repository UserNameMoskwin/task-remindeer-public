# Daily Status Telegram Bot (Google Sheets → Telegram)

## 1. Purpose

Telegram bot for automatic and manual publishing of daily task reports from Google Sheets.

**Functions:** read tasks from spreadsheet → classify by dates → send to Telegram with whitelist access control.

## 2. Data Source — Google Sheets

**General:** one hardcoded Spreadsheet, access via Google Sheets API (service account).

**Task Sheets** — sheets with `g_` prefix (example: `g_Project Management`).

| Column | Description |
|--------|-------------|
| Задача | task name |
| DDL | deadline |
| Взято в работу | start date |
| Статус | task status |
| Исполнители | executor names |

**Tech Sheet** (`tech`) — mapping of executor names → Telegram @username.

## 3. Date Logic

`TODAY` — current date (without time).

| Category | Condition | Display |
|----------|-----------|---------|
| Due today | `DDL == TODAY` | task + link + @executors + status |
| In progress | `Start date ≤ TODAY ≤ DDL` | task + link + @executors |
| Overdue | `TODAY > DDL` AND status ∈ {В работе, Проверка} | task + link + @executors + status |

## 4. Report Format

```
Task status for <TODAY>:

Due today:
- <Task> (<link>). @user1 @user2. <Status>

Tasks in progress:
- <Task> (<link>). @user1

Overdue tasks:
- <Task> (<link>). @user2. <Status>
```

If section is empty: `— no tasks —`

## 5. Access Control

- **Group chats:** commands allowed for all if `chat_id` is in whitelist
- **Private messages:** only if `user_id` is in whitelist
- **Not in whitelist:** log, don't respond

**Command:** `/dailyStatus` — manual report generation.

## 6. Scheduling

Automatic sending: **daily at 10:00 GMT+3** (internal scheduler).

## 7. Logging

Log: unauthorized access (chat_id, user_id, timestamp), Google Sheets API errors, Telegram API errors.

## 8. Technical Requirements

- **Python**
- Modules: `google_sheets.py`, `telegram_bot.py`, `scheduler.py`, `access_control.py`
- Secrets only via environment variables
- No stubs or mocks

## 9. Constraints

- Dates in the spreadsheet are parsed without errors
- Column names match exactly
- Bot is read-only (doesn't modify the spreadsheet)
