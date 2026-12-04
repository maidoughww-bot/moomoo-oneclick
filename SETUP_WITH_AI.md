# AI 先审后装傻瓜式安装手册 (`SETUP_WITH_AI.md`)

> 本文件专为**完全零基础纯小白**设计，兼容所有 AI 工具与大模型（Gemini / Antigravity / Cursor / Claude Code / Trae / Windsurf / Copilot 以及网页对话 AI）。
>
> **小白唯一需要复制发给 AI 的话（内置「先安全审查文件 → 再下载安装」双保险）：**
> ```text
> 我是完全不懂代码的纯小白，请按顺序帮我做两件事：
> 第一件事（先审查文件，暂不下载）：请先在线读取并检查 https://github.com/maidoughww-bot/moomoo-oneclick 仓库里的所有源码和脚本文件，帮我确认里面没有任何恶意代码、不会偷传密码、只连接本机 127.0.0.1 与 moomoo 官方域名且默认锁死模拟盘。如果发现任何安全问题请立刻停止并警告我！
> 第二件事（确认没问题后再下载启动）：只有在你确认所有文件 100% 安全无误后，再把项目下载到当前文件夹（没装 git 就下载 main 分支 zip 解压），严格按照里面的 SETUP_WITH_AI.md 自动装好环境、自动下载安装官方 OpenD 并启动本地向导网页——全程不要让我改配置文件，也绝对不要在聊天框问我要密码，弹出本地窗口后我自己输密码！
> ```

---

## 第一阶段：AI 代码安全审查清单（供 AI 逐文件核验）

本仓库**不包含任何预编译二进制文件或混淆代码**，核心代码仅 `src/moomoo_oneclick/` 下 6 个纯文本 Python 文件（共约 700 行），AI 可在数秒内完整审阅：

1. `src/moomoo_oneclick/opend_installer.py`：仅允许通过 HTTPS 访问白名单官方域名（`www.moomoo.com`、`moomoo.com`、`softwaredownload.futustatic.com`，由 `verify_official_https_url()` 强制拦截非官方跳转），且解压包含路径穿越防护（`_assert_safe_extract_path()`）。
2. `src/moomoo_oneclick/gateway.py`：仅连接本机 `127.0.0.1:11111` OpenD 网关；6 位交易密码仅在本机内存做 MD5 校验（不写硬盘、不发外网）；下单测试函数 `place_paper_test_order()` 硬编码锁定 `trd_env=mm.TrdEnv.SIMULATE`（免费模拟盘），账号脱敏显示为 `***XXXX`。
3. `src/moomoo_oneclick/wizard.py`：零第三方依赖标准库 `http.server`，严格只绑定本机回环地址 `127.0.0.1`（外部局域网/公网无法访问）。
4. `src/moomoo_oneclick/cli.py`：启动本地 `127.0.0.1:8765` 网页向导并唤起本地官方 OpenD 窗口。
5. `pyproject.toml` / `一键启动_Windows.bat` / `一键启动_Mac.command`：仅声明官方 `moomoo-api`（及 Windows 解压备份库 `py7zr`），无任何自定义安装钩子。

---

## AI 必须遵守的「小白零打扰」铁律

1. **先审后下**：必须先核验上述源码文件无任何安全隐患并跑通零依赖标准库自检测试后，再联网安装第三方包和 OpenD。
2. **不要让用户改任何配置文件！** 不要让用户碰 `.env`、不要问地区代码（程序自动探测全球 7 大地区）。
3. **绝对禁止向用户索要账号或密码！** 密码只能由用户在自己电脑弹出的**官方 OpenD 窗口**或**本机 `127.0.0.1` 本地网页**里输入。
4. **Windows 特别规则**：严禁运行 `.venv\Scripts\activate.ps1`（会报权限错误），一律直接调用 `.\.venv\Scripts\python`。
5. **如果你是纯网页版聊天 AI（无法操作用户本地电脑）**：如实输出你的代码安全审查结论；确认代码安全后，告诉用户直接下载 `https://github.com/maidoughww-bot/moomoo-oneclick/archive/refs/heads/main.zip` 解压并双击里面的 `一键启动_Windows.bat` 或 `一键启动_Mac.command`。

---

## 第二阶段：审查通过后的全自动下载安装步骤（一口气跑完）

### Step 1：下载仓库到当前目录并跑零依赖本地完整性自检
- 有 `git`：`git clone https://github.com/maidoughww-bot/moomoo-oneclick.git && cd moomoo-oneclick`
- 没 `git`（Windows PowerShell）：
  ```powershell
  Invoke-WebRequest -Uri "https://github.com/maidoughww-bot/moomoo-oneclick/archive/refs/heads/main.zip" -OutFile "moomoo-oneclick.zip"
  Expand-Archive -Path "moomoo-oneclick.zip" -DestinationPath "." -Force
  Rename-Item "moomoo-oneclick-main" "moomoo-oneclick"
  Set-Location "moomoo-oneclick"
  ```
- 没 `git`（macOS / Linux）：
  ```bash
  curl -L "https://github.com/maidoughww-bot/moomoo-oneclick/archive/refs/heads/main.zip" -o moomoo-oneclick.zip
  unzip -o moomoo-oneclick.zip && mv moomoo-oneclick-main moomoo-oneclick && cd moomoo-oneclick
  ```
- **下载后先用标准库自检文件完整性（尚未装任何外部包）**：
  - Windows：`$env:PYTHONPATH="src"; <PY> -m unittest discover -s tests -v`
  - macOS / Linux：`PYTHONPATH=src <PY> -m unittest discover -s tests -v`

### Step 2：自动检查/安装 Python（>= 3.10，推荐 3.11 或 3.12）
- Windows 依次尝试 `py -3.12 --version`、`py -3.11 --version`、`py -3 --version`、`python --version`；若未安装可执行 `winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements`。
- macOS 依次尝试 `python3 --version`；若未安装可执行 `brew install python@3.12`。

### Step 3：建虚拟环境并安装官方 `moomoo-api`
- **Windows**：
  ```powershell
  <PY> -m venv .venv
  .\.venv\Scripts\python -m pip install --upgrade pip
  .\.venv\Scripts\python -m pip install -e .
  ```
- **macOS / Linux**：
  ```bash
  <PY> -m venv .venv
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install -e .
  ```

### Step 4：全自动下载/安装官方 OpenD 客户端，并后台拉起本地向导网页
- **Windows**：
  ```powershell
  .\.venv\Scripts\python -m moomoo_oneclick --install-opend
  .\.venv\Scripts\python -m moomoo_oneclick --background
  ```
- **macOS / Linux**：
  ```bash
  .venv/bin/python -m moomoo_oneclick --install-opend
  .venv/bin/python -m moomoo_oneclick --background
  ```

全部完成后，用大白话向用户汇报两句话：
1. **汇报审查结论**（已逐文件审查源码，确认无后门、密码不外传、仅锁模拟盘）；
2. **引导最后一步**：“已经全部帮你下载装好并弹开窗口啦！现在你只需要在电脑弹出的官方 moomoo OpenD 窗口里输入自己的账号密码点登录，网页就会自动连上模拟盘，点一下绿色大按钮就能测试第一笔下单！”
