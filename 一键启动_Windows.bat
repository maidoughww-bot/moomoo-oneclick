@echo off
chcp 65001 >nul
cd /d "%~dp0"
title 肉老师 moomoo Trade API 一键启动向导

set "PY_CMD="
py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if not errorlevel 1 (
    set "PY_CMD=py -3"
) else (
    python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
    if not errorlevel 1 (
        set "PY_CMD=python"
    )
)

if "%PY_CMD%"=="" (
    echo [错误] 未检测到 Python 3.10 及以上版本。
    echo 请先前往官方页面下载并安装 Python 3.12（安装时勾选 Add Python to PATH）：
    echo   https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] 正在创建本地虚拟环境 .venv ...
    %PY_CMD% -m venv .venv
    if errorlevel 1 (
        echo [错误] 创建虚拟环境失败，请重新安装 Python 3.12：https://www.python.org/downloads/
        pause
        exit /b 1
    )
)

".venv\Scripts\python.exe" -c "import moomoo_oneclick" >nul 2>&1
if errorlevel 1 (
    echo [2/3] 正在安装依赖 moomoo-api ...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    if errorlevel 1 (
        echo [错误] 升级 pip 失败，请检查网络或重新安装 Python 3.12：https://www.python.org/downloads/
        pause
        exit /b 1
    )
    ".venv\Scripts\python.exe" -m pip install -e .
    if errorlevel 1 (
        echo [错误] 安装 moomoo-oneclick 依赖失败，请检查网络或 Python 环境：https://www.python.org/downloads/
        pause
        exit /b 1
    )
)

echo [3/3] 正在启动官方 OpenD 与本地向导 ...
".venv\Scripts\python.exe" -m moomoo_oneclick --install-opend
".venv\Scripts\python.exe" -m moomoo_oneclick
pause
