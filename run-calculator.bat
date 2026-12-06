@echo off
title NEBULA CALC
chcp 65001 >nul 2>nul
color 0f >nul 2>nul
mode con cols=110 lines=34 >nul 2>nul
cd /d "%~dp0"
"C:\Users\Administrator\AppData\Local\Programs\Python\Python314\python.exe" calculator.py
if errorlevel 1 (
    echo.
    echo 启动失败：请确认已安装 Python 3.10+ 并已加入 PATH。
    pause
)