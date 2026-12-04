# AI 一键傻瓜式安装手册 (`SETUP_WITH_AI.md`)

> 本文件专为**完全零基础小白**设计，兼容所有 AI 工具与大模型（Gemini / Antigravity / Cursor / Claude Code / Trae / Windsurf / Copilot 以及网页对话 AI）。
>
> **小白唯一需要复制发给 AI 的话：**
> ```text
> 帮我从 https://github.com/maidoughww-bot/moomoo-oneclick 下载这个项目并按里面的 SETUP_WITH_AI.md 自动装好启动，我什么代码都不会，全程你帮我弄好，只留最后一步让我自己输密码登录就行。
> ```

---

## AI 必须遵守的「小白零打扰」铁律

1. **不要让用户改任何配置文件！** 不要让用户碰 `.env`、不要问用户什么地区代码（程序会自动探测全球 6 大地区）、不要讲专业术语。
2. **绝对禁止向用户索要账号或密码！** 千万不要让用户在 AI 聊天框里输入 moomoo 密码！密码只能由用户在自己电脑弹出的**官方 OpenD 窗口**或**本机 `127.0.0.1` 本地网页**里输入。
3. **默认锁死模拟盘（Paper Trading）**，绝不自动下实盘单。
4. **Windows 特别规则**：严禁运行 `.venv\Scripts\activate.ps1`（会报权限错误），一律直接调用 `.\.venv\Scripts\python`。
5. **如果你是纯网页版聊天 AI（无法操作用户本地电脑）**：不要假装已执行！直接告诉用户：*“点项目右上角绿色的 Code -> Download ZIP 解压，Windows 双击里面的 `一键启动_Windows.bat`（Mac 双击 `一键启动_Mac.command`）就全自动装好弹出了！”*

---

## AI 全自动执行步骤（共 4 步，一口气静默跑完，别中途烦用户！）

### Step 1：自动下载仓库（如当前目录已有 `pyproject.toml` 则跳过）
- 检查 `git --version`：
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

### Step 2：自动检查/安装 Python（>= 3.10，推荐 3.11 或 3.12）
- Windows 依次尝试 `py -3.12 --version`、`py -3.11 --version`、`py -3 --version`、`python --version`（避开微软商店空壳）。若完全未安装 Python，自动执行 `winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements`（或提示用户点一下确认）。
- macOS 依次尝试 `python3 --version`；若未安装，执行 `brew install python@3.12` 或引导安装官方包。

### Step 3：自动建虚拟环境并安装 `moomoo-oneclick`（含官方 `moomoo-api`）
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
（注：`--install-opend` 会自动检测本机是否已安装 `moomoo OpenD`；若未安装，会自动从 moomoo 官方最新直链下载对应系统的安装包、自动解压安装并直接弹出 OpenD 登录窗口！随后 `--background` 会在后台启动 `http://127.0.0.1:8765` 向导网页并立即返回退出码 `0`，不会卡死你的命令行工具！）

启动成功后，只用大白话跟用户说这一句：
> **“已经全部帮你装好并打开本地控制台啦！现在你只需要做一件事：在弹出来的官方 moomoo OpenD 窗口里输入你的账号和密码点登录，网页就会自动连上你的模拟盘，点一下绿色大按钮就能测试第一笔自动下单！”**
