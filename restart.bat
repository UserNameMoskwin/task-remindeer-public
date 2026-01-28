@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

echo [%date% %time%] Перезапуск бота...

:: Загружаем переменные из .env
for /f "usebackq tokens=1,* delims==" %%a in (".env") do (
    set "line=%%a"
    if not "!line:~0,1!"=="#" (
        if not "%%b"=="" set "%%a=%%b"
    )
)

:: Убиваем существующие процессы бота
echo [%date% %time%] Останавливаем старые процессы...
taskkill /f /fi "WINDOWTITLE eq reminder-bot" >nul 2>&1
:: Убиваем процессы python запущенные из этой папки
wmic process where "commandline like '%%reminder-bot%%main.py%%'" call terminate >nul 2>&1

:: Ждём завершения процессов
timeout /t 2 /nobreak >nul

:: Запускаем бота в новом окне
echo [%date% %time%] Запускаем бота...
cd /d "%~dp0"
start "reminder-bot" cmd /c "python main.py"

:: Ждём пока бот запустится
timeout /t 3 /nobreak >nul

:: Отправляем сообщение в личку
echo [%date% %time%] Отправляем уведомление...
set "MESSAGE=✅ Бот перезапущен: %date% %time%"
set "CHAT_ID=%ALLOWED_USER_IDS:~1,-1%"

curl -s -X POST "https://api.telegram.org/bot%TELEGRAM_BOT_TOKEN%/sendMessage" ^
    -d "chat_id=%CHAT_ID%" ^
    -d "text=%MESSAGE%" >nul

echo [%date% %time%] Готово!
