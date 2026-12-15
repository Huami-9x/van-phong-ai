"""Tìm chương trình claude / agy trên máy, kể cả khi PATH của cửa sổ đang mở bị cũ."""

import os
import shutil
from pathlib import Path

from .tien_ich import TREN_WINDOWS, chay_lenh

TEN_LENH = {"claude": "claude", "antigravity": "agy"}


def _path_moi_nhat() -> str:
    """Trên Windows đọc lại PATH từ registry (người dùng có thể vừa cài claude/agy)."""
    if not TREN_WINDOWS:
        return os.environ.get("PATH", "")
    try:
        import winreg
        phan = []
        for goc, khoa in ((winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
                          (winreg.HKEY_CURRENT_USER, r"Environment")):
            try:
                with winreg.OpenKey(goc, khoa) as k:
                    phan.append(os.path.expandvars(winreg.QueryValueEx(k, "Path")[0]))
            except OSError:
                pass
        phan.append(os.environ.get("PATH", ""))
        return ";".join(phan)
    except Exception:
        return os.environ.get("PATH", "")


def _cho_hay_gap(ten: str) -> list[Path]:
    home = Path.home()
    la = Path(os.environ.get("LOCALAPPDATA", home / "AppData" / "Local"))
    ad = Path(os.environ.get("APPDATA", home / "AppData" / "Roaming"))
    if ten == "claude":
        return [home / ".local" / "bin" / "claude.exe", home / ".local" / "bin" / "claude", ad / "npm" / "claude.cmd"]
    if ten == "agy":
        return [la / "agy" / "bin" / "agy.exe", home / ".local" / "bin" / "agy"]
    return []


def tim(ten: str) -> str | None:
    duong = shutil.which(ten, path=_path_moi_nhat())
    if duong:
        return duong
    for p in _cho_hay_gap(ten):
        if p.exists():
            return str(p)
    return None


def lenh_cho_ai(ai: str, cau_hinh: dict | None = None) -> list[str]:
    """Lệnh để chạy AI. `cau_hinh` (cài đặt "lenh_ai") cho phép chỉ định đường dẫn riêng (dùng khi thử)."""
    rieng = (cau_hinh or {}).get(ai)
    if rieng:
        return list(rieng)
    duong = tim(TEN_LENH[ai])
    if not duong:
        raise FileNotFoundError(TEN_LENH[ai])
    return [duong]


def phien_ban(ai: str, cau_hinh: dict | None = None) -> str:
    try:
        lenh = lenh_cho_ai(ai, cau_hinh)
    except FileNotFoundError:
        return ""
    ma, ra = chay_lenh(lenh + ["--version"], thoi_gian=20)
    return ra.strip().splitlines()[0][:80] if ma == 0 and ra.strip() else ""
