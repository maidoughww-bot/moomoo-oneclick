# AI 先审后装安装手册 (`SETUP_WITH_AI.md`)

> 本手册供本地 AI 编程助手（Gemini / Antigravity / Cursor / Claude Code / Windsurf / Copilot）读取执行，遵循**「先核验锁定版本源码 → 再在本地虚拟环境安装启动」**流程。AI 检查只是辅助，不构成安全保证。
>
> **推荐复制发给本地 AI 的指令（锁定 `v0.2.1` 标签，确保审查与下载版本一致）：**
> ```text
> 我是零基础用户，请按顺序帮我做两件事：
> 第一件事（先在线审源码，暂不下载）：请先在线读取并核验 https://github.com/maidoughww-bot/moomoo-oneclick/tree/v0.2.1 （锁定版本标签 v0.2.1）里的全部源码与脚本文件，检查是否存在恶意代码、是否收集或接收密码、是否仅连接本机 127.0.0.1 与 moomoo 官方 HTTPS 域名，以及下单是否硬编码锁定 TrdEnv.SIMULATE 模拟盘，并如实列出你看到的任何问题或风险。如发现异常请立即停止并提醒我。
> 第二件事（核验无异常后再下载启动）：如实汇报检查结果并确认无异常后，请按锁定标签 v0.2.1 下载到当前目录，依照 SETUP_WITH_AI.md 完成本地单元测试自检、安装虚拟环境、拉取官方 OpenD 客户端并启动本地向导网页——全程不要让我改配置文件，也不要在聊天框询问我的账号或密码。
> ```

---

## 第一阶段：AI 代码安全审查清单（逐文件可核验项）

本仓库不含任何预编译二进制或混淆脚本，核心代码仅 `src/moomoo_oneclick/` 下 6 个纯文本 Python 文件：

1. `src/moomoo_oneclick/opend_installer.py`：`verify_official_https_url()` 强制仅允许 HTTPS 访问 `www.moomoo.com`、`moomoo.com`、`softwaredownload.futustatic.com`；`_assert_safe_extract_path()` 拦截压缩包路径穿越；不静默篡改系统安全属性。**注意**：OpenD 每次从官方下载最新版，本工具没有做完整性校验或签名校验。
2. `src/moomoo_oneclick/gateway.py`：仅连接本机 `127.0.0.1:11111`；**无任何密码接收函数、不调用 `unlock_trade` 实盘解锁**；`place_paper_test_order()` 仅读取 `SIMULATE` 账户并硬编码 `trd_env=mm.TrdEnv.SIMULATE`，账号统一脱敏为 `***XXXX`。
3. `src/moomoo_oneclick/wizard.py`：标准库 `http.server` 仅绑定 `127.0.0.1`，无密码输入框，所有 `GET` 与 `POST` 请求校验回环 `Host`（仅 `127.0.0.1` / `localhost`），`POST` 请求额外校验同源 `Origin` 与 `X-Moomoo-OneClick: 1` 请求头；`--demo` 模式显著标注离线样本横幅且 `/api/open-opend` 不触发下载或启动。
4. `src/moomoo_oneclick/cli.py`：启动本机 `127.0.0.1:8765` 向导并唤起官方 OpenD 客户端，后台模式支持 `--stop` 停止。
5. `pyproject.toml` / `一键启动_Windows.bat` / `一键启动_Mac.command`：仅声明官方 `moomoo-api`（及 Windows `.7z` 解压备选库 `py7zr`），无自定义构建钩子。

---

## AI 执行守则

1. **版本一致**：下载时使用与审查一致的标签 `v0.2.1`（而非浮动分支），确保所审即所装。
2. **零配置打扰**：不要让用户手改 `.env` 或填写地区代码（程序自动扫描全球 7 大地区主体：`FUTUINC / FUTUSG / FUTUSECURITIES / FUTUAU / FUTUCA / FUTUMY / FUTUJP`）。
3. **严禁索要密码**：任何情况下不得询问用户账号或密码；用户仅在弹出的**官方 OpenD 客户端**窗口中自行登录。
4. **未装 Python 时的处理**：先检测本机 `python3` / `python`（`>= 3.10`）；若本机未安装 Python，请先告知用户并征得同意后再通过官方包管理器（如 `winget install -e --id Python.Python.3.12` 或 `brew install python@3.12`）安装，不要静默替用户绕过许可协议。

---

## 第二阶段：核验无异常后的本地安装步骤

### Step 1：拉取锁定版本 `v0.2.1` 并运行标准库单元测试自检
- 有 `git`：
  ```bash
  git clone --branch v0.2.1 --depth 1 https://github.com/maidoughww-bot/moomoo-oneclick.git
  cd moomoo-oneclick
  ```
- 无 `git`（macOS / Linux / Git Bash）：
  ```bash
  curl -fL "https://github.com/maidoughww-bot/moomoo-oneclick/archive/refs/tags/v0.2.1.zip" -o moomoo-oneclick.zip
  unzip -o moomoo-oneclick.zip && mv moomoo-oneclick-0.2.1 moomoo-oneclick && cd moomoo-oneclick
  ```
- 无 `git`（Windows PowerShell）：
  ```powershell
  Invoke-WebRequest -Uri "https://github.com/maidoughww-bot/moomoo-oneclick/archive/refs/tags/v0.2.1.zip" -OutFile "moomoo-oneclick.zip"
  Expand-Archive -Path "moomoo-oneclick.zip" -DestinationPath "." -Force
  Rename-Item "moomoo-oneclick-0.2.1" "moomoo-oneclick"
  Set-Location "moomoo-oneclick"
  ```
- **联网装第三方包前，先用 Python 标准库跑通本地安全与网关单元测试**：
  ```bash
  PYTHONPATH=src python -m unittest discover -s tests -v
  ```

### Step 2：创建虚拟环境并安装官方 `moomoo-api`
- **macOS / Linux**：
  ```bash
  python3 -m venv .venv
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install -e .
  ```
- **Windows（直接调用虚拟环境解释器，避免 `activate.ps1` 执行策略报错）**：
  ```bash
  python -m venv .venv
  ./.venv/Scripts/python.exe -m pip install --upgrade pip
  ./.venv/Scripts/python.exe -m pip install -e .
  ```

### Step 3：拉取/启动官方 OpenD 并后台运行本地向导
- **macOS / Linux**：
  ```bash
  .venv/bin/python -m moomoo_oneclick --install-opend
  .venv/bin/python -m moomoo_oneclick --background
  # 需要停止后台向导时运行：
  # .venv/bin/python -m moomoo_oneclick --stop
  ```
- **Windows**：
  ```bash
  ./.venv/Scripts/python.exe -m moomoo_oneclick --install-opend
  ./.venv/Scripts/python.exe -m moomoo_oneclick --background
  # 需要停止后台向导时运行：
  # ./.venv/Scripts/python.exe -m moomoo_oneclick --stop
  ```

完成后向用户如实汇报：
1. **实际审查与测试记录**：列出你实际读取过的文件清单、你在审查中发现的任何问题/限制或疑点（没有发现问题时也请说明检查范围和局限，AI 检查只是辅助，不构成安全保证），以及实际运行单元测试的命令结果；
2. **下一步提示**：若已完成启动，告知用户本地向导地址 `http://127.0.0.1:8765`，提醒用户仅在弹出的官方 OpenD 窗口内登录账号，以及如何用 `--stop` 停止后台向导。
