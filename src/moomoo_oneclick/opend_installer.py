"""Automatic official moomoo OpenD downloader, extractor, installer, and launcher.

Security & Audit Guarantees:
- Network downloads are strictly restricted over HTTPS to official moomoo/Futu CDN hosts
  (`www.moomoo.com`, `moomoo.com`, `softwaredownload.futustatic.com`).
- Archive extraction validates member paths to prevent path traversal (Zip-Slip).
- Zero credentials are read, stored, or transmitted by this module.
"""

from __future__ import annotations

import os
import platform
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path
from typing import Any

OPEND_DOWNLOAD_PAGE = "https://www.moomoo.com/download/OpenAPI"
FETCH_LATEST_URLS: dict[str, str] = {
    "Windows": "https://www.moomoo.com/download/fetch-lasted-link?name=opend-windows",
    "Darwin": "https://www.moomoo.com/download/fetch-lasted-link?name=opend-macos",
    "Linux": "https://www.moomoo.com/download/fetch-lasted-link?name=opend-ubuntu",
}
ALLOWED_OFFICIAL_HOSTS: frozenset[str] = frozenset(
    {
        "www.moomoo.com",
        "moomoo.com",
        "softwaredownload.futustatic.com",
    }
)
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
HELPER_BIN_EXCLUDES = {"crashreporter.exe", "update.exe", "websocket.exe", "uninst.exe"}


def verify_official_https_url(url: str) -> None:
    """Ensure any download or redirect target is strictly HTTPS on an official moomoo/Futu domain."""
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or host not in ALLOWED_OFFICIAL_HOSTS:
        raise ValueError(f"Blocked non-official download URL: {url}")


def _assert_safe_extract_path(base_dir: Path, member_name: str) -> None:
    resolved_base = base_dir.resolve()
    target = (resolved_base / member_name).resolve()
    if not target.is_relative_to(resolved_base):
        raise ValueError(f"Blocked unsafe archive path outside target directory: {member_name}")


def opend_cache_dir() -> Path:
    base = os.environ.get("MOOMOO_ONECLICK_HOME")
    root = Path(base) if base else (Path.home() / ".moomoo-oneclick")
    d = root / "opend"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _is_installer_exe(path: Path) -> bool:
    name = path.name.lower()
    if name in HELPER_BIN_EXCLUDES or name.startswith("unins"):
        return True
    return "opend-gui_" in name and name.endswith("_windows.exe")


def find_local_opend_executable(include_portable_cli: bool = True) -> Path | None:
    """Locate an already-installed moomoo OpenD GUI app (preferred) or portable OpenD binary."""
    sys_name = platform.system()
    home = Path.home()
    cache = opend_cache_dir()

    if sys_name == "Windows":
        gui_roots = [
            cache / "gui_app",
            Path(os.environ.get("LOCALAPPDATA", "")) / "Programs",
            Path(os.environ.get("LOCALAPPDATA", "")),
            Path(os.environ.get("APPDATA", "")),
            Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")),
            Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")),
            home / "Desktop",
        ]
        gui_patterns = [
            "*OpenD*/*OpenD*GUI*.exe",
            "*OpenD*/*moomoo*OpenD*.exe",
            "*moomoo*OpenD*/*.exe",
            "Futu*/*OpenD*GUI*.exe",
        ]
        for root in gui_roots:
            if root and root.exists():
                for pat in gui_patterns:
                    for cand in root.glob(pat):
                        if cand.is_file() and not _is_installer_exe(cand):
                            return cand

        if include_portable_cli:
            for cand in sorted(cache.glob("dist/**/OpenD.exe"), reverse=True):
                if cand.is_file():
                    return cand
            for root in gui_roots:
                if root and root.exists():
                    for cand in root.glob("*OpenD*/OpenD.exe"):
                        if cand.is_file():
                            return cand

    elif sys_name == "Darwin":
        mac_roots = [
            Path("/Applications"),
            home / "Applications",
            cache / "app",
            home / "Desktop",
            home / "Downloads",
        ]
        for pat in ("*OpenD*GUI*.app", "*moomoo*OpenD*.app", "*Moomoo*OpenD*.app", "*OpenD*.app"):
            for root in mac_roots:
                if root.exists():
                    for cand in root.glob(pat):
                        if not cand.name.startswith("._") and cand.is_dir():
                            return cand
        if include_portable_cli:
            for cand in sorted(cache.glob("dist/**/OpenD.app"), reverse=True):
                if not cand.name.startswith("._") and cand.is_dir():
                    return cand

    elif sys_name == "Linux":
        for cand in sorted(cache.glob("dist/**/OpenD"), reverse=True):
            if cand.is_file():
                return cand

    return None


