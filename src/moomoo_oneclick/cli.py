"""CLI launcher: starts the local 127.0.0.1 wizard (foreground or detached --background) and opens browser."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request
import webbrowser

from moomoo_oneclick.gateway import MoomooOneClickGateway, is_port_open, launch_or_download_opend
from moomoo_oneclick.opend_installer import ensure_and_launch_opend, find_local_opend_executable
from moomoo_oneclick.wizard import create_wizard_server


def _reconfigure_utf8_console() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconf = getattr(stream, "reconfigure", None)
        if callable(reconf):
            try:
                reconf(encoding="utf-8", errors="replace")
            except Exception:
                pass


def _wizard_alive(port: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/status", timeout=0.8) as resp:
            return resp.status == 200
    except Exception:
        return False


def _pick_port(preferred: int) -> int:
    if _wizard_alive(preferred) or not is_port_open("127.0.0.1", preferred, timeout=0.2):
        return preferred
    for candidate in range(preferred + 1, preferred + 15):
        if not is_port_open("127.0.0.1", candidate, timeout=0.2):
            return candidate
    return preferred


def _spawn_detached_wizard(port: int, demo: bool) -> bool:
    if _wizard_alive(port):
        return True

    cmd = [sys.executable, "-m", "moomoo_oneclick", "--port", str(port), "--no-browser"]
    if demo:
        cmd.append("--demo")

    kwargs: dict[str, object] = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
    }
    if os.name == "nt":
        flags = (
            getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
            | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
            | getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        )
        kwargs["creationflags"] = flags
    else:
        kwargs["start_new_session"] = True

    subprocess.Popen(cmd, **kwargs)  # noqa: S603
    for _ in range(35):
        if _wizard_alive(port):
            return True
        time.sleep(0.15)
    return False


def main(argv: list[str] | None = None) -> int:
    _reconfigure_utf8_console()

    parser = argparse.ArgumentParser(
        prog="moomoo-oneclick",
        description="Zero-config local setup wizard for moomoo OpenD & Trade API.",
    )
    parser.add_argument("--port", type=int, default=8765, help="Local wizard web port (default: 8765).")
    parser.add_argument("--demo", action="store_true", help="Run in offline demo preview mode.")
    parser.add_argument("--check", action="store_true", help="Print current OpenD & account status JSON and exit.")
    parser.add_argument(
        "--install-opend",
        action="store_true",
        help="Ensure official moomoo OpenD is downloaded, installed, and launched locally, then exit.",
    )
    parser.add_argument("--background", action="store_true", help="Start detached background server, open UI, and exit 0.")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open browser window.")
    args = parser.parse_args(argv)

    gw = MoomooOneClickGateway(demo_mode=args.demo)

    if args.check:
        print(json.dumps(gw.inspect_status().to_dict(), ensure_ascii=False, indent=2))
        return 0

    if args.install_opend:
        if args.demo or is_port_open("127.0.0.1", 11111, timeout=0.6):
            print("[OK] Local moomoo OpenD is already running on 127.0.0.1:11111.")
            return 0
        result = ensure_and_launch_opend(auto_download=True, verbose=True)
        print(json.dumps(result, ensure_ascii=False))
        return 0

    port = _pick_port(args.port)
    url = f"http://127.0.0.1:{port}"

    if args.background:
        ok = _spawn_detached_wizard(port, args.demo)
        if not ok:
            print(f"[ERROR] Failed to start background wizard on {url}")
            return 1
        if not args.no_browser:
            webbrowser.open(url)
            if not args.demo and not is_port_open("127.0.0.1", 11111, timeout=0.5):
                # Launch if already downloaded; otherwise --install-opend or UI button handles full download
                if find_local_opend_executable() is not None:
                    ensure_and_launch_opend(auto_download=False, verbose=False)
        print(f"[OK] Wizard is running in background at {url}")
        return 0

    if _wizard_alive(port):
        print(f"[OK] Wizard is already running at {url}")
        if not args.no_browser:
            webbrowser.open(url)
        return 0

    server = create_wizard_server(gw, host="127.0.0.1", port=port)
    print("=" * 62)
    print("[OK] Prof. Rou moomoo Trade API Wizard Started!")
    print(f" -> Local URL: {url}")
    print(" -> Next step: Log in inside the official moomoo OpenD window.")
    print("    (Press Ctrl+C anytime to stop)")
    print("=" * 62)

    if not args.no_browser:
        webbrowser.open(url)
        if not args.demo and not is_port_open("127.0.0.1", 11111, timeout=0.5):
            launch_or_download_opend()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[OK] Wizard stopped cleanly.")
    finally:
        server.server_close()
    return 0
