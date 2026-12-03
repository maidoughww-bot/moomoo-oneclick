"""Zero-config local moomoo OpenD auto-discovery, password-MD5 unlock, and paper test order."""

from __future__ import annotations

import hashlib
import os
import platform
import signal
import socket
import subprocess
import webbrowser
from dataclasses import asdict, dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

OPEND_DOWNLOAD_URL = "https://www.moomoo.com/download/OpenAPI"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 11111
RET_OK = 0

GLOBAL_SECURITY_FIRMS: tuple[str, ...] = (
    "FUTUINC",          # US
    "FUTUSG",           # Singapore
    "FUTUSECURITIES",   # Hong Kong
    "FUTUAU",           # Australia
    "FUTUCA",           # Canada
    "FUTUMY",           # Malaysia
    "FUTUJP",           # Japan
)


def mask_account(acc_id: str | int | None) -> str:
    """Mask account ID so only the last 4 digits are ever shown."""
    s = str(acc_id or "").strip()
    if not s:
        return "***"
    return "****" if len(s) <= 4 else f"***{s[-4:]}"


def md5_trade_password(raw_password: str) -> str:
    """Hash a trade password to 32-char lowercase MD5 locally in memory (never stored on disk)."""
    cleaned = raw_password.strip()
    if not cleaned:
        raise ValueError("密码不能为空")
    if len(cleaned) == 32 and all(c in "0123456789abcdefABCDEF" for c in cleaned):
        return cleaned.lower()
    return hashlib.md5(cleaned.encode("utf-8")).hexdigest().lower()  # noqa: S324 - required by moomoo SDK


def round_us_tick(price: float) -> float:
    dec = Decimal(str(max(0.01, price)))
    tick = Decimal("0.01") if dec >= Decimal("1") else Decimal("0.0001")
    return float(dec.quantize(tick, rounding=ROUND_HALF_UP))


def is_port_open(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT, timeout: float = 0.8) -> bool:
    """Fast TCP check so moomoo SDK never blocks retrying when OpenD is closed."""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def find_local_opend_executable() -> Path | None:
    """Search common Windows & macOS install/download folders for official moomoo OpenD GUI/CLI."""
    sys_name = platform.system()
    candidates: list[Path] = []
    home = Path.home()

    if sys_name == "Windows":
        roots = [
            Path(os.environ.get("LOCALAPPDATA", "")),
            Path(os.environ.get("APPDATA", "")),
            Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")),
            Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")),
            home / "Desktop",
            home / "Downloads",
        ]
        patterns = [
            "*OpenD*/*OpenD*GUI*.exe",
            "*OpenD*/*/*OpenD*GUI*.exe",
            "*OpenD*/OpenD.exe",
            "Futu*/*OpenD*.exe",
            "moomoo*/*OpenD*.exe",
            "Moomoo*/*OpenD*.exe",
        ]
        for root in roots:
            if root and root.exists():
                for pat in patterns:
                    candidates.extend(root.glob(pat))
    elif sys_name == "Darwin":
        roots = [Path("/Applications"), home / "Applications", home / "Downloads", home / "Desktop"]
        for root in roots:
            if root.exists():
                candidates.extend(root.glob("*OpenD*GUI*.app"))
                candidates.extend(root.glob("*OpenD*/*OpenD*GUI*.app"))
                candidates.extend(root.glob("*OpenD*.app"))
                candidates.extend(root.glob("*OpenD*/*OpenD*.app"))

    for c in candidates:
        if c.exists():
            return c
    return None


def launch_or_download_opend() -> dict[str, Any]:
    """Launch local OpenD if found on disk; otherwise open the official moomoo OpenD download page."""
    exe = find_local_opend_executable()
    if exe is not None:
        try:
            if platform.system() == "Darwin" and exe.suffix == ".app":
                subprocess.Popen(["open", str(exe)])  # noqa: S603, S607
            else:
                subprocess.Popen([str(exe)], cwd=str(exe.parent))  # noqa: S603
            return {"launched": True, "path": str(exe), "opened_download": False}
        except OSError:
            pass

    webbrowser.open(OPEND_DOWNLOAD_URL)
    return {"launched": False, "path": None, "opened_download": True, "url": OPEND_DOWNLOAD_URL}


