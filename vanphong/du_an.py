"""Dự án: mở thư mục, tạo dự án mới, chuẩn bị git và thư mục dữ liệu .van-phong-ai."""

import os
import re
from pathlib import Path

from .tien_ich import chay_lenh

THU_MUC_DU_LIEU = ".van-phong-ai"
# Commit do app tạo (dự án mới, commit đầu tiên) mang tên app, không cần người dùng đặt git user
TEN_GIT = ["-c", "user.name=Văn phòng AI", "-c", "user.email=van-phong-ai@may-cuc-bo"]
TEN_CAM = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
TEN_DANH_RIENG = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}


class LoiDuAn(Exception):
    """Lỗi người dùng đọc được (tiếng Việt)."""


def git(duong: str | Path, *ts: str, thoi_gian: float = 60) -> tuple[int, str]:
    return chay_lenh(["git", *ts], cwd=duong, thoi_gian=thoi_gian)


def co_git_tren_may() -> bool:
    return git(".", "--version")[0] == 0


def thong_tin(duong: str) -> dict:
    p = Path(duong)
    tt = {"duong_dan": str(p), "ten": p.name or str(p), "con": p.is_dir(), "co_git": False, "nhanh": "",
          "co_commit": False}
    if not tt["con"]:
        return tt
    ma, ra = git(p, "rev-parse", "--show-toplevel")
    if ma == 0 and os.path.normcase(os.path.realpath(ra.strip())) == os.path.normcase(os.path.realpath(p)):
        tt["co_git"] = True
        tt["nhanh"] = git(p, "branch", "--show-current")[1].strip()
        tt["co_commit"] = git(p, "rev-parse", "--verify", "HEAD")[0] == 0
    return tt


def chuan_bi_du_lieu(duong: str | Path) -> Path:
    """Tạo .van-phong-ai và báo git bỏ qua nó (ghi vào .git/info/exclude, không đụng tệp của bạn)."""
    p = Path(duong)
    dl = p / THU_MUC_DU_LIEU
    dl.mkdir(exist_ok=True)
    loai_tru = p / ".git" / "info" / "exclude"
    if (p / ".git").is_dir():
        loai_tru.parent.mkdir(parents=True, exist_ok=True)
        cu = loai_tru.read_text("utf-8", errors="replace") if loai_tru.exists() else ""
        dong = f"/{THU_MUC_DU_LIEU}/"
        if dong not in cu.splitlines():
            with open(loai_tru, "a", encoding="utf-8") as f:
                f.write(("" if cu.endswith("\n") or not cu else "\n") + dong + "\n")
    return dl


def khoi_tao_git(duong: str | Path) -> None:
    """git init + commit đầu tiên chứa các tệp đang có (thư mục .van-phong-ai được bỏ qua)."""
    p = Path(duong)
    if not co_git_tren_may():
        raise LoiDuAn("Máy chưa cài git. Hãy cài Git for Windows (git-scm.com) rồi thử lại.")
    if not (p / ".git").exists():
        ma, ra = git(p, "init")
        if ma != 0:
            raise LoiDuAn(f"Không tạo được git: {ra}")
    chuan_bi_du_lieu(p)
    if git(p, "rev-parse", "--verify", "HEAD")[0] != 0:
        git(p, "add", "-A")
        ma, ra = git(p, *TEN_GIT, "commit", "--allow-empty", "-m", "Bắt đầu dự án (Văn phòng AI)")
        if ma != 0:
            raise LoiDuAn(f"Không tạo được commit đầu tiên: {ra}")


def kiem_tra_ten(ten: str) -> str:
    ten = (ten or "").strip().rstrip(".")
    if not ten:
        raise LoiDuAn("Hãy đặt tên cho dự án.")
    if TEN_CAM.search(ten):
        raise LoiDuAn('Tên dự án không được chứa các ký tự < > : " / \\ | ? *')
    if ten.upper() in TEN_DANH_RIENG:
        raise LoiDuAn("Windows không cho dùng tên này, hãy chọn tên khác.")
    return ten


def tao_du_an_moi(thu_muc_cha: str, ten: str) -> str:
    cha = Path((thu_muc_cha or "").strip().strip('"'))
    if not cha.is_dir():
        raise LoiDuAn("Thư mục cha không tồn tại.")
    moi = cha / kiem_tra_ten(ten)
    if moi.exists():
        raise LoiDuAn("Đã có thư mục cùng tên ở đây.")
    moi.mkdir()
    (moi / "README.md").write_text(f"# {moi.name}\n", "utf-8")
    khoi_tao_git(moi)
    return str(moi)
