"""Unit tests for zero-password moomoo-oneclick gateway, SIMULATE-only order routing, and CSRF guard."""

from __future__ import annotations

import http.client
import json
import platform
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from moomoo_oneclick import __version__
from moomoo_oneclick import cli as cli_mod
from moomoo_oneclick.gateway import (
    GLOBAL_SECURITY_FIRMS,
    MoomooOneClickGateway,
    mask_account,
    round_us_tick,
)
from moomoo_oneclick.opend_installer import (
    _assert_safe_extract_path,
    _is_installer_exe,
    find_local_opend_executable,
    verify_official_https_url,
)
from moomoo_oneclick.wizard import CSRF_HEADER, create_wizard_server


def test_seven_global_firms_configured() -> None:
    assert len(GLOBAL_SECURITY_FIRMS) == 7
    assert "FUTUMY" in GLOBAL_SECURITY_FIRMS


def test_mask_account_never_leaks_prefix() -> None:
    assert mask_account("8888777766661234") == "***1234"
    assert mask_account("1234") == "****"
    assert mask_account(None) == "***"


def test_gateway_has_zero_password_or_unlock_methods() -> None:
    gw = MoomooOneClickGateway(demo_mode=True)
    assert not hasattr(gw, "unlock_trade_check")
    assert not hasattr(gw, "set_trade_password")


def test_round_us_tick() -> None:
    assert round_us_tick(582.456) == 582.46
    assert round_us_tick(0.54321) == 0.5432


def test_demo_gateway_explicitly_marks_demo_mode() -> None:
    gw = MoomooOneClickGateway(demo_mode=True)
    st = gw.inspect_status()
    assert st.connected is True
    assert st.demo_mode is True
    assert st.paper_account is not None
    assert st.paper_account.masked_id == "DEMO-8801"

    order = gw.place_paper_test_order("SPY")
    assert order["ok"] is True
    assert order["demo"] is True
    assert order["env"] == "SIMULATE"
    assert order["order_id"].startswith("DEMO-")


def test_live_sdk_region_discovery_and_non_demo_paper_order() -> None:
    placed_calls: list[dict[str, object]] = []

    with patch("moomoo_oneclick.gateway.is_port_open", return_value=True):

        class FakeQuoteCtx:
            def get_market_snapshot(self, codes: list[str]):
                return 0, [{"code": codes[0], "last_price": 590.12}]

            def close(self) -> None:
                pass

        class FakeTradeCtx:
            def __init__(self, firm: str) -> None:
                self.firm = firm

            def get_acc_list(self):
                if self.firm == "FUTUSG":
                    return 0, [
                        # REAL account listed first — must NEVER be touched!
                        {"acc_id": 11009999, "trd_env": "REAL", "acc_status": "ACTIVE", "sim_acc_type": ""},
                        {"acc_id": 99004321, "trd_env": "SIMULATE", "acc_status": "ACTIVE", "sim_acc_type": "STOCK"},
                    ]
                return 0, []

            def accinfo_query(self, **_):
                return 0, [{"cash": 50000.0, "total_assets": 50000.0}]

            def place_order(self, **kwargs):
                placed_calls.append(kwargs)
                return 0, [{"order_id": "SG-SIM-778899"}]

            def close(self) -> None:
                pass

        fake_sdk = SimpleNamespace(
            SecurityFirm=SimpleNamespace(FUTUINC="FUTUINC", FUTUSG="FUTUSG"),
            TrdMarket=SimpleNamespace(US="US"),
            TrdEnv=SimpleNamespace(SIMULATE="SIMULATE", REAL="REAL"),
            TrdSide=SimpleNamespace(BUY="BUY", SELL="SELL"),
            OrderType=SimpleNamespace(NORMAL="NORMAL"),
            Currency=SimpleNamespace(USD="USD"),
            OpenQuoteContext=lambda **_: FakeQuoteCtx(),
            OpenSecTradeContext=lambda **kw: FakeTradeCtx(kw["security_firm"]),
        )

        gw = MoomooOneClickGateway(demo_mode=False, sdk_module=fake_sdk)
        st = gw.inspect_status()
        assert st.connected is True
        assert st.demo_mode is False
        assert st.region_firm == "FUTUSG"
        assert st.real_account_detected is True
        assert st.paper_account is not None
        assert st.paper_account.masked_id == "***4321"
        assert st.spy_price == 590.12

        order = gw.place_paper_test_order("us.spy")
        assert order["ok"] is True
        assert order["demo"] is False
        assert order["order_id"] == "SG-SIM-778899"
        assert order["env"] == "SIMULATE"
        assert order["masked_account"] == "***4321"
        assert order["limit_price"] == round_us_tick(590.12 * 1.002)

        assert len(placed_calls) == 1
        assert placed_calls[0]["trd_env"] == "SIMULATE"
        assert placed_calls[0]["acc_id"] == 99004321
        assert placed_calls[0]["qty"] == 1
        assert placed_calls[0]["code"] == "US.SPY"

        bad_sym = gw.place_paper_test_order("SPY; DROP")
        assert bad_sym["ok"] is False


