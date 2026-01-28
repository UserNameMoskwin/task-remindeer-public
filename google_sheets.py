"""
Google Sheets data access module.
Handles reading tasks from Google Spreadsheet using service account.
"""

from dataclasses import dataclass
from datetime import datetime, date
from typing import Optional

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from config import get_config
from logger import log_google_sheets_error, log_sheets_read, logger

SCOPES = ["https://www.googleapis.com/auth/spreadsheets.readonly"]

# Required column names
COL_TASK = "Задача"
COL_DEADLINE = "DDL"
COL_START_DATE = "Взято в работу"
COL_STATUS = "Статус"
COL_EXECUTORS = "Исполнители"

# Active statuses (tasks that should be shown in reports)
ACTIVE_STATUSES = {"В работе", "Проверка"}


@dataclass
class Task:
    """Represents a task from Google Sheets."""

    name: str
    deadline: Optional[date]
    start_date: Optional[date]
    status: str
    executors: str
    sheet_name: str
    row_number: int
    cell_link: str


@dataclass
class ClassifiedTasks:
    """Tasks classified by their status relative to today."""

    deadline_today: list[Task]
    in_progress: list[Task]
    overdue: list[Task]
    no_deadline_count: int  # Has start_date but no deadline
    no_start_date_count: int  # Has deadline but no start_date


