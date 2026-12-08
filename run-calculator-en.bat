@echo off
title NEBULA CALC - EN
chcp 65001 >nul 2>nul
color 0f >nul 2>nul
mode con cols=110 lines=34 >nul 2>nul
cd /d "%~dp0"
set NEBULA_LANG=en
"C:\Users\Administrator\AppData\Local\Programs\Python\Python314\python.exe" calculator.py --lang en
if errorlevel 1 (
    echo.
    echo Failed to start: install Python 3.10+ and make sure it is on PATH.
    pause
)
