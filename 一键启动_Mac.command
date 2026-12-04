#!/usr/bin/env bash
cd "$(dirname "$0")"
if [ ! -x ".venv/bin/python" ]; then
  python3 -m venv .venv
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install -e .
fi
.venv/bin/python -m moomoo_oneclick --install-opend
.venv/bin/python -m moomoo_oneclick
