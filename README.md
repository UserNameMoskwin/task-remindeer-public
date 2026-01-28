# Daily Status Telegram Bot

Telegram-бот для ежедневных отчётов по задачам из Google Sheets.

## Возможности

- Чтение задач из Google Sheets таблицы
- Классификация задач по статусам и датам (дедлайн сегодня, в работе, просрочено)
- Отправка отчётов в Telegram (вручную по команде или по расписанию)
- Контроль доступа по whitelist (chat_id и user_id)
- Автоматическая отправка отчётов в 10:00 (GMT+3)
- Преобразование имён исполнителей в @mentions

## Структура проекта

```
├── main.py              # Точка входа
├── config.py            # Загрузка конфигурации из .env
├── telegram_bot.py      # Telegram бот (команды, обработчики)
├── google_sheets.py     # Google Sheets API клиент
├── scheduler.py         # Планировщик автоматических отчётов
├── access_control.py    # Контроль доступа по whitelist
├── logger.py            # Система логирования
├── requirements.txt     # Python зависимости
├── .env.example         # Шаблон переменных окружения
├── restart.bat          # Скрипт перезапуска (Windows)
└── techspec.md          # Техническая спецификация
```

## Требования

- Python 3.10+
- Telegram Bot Token (от [@BotFather](https://t.me/BotFather))
- Google Cloud проект с включённым Google Sheets API
- Service Account с доступом к таблице

## Установка

```bash
# Клонировать репозиторий
git clone <repo-url>
cd reminder-bot

# Создать виртуальное окружение
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Установить зависимости
pip install -r requirements.txt
```

## Настройка

### 1. Telegram Bot

1. Открыть [@BotFather](https://t.me/BotFather) в Telegram
2. Создать бота: `/newbot`
3. Скопировать токен

### 2. Google Sheets API

1. Перейти в [Google Cloud Console](https://console.cloud.google.com/)
2. Создать проект или выбрать существующий
3. Включить **Google Sheets API** (APIs & Services → Enable APIs)
4. Создать Service Account (APIs & Services → Credentials → Create Credentials → Service Account)
5. Создать ключ для Service Account (Keys → Add Key → Create new key → JSON)
6. Скачать JSON-ключ → сохранить как `service_account.json` в папку проекта
7. Открыть Google-таблицу → Share → добавить email сервисного аккаунта (из JSON) с правами Viewer

### 3. Переменные окружения

Создать файл `.env` на основе `.env.example`:

```bash
cp .env.example .env
```

Заполнить значения:

| Переменная | Описание |
|------------|----------|
| `TELEGRAM_BOT_TOKEN` | Токен от @BotFather |
| `GOOGLE_SPREADSHEET_ID` | ID таблицы из URL: `docs.google.com/spreadsheets/d/{ID}/edit` |
| `GOOGLE_CREDENTIALS_FILE` | Путь к JSON сервисного аккаунта (по умолчанию `service_account.json`) |
| `ALLOWED_CHAT_IDS` | JSON-массив разрешённых chat_id групп, например `[-1001234567890]` |
| `ALLOWED_USER_IDS` | JSON-массив разрешённых user_id для личных сообщений, например `[123456789]` |
| `TARGET_CHAT_ID` | ID чата для автоматических отчётов |

**Как узнать chat_id:** добавить бота в группу, отправить `/myid`, или использовать [@userinfobot](https://t.me/userinfobot).

## Запуск

```bash
python main.py
```

Бот запустится и будет:
- Отвечать на команды через клавиатуру
- Автоматически отправлять отчёт в 10:00 (GMT+3)

## Структура Google-таблицы

### Листы задач (префикс `g_`)

Листы с задачами должны начинаться с `g_`, например: `g_Проект1`, `g_Разработка`.

| Колонка | Описание |
|---------|----------|
| Задача | Название задачи |
| DDL | Дедлайн (формат: ДД.ММ.ГГГГ) |
| Взято в работу | Дата начала работы |
| Статус | Текущий статус задачи |
| Исполнители | Имена исполнителей через запятую |

### Лист `tech` (маппинг исполнителей)

| Имя | Telegram |
|-----|----------|
| Иванов | ivanov |
| Петров | petrov |

Имена из колонки "Исполнители" преобразуются в @mentions по этому маппингу.

## Команды бота

| Команда/Кнопка | Описание |
|----------------|----------|
| `/start` | Показать главное меню |
| `/dailyStatus` | Сформировать отчёт |
| `/serviceStatus` | Проверить статус сервиса |
| `/setup` | Настройки (изменение конфигурации) |
| `/myid` | Показать ваш user_id и chat_id |

## Формат отчёта

```
Статус по задачам на 17.01.2026:

⚠️ Дедлайн сегодня:
• Задача 1 (ссылка). @ivanov @petrov. В работе

✅ Задачи в работе:
• Задача 2 (ссылка). @sidorov

❌ Просроченные задачи:
— нет задач —

⚠️ Ошибки в таблице:
• Задач без дедлайна: 0
• Задач без даты старта: 1
```

## Логика классификации задач

| Категория | Условие |
|-----------|---------|
| Дедлайн сегодня | DDL == TODAY |
| В работе | Взято в работу ≤ TODAY ≤ DDL |
| Просрочено | TODAY > DDL и статус "В работе" или "Проверка" |

## Логи

Логи сохраняются в директорию `logs/`:
- `bot.log` — все события
- `errors.log` — только ошибки
- `access.log` — попытки неавторизованного доступа

## Лицензия

MIT License
