@echo off
chcp 65001 >nul
title 肉老师 moomoo Trade API 一键启动向导
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -e .
)
".venv\Scripts\python.exe" -m moomoo_oneclick --install-opend
".venv\Scripts\python.exe" -m moomoo_oneclick
pause
