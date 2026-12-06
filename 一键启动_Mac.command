#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1 || ! python3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >/dev/null 2>&1; then
  echo "[错误] 未检测到 Python 3.10 及以上版本（macOS 自带的 Python 3.9 不满足要求）。"
  echo "请先安装 Python 3.12："
  echo "  方式 1（官网安装包）：https://www.python.org/downloads/macos/"
  echo "  方式 2（Homebrew）：brew install python@3.12"
  echo ""
  [ -t 0 ] && read -r -p "按回车键退出..." _
  exit 1
fi

if [ ! -x ".venv/bin/python" ]; then
  echo "[1/3] 正在创建本地虚拟环境 .venv ..."
  python3 -m venv .venv
fi

if ! .venv/bin/python -c "import moomoo_oneclick" >/dev/null 2>&1; then
  echo "[2/3] 正在安装依赖 moomoo-api ..."
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install -e .
fi

echo "[3/3] 正在启动官方 OpenD 与本地向导 ..."
.venv/bin/python -m moomoo_oneclick --install-opend
.venv/bin/python -m moomoo_oneclick