class GoogleSheetsClient:
    """Client for Google Sheets API operations."""

    def __init__(self):
        self.config = get_config()
        self._service = None
        self._executor_map: dict[str, str] = {}

    def _get_service(self):
        """Get or create the Google Sheets API service."""
        if self._service is None:
            try:
                credentials = Credentials.from_service_account_file(
                    self.config.google_credentials_file,
                    scopes=SCOPES
                )
                self._service = build("sheets", "v4", credentials=credentials)
            except Exception as e:
                log_google_sheets_error(e, "API initialization")
                raise
        return self._service

    def _load_executor_map(self) -> dict[str, str]:
        """Load executor name to Telegram username mapping from tech sheet."""
        if self._executor_map:
            return self._executor_map

        try:
            service = self._get_service()
            result = service.spreadsheets().values().get(
                spreadsheetId=self.config.google_spreadsheet_id,
                range="tech!A:B"
            ).execute()

            values = result.get("values", [])
            for row in values[1:]:  # Skip header
                if len(row) >= 2:
                    name = row[0].strip()
                    telegram_username = row[1].strip()
                    if name and telegram_username:
                        self._executor_map[name] = telegram_username

            logger.info(f"Loaded {len(self._executor_map)} executor mappings from tech sheet")

        except HttpError as e:
            log_google_sheets_error(e, "load executor map")

        return self._executor_map

    def _parse_date(self, date_str: str) -> Optional[date]:
        """Parse date string from Google Sheets."""
        if not date_str or not date_str.strip():
            return None

        date_str = date_str.strip()

        # Try common date formats
        formats = [
            "%d.%m.%Y",
            "%Y-%m-%d",
            "%d/%m/%Y",
            "%d.%m.%y",
        ]

        for fmt in formats:
            try:
                return datetime.strptime(date_str, fmt).date()
            except ValueError:
                continue

        logger.warning(f"Could not parse date: {date_str}")
        return None

    def _convert_executors_to_mentions(self, executors_str: str) -> str:
        """Convert executor names to Telegram @mentions."""
        if not executors_str:
            return ""

        executor_map = self._load_executor_map()
        names = [name.strip() for name in executors_str.split(",")]

        mentions = []
        for name in names:
            if name in executor_map:
                username = executor_map[name]
                # Remove leading @ if already present
                if username.startswith("@"):
                    mentions.append(username)
                else:
                    mentions.append(f"@{username}")
            else:
                mentions.append(name)

        return " ".join(mentions)

    def _build_cell_link(self, sheet_name: str, row_number: int) -> str:
        """Build a link to a specific cell in Google Sheets."""
        spreadsheet_id = self.config.google_spreadsheet_id
        return f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit#gid=0&range=A{row_number}"

    def _get_sheet_gid(self, sheet_name: str) -> Optional[int]:
        """Get the GID (sheet ID) for a given sheet name."""
        try:
            service = self._get_service()
            spreadsheet = service.spreadsheets().get(
                spreadsheetId=self.config.google_spreadsheet_id
            ).execute()

            for sheet in spreadsheet.get("sheets", []):
                if sheet["properties"]["title"] == sheet_name:
                    return sheet["properties"]["sheetId"]

        except HttpError as e:
            log_google_sheets_error(e, f"get sheet GID for {sheet_name}")

        return None

    def _build_cell_link_with_gid(self, sheet_name: str, row_number: int, gid: int) -> str:
        """Build a link to a specific cell with correct GID."""
        spreadsheet_id = self.config.google_spreadsheet_id
        return f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit#gid={gid}&range=A{row_number}"

    def get_task_sheets(self) -> list[str]:
        """Get list of sheet names that start with 'g_'."""
        try:
            service = self._get_service()
            spreadsheet = service.spreadsheets().get(
                spreadsheetId=self.config.google_spreadsheet_id
            ).execute()

            sheets = []
            for sheet in spreadsheet.get("sheets", []):
                title = sheet["properties"]["title"]
                if title.startswith("g_"):
                    sheets.append(title)

            logger.info(f"Found {len(sheets)} task sheets: {sheets}")
            return sheets

        except HttpError as e:
            log_google_sheets_error(e, "get spreadsheet metadata")
            raise

    def read_tasks_from_sheet(self, sheet_name: str) -> list[Task]:
        """Read all tasks from a specific sheet."""
        tasks = []

        try:
            service = self._get_service()
            result = service.spreadsheets().values().get(
                spreadsheetId=self.config.google_spreadsheet_id,
                range=f"'{sheet_name}'!A:Z"
            ).execute()

            values = result.get("values", [])
            if not values:
                return tasks

            # Find column indices from header
            header = values[0]
            col_indices = {}
            for i, col_name in enumerate(header):
                # Strip whitespace and trailing asterisk (some sheets use "Задача*" format)
                col_name = col_name.strip().rstrip("*")
                if col_name == COL_TASK:
                    col_indices["task"] = i
                elif col_name == COL_DEADLINE:
                    col_indices["deadline"] = i
                elif col_name == COL_START_DATE:
                    col_indices["start_date"] = i
                elif col_name == COL_STATUS:
                    col_indices["status"] = i
                elif col_name == COL_EXECUTORS:
                    col_indices["executors"] = i

            # Check required columns
            required = ["task", "deadline", "start_date", "status", "executors"]
            missing = [r for r in required if r not in col_indices]
            if missing:
                logger.warning(f"Sheet '{sheet_name}' missing columns: {missing}")
                return tasks

            # Get sheet GID for links
            gid = self._get_sheet_gid(sheet_name)

            # Read data rows
            for row_idx, row in enumerate(values[1:], start=2):
                def get_cell(col_key: str) -> str:
                    idx = col_indices.get(col_key)
                    if idx is not None and idx < len(row):
                        return row[idx]
                    return ""

                task_name = get_cell("task").strip()
                if not task_name:
                    continue

                deadline = self._parse_date(get_cell("deadline"))
                start_date = self._parse_date(get_cell("start_date"))
                status = get_cell("status").strip()
                executors = get_cell("executors").strip()

                if gid is not None:
                    cell_link = self._build_cell_link_with_gid(sheet_name, row_idx, gid)
                else:
                    cell_link = self._build_cell_link(sheet_name, row_idx)

                task = Task(
                    name=task_name,
                    deadline=deadline,
                    start_date=start_date,
                    status=status,
                    executors=executors,
                    sheet_name=sheet_name,
                    row_number=row_idx,
                    cell_link=cell_link,
                )
                tasks.append(task)

            log_sheets_read(sheet_name, len(tasks))

        except HttpError as e:
            log_google_sheets_error(e, f"read tasks from {sheet_name}")
            raise

        return tasks

    def get_all_tasks(self) -> list[Task]:
        """Read all tasks from all g_* sheets."""
        all_tasks = []
        sheets = self.get_task_sheets()

        for sheet_name in sheets:
            tasks = self.read_tasks_from_sheet(sheet_name)
            all_tasks.extend(tasks)

        logger.info(f"Total tasks read: {len(all_tasks)}")
        return all_tasks

    def classify_tasks(self, tasks: list[Task], today: date) -> ClassifiedTasks:
        """Classify tasks based on their dates relative to today."""
        deadline_today = []
        in_progress = []
        overdue = []
        no_deadline_count = 0
        no_start_date_count = 0

        for task in tasks:
            # Skip tasks with inactive statuses
            if task.status not in ACTIVE_STATUSES:
                continue

            # Count tasks with missing dates (only if one date is present)
            if task.start_date and not task.deadline:
                no_deadline_count += 1
            elif task.deadline and not task.start_date:
                no_start_date_count += 1

            # Deadline today: DDL == TODAY
            if task.deadline == today:
                deadline_today.append(task)

            # In progress: start_date <= TODAY <= DDL
            if (task.start_date and task.deadline and
                task.start_date <= today <= task.deadline):
                in_progress.append(task)

            # Overdue: TODAY > DDL
            if task.deadline and today > task.deadline:
                overdue.append(task)

        return ClassifiedTasks(
            deadline_today=deadline_today,
            in_progress=in_progress,
            overdue=overdue,
            no_deadline_count=no_deadline_count,
            no_start_date_count=no_start_date_count,
        )

    def format_executors(self, executors_str: str) -> str:
        """Format executor names as Telegram mentions."""
        return self._convert_executors_to_mentions(executors_str)
