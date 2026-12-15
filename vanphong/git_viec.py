"""Git cho phiếu việc (mục 4.4, 4.5): worktree theo việc, phạm vi tệp, commit, gộp, hoàn tác.

Chỉ app chạy các lệnh làm đổi kho. Commit của app mang tên "Văn phòng AI".
"""

import re
from pathlib import Path

from .du_an import TEN_GIT, THU_MUC_DU_LIEU, git


def nhanh_viec(ma: int) -> str:
    return f"vp/viec-{ma}"


def thu_muc_viec(du_an: str, ma: int) -> Path:
    return Path(du_an) / THU_MUC_DU_LIEU / "viec" / str(ma)


def nhanh_hien_tai(du_an: str) -> str:
    return git(du_an, "branch", "--show-current")[1].strip()


def co_nhanh(du_an: str, nhanh: str) -> bool:
    return git(du_an, "rev-parse", "--verify", "--quiet", f"refs/heads/{nhanh}")[0] == 0


def tao_worktree(du_an: str, ma: int, nhanh_chinh: str) -> tuple[str, str]:
    """Thư mục riêng của việc, trên nhánh riêng, tạo từ nhánh chính mới nhất."""
    tm, nh = thu_muc_viec(du_an, ma), nhanh_viec(ma)
    if (tm / ".git").exists():
        return str(tm), nh
    tm.parent.mkdir(parents=True, exist_ok=True)
    git(du_an, "worktree", "prune")
    if co_nhanh(du_an, nh):
        ma_ra, ra = git(du_an, "worktree", "add", str(tm), nh)
    else:
        ma_ra, ra = git(du_an, "worktree", "add", "-b", nh, str(tm), nhanh_chinh)
    if ma_ra != 0:
        raise RuntimeError(f"Không tạo được thư mục riêng cho việc #{ma}: {ra}")
    return str(tm), nh


def xoa_worktree(du_an: str, tm: str, lan: int = 6) -> bool:
    """Dọn thư mục của việc. Windows không cho xóa thư mục còn tiến trình đang dùng, nên thử lại vài lần."""
    import shutil
    import time
    for i in range(lan):
        git(du_an, "worktree", "remove", "--force", tm)
        if Path(tm).exists():
            shutil.rmtree(tm, ignore_errors=True)
        if not Path(tm).exists():
            git(du_an, "worktree", "prune")
            return True
        time.sleep(0.5 * (i + 1))
    git(du_an, "worktree", "prune")
    return False


def dang_gop_do(tm: str) -> bool:
    return git(tm, "rev-parse", "--verify", "--quiet", "MERGE_HEAD")[0] == 0


def commit_tat_ca(tm: str, thong_diep: str) -> bool:
    """Commit mọi thay đổi trong thư mục của việc. Trả về True nếu có commit mới."""
    git(tm, "add", "-A")
    co_doi = bool(git(tm, "status", "--porcelain")[1].strip())
    if not co_doi and not dang_gop_do(tm):
        return False
    ma, ra = git(tm, *TEN_GIT, "commit", "--no-verify", "-m", thong_diep)
    if ma != 0:
        raise RuntimeError(f"Không commit được: {ra}")
    return True


def tep_doi(du_an: str, nhanh_chinh: str, nhanh: str) -> list[str]:
    ma, ra = git(du_an, "diff", "--name-only", f"{nhanh_chinh}...{nhanh}")
    return [d.strip() for d in ra.splitlines() if d.strip()] if ma == 0 else []


def tep_dang_sua(tm: str) -> list[str]:
    """Tệp đã đổi trong thư mục việc nhưng chưa commit."""
    ra = git(tm, "status", "--porcelain")[1]
    kq = []
    for d in ra.splitlines():
        ten = d[3:].strip()
        if " -> " in ten:
            ten = ten.split(" -> ", 1)[1]
        if ten:
            kq.append(ten.strip('"'))
    return kq


def thong_ke(du_an: str, nhanh_chinh: str, nhanh: str) -> list[dict]:
    ma, ra = git(du_an, "diff", "--numstat", f"{nhanh_chinh}...{nhanh}")
    kq = []
    for d in ra.splitlines() if ma == 0 else []:
        phan = d.split("\t")
        if len(phan) >= 3:
            kq.append({"ten": phan[2], "them": int(phan[0]) if phan[0].isdigit() else 0,
                       "bot": int(phan[1]) if phan[1].isdigit() else 0})
    return kq


def diff(du_an: str, nhanh_chinh: str, nhanh: str, toi_da: int = 30000) -> str:
    ra = git(du_an, "diff", f"{nhanh_chinh}...{nhanh}")[1]
    return ra if len(ra) <= toi_da else ra[:toi_da] + f"\n… (cắt bớt, còn {len(ra) - toi_da} ký tự)"


def chua_commit(du_an: str) -> list[str]:
    """Tệp đang đổi chưa commit ở dự án chính (không tính tệp mới chưa theo dõi)."""
    ra = git(du_an, "status", "--porcelain", "--untracked-files=no")[1]
    return [d[3:].strip() for d in ra.splitlines() if d.strip()]


