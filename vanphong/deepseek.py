"""DeepSeek qua Claude Code có sẵn trên máy: Claude Code gọi máy chủ DeepSeek bằng key của người dùng.

Key do người dùng tự dán ở trang Tài khoản, Windows mã hóa (DPAPI): chỉ tài khoản Windows này trên máy này mở được.
App chỉ đưa key cho tiến trình Claude Code của DeepSeek và cho lần hỏi số dư, không ghi vào nhật ký hay gửi ra giao diện.
"""

import ctypes
import json
import re
import urllib.error
import urllib.request
from pathlib import Path

from .du_an import LoiDuAn
from .tien_ich import TREN_WINDOWS

MAY_CHU = "https://api.deepseek.com"
# [1m]: báo Claude Code model này nhận 1 triệu token. Tra tài liệu DeepSeek ngày 17/12/2026.
DS_MO_HINH = [{"ma": "deepseek-flash[1m]", "ten": "DeepSeek Flash", "muc": [{"ma": "high", "ten": "Cao"}, {"ma": "max", "ten": "Tối đa"}]},
              {"ma": "deepseek-v4-pro[1m]", "ten": "DeepSeek V4 Pro (đắt hơn, không xem được ảnh)",
               "muc": [{"ma": "high", "ten": "Cao"}, {"ma": "max", "ten": "Tối đa"}]}]


def _tep(goc: Path) -> Path:
    return Path(goc) / "deepseek.khoa"


def _dpapi(ham: str, du_lieu: bytes) -> bytes:
    if not TREN_WINDOWS:
        raise LoiDuAn("Chỉ giữ được key trên Windows.")
    from ctypes import wintypes

    class Khoi(ctypes.Structure):
        _fields_ = [("dai", wintypes.DWORD), ("tro", ctypes.POINTER(ctypes.c_char))]
    dem = ctypes.create_string_buffer(du_lieu, len(du_lieu))
    vao, ra = Khoi(len(du_lieu), ctypes.cast(dem, ctypes.POINTER(ctypes.c_char))), Khoi()
    if not getattr(ctypes.windll.crypt32, ham)(ctypes.byref(vao), None, None, None, None, 1, ctypes.byref(ra)):  # 1: không hiện cửa sổ
        raise LoiDuAn("Windows không mở được key DeepSeek đã lưu. Xóa rồi dán lại ở trang Tài khoản.")
    try:
        return ctypes.string_at(ra.tro, ra.dai)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.cast(ra.tro, ctypes.c_void_p))


def co_khoa(goc: Path) -> bool:
    return _tep(goc).is_file()


def luu_khoa(goc: Path, khoa: str):
    _tep(goc).parent.mkdir(parents=True, exist_ok=True)
    _tep(goc).write_bytes(_dpapi("CryptProtectData", khoa.encode("ascii")))


def _doc_khoa(goc: Path) -> str:
    if not co_khoa(goc):
        raise LoiDuAn("Chưa có key DeepSeek. Dán key ở trang Tài khoản.")
    return _dpapi("CryptUnprotectData", _tep(goc).read_bytes()).decode("ascii")


def xoa_khoa(goc: Path):
    _tep(goc).unlink(missing_ok=True)


def kiem_khoa(khoa: str) -> str:
    khoa = (khoa or "").strip()
    if not re.fullmatch(r"sk-[A-Za-z0-9_-]{16,200}", khoa):
        raise LoiDuAn("Key DeepSeek bắt đầu bằng sk- và không có dấu cách. Chép lại cả dòng rồi dán.")
    return khoa


def env(goc: Path) -> dict:
    """Không có key thì báo lỗi, không trả rỗng: trả rỗng là Claude Code sẽ chạy bằng gói Claude của người dùng."""
    flash, nho = DS_MO_HINH[0]["ma"], "deepseek-flash"
    return {"ANTHROPIC_BASE_URL": f"{MAY_CHU}/anthropic", "ANTHROPIC_AUTH_TOKEN": _doc_khoa(goc),
            "ANTHROPIC_MODEL": flash, "ANTHROPIC_DEFAULT_OPUS_MODEL": flash, "ANTHROPIC_DEFAULT_SONNET_MODEL": flash,
            "ANTHROPIC_DEFAULT_HAIKU_MODEL": nho, "CLAUDE_CODE_SUBAGENT_MODEL": nho,
            # thư mục riêng, trống: không dính tới đăng nhập Claude
            "CLAUDE_CONFIG_DIR": str(Path(goc) / "tai-khoan-deepseek"),
            # lệnh AI chạy không thấy được key
            "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"}


def so_du(khoa: str = "", goc: Path | None = None) -> dict:
    """Số dư ở DeepSeek, đúng dạng hạn mức của app. Không gọi model nên không tốn tiền."""
    req = urllib.request.Request(f"{MAY_CHU}/user/balance", headers={"Authorization": f"Bearer {khoa or _doc_khoa(goc)}"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise LoiDuAn("DeepSeek không nhận key này. Kiểm tra lại key trên trang DeepSeek." if e.code == 401 else f"DeepSeek báo lỗi {e.code}. Thử lại sau.")
    except (OSError, ValueError):
        raise LoiDuAn("Không hỏi được DeepSeek. Kiểm tra mạng rồi thử lại.")
    tien = ", ".join(f"{x.get('total_balance')} {x.get('currency')}" for x in d.get("balance_infos") or [])
    con = bool(d.get("is_available"))
    return {"muc": "xanh" if con else "do", "chu": f"Số dư {tien or 'không rõ'}" if con else f"Hết tiền trong tài khoản DeepSeek ({tien or '0'})",
            "trang_thai": "" if con else "rejected", "mo_lai": 0, "dung": None, "tinh_tien": False, "cua_so": []}
