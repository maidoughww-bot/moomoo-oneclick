"""Zero-dependency local browser wizard (`http://127.0.0.1:8765`) for total beginners."""

from __future__ import annotations

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from moomoo_oneclick.gateway import MoomooOneClickGateway, launch_or_download_opend

WIZARD_HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>肉老师 · moomoo Trade API 本地一键向导</title>
<style>
  :root { --bg:#090f1a; --card:#101b2d; --line:#233554; --ok:#34d399; --warn:#fbbf24; --sky:#38bdf8; --txt:#f1f5f9; --sub:#94a3b8; }
  * { box-sizing:border-box; margin:0; padding:0; font-family:"Microsoft YaHei","PingFang SC",system-ui,sans-serif; }
  body { background:radial-gradient(circle at 80% 0%,#112a3a 0%,var(--bg) 55%); color:var(--txt); min-height:100vh; padding:32px 20px; }
  .wrap { max-width:780px; margin:0 auto; }
  .badge { display:inline-block; background:#14332b; color:#6ee7b7; border:1px solid #34d39966; padding:6px 14px; border-radius:999px; font-size:14px; font-weight:700; margin-bottom:14px; }
  h1 { font-size:32px; margin-bottom:8px; }
  .lead { color:var(--sub); font-size:16px; margin-bottom:26px; }
  .card { background:var(--card); border:1px solid var(--line); border-radius:18px; padding:24px; margin-bottom:18px; box-shadow:0 12px 32px #00000055; }
  .step-hd { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px; }
  .step-title { font-size:20px; font-weight:700; }
  .pill { padding:5px 12px; border-radius:8px; font-size:13px; font-weight:700; }
  .pill.ok { background:#064e3b; color:#6ee7b7; border:1px solid #34d399; }
  .pill.wait { background:#451a03; color:#fde68a; border:1px solid #f59e0b; }
  p.desc { color:var(--sub); font-size:15px; line-height:1.6; margin-bottom:16px; }
  button { cursor:pointer; border:none; border-radius:12px; padding:14px 22px; font-size:16px; font-weight:700; transition:.15s; }
  .btn-primary { background:var(--ok); color:#062118; width:100%; font-size:18px; }
  .btn-primary:hover { filter:brightness(1.08); }
  .btn-sec { background:#1e293b; color:var(--txt); border:1px solid var(--sky); }
  .row { display:flex; gap:12px; margin-top:10px; }
  input[type="password"], input[type="text"] { flex:1; background:#09111e; border:1px solid var(--line); border-radius:12px; padding:13px 16px; color:#fff; font-size:16px; }
  .stat-box { background:#09111e; border:1px solid #1e3a5f; border-radius:12px; padding:16px; margin:12px 0; font-family:Consolas,monospace; font-size:15px; line-height:1.7; color:#a7f3d0; }
  .msg { margin-top:12px; padding:12px 16px; border-radius:10px; font-size:15px; display:none; }
  .msg.show { display:block; }
  .msg.ok { background:#064e3b; color:#ecfdf5; border:1px solid #34d399; }
  .msg.err { background:#4c0519; color:#ffe4e6; border:1px solid #f43f5e; }
  .foot { text-align:center; color:#64748b; font-size:13px; margin-top:22px; line-height:1.6; }
</style>
</head>
<body>
<div class="wrap">
  <span class="badge">🐶 肉老师 · 零配置本地安全控制台 (127.0.0.1)</span>
  <h1>moomoo Trade API 一键设置向导</h1>
  <p class="lead">无需改任何代码或配置文件！所有密码仅在你自己电脑本地处理，绝不经过 AI 或第三方服务器。</p>

  <div class="card">
    <div class="step-hd">
      <span class="step-title">第 1 步：打开官方 OpenD 并输入账号密码登录</span>
      <span id="opendPill" class="pill wait">正在检测...</span>
    </div>
    <p class="desc" id="hintText">正在自动扫描本地 127.0.0.1:11111 网关与全球 6 大地区账户...</p>
    <button id="openBtn" class="btn-sec" onclick="openOpenD()">一键打开本地 OpenD 登录框（本机未装会自动下载安装）</button>
    <div class="stat-box" id="accBox">等待登录 OpenD 后自动显示你的模拟盘账户...</div>
  </div>

  <div class="card">
    <div class="step-hd">
      <span class="step-title">第 2 步：（可选）输入 6 位交易密码校验解锁</span>
      <span class="pill ok">本机内存自动转 MD5 · 不存硬盘</span>
    </div>
    <p class="desc">模拟盘下单无需交易密码；如果你想测试实盘 API 解锁权限，在此输入 6 位数字交易密码即可本地验证：</p>
    <div class="row">
      <input id="pwdInput" type="password" maxlength="32" placeholder="输入 6 位 moomoo 交易密码（仅本机内存加密验证）">
      <button class="btn-sec" onclick="unlockTrade()">本地验证解锁</button>
    </div>
    <div id="unlockMsg" class="msg"></div>
  </div>

  <div class="card">
    <div class="step-hd">
      <span class="step-title">第 3 步：一键测试模拟盘自动下单（支持美股 23h 夜盘限价）</span>
      <span class="pill ok">100% 锁定模拟盘 (SIMULATE)</span>
    </div>
    <p class="desc">点下面按钮，程序会自动通过本地 Trade API 在你的模拟盘买入 1 股美股（默认 SPY），打开手机 moomoo 模拟盘立刻能看到订单！</p>
    <div class="row" style="margin-bottom:12px;">
      <input id="symInput" type="text" value="SPY" style="max-width:160px;" placeholder="美股代码 如 SPY">
      <button class="btn-primary" onclick="testOrder()">🚀 点我一键下 1 股模拟盘测试单</button>
    </div>
    <div id="orderMsg" class="msg"></div>
  </div>

  <div class="foot">
    🔒 安全承诺：本页面仅运行于你本机 127.0.0.1，关闭终端即彻底退出。<br>
    ⚠️ 免责声明：仅用于官方 API 连通性与模拟盘教学演示，不构成任何投资建议。
  </div>
</div>

<script>
async function refreshStatus() {
  try {
    const r = await fetch('/api/status');
    const s = await r.json();
    const pill = document.getElementById('opendPill');
    document.getElementById('hintText').textContent = s.hint || '';
    if (s.connected && s.paper_account) {
      pill.textContent = '✓ 已连通 (' + s.region_firm + ')';
      pill.className = 'pill ok';
      const p = s.paper_account;
      const spy = s.spy_price ? ('  |  SPY 实时价: $' + s.spy_price.toFixed(2)) : '';
      document.getElementById('accBox').innerHTML =
        '✅ Trade API 状态: READY (自动识别地区: ' + p.firm + ')<br>' +
        '🛡️ 当前绑定账户: moomoo SIMULATE (模拟盘) ' + p.masked_id + '<br>' +
        '💰 模拟盘可用现金: $' + p.cash_usd.toLocaleString() + '  |  总资产: $' + p.total_assets_usd.toLocaleString() + spy;
    } else if (s.opend_port_listening) {
      pill.textContent = '等待在 OpenD 窗口完成登录...';
      pill.className = 'pill wait';
    } else {
      pill.textContent = '未启动 OpenD';
      pill.className = 'pill wait';
    }
  } catch (e) {}
}

async function openOpenD() {
  const btn = document.getElementById('openBtn');
  const orig = btn.textContent;
  btn.disabled = true;
  btn.textContent = '正在自动检测 / 下载并启动官方 OpenD，请稍候（首次约 30 秒）...';
  try {
    const r = await fetch('/api/open-opend', {method:'POST'});
    const d = await r.json();
    alert(d.launched ? ('已自动为你启动官方 OpenD！\\n请在弹出的窗口输入账号密码登录即可！') : '已为你打开 moomoo 官方 OpenD 下载页，安装后打开输入账号密码即可！');
  } finally {
    btn.disabled = false;
    btn.textContent = orig;
  }
}

async function unlockTrade() {
  const pwd = document.getElementById('pwdInput').value;
  const box = document.getElementById('unlockMsg');
  const r = await fetch('/api/unlock', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({password:pwd})});
  const d = await r.json();
  document.getElementById('pwdInput').value = '';
  box.textContent = d.message;
  box.className = 'msg show ' + (d.ok ? 'ok' : 'err');
}

async function testOrder() {
  const sym = document.getElementById('symInput').value || 'SPY';
  const box = document.getElementById('orderMsg');
  box.textContent = '正在向本地 OpenD 发送模拟盘限价单...';
  box.className = 'msg show ok';
  const r = await fetch('/api/test-order', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({symbol:sym})});
  const d = await r.json();
  box.textContent = d.message;
  box.className = 'msg show ' + (d.ok ? 'ok' : 'err');
  refreshStatus();
}

refreshStatus();
setInterval(refreshStatus, 2500);
</script>
</body>
</html>
"""


def create_wizard_server(
    gateway: MoomooOneClickGateway,
    host: str = "127.0.0.1",
    port: int = 8765,
) -> ThreadingHTTPServer:
    """Create the local-only HTTP wizard server bound strictly to 127.0.0.1."""

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return  # Keep console clean for beginners

        def _send_json(self, payload: dict[str, Any], code: int = 200) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            return json.loads(raw.decode("utf-8") or "{}")

        def do_GET(self) -> None:  # noqa: N802
            if self.path in {"/", "/index.html"}:
                body = WIZARD_HTML.encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path == "/api/status":
                self._send_json(gateway.inspect_status().to_dict())
                return
            self.send_error(HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:  # noqa: N802
            if self.path == "/api/open-opend":
                self._send_json(launch_or_download_opend())
                return
            if self.path == "/api/unlock":
                data = self._read_json()
                pwd = str(data.get("password", ""))
                if not pwd.strip():
                    self._send_json({"ok": False, "message": "请先输入 6 位交易密码。"}, 400)
                    return
                self._send_json(gateway.unlock_trade_check(pwd))
                return
            if self.path == "/api/test-order":
                data = self._read_json()
                sym = str(data.get("symbol", "SPY"))
                self._send_json(gateway.place_paper_test_order(sym))
                return
            self.send_error(HTTPStatus.NOT_FOUND)

    return ThreadingHTTPServer((host, port), Handler)
