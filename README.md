# 🐶 肉老师 moomoo Trade API 一键傻瓜向导 (`moomoo-oneclick`)

> **专为零基础小白打造：不改一行代码、不配任何 `.env` 文件、不用懂什么端口和地区代码！**
> 你唯一要做的只有两件事：**① 复制一句话发给 AI → ② 在自己电脑弹出的窗口里输入密码**，60 秒打通本地 moomoo Trade API！

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![Zero Config](https://img.shields.io/badge/config-ZERO%20CONFIG-brightgreen.svg)](#两步搞定连修狗都会)
[![Paper Default](https://img.shields.io/badge/safety-SIMULATE%20DEFAULT-orange.svg)](#为什么绝对安全)

> ⚠️ **免责声明**：本开源工具仅用于帮助零基础用户快速打通官方 `moomoo OpenD` 本地接口与模拟盘（Paper Trading）连通性测试，**不带任何投资策略、不构成任何投资建议**。

---

## 两步搞定（连修狗都会🐾）

### 第一步：打开任意 AI 编程工具，复制发送这一句话
打开 **Gemini CLI / Antigravity / Cursor / Claude Code / Trae / Windsurf** 任选其一，新建一个空文件夹，原样粘贴发送：

```text
我是完全不懂代码的纯小白，请按顺序帮我做两件事：
第一件事（先审查文件，暂不下载）：请先在线读取并检查 https://github.com/maidoughww-bot/moomoo-oneclick 仓库里的所有源码和脚本文件，帮我确认里面没有任何恶意代码、不会偷传密码、只连接本机 127.0.0.1 与 moomoo 官方域名且默认锁死模拟盘。如果发现任何安全问题请立刻停止并警告我！
第二件事（确认没问题后再下载启动）：只有在你确认所有文件 100% 安全无误后，再把项目下载到当前文件夹（没装 git 就下载 main 分支 zip 解压），严格按照里面的 SETUP_WITH_AI.md 自动装好环境、自动下载安装官方 OpenD 并启动本地向导网页——全程不要让我改配置文件，也绝对不要在聊天框问我要密码，弹出本地窗口后我自己输密码！
```
*(如果你不用 AI 工具：直接点右上角绿色 `Code -> Download ZIP` 解压，Windows 双击 `一键启动_Windows.bat`，Mac 双击 `一键启动_Mac.command` 也能全自动装好弹出！)*

---

### 第二步：在自动弹出来的本地窗口里「输入密码」
AI 跑完后会自动替你下载安装好 **官方 `moomoo OpenD` 客户端**（如果电脑之前没装过会自动从官方 CDN 拉取安装），并同时弹开 **OpenD 登录框** 与 **《肉老师 moomoo API 本地一键控制台》（`http://127.0.0.1:8765`）**：

1. 你连下载网页都不用找——直接在电脑自动弹出的 **moomoo OpenD** 窗口里输入你的 **moomoo 账号与登录密码**；
2. 登录成功瞬间，网页会自动识别你的全球地区（美/新/港/澳/加/日全自动探测）、自动显示你打码后的 **模拟盘余额（如 `***1234`）**；
3. 点一下页面上的绿色大按钮 **【一键测试：在模拟盘买 1 股 SPY】**（如需测试交易解锁，在本地密码框输入 6 位交易密码即可，本机内存自动转 MD5 加密），你的手机 moomoo App 立刻就会收到模拟盘下单成功通知！🎉

---

## 为什么绝对安全？（小白最关心的问题）

1. **密码绝不经过 AI，也绝不上传云端**：你的登录密码只在 **moomoo 官方 OpenD 客户端** 输入；6 位交易密码只在你本机 `127.0.0.1` 内存里实时算成 MD5 传给本机 OpenD，**不存硬盘、不发外网、AI 聊天框完全看不到**。
2. **默认锁死模拟盘（Paper Trading）**：所有一键测试按钮全部硬编码锁定在 `TrdEnv.SIMULATE` 模拟盘，零真金白银风险。
3. **账号隐私自动打码**：界面与日志统一只显示后四位（`***1234`），截图发朋友圈或问人也不怕泄露账号。

---

## 还没有 moomoo 账号？（免费开模拟盘入口）

使用官方 OpenD 接口需要先注册一个免费 moomoo 账号（注册即可免费使用模拟盘测试）：
- 🎁 **肉老师专属官方新户福利注册入口**：https://start.moomoo.com/0BaIVT?global_content=%7B%22invite%22%3A17134342%7D
- *透明披露：通过上方官方推荐链接注册，你我均可获得 moomoo 官方新户奖励，不会增加你的任何费用，感谢给肉老师赚罐头支持开源！*

## 开源协议

[MIT License](./LICENSE)
