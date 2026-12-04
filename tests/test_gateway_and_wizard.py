"""Unit tests for zero-config moomoo-oneclick gateway, privacy masking, and local wizard HTTP API."""

from __future__ import annotations

import json
import threading
import urllib.request
from types import SimpleNamespace

from moomoo_oneclick.gateway import (
    MoomooOneClickGateway,
    mask_account,
    md5_trade_password,
    round_us_tick,
)
from moomoo_oneclick.wizard import create_wizard_server


def test_mask_account_never_leaks_prefix() -> None:
    assert mask_account("8888777766661234") == "***1234"
    assert mask_account("1234") == "****"
    assert mask_account(None) == "***"


def test_md5_trade_password_hashes_in_memory() -> None:
    digest = md5_trade_password("123456")
    assert len(digest) == 32
    assert digest == "e10adc3949ba59abbe56e057f20f883e"
    assert md5_trade_password(digest.upper()) == digest


def test_round_us_tick() -> None:
    assert round_us_tick(582.456) == 582.46
    assert round_us_tick(0.54321) == 0.5432


def test_demo_gateway_status_and_paper_order() -> None:
    gw = MoomooOneClickGateway(demo_mode=True)
    st = gw.inspect_status()
    assert st.connected is True
    assert st.paper_account is not None
    assert st.paper_account.masked_id == "***8801"

    unlock = gw.unlock_trade_check("654321")
    assert unlock["ok"] is True

    order = gw.place_paper_test_order("SPY")
    assert order["ok"] is True
    assert order["env"] == "SIMULATE"
    assert order["masked_account"] == "***8801"


def test_auto_region_discovery_with_fake_sdk() -> None:
    from unittest.mock import patch

    with patch("moomoo_oneclick.gateway.is_port_open", return_value=True):

        class FakeQuoteCtx:
            def get_market_snapshot(self, codes):
                return 0, [{"code": codes[0], "last_price": 590.12}]

            def close(self) -> None:
                pass

        class FakeTradeCtx:
            def __init__(self, firm: str) -> None:
                self.firm = firm

            def get_acc_list(self):
                # Simulate a Singapore user (FUTUINC empty, FUTUSG has paper account!)
                if self.firm == "FUTUSG":
                    return 0, [{"acc_id": 99004321, "trd_env": "SIMULATE", "acc_status": "ACTIVE", "sim_acc_type": "STOCK"}]
                return 0, []

            def accinfo_query(self, **_):
                return 0, [{"cash": 50000.0, "total_assets": 50000.0}]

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

        gw = MoomooOneClickGateway(sdk_module=fake_sdk)
        st = gw.inspect_status()
        assert st.connected is True
        assert st.region_firm == "FUTUSG"
        assert st.paper_account is not None
        assert st.paper_account.masked_id == "***4321"
        assert st.spy_price == 590.12


def test_wizard_http_endpoints() -> None:
    gw = MoomooOneClickGateway(demo_mode=True)
    srv = create_wizard_server(gw, host="127.0.0.1", port=0)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/status") as resp:
            data = json.loads(resp.read().decode("utf-8"))
            assert data["connected"] is True

        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/test-order",
            data=json.dumps({"symbol": "SPY"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req) as resp:
            odata = json.loads(resp.read().decode("utf-8"))
            assert odata["ok"] is True
            assert odata["env"] == "SIMULATE"
    finally:
        srv.shutdown()
        srv.server_close()


import unittest
import tempfile
from pathlib import Path
from moomoo_oneclick.opend_installer import (
    _assert_safe_extract_path,
    _is_installer_exe,
    find_local_opend_executable,
    verify_official_https_url,
)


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

        from unittest.mock import patch

        with patch.dict("os.environ", {"MOOMOO_ONECLICK_HOME": td}):
            portable_dir = Path(td) / "opend" / "dist" / "moomoo_OpenD_10.12.7208_Windows"
            portable_dir.mkdir(parents=True, exist_ok=True)
            exe = portable_dir / "OpenD.exe"
            exe.write_bytes(b"MZ")
            found = find_local_opend_executable(include_portable_cli=True)
            assert found is not None


class StdlibSuite(unittest.TestCase):
    def test_all(self) -> None:
        test_mask_account_never_leaks_prefix()
        test_md5_trade_password_hashes_in_memory()
        test_round_us_tick()
        test_demo_gateway_status_and_paper_order()
        test_auto_region_discovery_with_fake_sdk()
        test_wizard_http_endpoints()
        test_opend_installer_detection()