def test_non_demo_order_when_opend_closed() -> None:
    with patch("moomoo_oneclick.gateway.is_port_open", return_value=False):
        gw = MoomooOneClickGateway(demo_mode=False)
        res = gw.place_paper_test_order("SPY")
        assert res["ok"] is False


def test_wizard_http_and_csrf_protection() -> None:
    gw = MoomooOneClickGateway(demo_mode=True)
    srv = create_wizard_server(gw, host="127.0.0.1", port=0)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/status") as resp:
            data = json.loads(resp.read().decode("utf-8"))
            assert data["connected"] is True
            assert data["demo_mode"] is True

        # 1. Missing X-Moomoo-OneClick header -> 403 Forbidden
        req_no_hdr = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/test-order",
            data=b'{"symbol":"SPY"}',
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            urllib.request.urlopen(req_no_hdr)
            raise AssertionError("Expected 403 without CSRF header")
        except urllib.error.HTTPError as err:
            assert err.code == 403

        # 2. Evil Origin header -> 403 Forbidden
        req_bad_origin = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/test-order",
            data=b'{"symbol":"SPY"}',
            headers={
                "Content-Type": "application/json",
                CSRF_HEADER: "1",
                "Origin": "https://evil.example.com",
            },
            method="POST",
        )
        try:
            urllib.request.urlopen(req_bad_origin)
            raise AssertionError("Expected 403 for cross-origin POST")
        except urllib.error.HTTPError as err:
            assert err.code == 403

        # 3. Removed /api/unlock endpoint -> 404 Not Found
        req_unlock = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/unlock",
            data=b"{}",
            headers={"Content-Type": "application/json", CSRF_HEADER: "1"},
            method="POST",
        )
        try:
            urllib.request.urlopen(req_unlock)
            raise AssertionError("Expected 404 for removed /api/unlock")
        except urllib.error.HTTPError as err:
            assert err.code == 404

        # 4. Evil Host header on GET /api/status, GET /, and POST -> 403 Forbidden
        for method, path, body, extra_headers in (
            ("GET", "/api/status", None, {}),
            ("GET", "/", None, {}),
            ("POST", "/api/test-order", b'{"symbol":"SPY"}', {"Content-Type": "application/json", CSRF_HEADER: "1"}),
        ):
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            try:
                hdrs = {"Host": f"evil.example:{port}", **extra_headers}
                conn.request(method, path, body=body, headers=hdrs)
                resp = conn.getresponse()
                resp.read()
                assert resp.status == 403, f"Expected 403 for {method} {path} with evil Host, got {resp.status}"
            finally:
                conn.close()

        # 5. Demo mode POST /api/open-opend must not download or launch OpenD
        with patch("moomoo_oneclick.wizard.launch_or_download_opend") as mock_launch:
            req_opend = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/open-opend",
                data=b"{}",
                headers={"Content-Type": "application/json", CSRF_HEADER: "1"},
                method="POST",
            )
            with urllib.request.urlopen(req_opend) as resp:
                od = json.loads(resp.read().decode("utf-8"))
                assert od["ok"] is True
                assert od["demo"] is True
                assert od["launched"] is False
                assert od["downloaded"] is False
                assert od["message"]
            mock_launch.assert_not_called()

        # 6. Valid same-origin POST -> 200 OK
        req_ok = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/test-order",
            data=json.dumps({"symbol": "SPY"}).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                CSRF_HEADER: "1",
                "Origin": f"http://127.0.0.1:{port}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req_ok) as resp:
            odata = json.loads(resp.read().decode("utf-8"))
            assert odata["ok"] is True
            assert odata["env"] == "SIMULATE"
    finally:
        srv.shutdown()
        srv.server_close()


