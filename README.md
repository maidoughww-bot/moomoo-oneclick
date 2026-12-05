# moomoo Trade API 本地模拟盘连通向导 (`moomoo-oneclick`)

> **面向零基础用户的极简本地接口测试工具：不用改配置文件、不用手查地区代码。**
> 全流程只有两步：**① 让本地 AI 先审源码再自动配好环境 → ② 在弹出的官方 OpenD 客户端窗口里登录账号**，即可在本地跑通第一笔模拟盘（Paper Trading）API 测试单。

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![Zero Config](https://img.shields.io/badge/config-ZERO%20CONFIG-brightgreen.svg)](#快速开始两步跑通)
[![Simulate Only](https://img.shields.io/badge/env-SIMULATE%20ONLY-orange.svg)](#可核查的安全边界)

> ⚠️ **免责声明**：本开源工具仅用于官方 `moomoo OpenD` 本地接口连通性与免费模拟盘（Paper Trading）教学演示，**不包含任何交易策略或买卖信号，不构成任何投资建议**。

---

## 快速开始（两步跑通）

### 第一步：打开本地 AI 编程工具，发送这段话
新建一个空文件夹，打开 **Gemini CLI / Antigravity / Cursor / Claude Code / Windsurf** 任选其一，粘贴发送：

```text
我是零基础用户，请按顺序帮我做两件事：
第一件事（先在线审源码，暂不下载）：请先在线读取并核验 https://github.com/maidoughww-bot/moomoo-oneclick （锁定版本标签 v0.2.0）里的全部源码与脚本文件，确认无恶意代码、不收集或接收任何密码、仅连接本机 127.0.0.1 与 moomoo 官方 HTTPS 域名，且下单硬编码锁定 TrdEnv.SIMULATE 模拟盘。如发现任何异常请立即停止并提醒我。
第二件事（核验通过后再下载启动）：确认无误后，请按锁定标签 v0.2.0 下载到当前目录，依照 SETUP_WITH_AI.md 完成本地单元测试自检、安装虚拟环境、拉取官方 OpenD 客户端并启动本地向导网页——全程不要让我改配置文件，也不要在聊天框询问我的账号或密码。
```
*(不用 AI 工具也可以：直接下载 Release `v0.2.0` 压缩包解压，Windows 双击 `一键启动_Windows.bat`，macOS 双击 `一键启动_Mac.command` 启动。)*

---

### 第二步：在官方 OpenD 客户端窗口内登录
环境就绪后，你的电脑会自动打开 **官方 `moomoo OpenD` 登录窗口** 与 **本地向导页（`http://127.0.0.1:8765`）**：

1. 在 **官方 `moomoo OpenD` 窗口** 中输入你的账号与登录密码（本向导网页本身没有任何密码输入框）；
2. 登录后，向导会自动轮询识别全球 **7 大地区主体**（美/新/港/澳/加/马/日），并展示脱敏后的模拟盘余额（如 `***1234`）；
3. 点击页面上的绿色按钮 **【点我提交 1 股模拟盘测试单】**，即可在手机 App「模拟交易」中查看该笔测试委托。

---

## 可核查的安全边界

全仓库核心逻辑仅 `src/moomoo_oneclick/` 下 6 个纯文本 Python 文件，任何用户或 AI 都可逐行核实：

1. **零密码采集、零实盘解锁**：本工具已彻底移除交易密码输入与 `unlock_trade` 调用；账号登录仅在官方 `moomoo OpenD` 客户端内完成，向导与 AI 均不接触任何密码。
2. **硬编码锁定模拟盘（`TrdEnv.SIMULATE`）**：`gateway.py` 中 `place_paper_test_order()` 仅筛选 `SIMULATE` 模拟账户并固定传入 `trd_env=mm.TrdEnv.SIMULATE`。
3. **本机回环隔离与跨站防护**：`wizard.py` 仅监听 `127.0.0.1`，所有 `POST` 接口强制校验同源 `Origin/Host` 与自定义请求头 `X-Moomoo-OneClick: 1`。
4. **官方 HTTPS 白名单与路径校验**：`opend_installer.py` 仅允许从 `moomoo.com` / `softwaredownload.futustatic.com` 下载官方客户端，并校验归档解压路径防止目录穿越。

## 本地运行单元测试

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

## 开源协议

[MIT License](./LICENSE)
