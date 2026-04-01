@echo off
:: Проверка на администратора
net session >nul 2>&1
if %errorLevel% == 0 (
    echo Запуск с правами администратора...
) else (
    echo Требуются права администратора. Запускаю с повышенными правами...
    powershell -Command "Start-Process cmd -ArgumentList '/k cd /d \"%~dp0\" && python \"%~dp0LPTF.py\" && pause' -Verb RunAs"
    exit
)

:: Если уже запущено от администратора
cd /d "%~dp0"
python "%~dp0LPTH.py"
if %errorLevel% neq 0 (
    echo Ошибка при запуске Python скрипта!
    pause
) else (
    pause
)