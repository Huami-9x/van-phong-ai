"""Tìm chương trình claude / agy trên máy, kể cả khi PATH của cửa sổ đang mở bị cũ."""

import os
import re
import shutil
from pathlib import Path

from .tien_ich import TREN_WINDOWS, chay_lenh
from .tien_trinh import ENV_CLAUDE

TEN_LENH = {"claude": "claude", "antigravity": "agy", "codex": "codex", "deepseek": "claude"}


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


def _codex_kem_app() -> str | None:
    """CLI nằm trong app Codex (Microsoft Store). Thư mục đổi theo phiên bản nên tra registry, lấy bản mới nhất."""
    if not TREN_WINDOWS:
        return None
    import winreg
    goc = r"Software\Classes\Local Settings\Software\Microsoft\Windows\CurrentVersion\AppModel\Repository\Packages"
    ds = []
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, goc) as k:
            for i in range(winreg.QueryInfoKey(k)[0]):
                ten = winreg.EnumKey(k, i)
                if ten.startswith("OpenAI.Codex_"):
                    with winreg.OpenKey(k, ten) as g:
                        f = Path(winreg.QueryValueEx(g, "PackageRootFolder")[0]) / "app" / "resources" / "codex.exe"
                    if f.exists():
                        ds.append(([int(x) for x in ten.split("_")[1].split(".")], str(f)))
    except (OSError, ValueError):
        pass
    return max(ds)[1] if ds else None


def tim(ten: str) -> str | None:
    if ten == "codex" and (kem := _codex_kem_app()):
        return kem
    duong = shutil.which(ten, path=_path_moi_nhat())
    if duong:
        return duong
    for p in _cho_hay_gap(ten):
        if p.exists():
            return str(p)
    return None


def lenh_cho_ai(ai: str, cau_hinh: dict | None = None) -> list[str]:
    """Lệnh để chạy AI. `cau_hinh` (cài đặt "lenh_ai") cho phép chỉ định đường dẫn riêng (dùng khi thử)."""
    rieng = (cau_hinh or {}).get(ai) or (ai == "deepseek" and (cau_hinh or {}).get("claude"))  # DeepSeek chạy bằng Claude Code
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


def cap_nhat(ai: str, cau_hinh: dict | None = None) -> str:
    """Chạy lệnh cập nhật chính thức của CLI, trả về một dòng kết quả. Đã thử thật 19/12/2026 với claude và agy."""
    cu = phien_ban(ai, cau_hinh)
    if not cu:
        return "chưa cài."
    ma, ra = chay_lenh(lenh_cho_ai(ai, cau_hinh) + ["update"], thoi_gian=600, env_them=ENV_CLAUDE if ai == "claude" else None)
    moi = phien_ban(ai, cau_hinh)
    if not moi:
        return "cập nhật xong nhưng không chạy được. Hãy cài lại từ trang chính thức."
    if moi != cu:
        return f"{cu} → {moi}"
    if ma != 0:
        return f"chưa cập nhật được, vẫn dùng bản {cu}. Kiểm tra mạng rồi thử lại."
    if re.search(r"up to date|already on the latest", ra, re.I):
        return f"đã mới nhất ({cu})."
    return f"vẫn là {cu}. CLI báo: {(ra.strip().splitlines() or ['không nói gì'])[-1][:200]}"
