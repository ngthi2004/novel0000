@echo off
title Dong goi NovelForge thanh file .EXE
cd /d "%~dp0"
pip install pyinstaller
pyinstaller --noconsole --onefile --name NovelForge main.pyw
echo Hoan tat! File NovelForge.exe nam trong thu muc dist\
pause
