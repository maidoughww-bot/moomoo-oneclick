"""CLI launcher: starts the local 127.0.0.1 wizard and opens the browser automatically."""

from __future__ import annotations

import argparse
import json
import webbrowser

from moomoo_oneclick.gateway import MoomooOneClickGateway
from moomoo_oneclick.wizard import create_wizard_server


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="moomoo-oneclick",
        description="Zero-config local setup wizard for moomoo OpenD & Trade API.",
    )
    parser.add_argument("--port", type=int, default=8765, help="Local wizard web port (default: 8765).")
    parser.add_argument("--demo", action="store_true", help="Run in offline demo preview mode.")
    parser.add_argument("--check", action="store_true", help="Print current OpenD & account status JSON and exit.")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open browser window.")
    args = parser.parse_args(argv)

    gw = MoomooOneClickGateway(demo_mode=args.demo)

    if args.check:
        print(json.dumps(gw.inspect_status().to_dict(), ensure_ascii=False, indent=2))
        return 0

    server = create_wizard_server(gw, host="127.0.0.1", port=args.port)
    url = f"http://127.0.0.1:{args.port}"
    print("=" * 62)
    print("🐶 肉老师 moomoo Trade API 一键向导已启动！")
    print(f"👉 浏览器已自动打开：{url}")
    print("👉 你唯一要做的事：在 OpenD 窗口输入账号密码登录，网页会自动连通！")
    print("   （按 Ctrl+C 可随时关闭本向导）")
    print("=" * 62)

    if not args.no_browser:
        webbrowser.open(url)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已安全退出本地向导。")
    finally:
        server.server_close()
    return 0