@dataclass(slots=True)
class AccountSummary:
    masked_id: str
    env: str
    firm: str
    cash_usd: float
    total_assets_usd: float
    sim_type: str = ""


@dataclass(slots=True)
class GatewayStatus:
    sdk_installed: bool
    opend_port_listening: bool
    connected: bool
    region_firm: str = ""
    paper_account: AccountSummary | None = None
    real_account_detected: bool = False
    spy_price: float | None = None
    hint: str = ""
    accounts: list[AccountSummary] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _load_moomoo_safely(injected_sdk: Any = None) -> Any:
    if injected_sdk is not None:
        return injected_sdk
    prev_sigint = signal.getsignal(signal.SIGINT)
    try:
        import moomoo  # type: ignore[import-not-found]
    finally:
        try:
            signal.signal(signal.SIGINT, prev_sigint)
        except Exception:
            pass
    return moomoo


def _safe_float(val: Any, default: float = 0.0) -> float:
    try:
        if val is None or str(val).strip().upper() in {"", "N/A", "NAN"}:
            return default
        return float(val)
    except (TypeError, ValueError):
        return default


class MoomooOneClickGateway:
    """Zero-configuration local connector for moomoo OpenD."""

    def __init__(
        self,
        host: str = DEFAULT_HOST,
        port: int = DEFAULT_PORT,
        demo_mode: bool = False,
        sdk_module: Any = None,
    ) -> None:
        self.host = host
        self.port = port
        self.demo_mode = demo_mode
        self._sdk = sdk_module
        self._unlocked_md5: str | None = None

    def set_trade_password(self, raw_password: str) -> str:
        """Convert user's 6-digit trade password to MD5 in RAM only."""
        self._unlocked_md5 = md5_trade_password(raw_password)
        return self._unlocked_md5

    def inspect_status(self) -> GatewayStatus:
        """Auto-detect OpenD, region firm, paper account balance, and live SPY quote."""
        if self.demo_mode:
            paper = AccountSummary(
                masked_id="***8801",
                env="SIMULATE",
                firm="FUTUINC (Auto)",
                cash_usd=100_000.00,
                total_assets_usd=100_000.00,
                sim_type="STOCK_AND_OPTION",
            )
            return GatewayStatus(
                sdk_installed=True,
                opend_port_listening=True,
                connected=True,
                region_firm="FUTUINC",
                paper_account=paper,
                real_account_detected=True,
                spy_price=582.40,
                hint="演示模式已就绪：moomoo Trade API 已连通模拟盘！",
                accounts=[paper],
            )

        try:
            mm = _load_moomoo_safely(self._sdk)
        except ImportError:
            return GatewayStatus(
                sdk_installed=False,
                opend_port_listening=False,
                connected=False,
                hint="正在等待安装 moomoo-api，请运行 pip install -e .",
            )

        if not is_port_open(self.host, self.port):
            return GatewayStatus(
                sdk_installed=True,
                opend_port_listening=False,
                connected=False,
                hint="还没检测到本地 moomoo OpenD 登录：请点上方按钮打开 OpenD，输入你的账号密码登录即可！",
            )

        # Auto-scan global security firms so the user NEVER needs to configure region codes!
        detected_firm = ""
        paper_acc: AccountSummary | None = None
        real_seen = False
        all_summaries: list[AccountSummary] = []

        for firm_name in GLOBAL_SECURITY_FIRMS:
            firm_enum = getattr(mm.SecurityFirm, firm_name, None)
            if firm_enum is None:
                continue
            trd_ctx = None
            try:
                trd_ctx = mm.OpenSecTradeContext(
                    filter_trdmarket=mm.TrdMarket.US,
                    host=self.host,
                    port=self.port,
                    security_firm=firm_enum,
                )
                ret, df = trd_ctx.get_acc_list()
                if ret != RET_OK or df is None:
                    continue
                rows = df.to_dict(orient="records") if hasattr(df, "to_dict") else list(df)
                active_rows = [
                    r for r in rows if str(r.get("acc_status", "ACTIVE")).upper() in {"ACTIVE", ""}
                ]
                if not active_rows:
                    continue

                for r in active_rows:
                    env_str = str(r.get("trd_env", "")).upper()
                    acc_id = int(r["acc_id"])
                    sim_type = str(r.get("sim_acc_type", "")).upper()
                    if env_str == "REAL":
                        real_seen = True
                        continue
                    if env_str == "SIMULATE" and sim_type not in {"OPTION", "FUTURES", "COMPETITION"}:
                        cash, assets = 0.0, 0.0
                        iret, idf = trd_ctx.accinfo_query(
                            trd_env=mm.TrdEnv.SIMULATE,
                            acc_id=acc_id,
                            currency=mm.Currency.USD,
                        )
                        if iret == RET_OK and idf is not None:
                            irows = idf.to_dict(orient="records") if hasattr(idf, "to_dict") else list(idf)
                            if irows:
                                cash = round(_safe_float(irows[0].get("cash")), 2)
                                assets = round(_safe_float(irows[0].get("total_assets"), cash), 2)
                        summary = AccountSummary(
                            masked_id=mask_account(acc_id),
                            env="SIMULATE",
                            firm=firm_name,
                            cash_usd=cash,
                            total_assets_usd=assets,
                            sim_type=sim_type,
                        )
                        all_summaries.append(summary)
                        if paper_acc is None:
                            paper_acc = summary
                            detected_firm = firm_name
                if paper_acc is not None:
                    break
            except Exception:
                continue
            finally:
                if trd_ctx is not None:
                    try:
                        trd_ctx.close()
                    except Exception:
                        pass

        spy_last: float | None = None
        q_ctx = None
        try:
            q_ctx = mm.OpenQuoteContext(host=self.host, port=self.port)
            qret, qdf = q_ctx.get_market_snapshot(["US.SPY"])
            if qret == RET_OK and qdf is not None:
                qrows = qdf.to_dict(orient="records") if hasattr(qdf, "to_dict") else list(qdf)
                if qrows:
                    val = _safe_float(qrows[0].get("last_price"))
                    spy_last = val if val > 0 else None
        except Exception:
            pass
        finally:
            if q_ctx is not None:
                try:
                    q_ctx.close()
                except Exception:
                    pass

        if paper_acc is None:
            return GatewayStatus(
                sdk_installed=True,
                opend_port_listening=True,
                connected=False,
                spy_price=spy_last,
                hint="OpenD 已打开，但还没登录完成（如果弹出了手机短信验证码，请在 OpenD 窗口里输入验证码）。",
            )

        return GatewayStatus(
            sdk_installed=True,
            opend_port_listening=True,
            connected=True,
            region_firm=detected_firm,
            paper_account=paper_acc,
            real_account_detected=real_seen,
            spy_price=spy_last,
            hint="恭喜！你的本地 moomoo Trade API 已成功连通模拟盘！",
            accounts=all_summaries,
        )

    def unlock_trade_check(self, raw_trade_password: str) -> dict[str, Any]:
        """Verify user's 6-digit trade password against local OpenD (hashed in RAM, never saved)."""
        pwd_md5 = self.set_trade_password(raw_trade_password)
        if self.demo_mode:
            return {
                "ok": True,
                "message": "交易密码本地 MD5 校验通过！（仅保存在本机内存，未写入任何文件）",
            }

        if not is_port_open(self.host, self.port):
            return {"ok": False, "message": "请先打开并登录本地 moomoo OpenD 窗口。"}

        mm = _load_moomoo_safely(self._sdk)
        for firm_name in GLOBAL_SECURITY_FIRMS:
            firm_enum = getattr(mm.SecurityFirm, firm_name, None)
            if firm_enum is None:
                continue
            trd_ctx = None
            try:
                trd_ctx = mm.OpenSecTradeContext(
                    filter_trdmarket=mm.TrdMarket.US,
                    host=self.host,
                    port=self.port,
                    security_firm=firm_enum,
                )
                ret, data = trd_ctx.unlock_trade(password_md5=pwd_md5, is_unlock=True)
                if ret == RET_OK:
                    return {
                        "ok": True,
                        "message": f"交易解锁成功（{firm_name}）！你的 Trade API 权限已完全就绪。",
                    }
            except Exception:
                continue
            finally:
                if trd_ctx is not None:
                    try:
                        trd_ctx.close()
                    except Exception:
                        pass
        return {"ok": False, "message": "交易解锁未通过：请检查输入的 6 位 moomoo 交易密码是否正确。"}

    def place_paper_test_order(self, symbol: str = "SPY") -> dict[str, Any]:
        """Submit a 1-share US extended-hours-compatible LIMIT order strictly on SIMULATE (Paper Trading)."""
        clean_sym = symbol.strip().upper().replace("US.", "") or "SPY"
        code = f"US.{clean_sym}"

        if self.demo_mode:
            return {
                "ok": True,
                "order_id": "SIM-20268801",
                "symbol": clean_sym,
                "qty": 1,
                "limit_price": 582.98,
                "env": "SIMULATE",
                "masked_account": "***8801",
                "message": f"模拟盘下单成功！已提交买入 1 股 {clean_sym} @ $582.98（支持美股23小时夜盘限价单）",
            }

        if not is_port_open(self.host, self.port):
            return {"ok": False, "message": "请先打开并登录本地 moomoo OpenD。"}

        mm = _load_moomoo_safely(self._sdk)
        ref_price = 580.00
        q_ctx = None
        try:
            q_ctx = mm.OpenQuoteContext(host=self.host, port=self.port)
            qret, qdf = q_ctx.get_market_snapshot([code])
            if qret == RET_OK and qdf is not None:
                qrows = qdf.to_dict(orient="records") if hasattr(qdf, "to_dict") else list(qdf)
                if qrows and _safe_float(qrows[0].get("last_price")) > 0:
                    ref_price = _safe_float(qrows[0].get("last_price"))
        except Exception:
            pass
        finally:
            if q_ctx is not None:
                try:
                    q_ctx.close()
                except Exception:
                    pass

        limit_price = round_us_tick(ref_price * 1.002)

        for firm_name in GLOBAL_SECURITY_FIRMS:
            firm_enum = getattr(mm.SecurityFirm, firm_name, None)
            if firm_enum is None:
                continue
            trd_ctx = None
            try:
                trd_ctx = mm.OpenSecTradeContext(
                    filter_trdmarket=mm.TrdMarket.US,
                    host=self.host,
                    port=self.port,
                    security_firm=firm_enum,
                )
                ret, df = trd_ctx.get_acc_list()
                if ret != RET_OK or df is None:
                    continue
                rows = df.to_dict(orient="records") if hasattr(df, "to_dict") else list(df)
                sim_rows = [
                    r
                    for r in rows
                    if str(r.get("trd_env", "")).upper() == "SIMULATE"
                    and str(r.get("sim_acc_type", "")).upper() not in {"OPTION", "FUTURES", "COMPETITION"}
                ]
                if not sim_rows:
                    continue
                acc_id = int(sim_rows[0]["acc_id"])
                oret, odf = trd_ctx.place_order(
                    price=limit_price,
                    qty=1,
                    code=code,
                    trd_side=mm.TrdSide.BUY,
                    order_type=mm.OrderType.NORMAL,
                    trd_env=mm.TrdEnv.SIMULATE,
                    acc_id=acc_id,
                    remark="oneclick-paper-test",
                    fill_outside_rth=True,
                )
                if oret != RET_OK:
                    return {"ok": False, "message": f"模拟盘下单返回提示：{odf}"}
                orows = odf.to_dict(orient="records") if hasattr(odf, "to_dict") else list(odf)
                oid = str(orows[0].get("order_id", "")) if orows else ""
                return {
                    "ok": True,
                    "order_id": oid,
                    "symbol": clean_sym,
                    "qty": 1,
                    "limit_price": limit_price,
                    "env": "SIMULATE",
                    "masked_account": mask_account(acc_id),
                    "message": (
                        f"模拟盘下单成功！订单号 {oid}：买入 1 股 {clean_sym} @ ${limit_price:.2f} "
                        f"（账户 {mask_account(acc_id)}，快打开手机 moomoo 模拟盘查看！）"
                    ),
                }
            except Exception:
                continue
            finally:
                if trd_ctx is not None:
                    try:
                        trd_ctx.close()
                    except Exception:
                        pass

        return {"ok": False, "message": "未找到可用的美股模拟盘账户，请先在手机 moomoo App 里点开一次『模拟交易』激活。"}
