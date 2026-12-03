@echo off
chcp 65001 >nul
title 肉老师 moomoo Trade API 一键启动向导
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -m moomoo_oneclick
) else (
    python -m venv .venv
    ".venv\Scripts\python.exe" -m pip install -e .
    ".venv\Scripts\python.exe" -m moomoo_oneclick
)
pause