def test_cli_stop_and_version() -> None:
    assert __version__ == "0.2.1"
    with tempfile.TemporaryDirectory() as td, patch.dict("os.environ", {"MOOMOO_ONECLICK_HOME": td}):
        with patch("moomoo_oneclick.cli._wizard_alive", return_value=False):
            assert cli_mod.main(["--stop", "--port", "18765"]) == 0

        # 1. Stale PID file (wizard not alive): remove PID file, never terminate PID
        pid_path = cli_mod._pid_file(18765)
        pid_path.write_text("999999", encoding="utf-8")
        terminated: list[int] = []
        with (
            patch("moomoo_oneclick.cli._terminate_pid", side_effect=lambda p: terminated.append(p) or True),
            patch("moomoo_oneclick.cli._wizard_alive", return_value=False),
        ):
            assert cli_mod.main(["--stop", "--port", "18765"]) == 0
            assert terminated == []
            assert not pid_path.exists()

        # 2. Alive wizard: terminate PID, wait until stopped, remove PID file
        pid_path.write_text("999999", encoding="utf-8")
        terminated.clear()
        with (
            patch("moomoo_oneclick.cli._terminate_pid", side_effect=lambda p: terminated.append(p) or True),
            patch("moomoo_oneclick.cli._wizard_alive", side_effect=[True, False]),
        ):
            assert cli_mod.main(["--stop", "--port", "18765"]) == 0
            assert terminated == [999999]
            assert not pid_path.exists()


def test_opend_installer_detection() -> None:
    assert _is_installer_exe(Path("moomoo_OpenD-GUI_10.12.7208_Windows.exe")) is True
    assert _is_installer_exe(Path("CrashReporter.exe")) is True
    assert _is_installer_exe(Path("moomoo_OpenD-GUI.exe")) is False

    verify_official_https_url("https://www.moomoo.com/download/fetch-lasted-link?name=opend-macos")
    verify_official_https_url("https://softwaredownload.futustatic.com/moomoo_OpenD_10.12.7208_Mac.tar.gz")

    for bad_url in (
        "http://www.moomoo.com/download/OpenAPI",
        "https://evil-mirror.example.com/OpenD.exe",
    ):
        try:
            verify_official_https_url(bad_url)
            raise AssertionError("Expected ValueError for untrusted URL")
        except ValueError:
            pass

    with tempfile.TemporaryDirectory() as td:
        _assert_safe_extract_path(Path(td), "moomoo_OpenD/OpenD.app/Contents/MacOS/OpenD")
        try:
            _assert_safe_extract_path(Path(td), "../../etc/passwd")
            raise AssertionError("Expected ValueError for path traversal")
        except ValueError:
            pass

        with patch.dict("os.environ", {"MOOMOO_ONECLICK_HOME": td}):
            sys_name = platform.system()
            portable_dir = Path(td) / "opend" / "dist" / f"moomoo_OpenD_10.12.7208_{sys_name}"
            portable_dir.mkdir(parents=True, exist_ok=True)
            if sys_name == "Darwin":
                (portable_dir / "OpenD.app").mkdir()
            elif sys_name == "Linux":
                (portable_dir / "OpenD").write_bytes(b"\x7fELF")
            else:
                (portable_dir / "OpenD.exe").write_bytes(b"MZ")
            found = find_local_opend_executable(include_portable_cli=True)
            assert found is not None


class StdlibSuite(unittest.TestCase):
    def test_all(self) -> None:
        test_seven_global_firms_configured()
        test_mask_account_never_leaks_prefix()
        test_gateway_has_zero_password_or_unlock_methods()
        test_round_us_tick()
        test_demo_gateway_explicitly_marks_demo_mode()
        test_live_sdk_region_discovery_and_non_demo_paper_order()
        test_non_demo_order_when_opend_closed()
        test_wizard_http_and_csrf_protection()
        test_cli_stop_and_version()
        test_opend_installer_detection()
