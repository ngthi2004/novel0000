@echo off
title NovelForge - Ung dung Viet Tieu Thuyet
cd /d "%~dp0"
where pythonw >nul 2>nul
if %errorlevel%==0 (
    start "" pythonw main.pyw
) else (
    where python >nul 2>nul
    if %errorlevel%==0 (
        start "" python main.pyw
    ) else (
        echo Khong tim thay Python 3! Vui long cai dat Python 3.10+ tu https://www.python.org/downloads/
        pause
    )
)