def trang_thai_sach(du_an: str) -> str:
    return git(du_an, "status", "--porcelain")[1]


def gop(du_an: str, nhanh: str, thong_diep: str) -> tuple[str, str | list]:
    """('ok', commit) | ('xung_dot', [tệp]) | ('loi', chữ). Xung đột thì hủy ngay, dự án chính không bị để dở."""
    ma, ra = git(du_an, *TEN_GIT, "merge", "--no-ff", "--no-edit", "-m", thong_diep, nhanh, thoi_gian=120)
    if ma == 0:
        return "ok", git(du_an, "rev-parse", "HEAD")[1].strip()
    xd = [d for d in git(du_an, "diff", "--name-only", "--diff-filter=U")[1].splitlines() if d.strip()]
    git(du_an, "merge", "--abort")
    return ("xung_dot", xd) if xd else ("loi", ra)


def hoan_tac(du_an: str, commit: str) -> tuple[bool, str]:
    ma, ra = git(du_an, *TEN_GIT, "revert", "-m", "1", "--no-edit", commit, thoi_gian=120)
    if ma != 0:
        git(du_an, "revert", "--abort")
    return ma == 0, ra


def tep_cua_commit(du_an: str, commit: str) -> list[str]:
    ma, ra = git(du_an, "diff", "--name-only", f"{commit}^1", commit)
    return [d.strip() for d in ra.splitlines() if d.strip()] if ma == 0 else []


def cap_nhat_theo_chinh(tm: str, nhanh_chinh: str, giu_xung_dot: bool) -> tuple[str, list]:
    """Gộp nhánh chính mới vào nhánh của việc, ngay trong thư mục việc.

    giu_xung_dot=True: để lại dấu xung đột cho nhân viên sửa (mục 4.5 bước 7).
    giu_xung_dot=False: xung đột thì hủy, giữ nguyên nhánh (mục 4.5 bước 9)."""
    ma, ra = git(tm, *TEN_GIT, "merge", "--no-edit", nhanh_chinh, thoi_gian=120)
    if ma == 0:
        return "ok", []
    xd = [d for d in git(tm, "diff", "--name-only", "--diff-filter=U")[1].splitlines() if d.strip()]
    if not xd:  # git từ chối (ví dụ thư mục đang có thay đổi chưa commit đụng tới)
        return "khong_duoc", [ra[:300]]
    if not giu_xung_dot:
        git(tm, "merge", "--abort")
    return "xung_dot", xd


# ---------------- phạm vi tệp ----------------
def _chuan(p: str) -> str:
    p = p.replace("\\", "/").strip()
    while p.startswith("./"):
        p = p[2:]
    return p.lstrip("/")


def _sang_regex(mau: str) -> re.Pattern:
    kq, i = "", 0
    while i < len(mau):
        if mau.startswith("**/", i):
            kq += "(?:.*/)?"
            i += 3
        elif mau.startswith("**", i):
            kq += ".*"
            i += 2
        elif mau[i] == "*":
            kq += "[^/]*"
            i += 1
        elif mau[i] == "?":
            kq += "[^/]"
            i += 1
        else:
            kq += re.escape(mau[i])
            i += 1
    return re.compile(kq + "$", re.I)


def co_ky_tu_dai_dien(mau: str) -> bool:
    return any(c in mau for c in "*?")


def khop(tep: str, mau: str) -> bool:
    tep, mau = _chuan(tep), _chuan(mau)
    if not mau:
        return False
    if not co_ky_tu_dai_dien(mau):
        m = mau.rstrip("/")
        return tep.lower() == m.lower() or tep.lower().startswith(m.lower() + "/")
    return bool(_sang_regex(mau).match(tep))


def ngoai_pham_vi(ds_tep: list[str], pham_vi: list[str]) -> list[str]:
    if not pham_vi:  # việc giao thẳng: không giới hạn
        return []
    return [t for t in ds_tep if not any(khop(t, m) for m in pham_vi)]


def _phan_co_dinh(mau: str) -> str:
    mau = _chuan(mau)
    vt = min([mau.find(c) for c in "*?" if c in mau] or [len(mau)])
    return mau[:vt].lower()


def chong_nhau(a: list[str], b: list[str]) -> list[tuple[str, str]]:
    """Cặp mẫu có thể chồng nhau (thận trọng: nghi ngờ là báo)."""
    kq = []
    for x in a:
        for y in b:
            cx, cy = _phan_co_dinh(x), _phan_co_dinh(y)
            if not co_ky_tu_dai_dien(x) and not co_ky_tu_dai_dien(y):
                trung = khop(x, y) or khop(y, x)
            elif not co_ky_tu_dai_dien(x):
                trung = khop(x, y) or cx.startswith(cy)
            elif not co_ky_tu_dai_dien(y):
                trung = khop(y, x) or cy.startswith(cx)
            else:
                trung = cx.startswith(cy) or cy.startswith(cx)
            if trung:
                kq.append((x, y))
    return kq