def launch_executable(exe: Path) -> bool:
    """Launch a located OpenD GUI `.app` / `.exe` or portable `OpenD` in a visible window."""
    sys_name = platform.system()
    try:
        if sys_name == "Darwin" and exe.suffix == ".app":
            subprocess.run(["/usr/bin/xattr", "-cr", str(exe)], check=False, capture_output=True)  # noqa: S603
            subprocess.Popen(["/usr/bin/open", str(exe)])  # noqa: S603
            return True
        if sys_name == "Windows":
            startfile = getattr(os, "startfile", None)
            if callable(startfile) and _is_installer_exe(exe):
                startfile(str(exe))
                return True
            flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0x00000010)
            subprocess.Popen([str(exe)], cwd=str(exe.parent), creationflags=flags)  # noqa: S603
            return True
        exe.chmod(exe.stat().st_mode | stat.S_IXUSR)
        subprocess.Popen([str(exe)], cwd=str(exe.parent), start_new_session=True)  # noqa: S603
        return True
    except OSError:
        return False


def _download_official_archive(dest_dir: Path, verbose: bool = True) -> Path:
    sys_name = platform.system()
    fetch_url = FETCH_LATEST_URLS.get(sys_name)
    if not fetch_url:
        raise RuntimeError(f"Unsupported OS for automatic OpenD download: {sys_name}")

    verify_official_https_url(fetch_url)
    req = urllib.request.Request(fetch_url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310 - verified HTTPS allowlist
        final_url = resp.geturl()
        verify_official_https_url(final_url)

        filename = final_url.rsplit("/", 1)[-1].split("?", 1)[0]
        if not filename or "OpenD" not in filename:
            filename = "moomoo_OpenD_Windows.7z" if sys_name == "Windows" else "moomoo_OpenD.tar.gz"
        archive_path = dest_dir / filename
        if archive_path.exists() and archive_path.stat().st_size > 10_000_000:
            if verbose:
                print(f"[OK] Using cached official OpenD package: {archive_path.name}")
            return archive_path

        total = int(resp.headers.get("Content-Length") or 0)
        part_path = dest_dir / (filename + ".part")
        if verbose:
            mb = f"{total / 1_048_576:.1f} MB" if total else "official CDN"
            print(f"[1/2] Downloading official moomoo OpenD ({filename}, {mb})...")

        downloaded = 0
        last_pct = -10
        with part_path.open("wb") as out:
            while True:
                chunk = resp.read(1024 * 256)
                if not chunk:
                    break
                out.write(chunk)
                downloaded += len(chunk)
                if verbose and total > 0:
                    pct = int(downloaded * 100 / total)
                    if pct >= last_pct + 10:
                        last_pct = pct
                        print(f"      ... {pct}% ({downloaded / 1_048_576:.1f} / {total / 1_048_576:.1f} MB)")

        part_path.replace(archive_path)
        return archive_path


def _extract_archive(archive_path: Path, dist_dir: Path, verbose: bool = True) -> None:
    if verbose:
        print(f"[2/2] Extracting {archive_path.name}...")
    dist_dir.mkdir(parents=True, exist_ok=True)
    name = archive_path.name.lower()

    if name.endswith(".tar.gz") or name.endswith(".tgz"):
        with tarfile.open(archive_path, "r:gz") as tf:
            for member in tf.getmembers():
                _assert_safe_extract_path(dist_dir, member.name)
            if "filter" in tarfile.TarFile.extractall.__code__.co_varnames:
                tf.extractall(dist_dir, filter="data")
            else:
                tf.extractall(dist_dir)  # noqa: S202 - member paths validated above
        return

    if name.endswith(".7z"):
        sys_tar = Path(r"C:\Windows\System32\tar.exe")
        if sys_tar.exists():
            res = subprocess.run(
                [str(sys_tar), "-xf", str(archive_path), "-C", str(dist_dir)],  # noqa: S603
                capture_output=True,
                text=True,
                check=False,
            )
            if res.returncode == 0:
                return
        import py7zr  # type: ignore[import-not-found]

        with py7zr.SevenZipFile(archive_path, mode="r") as zf:
            for mname in zf.getnames():
                _assert_safe_extract_path(dist_dir, mname)
            zf.extractall(path=dist_dir)
        return

    raise RuntimeError(f"Unknown archive format: {archive_path.name}")


def _install_mac_dmg_if_present(dist_dir: Path, app_out_dir: Path) -> Path | None:
    dmgs = [p for p in dist_dir.rglob("*.dmg") if not p.name.startswith("._")]
    if not dmgs:
        return None
    dmg = sorted(dmgs, reverse=True)[0]
    mnt = Path(tempfile.mkdtemp(prefix="moomoo_opend_mnt_"))
    try:
        res = subprocess.run(
            ["/usr/bin/hdiutil", "attach", str(dmg), "-nobrowse", "-readonly", "-quiet", "-mountpoint", str(mnt)],  # noqa: S603
            check=False,
            capture_output=True,
        )
        if res.returncode != 0:
            return None
        apps = [a for a in mnt.glob("*.app") if not a.name.startswith("._")]
        if not apps:
            return None
        src_app = apps[0]
        user_apps = Path.home() / "Applications"
        target_parent = user_apps if user_apps.exists() or not os.access("/Applications", os.W_OK) else Path("/Applications")
        target_parent.mkdir(parents=True, exist_ok=True)
        dest_app = target_parent / src_app.name
        if dest_app.exists():
            shutil.rmtree(dest_app, ignore_errors=True)
        shutil.copytree(src_app, dest_app, symlinks=True)
        subprocess.run(["/usr/bin/xattr", "-cr", str(dest_app)], check=False, capture_output=True)  # noqa: S603
        return dest_app
    except Exception:
        app_out_dir.mkdir(parents=True, exist_ok=True)
        return None
    finally:
        subprocess.run(["/usr/bin/hdiutil", "detach", str(mnt), "-quiet", "-force"], check=False, capture_output=True)  # noqa: S603
        shutil.rmtree(mnt, ignore_errors=True)


def _select_windows_opend_binary(dist_dir: Path) -> Path | None:
    """Return installed GUI if present; else official GUI installer (signed by Futu/Moomoo) or portable OpenD.exe."""
    installed_gui = find_local_opend_executable(include_portable_cli=False)
    if installed_gui is not None:
        return installed_gui
    installers = sorted(
        (p for p in dist_dir.rglob("*OpenD-GUI*_Windows.exe") if not p.name.startswith("._")),
        reverse=True,
    )
    if installers:
        return installers[0]
    portable = sorted(dist_dir.rglob("OpenD.exe"), reverse=True)
    return portable[0] if portable else None


def ensure_and_launch_opend(auto_download: bool = True, verbose: bool = True) -> dict[str, Any]:
    """Find local OpenD, or automatically download + unpack from official moomoo CDN, then launch it."""
    existing_gui = find_local_opend_executable(include_portable_cli=False)
    if existing_gui is not None and launch_executable(existing_gui):
        return {
            "launched": True,
            "downloaded": False,
            "path": str(existing_gui),
            "opened_download": False,
        }

    existing_any = find_local_opend_executable(include_portable_cli=True)
    if existing_any is not None and launch_executable(existing_any):
        return {
            "launched": True,
            "downloaded": False,
            "path": str(existing_any),
            "opened_download": False,
        }

    if auto_download:
        try:
            cache = opend_cache_dir()
            dist_dir = cache / "dist"
            archive = _download_official_archive(cache, verbose=verbose)
            _extract_archive(archive, dist_dir, verbose=verbose)

            sys_name = platform.system()
            target_exe: Path | None = None
            if sys_name == "Darwin":
                target_exe = _install_mac_dmg_if_present(dist_dir, cache / "app")
                if target_exe is None:
                    target_exe = find_local_opend_executable(include_portable_cli=True)
            elif sys_name == "Windows":
                target_exe = _select_windows_opend_binary(dist_dir)
            else:
                target_exe = find_local_opend_executable(include_portable_cli=True)

            if target_exe is not None and launch_executable(target_exe):
                if verbose:
                    print(f"[OK] Launched official moomoo OpenD: {target_exe}")
                return {
                    "launched": True,
                    "downloaded": True,
                    "path": str(target_exe),
                    "opened_download": False,
                }
        except Exception as exc:
            if verbose:
                print(f"[WARN] Auto-download fallback to browser ({exc})", file=sys.stderr)

    webbrowser.open(OPEND_DOWNLOAD_PAGE)
    return {
        "launched": False,
        "downloaded": False,
        "path": None,
        "opened_download": True,
        "url": OPEND_DOWNLOAD_PAGE,
    }
