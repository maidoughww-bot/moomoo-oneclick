"""Zero-dependency local browser wizard (`http://127.0.0.1:8765`) for total beginners.

Security Guarantees:
- Bound strictly to loopback `127.0.0.1`.
- Zero password inputs: neither login passwords nor trade passwords are accepted here.
- All GET and POST endpoints validate the `Host` header (`127.0.0.1` / `localhost`) against DNS rebinding; state-changing POST endpoints additionally enforce same-origin `Origin` + custom `X-Moomoo-OneClick: 1` header against CSRF.
"""

from __future__ import annotations

import json
import urllib.parse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from moomoo_oneclick.gateway import MoomooOneClickGateway, launch_or_download_opend

CSRF_HEADER = "X-Moomoo-OneClick"
ALLOWED_LOOPBACK_HOSTS = {"127.0.0.1", "localhost"}

WIZARD_HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>肉老师 · Trade API 本地模拟盘连通向导</title>
<style>
  :root { --bg:#090f1a; --card:#101b2d; --line:#233554; --ok:#34d399; --warn:#fbbf24; --sky:#38bdf8; --txt:#f1f5f9; --sub:#94a3b8; }
  * { box-sizing:border-box; margin:0; padding:0; font-family:"Noto Sans SC","Source Han Sans SC","PingFang SC",system-ui,sans-serif; }
  body { background:radial-gradient(circle at 80% 0%,#112a3a 0%,var(--bg) 55%); color:var(--txt); min-height:100vh; padding:32px 20px; }
  .wrap { max-width:780px; margin:0 auto; }
  .demo-banner { display:none; background:#451a03; color:#fde68a; border:2px solid #f59e0b; border-radius:14px; padding:14px 18px; margin-bottom:18px; font-size:15px; font-weight:700; line-height:1.5; }
  .demo-banner.show { display:block; }
  .badge { display:inline-block; background:#14332b; color:#6ee7b7; border:1px solid #34d39966; padding:6px 14px; border-radius:999px; font-size:14px; font-weight:700; margin-bottom:14px; }
  h1 { font-size:32px; margin-bottom:8px; }
  .lead { color:var(--sub); font-size:16px; margin-bottom:26px; line-height:1.6; }
  .card { background:var(--card); border:1px solid var(--line); border-radius:18px; padding:24px; margin-bottom:18px; box-shadow:0 12px 32px #00000055; }
  .step-hd { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px; gap:12px; }
  .step-title { font-size:20px; font-weight:700; }
  .pill { padding:5px 12px; border-radius:8px; font-size:13px; font-weight:700; white-space:nowrap; }
  .pill.ok { background:#064e3b; color:#6ee7b7; border:1px solid #34d399; }
  .pill.wait { background:#451a03; color:#fde68a; border:1px solid #f59e0b; }
  p.desc { color:var(--sub); font-size:15px; line-height:1.6; margin-bottom:16px; }
  button { cursor:pointer; border:none; border-radius:12px; padding:14px 22px; font-size:16px; font-weight:700; transition:.15s; }
  .btn-primary { background:var(--ok); color:#062118; width:100%; font-size:18px; }
  .btn-primary:hover { filter:brightness(1.08); }
  .btn-sec { background:#1e293b; color:var(--txt); border:1px solid var(--sky); }
  .row { display:flex; gap:12px; margin-top:10px; }
  input[type="text"] { flex:1; background:#09111e; border:1px solid var(--line); border-radius:12px; padding:13px 16px; color:#fff; font-size:16px; }
  .stat-box { background:#09111e; border:1px solid #1e3a5f; border-radius:12px; padding:16px; margin:12px 0; font-family:Consolas,monospace; font-size:15px; line-height:1.7; color:#a7f3d0; }
  .msg { margin-top:12px; padding:12px 16px; border-radius:10px; font-size:15px; display:none; }
  .msg.show { display:block; }
  .msg.ok { background:#064e3b; color:#ecfdf5; border:1px solid #34d399; }
  .msg.err { background:#4c0519; color:#ffe4e6; border:1px solid #f43f5e; }
  .foot { text-align:center; color:#64748b; font-size:13px; margin-top:22px; line-height:1.7; }
</style>
</head>
<body>
<div class="wrap">
  <div id="demoBanner" class="demo-banner">
    ⚠️ 离线演示模式（--demo）：当前页面显示的账户（DEMO-8801）与订单回执均为本地教学样本假数据，未连接真实 OpenD。去掉 --demo 参数启动即可连接你的真实模拟盘。
  </div>
  <span class="badge">肉老师 · 零配置本地模拟盘向导 (127.0.0.1)</span>
  <h1>moomoo Trade API 本地连通向导</h1>
  <p class="lead">无需改配置文件，本工具也不设任何密码输入框——账号登录仅在官方 OpenD 客户端窗口内完成，下单硬编码锁定模拟盘（TrdEnv.SIMULATE）。</p>

  <div class="card">
    <div class="step-hd">
      <span class="step-title">第 1 步：启动官方 OpenD 并在官方窗口内登录</span>
      <span id="opendPill" class="pill wait">正在检测...</span>
    </div>
    <p class="desc" id="hintText">正在扫描本机 127.0.0.1:11111 网关与全球 7 大地区（美/新/港/澳/加/马/日）模拟盘账户...</p>
    <button id="openBtn" class="btn-sec" onclick="openOpenD()">启动本机官方 OpenD 登录窗口（未安装会自动从官网拉取）</button>
    <div class="stat-box" id="accBox">等待在官方 OpenD 窗口登录后自动显示模拟盘账户...</div>
  </div>

  <div class="card">
    <div class="step-hd">
      <span class="step-title">第 2 步：一键测试模拟盘下单连通性</span>
      <span class="pill ok">硬编码锁定 SIMULATE 模拟盘</span>
    </div>
    <p class="desc">模拟盘下单无需输入交易密码、也不会调用实盘解锁接口。点击下方按钮将在模拟盘提交 1 股限价测试单（默认 SPY）：</p>
    <div class="row" style="margin-bottom:12px;">
      <input id="symInput" type="text" value="SPY" style="max-width:160px;" placeholder="美股代码 如 SPY">
      <button class="btn-primary" onclick="testOrder()">点我提交 1 股模拟盘测试单</button>
    </div>
    <div id="orderMsg" class="msg"></div>
  </div>

  <div class="foot">
    安全边界：本服务仅绑定本机回环地址 127.0.0.1，不收集任何密码；前台模式按 Ctrl+C 退出，后台模式可运行 python -m moomoo_oneclick --stop 停止。<br>
    免责声明：仅用于官方 API 连通性与免费模拟盘（Paper Trading）教学演示，不含交易策略，不构成任何投资建议。
  </div>
</div>

<script>
const POST_HEADERS = {'Content-Type':'application/json', 'X-Moomoo-OneClick':'1'};

async function refreshStatus() {
  try {
    const r = await fetch('/api/status');
    const s = await r.json();
    const banner = document.getElementById('demoBanner');
    banner.className = s.demo_mode ? 'demo-banner show' : 'demo-banner';
    const pill = document.getElementById('opendPill');
    document.getElementById('hintText').textContent = s.hint || '';
    if (s.connected && s.paper_account) {
      pill.textContent = (s.demo_mode ? '[演示模式] ' : '已连通 ') + '(' + s.region_firm + ')';
      pill.className = 'pill ok';
      const p = s.paper_account;
      const spy = s.spy_price ? ('  |  SPY 参考价: $' + s.spy_price.toFixed(2)) : '';
      document.getElementById('accBox').textContent = '';
      const lines = [
        'Trade API 状态: ' + (s.demo_mode ? 'DEMO PREVIEW' : 'READY') + ' (自动匹配主体: ' + p.firm + ')',
        '当前绑定环境: SIMULATE (模拟盘) ' + p.masked_id,
        '模拟盘可用现金: $' + p.cash_usd.toLocaleString() + '  |  总资产: $' + p.total_assets_usd.toLocaleString() + spy
      ];
      lines.forEach((ln, idx) => {
        if (idx > 0) document.getElementById('accBox').appendChild(document.createElement('br'));
        document.getElementById('accBox').appendChild(document.createTextNode(ln));
      });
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
  btn.textContent = '正在检测 / 下载并启动官方 OpenD，请稍候...';
  try {
    const r = await fetch('/api/open-opend', {method:'POST', headers:POST_HEADERS, body:'{}'});
    const d = await r.json();
    if (d.message) {
      alert(d.message);
    } else {
      alert(d.launched ? '已启动本机官方 OpenD，请在弹出的官方窗口内输入账号密码登录。' : '已打开官方 OpenD 下载页，安装后启动并登录即可。');
    }
  } finally {
    btn.disabled = false;
    btn.textContent = orig;
  }
}

async function testOrder() {
  const sym = document.getElementById('symInput').value || 'SPY';
  const box = document.getElementById('orderMsg');
  box.textContent = '正在向本机 OpenD 提交模拟盘限价测试单...';
  box.className = 'msg show ok';
  const r = await fetch('/api/test-order', {method:'POST', headers:POST_HEADERS, body:JSON.stringify({symbol:sym})});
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


def _is_valid_loopback_host(headers: Any) -> bool:
    """Validate that the Host header (when present) is strictly loopback (`127.0.0.1` or `localhost`)."""
    host_hdr = (headers.get("Host") or "").strip()
    if not host_hdr:
        return True
    if host_hdr.startswith("["):
        host = host_hdr.split("]", 1)[0][1:].lower()
    else:
        host = host_hdr.split(":", 1)[0].lower()
    return host in ALLOWED_LOOPBACK_HOSTS


def _is_valid_same_origin_post(headers: Any) -> bool:
    """Block cross-site POST requests by requiring custom header + loopback Origin/Host."""
    if headers.get(CSRF_HEADER) != "1":
        return False
    origin = headers.get("Origin")
    if origin:
        parsed = urllib.parse.urlparse(origin)
        if (parsed.hostname or "").lower() not in ALLOWED_LOOPBACK_HOSTS:
            return False
    return _is_valid_loopback_host(headers)


def create_wizard_server(
    gateway: MoomooOneClickGateway,
    host: str = "127.0.0.1",
    port: int = 8765,
) -> ThreadingHTTPServer:
    """Create the local-only HTTP wizard server bound strictly to 127.0.0.1."""

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _send_json(self, payload: dict[str, Any], code: int = 200) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self) -> dict[str, Any]:
            length = min(4096, max(0, int(self.headers.get("Content-Length", "0"))))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            return json.loads(raw.decode("utf-8") or "{}")

        def do_GET(self) -> None:  # noqa: N802
            if not _is_valid_loopback_host(self.headers):
                self._send_json({"ok": False, "message": "Blocked non-loopback Host header."}, 403)
                return
            if self.path in {"/", "/index.html"}:
                body = WIZARD_HTML.encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path == "/api/status":
                self._send_json(gateway.inspect_status().to_dict())
                return
            self.send_error(HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:  # noqa: N802
            if not _is_valid_same_origin_post(self.headers):
                self._send_json({"ok": False, "message": "Blocked cross-origin request (CSRF protection)."}, 403)
                return
            if self.path == "/api/open-opend":
                if gateway.demo_mode:
                    self._send_json(
                        {
                            "ok": True,
                            "demo": True,
                            "launched": False,
                            "downloaded": False,
                            "opened_download": False,
                            "message": "当前为离线演示模式（--demo），不会下载或启动本机 OpenD。去掉 --demo 启动即可连接真实模拟盘。",
                        }
                    )
                    return
                self._send_json(launch_or_download_opend())
                return
            if self.path == "/api/test-order":
                data = self._read_json()
                sym = str(data.get("symbol", "SPY"))
                self._send_json(gateway.place_paper_test_order(sym))
                return
            self.send_error(HTTPStatus.NOT_FOUND)

    return ThreadingHTTPServer((host, port), Handler)
