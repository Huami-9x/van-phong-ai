"""Tài khoản và cài AI (mục 12). App không đọc, chép hay giữ mã đăng nhập.

- Claude: mỗi tài khoản một thư mục CLAUDE_CONFIG_DIR do app tạo; người dùng đăng nhập bằng
  `claude auth login` trong cửa sổ dòng lệnh. App chỉ đọc kết quả của `claude auth status`.
- Antigravity: cả máy dùng chung một đăng nhập; đổi bằng `agy logout` rồi `agy login`.
"""

import json
import os
import re
import subprocess
import sys
import webbrowser
from pathlib import Path

from .kien_thuc import slug
from .tien_ich import TREN_WINDOWS, chay_lenh
from .tim_lenh import lenh_cho_ai

TRANG_TAI = {"claude": "https://docs.claude.com/en/docs/claude-code/setup", "antigravity": "https://antigravity.google"}


def thu_muc_tai_khoan(goc_du_lieu: Path, ten: str) -> Path:
    return Path(goc_du_lieu) / "tai-khoan-claude" / slug(ten, "tai-khoan")


def env_tai_khoan(goc_du_lieu: Path, ten: str) -> dict:
    return {"CLAUDE_CONFIG_DIR": str(thu_muc_tai_khoan(goc_du_lieu, ten))} if ten else {}


def _tim_email(ra: str) -> str:
    try:
        d = json.loads(ra[ra.find("{"): ra.rfind("}") + 1])
    except ValueError:
        d = None
    if isinstance(d, dict):
        stack = [d]
        while stack:
            x = stack.pop()
            for k, v in x.items():
                if isinstance(v, str) and "email" in k.lower() and "@" in v:
                    return v
                if isinstance(v, dict):
                    stack.append(v)
    m = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", ra)
    return m.group(0) if m else ""


def trang_thai(ai: str, cau_hinh_lenh: dict, env: dict | None = None) -> dict:
    try:
        lenh = lenh_cho_ai(ai, cau_hinh_lenh)
    except FileNotFoundError:
        return {"da_cai": False, "da_dang_nhap": False, "mo_ta": "Chưa cài trên máy này"}
    if ai == "claude":
        moi = dict(os.environ, **(env or {}))
        try:
            kq = subprocess.run(lenh + ["auth", "status"], capture_output=True, text=True, encoding="utf-8",
                                errors="replace", timeout=20, env=moi, stdin=subprocess.DEVNULL,
                                creationflags=0x08000000 if TREN_WINDOWS else 0)
            ma, ra = kq.returncode, (kq.stdout or "") + (kq.stderr or "")
        except (OSError, subprocess.TimeoutExpired) as e:
            ma, ra = -1, str(e)
        email = _tim_email(ra)
        dang_nhap = ma == 0 and "not logged" not in ra.lower()
        return {"da_cai": True, "da_dang_nhap": dang_nhap,
                "mo_ta": ("Đã đăng nhập" + (f": {email}" if email else "")) if dang_nhap else "Chưa đăng nhập"}
    ma, ra = chay_lenh(lenh + ["login", "--status"], thoi_gian=20)
    return {"da_cai": True, "da_dang_nhap": ma == 0, "mo_ta": "Đã đăng nhập" if ma == 0 else "Chưa đăng nhập hoặc chưa rõ"}


def mo_cua_so_dang_nhap(ai: str, cau_hinh_lenh: dict, env: dict | None = None, doi: bool = False) -> str:
    """Mở cửa sổ dòng lệnh chạy lệnh đăng nhập chính hãng. Người dùng tự đăng nhập trên trình duyệt."""
    lenh = subprocess.list2cmdline(lenh_cho_ai(ai, cau_hinh_lenh))
    if ai == "claude":
        chuoi = (f"{lenh} auth logout & " if doi else "") + f"{lenh} auth login"
    else:
        chuoi = f"{lenh} logout & {lenh} login" if doi else f"{lenh} login"
    if TREN_WINDOWS:
        subprocess.Popen(["cmd", "/c", "start", "Dang nhap", "cmd", "/k",
                          f"echo Dang nhap {ai}... & {chuoi} & echo. & echo Xong. Dong cua so nay roi bam 'Kiem tra lai' trong app."],
                         env=dict(os.environ, **(env or {})))
    else:
        subprocess.Popen([sys.executable, "-c", "print('Hay chay: " + chuoi.replace("'", "") + "')"], env=dict(os.environ, **(env or {})))
    return "Đã mở cửa sổ đăng nhập. Đăng nhập trên trình duyệt, đóng cửa sổ đó rồi bấm “Kiểm tra lại”."


def mo_trang_tai(ai: str):
    webbrowser.open(TRANG_TAI[ai])
