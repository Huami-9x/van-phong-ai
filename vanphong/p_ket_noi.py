"""Kết nối AI, hàng đợi đánh thức, xin quyền, canh treo, hết lượt (mục 4.2, 5, 6, 7, 9)."""

import base64
import json
import os
import re
import secrets
import sys
import threading
import time
from pathlib import Path

from . import deepseek, git_viec, kien_thuc, loi_dan
from .du_an import THU_MUC_DU_LIEU, LoiDuAn
from .ket_noi import MCP_AGY, LoiRPC, phan_loai_loi, tao_ket_noi
from .luot_dung import AGY_KHAC, NHOM_AGY, cua_so_hien, hoi_claude, tu_agy_usage, tu_claude_usage, tu_codex, tu_su_kien_claude
from .mo_hinh import MUC_NGHI, ds_mo_hinh, manh_nhat
from .tai_khoan import env_ai
from .tai_lieu import la_link, trang_duoc_mo, trong
from .cai_dat import THU_MUC_DU_LIEU as DL_APP
from .tien_ich import chay_lenh
from .tim_lenh import lenh_cho_ai
from .p_duyet_thay import BAT, TRO_LY
from .xet_lenh import GHI, RIENG_TU, XOA, dung_mat_khau, khoa_cung, tep_lien_quan, tu_duyet_duoc, xep_loai

FILE_MCP = Path(__file__).resolve().parent / "mcp_vanphong.py"
CHAN_HOI = "Người dùng chỉ đang hỏi. Trả lời và nêu phương án, chưa làm gì; họ bảo làm thì mới làm."
CONG_CU_DOC = {"Read", "Grep", "Glob"}
CONG_CU_SUA = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
GIT_DOI_KHO = re.compile(
    r"\bgit(?:\.exe)?\b(?:\s+-[^\s]+(?:\s+\S+)?)*\s+(commit|checkout|switch|merge|rebase|reset|stash(?!\s+list\b)|push|pull|cherry-pick|"
    r"revert|am|apply|tag|worktree(?!\s+list\b)|clean|restore|rm|mv|fetch|clone|init|gc|filter-branch|update-ref|config|"
    r"branch\s+(?:-[a-zA-Z]*[dDmMcCf]|--delete|--move|--force))\b", re.I)
# công cụ tìm kiếm chỉ đọc của plugin agy-fast (phần git của nó cũng tự chặn lệnh sửa kho)
AGY_TIM = re.compile(r"mcp_agy-fast_(?:fast_)?(?:batch_search|read_slices|quick_outline)")
# script mà lệnh gọi thẳng: chỉ soi hai thứ người dùng dặn phải hỏi là thanh toán và tệp hệ thống
NGUY_SCRIPT = re.compile(r"\bsk_live_|\bapi\.stripe\.com|\bapi(?:-m)?\.paypal\.com|\b(?:diskpart|bcdedit|vssadmin)\b|\bformat\s+[A-Za-z]:"
                         r"|(?:rmtree|os\.(?:remove|unlink)|Remove-Item|\bdel\b|\brm\b)[^\n]*(?:[A-Za-z]:[\\/]+(?:Windows|Program Files|Users)|System32|\$env:(?:SystemRoot|windir))", re.I)
XET = re.compile(r"<<<XET\s*(DUYET|HOI)\b[:\s]*(.*?)\s*XET>>>", re.S)
KHOI_DU_PHONG = re.compile(r"<<<VANPHONG\s*(\{.*?\})\s*VANPHONG>>>", re.S)
GIO_NGHI_PHIEN = 3600
PHAN_NGU_CANH = {"messages": "Tin nhắn", "system_prompt": "Lời dặn của app và hệ thống", "system_tools": "Công cụ có sẵn",
                 "mcp_tools": "Công cụ của văn phòng", "memory_files": "Tệp bộ nhớ", "skills": "Kỹ năng"}


def _python_cho_mcp() -> str:
    """pythonw.exe không có cửa sổ; máy chủ MCP chạy bằng python.exe cùng thư mục nếu có."""
    p = Path(sys.executable)
    if p.name.lower() == "pythonw.exe" and (p.parent / "python.exe").exists():
        return str(p.parent / "python.exe")
    return sys.executable


class NgheDuAn:
    """Chuyển sự kiện của một kết nối tới lõi, gắn với lần mở dự án lúc tạo kết nối."""

    def __init__(self, vp):
        self.vp, self.the_he = vp, vp._the_he

    def __getattr__(self, ten: str):
        ham = getattr(self.vp, ten)
        return lambda *a, **k: self.vp.trong_the_he(self.the_he, ham, *a, **k)


def duong_acp(tc: dict) -> list[str]:
    """Đường dẫn tệp trong một yêu cầu quyền ACP."""
    ri = tc.get("rawInput") if isinstance(tc.get("rawInput"), dict) else {}
    return [vt["path"] for vt in tc.get("locations") or [] if vt.get("path")] or \
        [str(ri[k]) for k in ("Path", "path", "file_path", "TargetFile", "AbsolutePath", "filePath") if ri.get(k)]


def dung_git(duong: str) -> bool:
    """Tệp .git hoặc thứ nằm trong đó: sửa được thì cài được hook, đổi được kho."""
    return any(p.split(":")[0].rstrip(". ").lower() == ".git" for p in re.split(r"[\\/]", duong + "/" + os.path.realpath(duong)))


class PhanKetNoi:
    def _khoi_tao_ket_noi(self):
        self.kn: dict = {}            # khóa kết nối -> KetNoi
        self.ma_kn: dict = {}         # mã riêng của kết nối (cho máy chủ MCP) -> KetNoi
        self.xac_nhan_tien: dict = {}
        self._khoa_nhac = threading.Lock()
        self._khoa_gop = threading.Lock()
        self._luong_gop: list = []
        self.dem_tu_danh_thuc: dict = {}
        self._cho_quyen: dict = {}
        self.lenh_tn_duyet: set = set()  # lệnh trưởng nhóm đã duyệt, theo từng việc
        self._khoa_tv: dict = {}
        self._da_bao: set = set()
        self._luc_hoi: dict = {}  # AI -> lần cuối hỏi lại số hạn mức
        self._xoa_trang_thai_du_an()
        threading.Thread(target=self._canh_treo, daemon=True).start()

    def _xoa_trang_thai_du_an(self):
        """Những gì chỉ đúng với dự án đang mở; đổi dự án thì làm lại từ đầu."""
        self.loi_tv: dict = {}        # mã thành viên -> (trạng thái, câu)
        self.chua_doc: dict = {}
        self.ngu_canh: dict = {}
        self.nen_som: dict = {}  # (ma_tv, ma_viec) → nén ở lượt sau nếu phiên đã quá số token này, dù chưa tới ngưỡng
        self.dem_nguoi: dict = {}
        self.dem_noi_bo = 0
        self.tam_dung = ""            # "" | "noi_bo" | "khoi_dong" | "nguoi_dung"
        self.tv_dung: set = set()     # người dùng bấm dừng: không tự đánh thức người này
        self.luon: dict = {}          # mã thành viên -> tập khóa "luôn cho phép"
        self.khong_tien_trien: dict = {}
        self.dem_bi_chan: dict = {}   # (mã thành viên, việc) -> số lượt liền bị ngắt vì app từ chối một lệnh
        self.dem_ra_soat: dict = {}   # việc -> số lần đã nhắc trưởng nhóm rà soát
        self.cho_gio: dict = {}       # mã thành viên -> lúc hết bị giới hạn lượt gọi mỗi giờ
        self.the_thay: dict = {}      # Trợ lý duyệt thay: thẻ -> lúc thấy lần đầu, thẻ đã xét, đang xét
        self.da_duyet_thay: set = set()
        self.dang_duyet_thay = False
        self.giu_ai: set = set()      # (mã thành viên, khóa hạn mức, đã hết hẳn chưa): người dùng bấm "Giữ nguyên"

    # ---------- lời nhắc chèn vào lượt sau ("tn": trưởng nhóm, số: nhân viên làm việc đó); lưu theo dự án để tắt app không mất ----------
    def xem_nhac(self, cho) -> list:
        return self.db.lay_cd(f"nhac:{cho}", [])

    def them_nhac(self, cho, chu: str):
        with self._khoa_nhac:
            self.db.dat_cd(f"nhac:{cho}", self.xem_nhac(cho) + [chu])

    def bo_nhac(self, cho, so: int):
        """Bỏ các lời nhắc đã gửi xong; lời nhắc tới giữa lượt thì giữ cho lượt sau."""
        with self._khoa_nhac:
            self.db.dat_cd(f"nhac:{cho}", self.xem_nhac(cho)[so:])

    # ---------- tra cứu ----------
    def kn_dang_chay(self, ma_tv: str):
        return next((k for k in list(self.kn.values()) if k.ma_tv == ma_tv and k.ban), None)

    def co_ket_noi(self, ma_tv: str) -> bool:
        return any(k.ma_tv == ma_tv for k in list(self.kn.values()))

    def co_dang_cho(self, ma_tv: str) -> bool:
        return bool(self.db and self.db.mot("SELECT id FROM hang_doi WHERE thanh_vien=? AND ma_luot IS NULL", (ma_tv,)))

    def khoa_luot(self, ai: str, mo_hinh: str = "") -> str:
        """Khóa của hạn mức. Antigravity có hai hạn mức riêng: Gemini (cả mặc định và Orchestrator) và Claude, GPT."""
        if ai == "antigravity":
            return AGY_KHAC if mo_hinh and not mo_hinh.startswith("gemini") else ai
        if ai == "claude":
            tk = self.db.lay_cd("tai_khoan_claude", "") if self.db else ""
            return f"claude:{tk}"
        return ai

    def khoa_luot_tv(self, t: dict) -> str:
        return self.khoa_luot(t["ai"], t["mo_hinh"] or "")

    def luot_cua(self, ai: str, mo_hinh: str = "") -> dict:
        d = self.so_luot.lay(self.khoa_luot(ai, mo_hinh))
        return {"muc": d.get("muc", "xam"), "chu": d.get("chu", "Chưa có số liệu"),
                "goi": d.get("goi", ""), "cua_so": cua_so_hien(d), "luc": d.get("luc", 0)}

    def ly_do_tam_dung(self) -> str:
        return {"noi_bo": f"Các AI đã trao đổi {self.cd['toi_da_luot_noi_bo']} lượt liền không có bạn",
                "khoi_dong": "Lần trước tắt app còn việc dở, chờ bạn quyết", "nguoi_dung": "Bạn đã dừng cả nhóm"
                }.get(self.tam_dung, "")

    # ---------- hàng đợi ----------
    def xep_hang(self, ma_tv: str, ma_viec: int, noi_dung: str, tu_nguoi_dung: bool = False, day: bool = True,
                 anh: list | None = None, chi_hoi: bool = False):
        if not self.db or not noi_dung.strip():
            return
        self.db.them("hang_doi", {"thanh_vien": ma_tv, "ma_viec": int(ma_viec or 0), "noi_dung": noi_dung,
                                  "tu_nguoi_dung": int(tu_nguoi_dung), "anh": anh or [], "chi_hoi": int(chi_hoi), "luc": time.time()})
        if tu_nguoi_dung:
            self.tv_dung.discard(ma_tv)
            if self.tam_dung:
                self.tam_dung = ""
                self.xoa_the_loai("tam_dung")
                for t in self.ds_tv():
                    if t["ma"] != ma_tv:
                        self.day(t["ma"])
                self.phan_viec()
        if day:
            self.day(ma_tv)

    def day(self, ma_tv: str):
        self._nen(self._day_mot, ma_tv)

    def day_tat_ca(self):
        for t in self.ds_tv():
            self.day(t["ma"])
        self.phan_viec()

    def _day_mot(self, ma_tv: str):
        self.cho_mo_ai.wait()
        if not self.db:
            return
        khoa = self._khoa_tv.setdefault(ma_tv, threading.Lock())
        with khoa:
            try:
                self._day_that(ma_tv)
            except Exception as e:  # không để một lỗi làm kẹt hàng đợi của cả nhóm
                self.loi_tv[ma_tv] = ("loi", f"Lỗi khi gửi việc: {e}")
                self.he_thong(f"Không gửi được việc cho {ma_tv}: {e}")
                self.phat_phan("doi")

    def _day_that(self, ma_tv: str):
        db = self.db
        t = self.tv(ma_tv)
        if not t or self.kn_dang_chay(ma_tv):
            return
        dong = db.nhieu("SELECT * FROM hang_doi WHERE thanh_vien=? AND ma_luot IS NULL ORDER BY id", (ma_tv,))
        if not dong:
            return
        uu_tien = next((r for r in dong if r["tu_nguoi_dung"]), dong[0])
        ma_viec = uu_tien["ma_viec"] if not t["la_truong_nhom"] else 0
        dong = [r for r in dong if r["ma_viec"] == ma_viec and r["chi_hoi"] == uu_tien["chi_hoi"]]  # câu hỏi đi riêng một lượt
        co_nd = any(r["tu_nguoi_dung"] for r in dong)
        if not co_nd and (self.tam_dung or ma_tv in self.tv_dung):
            return
        if ma_viec and not co_nd:
            v = self.viec(ma_viec)
            if not v or v["trang_thai"] in ("xong", "huy") or v["ket"]:
                db.chay("DELETE FROM hang_doi WHERE thanh_vien=? AND ma_viec=? AND ma_luot IS NULL", (ma_tv, ma_viec))
                return self._day_that(ma_tv)  # còn tin của việc khác thì gửi tiếp
        if t["ai_goc"] and self._nen_doi_lai(t, ma_viec):
            return self.doi_tam(t, t["ai_goc"], "đã có lượt trở lại")
        kl = self.khoa_luot_tv(t)
        sl = self.so_luot.lay(kl)
        if (self.so_luot.bi_chan(kl) or sl.get("tinh_tien")) and not self.xac_nhan_tien.get(kl) and self._tu_doi(t):
            return
        if sl.get("tinh_tien") and not self.xac_nhan_tien.get(kl):
            if not any(x["loai"] == "tinh_tien" and x.get("khoa") == kl for x in self.ds_the()):
                self.them_the("tinh_tien", {"khoa": kl, "ai": t["ai"], "chu": sl.get("chu", "")}, luu=False)
            return
        if not co_nd and self.so_luot.bi_chan(kl) and not self.xac_nhan_tien.get(kl):
            self._the_het_luot(kl, sl, chi=ma_tv)
            return
        duoc, phut = self.gioi_han.cho_phep(t["ai"])
        self.cho_gio.pop(ma_tv, None)
        if not duoc and not co_nd:  # giới hạn để chặn AI tự gọi nhau quá nhiều; người dùng nhắn thì luôn gửi
            self.cho_gio[ma_tv] = time.time() + phut * 60
            self.phat_phan("doi")
            khoa_bao = f"gh:{t['ai']}:{int(time.time() // 600)}"
            if khoa_bao not in self._da_bao:
                self._da_bao.add(khoa_bao)
                self.he_thong(f"{self.ten_ai(t['ai'])} đã dùng hết số lượt cho phép trong 60 phút. "
                              f"Việc của {t['ten']} sẽ tự gửi sau khoảng {phut} phút.")
            self._nen(self.day, ma_tv, sau=phut * 60)
            return
        if co_nd:
            self.dem_noi_bo = 0
        else:
            self.dem_noi_bo += 1
            if self.dem_noi_bo > self.cd["toi_da_luot_noi_bo"]:
                self.tam_dung = "noi_bo"
                if not any(x["loai"] == "tam_dung" for x in self.ds_the()):
                    self.them_the("tam_dung", {"ly_do": "noi_bo", "chu": self.ly_do_tam_dung() + ". Bạn xem rồi cho làm tiếp."},
                                  luu=False)
                return
        ph = db.mot("SELECT tong_token FROM phien WHERE thanh_vien=? AND ma_viec=?", (ma_tv, ma_viec))
        som = self.nen_som.pop((ma_tv, ma_viec), None)
        can_nen = bool(ph) and ph["tong_token"] > (self._nguong(t) if som is None else min(som, self._nguong(t)))
        try:
            kn = self._lay_kn(t, ma_viec, giu_phien=can_nen)
        except FileNotFoundError as e:
            self.loi_tv[ma_tv] = ("loi", f"Máy chưa cài {e}. Xem trang Tài khoản để tải về.")
            self.he_thong(f"Không mở được {t['ten']}: máy chưa cài {self.ten_ai(t['ai'])}. Vào trang Tài khoản để tải.")
            self.phat_phan("doi")
            return
        except Exception as e:
            self.loi_tv[ma_tv] = ("loi", f"Không mở được kết nối: {e}")
            self.he_thong(f"Không mở được kết nối cho {t['ten']}: {e}")
            self.phat_phan("doi")
            return
        self.loi_tv.pop(ma_tv, None)
        if can_nen and not kn.phien_moi:
            return self._gui_nen(kn, t)
        phan = []
        if kn.phien_moi:
            phan.append(self.brief_truong_nhom() if t["la_truong_nhom"] else self.brief_viec(self.viec(ma_viec), moi=True))
            kn.phien_moi = False
        if t["la_truong_nhom"]:
            nhac = self.xem_nhac("tn")
            if nhac:
                phan.append("Cập nhật từ app:\n" + "\n".join(f"- {x}" for x in nhac))
        else:
            nhac = self.xem_nhac(ma_viec)
            if nhac:
                phan.append("Nhắc từ app:\n" + "\n".join(f"- {x}" for x in nhac))
        phan += [r["noi_dung"] for r in dong]
        if uu_tien["chi_hoi"]:
            phan.append(loi_dan.CHI_HOI)
        anh = [str(self.thu_muc_anh() / x) for r in dong for x in r["anh"]]
        if anh:
            phan.append("Ảnh người dùng gửi kèm (nhắc tới đường dẫn này khi cần người khác trong đội xem):\n" + "\n".join(f"- {x}" for x in anh))
        ma_luot = secrets.token_hex(6)
        db.chay(f"UPDATE hang_doi SET ma_luot=? WHERE id IN ({','.join(str(r['id']) for r in dong)})", (ma_luot,))
        db.them("luot", {"ma": ma_luot, "ma_viec": ma_viec or None, "thanh_vien": ma_tv, "ai": t["ai"],
                         "bat_dau": time.time(), "trang_thai": "dang_chay"})
        if ma_viec:
            db.chay("UPDATE viec SET khoa_luot=? WHERE ma=?", (ma_luot, ma_viec))
        kn.luot_db, kn.co_nguoi_dung, kn.goi_cong_cu = ma_luot, co_nd, set()
        kn.bi_chan, kn.chi_hoi = [], bool(uu_tien["chi_hoi"])
        kn.so_nhac = len(nhac)  # lượt xong mới bỏ, lượt lỗi thì gửi lại
        kn.truoc = self.anh_truoc_luot(kn)
        kn.gui("\n\n---\n\n".join(phan), anh)
        self.phat_phan("doi")

    # ---------- nén ngữ cảnh: AI tự tóm tắt phiên cũ rồi mới mở phiên mới, dùng chung cho mọi AI ----------
    def _nguong(self, t: dict) -> int:
        return min(t["nguong_token"] or self.cd["nguong_token"], 1_000_000)

    def nen_som_truong_nhom(self):
        """Chuyển giai đoạn (kế hoạch vừa duyệt, giai đoạn vừa xong): trưởng nhóm đã dùng quá nửa ngưỡng thì nén luôn, bớt chuyện cũ."""
        t = self.truong_nhom()
        if t:
            self.nen_som[(t["ma"], 0)] = self._nguong(t) // 2

    def _gui_nen(self, kn, t: dict):
        """Tin đang chờ giữ nguyên trong hàng đợi, nén xong mới gửi."""
        self.dem_noi_bo = max(0, self.dem_noi_bo - 1)  # không tính là một lượt trao đổi
        ma_luot = secrets.token_hex(6)
        self.db.them("luot", {"ma": ma_luot, "ma_viec": kn.ma_viec or None, "thanh_vien": t["ma"], "ai": t["ai"],
                              "bat_dau": time.time(), "trang_thai": "dang_chay"})
        kn.luot_db, kn.co_nguoi_dung, kn.goi_cong_cu, kn.bi_chan, kn.chi_hoi = ma_luot, False, set(), [], False
        kn.so_nhac, kn.truoc, kn.nen = 0, {}, True
        self.ghi_hoat_dong(t["ma"], "Đang nén ngữ cảnh: tự tóm tắt để phiên mới làm tiếp", "dang_chay")
        kn.gui(loi_dan.NEN)
        self.phat_phan("doi")

    def _nen_xong(self, kn, kq: dict):
        """Lưu bản tóm tắt, bỏ phiên cũ. Nén hỏng thì phiên mới vẫn có bản bàn giao app tự ghi."""
        kn.nen = False
        t, chu = self.tv(kn.ma_tv), (kq["van_ban"] or "").strip()
        if not t or kq["bi_dung"]:
            return
        if kq["loi"] and phan_loai_loi(kq["loi"]) == "het_han_muc":  # giữ phiên, có lượt lại thì nén sau
            kl = self.khoa_luot(kn.ai, kn.mo_hinh)
            if self.so_luot.lay(kl).get("muc") != "do":
                self.so_luot.dat(kl, {"muc": "do", "chu": "Đã hết lượt", "trang_thai": "rejected", "mo_lai": 0, "dung": None, "tinh_tien": False})
            self._the_het_luot(kl, self.so_luot.lay(kl), chi=t["ma"])
            return self._tu_doi(t)
        duoc = not kq["loi"] and "## " in chu and not kn.phien_moi  # phien_moi: phiên cũ đã mất, bản tóm tắt là viết mò
        if duoc:
            loi_dan.ghi_nen(self.du_an["duong_dan"], f"viec-{kn.ma_viec}" if kn.ma_viec else "chat-truong_nhom", chu)
        cu = self.ngu_canh.pop(kn.ma_tv, 0)
        self.db.chay("DELETE FROM phien WHERE thanh_vien=? AND ma_viec=?", (kn.ma_tv, kn.ma_viec))
        self._dong_kn(kn)
        self.he_thong(f"{t['ten']} đã nén ngữ cảnh ({round(cu / 1000)}k token) thành bản tóm tắt, làm tiếp ở phiên mới." if duoc else
                      f"{t['ten']} đầy ngữ cảnh nhưng không tự tóm tắt được. Mở phiên mới kèm bản bàn giao.", ma_viec=kn.ma_viec or None)
        self.day(kn.ma_tv)

    # ---------- mở kết nối và phiên ----------
    def _ly_do_lam_moi(self, t: dict, ph: dict) -> str:
        """Ngữ cảnh quá dài hoặc nghỉ quá lâu thì mở phiên mới kèm bản bàn giao, kể cả khi kết nối còn mở."""
        nguong = self._nguong(t)
        nghi = 300 if self.so_luot.lay(self.khoa_luot_tv(t)).get("tinh_tien") else GIO_NGHI_PHIEN
        if ph["tong_token"] > nguong:
            return f"ngữ cảnh đã {round(ph['tong_token'] / 1000)}k token, vượt ngưỡng {round(nguong / 1000)}k"
        if time.time() - ph["luc_cuoi"] > nghi:
            return f"phiên nghỉ quá {nghi // 60} phút"
        return ""

    def _nang_model(self, t: dict, ma_viec: int) -> dict | None:
        """Model mạnh cho việc đã sửa 2 lần chưa hết lỗi. Chỉ việc đó dùng, nên việc xong là tự về model cũ."""
        v = self.viec(ma_viec) if ma_viec else None
        if not v or v["nang_model"] != 1:
            return None
        try:
            return manh_nhat(t["ai"], self.lenh_ds_mo_hinh({"ai": t["ai"]})["ds"], t["mo_hinh"] or "", t["muc_nghi"])
        except LoiDuAn:
            return None  # không hỏi được danh sách model: sửa tiếp bằng model đang dùng

    def _lay_kn(self, t: dict, ma_viec: int, giu_phien: bool = False):
        nang = self._nang_model(t, ma_viec)
        t = {**t, **(nang or {})}
        khoa = t["ma"] if not ma_viec else f"{t['ma']}:{ma_viec}"
        kn = self.kn.get(khoa)
        ph = self.db.mot("SELECT * FROM phien WHERE thanh_vien=? AND ma_viec=?", (t["ma"], ma_viec))
        tai_lieu = self.db.lay_cd("tai_lieu", [])
        con_dung = kn and (kn.mo_hinh, kn.muc_nghi, kn.tai_lieu) == (t["mo_hinh"] or "", t["muc_nghi"], tai_lieu)
        if kn and not kn.da_dung and con_dung and (giu_phien or not (ph and self._ly_do_lam_moi(t, ph))):
            return kn
        for k in list(self.kn.values()):  # mỗi người tối đa một tiến trình
            if k.ma_tv == t["ma"] and not k.ban:
                self._dong_kn(k)
        du_an = self.du_an["duong_dan"]
        if ma_viec:
            v = self.viec(ma_viec)
            if not v.get("thu_muc") or not Path(v["thu_muc"], ".git").exists():
                tm, nh = git_viec.tao_worktree(du_an, ma_viec, self.nhanh_chinh())
                self.db.sua("viec", "ma", ma_viec, {"thu_muc": tm, "nhanh": nh})
                v = self.viec(ma_viec)
            cwd = v["thu_muc"]
        else:
            cwd = du_an
        lenh = lenh_cho_ai(t["ai"], self.cd["lenh_ai"])
        doi = self.ds_tv()
        khong_mcp = t["ai"] == "antigravity"
        tl = {**t, "ky_nang": self.ky_nang_nap(t, v if ma_viec else None), "muc_dich": self.db.lay_cd("muc_dich", ""),
              "tai_lieu": tai_lieu, "ky_nang_rieng": kien_thuc.muc_luc_ky_nang_rieng(du_an, t["ma"])}
        tl_bam = {**tl, "ky_nang_rieng": ""}  # vừa tự ghi kỹ năng thì không phải mở phiên mới
        if t["la_truong_nhom"]:
            ld = loi_dan.loi_dan_truong_nhom(du_an, tl, doi, bool(self.db.lay_cd("truong_nhom_sua_code", False)), khong_mcp)
            bam = loi_dan.bam(loi_dan.loi_dan_truong_nhom(du_an, tl_bam, doi, False, khong_mcp))
        else:
            ld = loi_dan.loi_dan_nhan_vien(du_an, tl, doi, khong_mcp)
            bam = loi_dan.bam(loi_dan.loi_dan_nhan_vien(du_an, tl_bam, doi, khong_mcp))
        tk = self.db.lay_cd("tai_khoan_claude", "") if t["ai"] == "claude" else ""
        tiep, ly_do = None, ""
        if ph:
            if ph["ai"] != t["ai"]:
                ly_do = "đổi AI"
            elif ph["tai_khoan"] != tk:
                ly_do = "đổi tài khoản Claude"
            elif ph["mo_hinh"] != (t["mo_hinh"] or ""):
                ly_do = f"chuyển lên {self.ten_mo_hinh(t)} để sửa lỗi" if nang else "đổi model"
            elif ph["bam_loi_dan"] != bam:
                ly_do = "đổi lời dặn"
            else:
                ly_do = "" if giu_phien else self._ly_do_lam_moi(t, ph)
                tiep = None if ly_do else ph["ma_phien"]
            if ly_do:
                self.db.chay("DELETE FROM phien WHERE thanh_vien=? AND ma_viec=?", (t["ma"], ma_viec))
                self.he_thong(f"Mở phiên mới cho {t['ten']} kèm bản bàn giao ({ly_do}).", ma_viec=ma_viec or None)
        ma_rieng = secrets.token_urlsafe(18)
        mcp = {"command": _python_cho_mcp(), "args": [str(FILE_MCP)],
               "env": {"VP_URL": self.url_app, "VP_MA": ma_rieng, "VP_VAI": "truong_nhom" if t["la_truong_nhom"] else "nhan_vien",
                       "PYTHONIOENCODING": "utf-8"}}
        dl = Path(du_an) / THU_MUC_DU_LIEU
        kn = tao_ket_noi(khoa, t["ai"], lenh, cwd, ld, NgheDuAn(self), thu_muc_nk=dl / "luot", tiep_phien=tiep,
                         la_truong_nhom=bool(t["la_truong_nhom"]), mcp=mcp,
                         env_them=env_ai(DL_APP, t["ai"], tk),
                         mo_hinh=t["mo_hinh"] or "", muc_nghi=t["muc_nghi"], thu_muc_tam=dl / "tam")
        kn.tai_lieu, kn.trang_ok = tai_lieu, set()
        kn.nang = bool(nang)
        kn.ma_tv, kn.ma_viec, kn.ma_rieng, kn.loai = t["ma"], ma_viec, ma_rieng, "thuong"
        kn.bam, kn.tai_khoan, kn.phien_moi, kn.luot_db = bam, tk, tiep is None, ""
        kn.co_nguoi_dung, kn.goi_cong_cu, kn.truoc, kn.nen = False, set(), {}, False
        self.ma_kn[ma_rieng] = kn
        try:
            kn.start()
            self._con_mo()  # dự án vừa đóng trong lúc mở kết nối: tắt luôn
        except Exception:
            kn.tat_cung()
            self.ma_kn.pop(ma_rieng, None)
            raise
        self.kn[khoa] = kn
        if t["la_truong_nhom"] and t["ai"] == "antigravity" and self.db.lay_cd("truong_nhom_sua_code", False):
            kn.dat_che_do("default")
        return kn

    def _dong_kn(self, kn, cung: bool = False):
        self.kn.pop(kn.khoa, None)
        self.ma_kn.pop(getattr(kn, "ma_rieng", ""), None)
        threading.Thread(target=kn.tat_cung if cung else kn.dong, daemon=True).start()

    def dong_ket_noi_tv(self, ma_tv: str):
        for k in list(self.kn.values()):
            if k.ma_tv == ma_tv:
                self._dong_kn(k, cung=True)

    def dong_ket_noi_viec(self, ma_viec: int, cho: int = 0):
        """cho > 0: đợi lượt đang chạy kết thúc (tối đa chừng đó giây) để khỏi mất câu trả lời,
        rồi đợi tiến trình tắt hẳn (cần trước khi xóa thư mục của việc trên Windows)."""
        for k in list(self.kn.values()):
            if k.ma_viec == ma_viec and k.loai == "thuong":
                if cho:
                    het = time.time() + cho
                    while (k.ban or k.dang_ghi) and time.time() < het:
                        time.sleep(0.1)
                    if k.ban and k.luot_db:  # AI không chịu dừng: tắt hẳn, đừng để lượt treo ở "đang chạy"
                        self.db.sua("luot", "ma", k.luot_db, {"ket_thuc": time.time(), "trang_thai": "dung"})
                    self.kn.pop(k.khoa, None)
                    self.ma_kn.pop(getattr(k, "ma_rieng", ""), None)
                    k.dong()
                else:
                    self._dong_kn(k)

    def tat_moi_ket_noi(self):
        tro_ly = {m: k for m, k in self.ma_kn.items() if k.loai == "tro_ly"}  # trợ lý không thuộc dự án: tắt riêng khi tắt app
        for k in {*self.kn.values(), *self.ma_kn.values()} - set(tro_ly.values()):  # ma_kn có cả lượt riêng (rà độc lập, bài thử)
            k.tat_cung()
            if k.loai == "mot_luot":
                k.xong_su_kien.set()
        self.kn, self.ma_kn = {}, tro_ly
        for o in list(self._cho_quyen.values()):
            o["kq"] = ("tu_choi", "App đang tắt.")
            o["su_kien"].set()

    def doi_ai_tv(self, ma_tv: str, ai: str, ly_do: str = ""):
        """Đổi AI ngồi ghế này: tắt kết nối, phiên mới kèm bàn giao; việc đang dở giữ lại và gửi sau."""
        self.dong_ket_noi_tv(ma_tv)
        if self.db:
            self.db.chay("UPDATE hang_doi SET ma_luot=NULL WHERE thanh_vien=?", (ma_tv,))
            self.db.chay("DELETE FROM phien WHERE thanh_vien=?", (ma_tv,))
            self.db.chay("UPDATE luot SET trang_thai='dung', ket_thuc=? WHERE thanh_vien=? AND trang_thai='dang_chay'", (time.time(), ma_tv))
            self.db.chay("UPDATE viec SET khoa_luot=NULL WHERE nguoi=?", (ma_tv,))
        t = self.tv(ma_tv)
        self.loi_tv.pop(ma_tv, None)
        if t:
            self.he_thong(f"{t['ten']} giờ dùng {self.ten_ai(ai)}{f' ({ly_do})' if ly_do else ''}. Phiên mới sẽ đọc bản bàn giao rồi làm tiếp.")
        self.day(ma_tv)

    @staticmethod
    def ten_ai(ai: str) -> str:
        return {"claude": "Claude", "antigravity": "Antigravity", "codex": "Codex", "deepseek": "DeepSeek"}.get(ai, ai)

    # ---------- sự kiện từ kết nối ----------
    def kn_phien(self, kn, ma: str):
        if getattr(kn, "loai", "") != "thuong" or not ma or not self.db:
            return
        cu = self.db.mot("SELECT tong_token, dem_truoc, luc_cuoi FROM phien WHERE thanh_vien=? AND ma_viec=?", (kn.ma_tv, kn.ma_viec))
        self.db.chay("INSERT OR REPLACE INTO phien VALUES (?,?,?,?,?,?,?,?,?,?)",
                     (kn.ma_tv, kn.ma_viec, kn.ai, ma, kn.tai_khoan, kn.mo_hinh, kn.bam,
                      cu["tong_token"] if cu else 0, cu["dem_truoc"] if cu else 0,
                      cu["luc_cuoi"] if cu else time.time()))  # Claude báo phiên ở đầu mỗi lượt: giữ mốc cuối lượt trước

    def kn_mat_phien(self, kn, im_lang: bool = False):
        if self.db and getattr(kn, "loai", "") == "thuong":
            self.db.chay("DELETE FROM phien WHERE thanh_vien=? AND ma_viec=?", (kn.ma_tv, kn.ma_viec))
        kn.phien_moi = True
        if im_lang or getattr(kn, "loai", "") != "thuong":
            return
        # Claude: phiên cũ không còn. Mở lại phiên mới, gửi lại các tin đang gửi kèm bản giao việc đầy đủ.
        self.he_thong("Phiên cũ không còn, mở phiên mới kèm bản bàn giao.", ma_viec=kn.ma_viec or None)
        if kn.luot_db:
            self.db.chay("UPDATE hang_doi SET ma_luot=NULL WHERE ma_luot=?", (kn.luot_db,))
            self.db.chay("DELETE FROM luot WHERE ma=?", (kn.luot_db,))
        kn.ban = False
        self._dong_kn(kn, cung=True)
        self.day(kn.ma_tv)

    def kn_che_do(self, kn, che_do: str):
        if getattr(kn, "loai", "") == "thuong" and kn.la_truong_nhom:
            self.ghi_hoat_dong(kn.ma_tv, "Đang lập kế hoạch" if "plan" in che_do else "Đã sang chế độ làm việc", "xong")
            self.phat_phan("doi")

    def kn_ngu_canh(self, kn, so: int):
        if self.ngu_canh.get(kn.ma_tv) != so:
            self.ngu_canh[kn.ma_tv] = so
            self.phat_phan("doi")

    def kn_hoat_dong(self, kn, chu, loai, doc=None, sua=None):
        if getattr(kn, "loai", "") == "mot_luot":
            return
        if chu:
            self.ghi_hoat_dong(kn.ma_tv, chu, loai or "dang_chay")
            self.moc_giua_luot(kn)
        if (doc or sua) and kn.ma_viec and self.db:
            v = self.viec(kn.ma_viec)
            if v and v.get("thu_muc"):
                duong = doc or sua
                p = Path(duong) if os.path.isabs(duong) else Path(v["thu_muc"]) / duong
                if trong(str(p), v["thu_muc"]):
                    rel = os.path.relpath(p, v["thu_muc"]).replace("\\", "/")
                    cot = "tep_doc" if doc else "tep_doi"
                    ds = v[cot] or []
                    if rel not in ds:
                        self.db.sua("viec", "ma", kn.ma_viec, {cot: (ds + [rel])[-200:]})

    def kn_gioi_han(self, kn, info: dict):
        if kn.ai == "deepseek":  # không có hạn mức theo gói, chỉ có số dư
            return
        d = tu_codex(info) if kn.ai == "codex" else tu_su_kien_claude(info)
        if d["muc"] == "xam":
            return
        if getattr(kn, "nang", False) and d["muc"] == "do" and not d.get("tinh_tien"):
            return  # có thể chỉ là hạn mức riêng của model mạnh: đừng coi là cả AI hết lượt, kn_xong sẽ về model cũ
        kl = self.khoa_luot(kn.ai)
        cu = self.so_luot.lay(kl)
        self.so_luot.dat(kl, d)
        self._muc_doi(kl, cu, d)
        if d.get("tinh_tien") and not cu.get("tinh_tien"):
            self.he_thong("Tài khoản Claude đang dùng lượt mua thêm: chạy tiếp có thể bị tính tiền. App sẽ hỏi bạn trước mỗi lần chạy.")
        self.phat_phan("doi")

    # ---------- gần hết, hết lượt và AI dự phòng (mục 9) ----------
    def _muc_doi(self, khoa: str, cu: dict, moi: dict):
        """Số hạn mức vừa cập nhật: sang mức khác thì thay thẻ cũ."""
        if moi["muc"] == cu.get("muc"):
            return
        self.xoa_the_loai("het_luot", khoa=khoa)
        if moi["muc"] in ("vang", "do"):
            self._the_het_luot(khoa, moi)
        else:
            self.giu_ai = {x for x in self.giu_ai if x[1] != khoa}

    def _the_het_luot(self, khoa: str, d: dict, chi: str = ""):
        """Mỗi người đang dùng hạn mức này một thẻ. Hết hẳn mà có dự phòng thì app tự đổi, không cần hỏi."""
        het = d.get("muc") == "do"
        for t in self.ds_tv():
            if self.khoa_luot_tv(t) != khoa or (chi and t["ma"] != chi) or (t["ma"], khoa, het) in self.giu_ai or \
                    (het and self._ai_thay(t)) or \
                    any(x["loai"] == "het_luot" and x.get("nguoi") == t["ma"] for x in self.ds_the()):
                continue
            self.them_the("het_luot", {"nguoi": t["ma"], "ai": t["ai"], "khoa": khoa, "het": het, "doi_sang": self.doi_sang(t),
                "chu": f"{t['ten']}: {' '.join(x for x in (self.ten_ai(t['ai']), NHOM_AGY.get(khoa)) if x)} " + ("đã hết lượt" if het else "sắp hết lượt") + (
                    f", mở lại lúc {d['chu'].split('lúc ')[-1]}" if "lúc" in d.get("chu", "") else "") + (
                    ". AI dự phòng cũng không dùng được." if het and t["ai_du_phong"] else
                    ". Chưa chọn AI dự phòng." if het else "")}, luu=False)

    def _ai_dung_duoc(self, ai: str, mo_hinh: str = "") -> bool:
        kl = self.khoa_luot(ai, mo_hinh)
        if ai == "deepseek" and not deepseek.co_khoa(DL_APP):
            return False
        if ai not in self.ai_dung() or self.so_luot.bi_chan(kl) or self.so_luot.lay(kl).get("tinh_tien"):
            return False
        try:
            return bool(lenh_cho_ai(ai, self.cd["lenh_ai"]))
        except FileNotFoundError:
            return False

    def _ai_thay(self, t: dict) -> str:
        """AI dự phòng người dùng đã chọn (hoặc AI ban đầu, nếu đang ngồi bằng dự phòng) còn dùng được."""
        return next((a for a in (t["ai_du_phong"], t["ai_goc"]) if a and a != t["ai"] and
                     self._ai_dung_duoc(a, t["mo_hinh_goc"] if a == t["ai_goc"] else "")), "")

    def doi_sang(self, t: dict) -> list[str]:
        """Các AI cho nút đổi nhỏ trên ô: khi gần hết, hết lượt, hoặc khi đang tạm dùng AI khác."""
        if self.so_luot.lay(self.khoa_luot_tv(t)).get("muc") in ("vang", "do"):
            chon = self._ai_thay(t)
            return [chon] if chon else [a for a in self.ai_dung() if a != t["ai"] and self._ai_dung_duoc(a)]
        return [t["ai_goc"]] if t["ai_goc"] and self._ai_dung_duoc(t["ai_goc"], t["mo_hinh_goc"]) else []

    def _nen_doi_lai(self, t: dict, ma_viec: int) -> bool:
        """AI ban đầu có lượt lại: chỉ quay về khi sang việc mới (trưởng nhóm: khi không còn việc nào mở)."""
        goc, mh = t["ai_goc"], t["mo_hinh_goc"]
        if not self._ai_dung_duoc(goc, mh) or self.so_luot.lay(self.khoa_luot(goc, mh)).get("muc") == "vang":
            return False
        if t["la_truong_nhom"]:
            return not self.db.mot("SELECT 1 AS c FROM viec WHERE trang_thai NOT IN ('xong','huy')")
        return not self.db.mot("SELECT 1 AS c FROM luot WHERE ma_viec=?", (ma_viec,))

    def _tu_doi(self, t: dict) -> bool:
        ai = self._ai_thay(t)
        if ai:
            self.doi_tam(t, ai, f"{self.ten_ai(t['ai'])} đã hết lượt")
        return bool(ai)

    def doi_tam(self, t: dict, ai: str, ly_do: str):
        """Đổi sang AI khác hãng nhưng nhớ AI ban đầu để quay về."""
        goc = t["ai_goc"] or t["ai"]
        ve = ai == goc
        self.db.sua("thanh_vien", "ma", t["ma"], {
            "ai": ai, "ai_goc": "" if ve else goc, "mo_hinh": t["mo_hinh_goc"] if ve else "",
            "mo_hinh_goc": "" if ve else (t["mo_hinh_goc"] if t["ai_goc"] else t["mo_hinh"]),
            "muc_nghi": t["muc_nghi_goc"] if ve else "",
            "muc_nghi_goc": "" if ve else (t["muc_nghi_goc"] if t["ai_goc"] else t["muc_nghi"])})
        self.xoa_the_loai("het_luot", nguoi=t["ma"])
        self.doi_ai_tv(t["ma"], ai, ly_do)
        self.phat_phan("doi")

    def lenh_doi_nhanh(self, d):
        self.can_du_an()
        t = self.tv(d.get("ma", ""))
        if not t or d.get("ai") == t["ai"]:
            raise LoiDuAn("Người này không cần đổi.")
        self.doi_tam(t, self._kiem_ai(d.get("ai", "")), "bạn chọn")

    def kn_thoat(self, kn, loi: str):
        if getattr(kn, "loai", "") == "mot_luot":
            kn.ket_qua = kn.ket_qua or {"loi": loi}
            kn.xong_su_kien.set()
            return
        if self.kn.get(kn.khoa) is kn:
            self.kn.pop(kn.khoa, None)
        self.ma_kn.pop(getattr(kn, "ma_rieng", ""), None)
        if self.db and kn.luot_db:
            self.db.chay("UPDATE hang_doi SET ma_luot=NULL WHERE ma_luot=?", (kn.luot_db,))
        t = self.tv(kn.ma_tv) if self.db else None
        if t:
            self.loi_tv[kn.ma_tv] = ("mat_ket_noi", "Kết nối đã ngắt. Bấm “Kết nối lại” trong khung chat.")
            self.he_thong(f"Kết nối của {t['ten']} đã ngắt: {loi[:300]}")
            self.phat_phan("doi")

    def kn_xong(self, kn, kq: dict):
        if getattr(kn, "loai", "") == "mot_luot":
            kn.ket_qua = kq
            kn.xong_su_kien.set()
            return
        if not self.db:
            return
        db = self.db
        t = self.tv(kn.ma_tv)
        u = kq["usage"]
        tong = (u.get("moi") or 0) + (u.get("dem_doc") or 0) + (u.get("dem_tao") or 0)
        db.sua("luot", "ma", kn.luot_db, {"ket_thuc": time.time(), "token": tong + (u.get("ra") or 0),
                                          "trang_thai": "dung" if kq["bi_dung"] else ("loi" if kq["loi"] else "xong"),
                                          "tom_tat": (kq["van_ban"] or kq["loi"] or "")[:300]})
        if kn.ma_viec:
            db.chay("UPDATE viec SET khoa_luot=NULL WHERE ma=? AND khoa_luot=?", (kn.ma_viec, kn.luot_db))
        if kq["loi"]:
            db.chay("UPDATE hang_doi SET ma_luot=NULL WHERE ma_luot=?", (kn.luot_db,))
        else:
            db.chay("DELETE FROM hang_doi WHERE ma_luot=?", (kn.luot_db,))
            if kn.so_nhac:
                self.bo_nhac("tn" if t and t["la_truong_nhom"] else kn.ma_viec, kn.so_nhac)
        if kn.nen:
            self._nen_xong(kn, kq)
            return self.phat_phan("doi", "viec")
        # token, ngữ cảnh, bộ nhớ đệm nguội
        ph = db.mot("SELECT * FROM phien WHERE thanh_vien=? AND ma_viec=?", (kn.ma_tv, kn.ma_viec))
        ngu = u.get("ngu_canh")
        if ngu:
            self.ngu_canh[kn.ma_tv] = ngu
            if ph:
                nguoi = ""
                if u.get("co_dem") and ph["dem_truoc"] and (u.get("dem_dau") or 0) < ph["dem_truoc"] / 2:
                    nghi_phut = (time.time() - ph["luc_cuoi"]) / 60
                    nguoi = "nghỉ quá lâu" if nghi_phut > 5 else "vừa đổi chế độ hoặc lời dặn"
                self.dem_nguoi[kn.ma_tv] = nguoi
                db.chay("UPDATE phien SET tong_token=?, dem_truoc=?, luc_cuoi=? WHERE thanh_vien=? AND ma_viec=?",
                        (ngu, ngu, time.time(), kn.ma_tv, kn.ma_viec))
        elif ph:
            db.chay("UPDATE phien SET luc_cuoi=? WHERE thanh_vien=? AND ma_viec=?", (time.time(), kn.ma_tv, kn.ma_viec))
        if tong:
            moi = f"{u.get('moi', 0):,} mới + {u.get('dem_doc', 0):,} từ bộ nhớ đệm, {u.get('ra', 0):,} trả ra".replace(",", ".")
            self.ghi_hoat_dong(kn.ma_tv, f"Token lượt này: {moi}", "xong")
        for x in kq["tu_choi"]:
            self.ghi_hoat_dong(kn.ma_tv, f"Bị từ chối: {x}", "loi")
        # công cụ gọi bằng khối chữ dự phòng (agy chưa nhận MCP)
        van_ban = kq["van_ban"] or ""
        loi_cong_cu = []
        for m in KHOI_DU_PHONG.finditer(van_ban):
            try:
                d = json.loads(m.group(1))
                kq_cc = self.goi_cong_cu(kn, str(d.get("cong_cu", "")), d.get("tham_so") or {})
                if kq_cc.get("loi"):
                    loi_cong_cu.append(f"{d.get('cong_cu')}: {kq_cc['text']}")
            except ValueError:
                loi_cong_cu.append("Khối VANPHONG không phải JSON hợp lệ.")
        van_ban = KHOI_DU_PHONG.sub("", van_ban).strip()
        if van_ban and t:
            if t["la_truong_nhom"]:
                self.them_tin("tin", t["ma"], van_ban, den="nguoi_dung")
            else:
                v = self.viec(kn.ma_viec)
                den = "nguoi_dung" if kn.co_nguoi_dung or (v and v["giao_thang"]) else ""
                self.them_tin("tin", t["ma"], van_ban, den=den, ma_viec=kn.ma_viec or None)
        if t and kn.ma_viec:
            self.luu_tien_do(t["ma"], kn.ma_viec, van_ban)
        if kq["loi"] and t and kn.nang:  # gói không có hoặc hết lượt riêng của model mạnh: không để việc dừng
            db.sua("viec", "ma", kn.ma_viec, {"nang_model": 2})
            self.he_thong(f"{t['ten']} không chạy được model mạnh hơn ({kq['loi'][:200]}). Sửa tiếp bằng model cũ.", ma_viec=kn.ma_viec)
            self.phat_phan("doi", "viec")
            self.day(kn.ma_tv)
            return
        if kq["loi"] and t:
            loai = phan_loai_loi(kq["loi"])
            if loai == "het_han_muc":
                kl = self.khoa_luot(kn.ai, kn.mo_hinh)  # model lúc chạy, phòng khi người dùng vừa đổi
                if self.so_luot.lay(kl).get("muc") != "do":
                    self.xoa_the_loai("het_luot", khoa=kl)
                    self.so_luot.dat(kl, {"muc": "do", "chu": "Đã hết lượt", "trang_thai": "rejected", "mo_lai": 0,
                                          "dung": None, "tinh_tien": False})
                self._the_het_luot(kl, self.so_luot.lay(kl), chi=t["ma"])
            self.loi_tv[t["ma"]] = ("loi", f"Lượt vừa rồi lỗi: {kq['loi'][:200]}")
            self.he_thong(f"{t['ten']} gặp lỗi: {kq['loi'][:400]}", ma_viec=kn.ma_viec or None)
        if loi_cong_cu and t:
            self.xep_hang(t["ma"], kn.ma_viec, "App báo lỗi khi chạy công cụ:\n" + "\n".join(loi_cong_cu), day=False)
        if t and not kq["loi"] and not kq["bi_dung"]:
            self._noi_luot_bi_chan(kn)
        if t and t["ai"] == "antigravity":
            self.kiem_sau_agy(kn)
            self._hoi_lai("antigravity", 15)
        if t and t["la_truong_nhom"]:
            self.cap_nhat_ban_giao_chat(van_ban)
            if not kq["loi"] and not kq["bi_dung"]:
                self.dong_viec_thu()
                self.nhac_ra_soat()
                self.kd_xet_hoi()
                self.kd_sau_luot()
        elif t and kn.ma_viec and not kq["loi"]:
            self.sau_luot_nhan_vien(kn, kq)
        self.phat_phan("doi", "viec")
        if not kq["loi"]:
            self.day(kn.ma_tv)
        elif t and phan_loai_loi(kq["loi"]) == "het_han_muc":
            self._tu_doi(t)
        self.phan_viec()

    def _noi_luot_bi_chan(self, kn):
        """agy bị từ chối một lệnh là kết thúc luôn lượt, không nói gì. App báo lý do rồi cho làm tiếp, tối đa 3 lượt liền."""
        khoa, chan = (kn.ma_tv, kn.ma_viec), getattr(kn, "bi_chan", [])
        self.dem_bi_chan[khoa] = n = self.dem_bi_chan.get(khoa, 0) + 1 if chan else 0
        if 0 < n <= 3:
            self.dem_noi_bo = max(0, self.dem_noi_bo - 1)  # vẫn là lượt cũ, không tính thêm vào giới hạn tự gọi nhau
            self.xep_hang(kn.ma_tv, kn.ma_viec, "Lượt trước dừng giữa chừng vì app không cho làm việc này:\n" + "\n".join(f"- {x}" for x in chan)
                          + "\nKhông thử lại y như vậy. Làm tiếp phần đang dở bằng cách khác.", day=False, chi_hoi=getattr(kn, "chi_hoi", False))

    def _hoi_agy_usage(self) -> bool:
        try:
            lenh = lenh_cho_ai("antigravity", self.cd["lenh_ai"])
        except FileNotFoundError:
            return False
        for ts in (["usage"], ["usage", "--json"]):
            ma, ra = chay_lenh(lenh + ts, thoi_gian=20)
            if ma == 0 and ra.strip():
                ds = tu_agy_usage(ra)
                for kl, d in ds.items():
                    cu = self.so_luot.lay(kl)
                    self.so_luot.dat(kl, d)
                    self._muc_doi(kl, cu, d)
                self.phat_phan("doi")
                return bool(ds)
        return False

    def _hoi_claude_usage(self) -> bool:
        kl = self.khoa_luot("claude")
        try:
            tra = hoi_claude(lenh_cho_ai("claude", self.cd["lenh_ai"]),
                             env_ai(DL_APP, "claude", self.db.lay_cd("tai_khoan_claude", "")))
        except FileNotFoundError:
            return False
        cu = self.so_luot.lay(kl)
        moi = tu_claude_usage(tra, cu)
        if moi["muc"] == "xam":
            return False
        self.so_luot.dat(kl, moi)
        self._muc_doi(kl, cu, moi)
        self.phat_phan("doi")
        return True

    def lenh_ds_mo_hinh(self, d):
        """Danh sách model để chọn. Nhớ tới khi tắt app; hỏi không được thì lần sau hỏi lại."""
        ai = self._kiem_ai(d.get("ai", ""))  # trợ lý hỏi được khi chưa mở dự án, dùng tài khoản mặc định
        tk = self.db.lay_cd("tai_khoan_claude", "") if ai == "claude" and self.db and not d.get("tro_ly") else ""
        if not self.ds_mh.get((ai, tk)):
            try:
                ds = ds_mo_hinh(ai, lenh_cho_ai(ai, self.cd["lenh_ai"]), env_ai(DL_APP, ai, tk))
            except (OSError, LoiRPC):
                ds = []
            if not ds:
                raise LoiDuAn(f"Chưa lấy được danh sách model của {self.ten_ai(ai)}. Kiểm tra đã đăng nhập chưa rồi mở lại.")
            self.ds_mh[ai, tk] = ds
            self.phat_phan("doi")
        return {"ds": self.ds_mh[ai, tk]}

    def ten_mo_hinh(self, t: dict) -> str:
        """"Opus 5.5 · Cao"; trống khi để mặc định."""
        ten = next((m["ten"] for (ai, _), ds in list(self.ds_mh.items()) if ai == t["ai"] for m in ds if m["ma"] == t["mo_hinh"]),
                   t["mo_hinh"] or "")
        return " · ".join(x for x in (ten, MUC_NGHI.get(t["muc_nghi"])) if x)

    def _hoi_codex(self) -> bool:
        kc = next((k for k in list(self.kn.values()) if k.ai == "codex"), None)
        return bool(kc and kc.hoi_han_muc())

    def _hoi_deepseek(self) -> bool:
        try:
            moi = deepseek.so_du(goc=DL_APP)
        except LoiDuAn:
            return False
        cu = self.so_luot.lay("deepseek")
        self.so_luot.dat("deepseek", moi)
        self._muc_doi("deepseek", cu, moi)
        self.phat_phan("doi")
        return True

    def _hoi_lai(self, ai: str, cach: float):
        if time.time() - self._luc_hoi.get(ai, 0) >= cach:
            self._luc_hoi[ai] = time.time()
            self._nen({"claude": self._hoi_claude_usage, "antigravity": self._hoi_agy_usage, "codex": self._hoi_codex, "deepseek": self._hoi_deepseek}[ai])

    def lenh_lam_moi_han_muc(self, d):
        """Giao diện gọi mỗi phút khi cửa sổ đang hiện: người dùng có thể đang dùng AI đó ở ngoài app. Không tốn lượt."""
        self.can_du_an()
        for ai in {t["ai"] for t in self.ds_tv()}:
            self._hoi_lai(ai, 50)

    def hoi_so_het_han(self):
        """Mở dự án mà số lưu lần trước đã qua giờ mở lại: hỏi lại một lần, không tốn lượt (Codex chỉ hỏi được khi đang kết nối)."""
        for ai, hoi in (("claude", self._hoi_claude_usage), ("antigravity", self._hoi_agy_usage)):
            if any(c["dung"] is None for t in self.ds_tv() if t["ai"] == ai for c in self.luot_cua(ai, t["mo_hinh"] or "")["cua_so"]):
                self._nen(hoi)

    def lenh_xem_han_muc(self, d):
        """Bảng "Xem tất cả": hỏi lại hạn mức và các phần của ngữ cảnh. Không gửi tin cho AI nên không tốn lượt."""
        t = self.tv(d.get("ma", ""))
        if not t:
            raise LoiDuAn("Không tìm thấy thành viên này.")
        kn = next((k for k in list(self.kn.values()) if k.ma_tv == t["ma"] and k.ai == t["ai"]), None)
        if t["ai"] == "claude":
            duoc = self._hoi_claude_usage()
        elif t["ai"] == "codex":  # chỉ hỏi được khi Codex đang kết nối
            duoc = self._hoi_codex()
        elif t["ai"] == "deepseek":
            duoc = self._hoi_deepseek()
        else:
            self._luc_hoi["antigravity"] = time.time()
            duoc = self._hoi_agy_usage()
        nc = kn.xem_ngu_canh() if kn and t["ai"] in ("claude", "deepseek") else None
        phan = [{"ten": PHAN_NGU_CANH.get(x.get("id"), x.get("name", "")), "so": x.get("tokens") or 0}
                for x in (nc or {}).get("categories") or [] if x.get("kind") == "used"]
        return {"cap_nhat": duoc, "phan": sorted(phan, key=lambda x: -x["so"])}

    # ---------- ảnh chụp trước lượt (không tiến triển, agy ghi ra dự án chính) ----------
    def anh_truoc_luot(self, kn) -> dict:
        d = {}
        if kn.ai == "antigravity" and self.du_an:
            d["chinh"] = git_viec.trang_thai_sach(self.du_an["duong_dan"])
        if kn.ma_viec:
            v = self.viec(kn.ma_viec)
            if v and v.get("thu_muc"):
                d["tep"] = sorted(git_viec.tep_dang_sua(v["thu_muc"]))
                d["head"] = chay_lenh(["git", "rev-parse", "HEAD"], cwd=v["thu_muc"])[1]
                d["trang_thai"] = v["trang_thai"]
                d["da_lam"] = loi_dan.doc_ban_giao(self.du_an["duong_dan"], f"viec-{kn.ma_viec}")["Việc đã làm gần nhất"]
        return d

    def kiem_sau_agy(self, kn):
        """agy sửa tệp không xin quyền: kiểm dự án chính sau mỗi lượt (thư mục riêng là hàng rào)."""
        if kn.la_truong_nhom and self.db.lay_cd("truong_nhom_sua_code", False):
            return
        truoc = (kn.truoc or {}).get("chinh")
        if truoc is None:
            return
        sau = git_viec.trang_thai_sach(self.du_an["duong_dan"])
        moi = sorted(set(sau.splitlines()) - set(truoc.splitlines()))
        if moi:
            t = self.tv(kn.ma_tv)
            self.he_thong(f"⚠ {t['ten'] if t else kn.ma_tv} (Antigravity) vừa làm đổi tệp ở dự án chính, ngoài thư mục của việc: "
                          + ", ".join(x[3:] for x in moi[:10]) + ". Bạn kiểm tra lại các tệp này.")

    # ---------- xin quyền ----------
    def xu_ly_xin_quyen(self, ma_rieng: str, ten: str, dau_vao: dict) -> dict:
        kn = self.ma_kn.get(ma_rieng)
        if not kn:
            return {"cho_phep": False, "ly_do": "Kết nối không hợp lệ."}
        quyet = self._tl_quyen if kn.loai == "tro_ly" else self._quyet_quyen
        dap, ly_do = quyet(kn, {"loai": "claude", "ten": ten, "dau_vao": dau_vao or {}})
        return {"cho_phep": dap in ("cho_phep", "luon"), "ly_do": ly_do}

    def kn_xin_quyen(self, kn, yc: dict):
        dap, ly_do = self._quyet_quyen(kn, yc)
        if dap == "tu_choi" and kn.ai == "antigravity" and hasattr(kn, "bi_chan"):
            kn.bi_chan.append(f"{yc.get('ngan', '')} {str(yc.get('chi_tiet') or '')[:300]}".strip() + f" (lý do: {ly_do or 'không rõ'})")
        return dap, ly_do

    def _tim_trong_du_an(self, tc: dict) -> bool:
        """Lần gọi công cụ tìm kiếm chỉ đọc, và mọi đường dẫn trong đó đều nằm trong dự án."""
        ri = tc.get("rawInput") if isinstance(tc.get("rawInput"), dict) else {}
        if not AGY_TIM.fullmatch(str(tc.get("name") or "")) or not os.path.isabs(str(ri.get("cwd") or "")):
            return False

        def on(x, khoa="", loai=""):
            if isinstance(x, dict):
                return all(on(v, k, str(x.get("type") or "")) for k, v in x.items())
            if isinstance(x, list):
                return all(on(v, khoa, loai) for v in x)
            if not isinstance(x, str) or khoa in ("type", "toolSummary") or (khoa == "pattern" and loai not in ("glob", "git")):
                return True
            if khoa == "pattern" and loai == "git":
                return not re.search(r"--no-index|\.\.[\\/]|(?:^|[\s\"'=:])(?:[A-Za-z]:|~|[\\/])", x)
            return trong(os.path.join(ri["cwd"], x), self.du_an["duong_dan"])
        return on(ri)

    def _quyet_quyen(self, kn, yc: dict) -> tuple[str, str]:
        if getattr(kn, "nen", False):
            return "tu_choi", "Đang nén ngữ cảnh: chỉ viết bản tóm tắt, không dùng công cụ."
        # ACP đọc, sửa tệp: xét từng đường dẫn bằng cùng luật với Claude
        if yc["loai"] == "acp" and yc.get("kind") in ("edit", "delete", "move", "read"):
            for d in duong_acp(yc.get("tc") or {}):
                dap, ly_do = self._quyet_quyen(kn, {"loai": "claude", "ten": "Read" if yc["kind"] == "read" else "Write",
                                                    "dau_vao": {"file_path": d}})
                if dap == "tu_choi":
                    return dap, ly_do
            if duong_acp(yc.get("tc") or {}):
                return "cho_phep", ""
        if yc["loai"] == "acp" and self._tim_trong_du_an(yc.get("tc") or {}):
            return "cho_phep", ""
        if getattr(kn, "chinh_sach", None):
            return kn.chinh_sach(yc)
        t = self.tv(kn.ma_tv)
        if not t:
            return "tu_choi", "Người này không còn trong đội."
        ten, dv = yc.get("ten", ""), yc.get("dau_vao") or {}
        luon = self.luon.setdefault(t["ma"], set())
        if yc["loai"] == "claude":
            if ten == "mcp__vanphong__doc_tai_lieu":
                return self._xin_mo_trang(kn, t, dv)
            if ten.startswith("mcp__vanphong__"):
                return "cho_phep", ""
            if ten == "ExitPlanMode":
                if self.ke_hoach_da_duyet():  # đã duyệt một lần: kết nối mở lại không hỏi nữa
                    return "cho_phep", ""
                return self._hoi_the(kn, t, {"loai": "duyet_ke_hoach", "ngan": f"{t['ten']} trình kế hoạch",
                                             "chi_tiet": str(dv.get("plan") or "")[:20000]},
                                     tu_choi="Người dùng chưa duyệt kế hoạch. Hãy hỏi lại người dùng hoặc sửa kế hoạch.")
            duong = str(dv.get("file_path") or dv.get("notebook_path") or dv.get("path") or "")
            tuyet_doi = duong if (not duong or os.path.isabs(duong)) else os.path.join(kn.cwd, duong)
            du_an = self.du_an["duong_dan"]
            tai_lieu = [x["nguon"] for x in self.db.lay_cd("tai_lieu", [])]
            if ten in CONG_CU_DOC:
                kho = kien_thuc.kho_rieng(du_an, t["ma"])
                if trong(tuyet_doi, str(kho.parent)) and not trong(tuyet_doi, str(kho)):
                    return "tu_choi", "Đây là kho kỹ năng riêng của người khác. Bạn chỉ dùng kho của mình."
                duoc = [kn.cwd, str(kho), str(Path(du_an) / THU_MUC_DU_LIEU / "bo-nho"), str(self.thu_muc_anh()), *(x for x in tai_lieu if not la_link(x))]
                if not duong or any(trong(tuyet_doi, x) for x in duoc):
                    return "cho_phep", ""
                return "tu_choi", "Chỉ đọc trong thư mục làm việc của bạn, thư mục bộ nhớ và tài liệu tham khảo của dự án."
            if ten in CONG_CU_SUA:
                if dung_git(tuyet_doi):
                    return "tu_choi", "Không được sửa thư mục .git."
                if t["la_truong_nhom"]:
                    if getattr(kn, "chi_hoi", False):
                        return "tu_choi", CHAN_HOI
                    if not self.db.lay_cd("truong_nhom_sua_code", False):
                        return "tu_choi", "Trưởng nhóm chưa được sửa code. Hãy giao việc này cho nhân viên bằng giao_viec."
                    if not trong(tuyet_doi, du_an) or trong(tuyet_doi, str(Path(du_an) / THU_MUC_DU_LIEU)):
                        return "tu_choi", "Chỉ được sửa tệp trong dự án (không sửa thư mục .van-phong-ai)."
                    if "sua_tep" in luon:
                        return "cho_phep", ""
                    return self._hoi_the(kn, t, {"loai": "quyen", "ngan": f"{t['ten']} ({self.ten_ai(t['ai'])}) xin sửa tệp",
                                                 "chi_tiet": self.rel(tuyet_doi), "tu_duoc": True, "co_luon": True, "khoa_luon": "sua_tep",
                                                 "nhan_luon": "Luôn cho phép sửa tệp trong dự án"})
                v = self.viec(kn.ma_viec) if kn.ma_viec else None
                if not v or not trong(tuyet_doi, kn.cwd):
                    return "tu_choi", f"Chỉ được sửa tệp trong thư mục của việc ({kn.cwd})."
                if v["thu"]:
                    return "tu_choi", "Việc này chỉ chạy thử, không sửa tệp. Ghi lỗi vào báo cáo để trưởng nhóm giao người sửa."
                rel = os.path.relpath(tuyet_doi, kn.cwd).replace("\\", "/")
                if git_viec.ngoai_pham_vi([rel], v["pham_vi"]):
                    return "tu_choi", (f"Tệp {rel} nằm ngoài phạm vi được giao ({', '.join(v['pham_vi'])}). "
                                       "Nếu thật sự cần sửa, hãy hỏi trưởng nhóm bằng hoi_truong_nhom.")
                return "cho_phep", ""  # trong thư mục riêng và đúng phạm vi: chỉ vào dự án chính khi người dùng duyệt
            if ten in ("Bash", "PowerShell"):
                lenh = str(dv.get("command") or "")
                if GIT_DOI_KHO.search(lenh):
                    return "tu_choi", "Không chạy lệnh git làm đổi kho. App tự commit khi bạn báo xong, và chỉ app mới gộp."
                if "lenh:" + lenh in luon or (kn.ma_viec and lenh.strip() in self.lenh_da_duyet()):
                    return "cho_phep", ""
                ly_do = str(yc.get("ly_do") or dv.get("description") or "")[:500]
                duoc, vi_sao = self._xet_lenh(kn, t, lenh, ly_do)
                if duoc:
                    return duoc, ""
                return self._hoi_the(kn, t, {"loai": "quyen", "ngan": f"{t['ten']} ({self.ten_ai(t['ai'])}) xin chạy lệnh",
                                             "chi_tiet": lenh[:4000] + (f"\n\nLý do AI nêu: {ly_do}" if ly_do else "") + vi_sao,
                                             "tu_duoc": self._lenh_tu_duoc(kn, t, lenh),
                                             "lenh": lenh, "thu_muc": kn.cwd, "khoa": self._khoa_cung(kn, t, lenh),
                                             "co_luon": True, "khoa_luon": "lenh:" + lenh,
                                             "nhan_luon": "Luôn cho phép lệnh này"})
            return self._hoi_the(kn, t, {"loai": "quyen", "ngan": f"{t['ten']} xin dùng {ten}",
                                         "chi_tiet": str(dv)[:2000], "co_luon": False, "tu_duoc": ten in ("WebFetch", "WebSearch")})
        # ACP (agy 1.5.31): xin quyền cả khi sửa tệp và khi gọi công cụ MCP (đã thử 15/12/2026)
        tc = yc.get("tc") or {}
        ri = tc.get("rawInput") if isinstance(tc.get("rawInput"), dict) else {}
        if tc.get("name") == "call_mcp_tool" or "ServerName" in ri:
            if ri.get("ServerName") in MCP_AGY:
                if ri.get("ToolName") == "doc_tai_lieu":
                    self._xin_mo_trang(kn, t, ri.get("Arguments"))  # từ chối thì công cụ tự báo: agy bị chặn quyền là dừng hẳn lượt
                return "cho_phep", ""
            return "tu_choi", "Chỉ dùng công cụ của máy chủ vanphong."
        chi_tiet = yc.get("chi_tiet", "")
        if GIT_DOI_KHO.search(chi_tiet):
            return "tu_choi", "Không chạy lệnh git làm đổi kho."
        khoa_luon = f"acp:{yc.get('ngan', '')}\n{chi_tiet}"  # có tên công cụ: chi tiết trống không được mở cho mọi công cụ
        if khoa_luon in luon or (kn.ma_viec and str(ri.get("CommandLine") or "").strip() in self.lenh_da_duyet()
                                 and trong(str(ri.get("Cwd") or kn.cwd), kn.cwd)):
            return "cho_phep", ""
        lenh, vi_sao = str(ri.get("CommandLine") or ri.get("command") or ""), ""
        if lenh and yc.get("kind") == "execute":
            duoc, vi_sao = self._xet_lenh(kn, t, lenh, str(ri.get("toolSummary") or "")[:500], str(ri.get("Cwd") or ri.get("cwd") or ""))
            if duoc:
                return duoc, ""
        noi = str(ri.get("Cwd") or ri.get("cwd") or "")
        return self._hoi_the(kn, t, {"loai": "quyen", "ngan": f"{t['ten']} (Antigravity): {yc.get('ngan', '')}",
                                     "lenh": lenh, "thu_muc": kn.cwd, "khoa": self._khoa_cung(kn, t, lenh, noi) if lenh else "",
                                     "chi_tiet": chi_tiet[:4000] + vi_sao, "khoa_luon": khoa_luon,
                                     "tu_duoc": self._lenh_tu_duoc(kn, t, lenh, str(ri.get("Cwd") or ri.get("cwd") or "")) if lenh
                                     else yc.get("kind") == "fetch" or self._tim_thuong(tc),
                                     "co_luon": yc.get("kind") not in ("edit", "delete", "move"),  # không rõ sửa tệp nào
                                     "nhan_luon": "Luôn cho phép lệnh này"})

    @staticmethod
    def _tim_thuong(tc: dict) -> bool:
        """Công cụ tìm kiếm chỉ đọc ở ngoài dự án, không đụng thư mục riêng hay chỗ giữ mật khẩu."""
        chu = json.dumps(tc.get("rawInput") or {}, ensure_ascii=False).replace("\\\\", "\\")
        return bool(AGY_TIM.fullmatch(str(tc.get("name") or ""))) and not RIENG_TU.search(chu) and not dung_mat_khau(chu)

    @staticmethod
    def _co_ghi(lenh: str) -> bool:
        return bool(GHI.search(re.sub(r"\d?>&\d|\d?>\s*(?:\$null|nul|/dev/null)\b", "", lenh, flags=re.I)))

    def _lenh_tu_duoc(self, kn, t: dict, lenh: str, cwd: str = "") -> bool:
        """Lệnh mà nút gạt "Tự duyệt" cho chạy luôn. App chỉ đọc mặt chữ của lệnh và script mà lệnh gọi thẳng."""
        return not self._dung_cam(kn, t, lenh) and tu_duyet_duoc(lenh, kn.cwd, cwd)

    def _khoa_cung(self, kn, t: dict, lenh: str, cwd: str = "") -> str:
        """Mức 3: việc chỉ người dùng được bấm, dù họ vắng bao lâu. Trả về lý do, rỗng là Trợ lý xét được."""
        if self._dung_cam(kn, t, lenh, tro_ly_doc=True):
            return "đụng kho git, dữ liệu của app, tệp hệ thống hoặc thanh toán"
        return khoa_cung(lenh, kn.cwd, cwd, tep_lien_quan(lenh, kn.cwd))

    def _duoc_luon(self, tu_duoc: bool, khoa: str) -> bool:
        muc = self.muc_tu_duyet()
        return tu_duoc and (muc == BAT or muc == TRO_LY and not khoa)

    def _dung_cam(self, kn, t: dict, lenh: str, tro_ly_doc: bool = False) -> bool:
        sua = XOA.search(lenh) or self._co_ghi(lenh)
        if sua and re.search(r"\.git(?![\w-])", lenh):
            return True
        # trưởng nhóm rà soát hay chép tệp của việc ra thư mục nháp để chụp ảnh: Trợ lý đọc được, chỉ khóa khi xóa hay ghi thẳng vào
        dung_app = XOA.search(lenh) or re.search(r">\s*[\"']?[^\s\"';|&<>]*\.van-phong-ai", lenh) if tro_ly_doc else sua
        if t["la_truong_nhom"] and (dung_app and ".van-phong-ai" in lenh or XOA.search(lenh) and re.search(r"[*]|\s\.[\\/]?(?:\s|$)", lenh)):
            return True  # ở dự án chính: đừng đụng dữ liệu của app hay xóa cả loạt tệp
        return any(NGUY_SCRIPT.search(nd) for _, nd in tep_lien_quan(lenh, kn.cwd))

    def _xet_lenh(self, kn, t: dict, lenh: str, ly_do: str, cwd: str = "") -> tuple[str, str]:
        """Lệnh của nhân viên và của trưởng nhóm: ("cho_phep" | "tu_choi", "") nếu quyết được, không thì ("", câu nói vì sao phải hỏi người dùng)."""
        loai, vi_sao = xep_loai(lenh, kn.cwd, cwd)
        if loai == "xem":
            return "cho_phep", ""
        if getattr(kn, "chi_hoi", False) and (XOA.search(lenh) or self._co_ghi(lenh)):
            return "tu_choi", ""
        if self.muc_tu_duyet() and self._duoc_luon(self._lenh_tu_duoc(kn, t, lenh, cwd), self._khoa_cung(kn, t, lenh, cwd)):
            if kn.ma_viec and XOA.search(lenh):
                self.chup_moc(kn.ma_viec, f"Trước khi xóa: {lenh}")
            self.ghi_hoat_dong(t["ma"], f"Tự duyệt: {lenh[:120]}", "dang_chay")
            return "cho_phep", ""
        if t["la_truong_nhom"]:  # chạy ở dự án chính, không có mốc riêng để lấy lại
            v = {"ma": 0}
            if loai == "thuong" and (XOA.search(lenh) or self._co_ghi(lenh)):
                loai, vi_sao = "nhay_cam", "lệnh có xóa hoặc ghi tệp ở dự án chính"
        else:
            v = self.viec(kn.ma_viec) if kn.ma_viec else None
        if not v:
            return "", ""
        if loai == "thuong":
            kn.bat_dau_duyet()
            try:
                duoc, vi_sao = self._truong_nhom_xet(kn, t, v, lenh, ly_do)
            finally:
                kn.het_duyet()
            if not self.db or kn.bi_dung or kn.da_dung:  # người dùng dừng trong lúc chờ: đừng hiện thẻ nữa
                return "tu_choi", ""
            if duoc:
                if XOA.search(lenh):
                    self.chup_moc(v["ma"], f"Trước khi xóa: {lenh}")
                return "cho_phep", ""
        return "", f"\n\nVì sao cần bạn quyết: {vi_sao}"

    def _truong_nhom_xet(self, kn, t: dict, v: dict, lenh: str, ly_do: str) -> tuple[bool, str]:
        """Trưởng nhóm đọc lệnh trong một lượt riêng, không chen vào lượt đang chạy của trưởng nhóm."""
        tep = tep_lien_quan(lenh, kn.cwd)
        khoa = (v["ma"], lenh, tuple(tep))  # script đổi nội dung thì xét lại
        if khoa in self.lenh_tn_duyet:
            return True, ""
        if sum(len(x) for _, x in tep) > 60000:
            return False, "script quá dài để trưởng nhóm đọc hết"
        tn = self.truong_nhom()
        if self.tam_dung or not self._ai_dung_duoc(tn["ai"], tn["mo_hinh"] or ""):
            return False, "trưởng nhóm đang không duyệt được"
        self.ghi_hoat_dong(t["ma"], f"Chờ trưởng nhóm xem lệnh: {lenh[:120]}", "dang_chay")
        viec = (f"Việc #{v['ma']}: {v['tieu_de']}\nMục tiêu: {v['muc_tieu']}\nNhân viên {t['ten']} xin chạy lệnh này trong thư mục riêng của việc:" if v["ma"] else
                "Đây là lệnh của chính trưởng nhóm khi đang điều phối và rà soát, chạy ở thư mục dự án chính (không có mốc để lấy lại). "
                "Chỉ DUYET lệnh để xem, chạy thử hoặc chạy test. Lệnh hay script có xóa, ghi đè tệp của dự án thì HOI:")
        tin = (f"Dự án: {self.db.lay_cd('muc_dich', '')}\n{viec}\n```\n{lenh}\n```\nLý do nêu: {ly_do or '(không nêu)'}\n\n"
               f"Tệp đã lưu trong nhánh của việc (tối đa 100):\n{chr(10).join(git_viec.git(kn.cwd, 'ls-files')[1].splitlines()[:100])}\n"
               f"Tệp mới hoặc đang sửa:\n{chr(10).join(git_viec.tep_dang_sua(kn.cwd)[:100]) or '(không có)'}\n\n"
               + "".join(f"Nội dung {ten}:\n```\n{nd}\n```\n\n" for ten, nd in tep))
        kq = self._mot_luot(tn["ai"], kn.cwd, loi_dan.XET_LENH, tin, "chi_doc", self._chinh_sach_chi_doc(kn.cwd), 120,
                            mo_hinh=tn["mo_hinh"] or "", muc_nghi=tn["muc_nghi"])
        m = XET.findall(kq.get("van_ban") or "")
        if len(m) != 1 or not self.db:
            return False, "trưởng nhóm chưa xem được lệnh này"
        dap, vi_sao = m[0][0], m[0][1][:400]
        if dap == "DUYET" and tep != tep_lien_quan(lenh, kn.cwd):
            return False, "script vừa đổi trong lúc trưởng nhóm đang đọc"
        self._ghi_nhat_ky_viec(v["ma"] or None, f"Trưởng nhóm {'duyệt' if dap == 'DUYET' else 'chuyển cho bạn quyết'} lệnh: {lenh[:300]}\nVì: {vi_sao}")
        if dap != "DUYET":
            return False, vi_sao or "trưởng nhóm muốn bạn quyết"
        self.lenh_tn_duyet.add(khoa)
        self.ghi_hoat_dong(t["ma"], f"Trưởng nhóm đã duyệt: {lenh[:120]}", "dang_chay")
        return True, ""

    def duoc_mo(self, kn, nguon: str) -> bool:
        ds = [x["nguon"] for x in self.db.lay_cd("tai_lieu", [])]
        if la_link(nguon):
            return nguon in kn.trang_ok or any(la_link(x) and trang_duoc_mo(nguon, x) for x in ds)
        return os.path.isabs(nguon) and any(not la_link(x) and trong(nguon, x) for x in ds)

    def _xin_mo_trang(self, kn, t: dict, ts) -> tuple[str, str]:
        """Link người dùng đã ghi thì mở luôn, trang khác thì hỏi. Công cụ kiểm lại lần nữa khi chạy."""
        url = str((ts if isinstance(ts, dict) else {}).get("nguon") or "").strip()
        if not la_link(url) or self.duoc_mo(kn, url):
            return "cho_phep", ""
        dap, ly_do = self._hoi_the(kn, t, {"loai": "quyen", "ngan": f"{t['ten']} ({self.ten_ai(t['ai'])}) xin mở trang web",
                                           "chi_tiet": url[:2000], "co_luon": False, "tu_duoc": True})
        if dap == "cho_phep":
            kn.trang_ok.add(url)
        return dap, ly_do

    def _hoi_the(self, kn, t: dict, du_lieu: dict, tu_choi: str = "Người dùng đã từ chối. Đừng thử lại cách tương tự; hãy báo lại.") -> tuple[str, str]:
        if self._duoc_luon(du_lieu.get("tu_duoc"), du_lieu.get("khoa")):
            return "cho_phep", ""
        the = self.them_the(du_lieu["loai"], {**du_lieu, "nguoi": t["ma"], "khoa_kn": kn.khoa}, luu=False)
        o = {"su_kien": threading.Event(), "kq": None}
        self._cho_quyen[the["id"]] = o
        kn.bat_dau_duyet()
        self.phat_phan("doi")
        try:
            if not o["su_kien"].wait(3600):
                o["kq"] = ("tu_choi", "Hết thời gian chờ người dùng.")
        finally:
            kn.het_duyet()
            self._cho_quyen.pop(the["id"], None)
            self.xoa_the(the["id"])
        dap, ly_do = o["kq"] or ("tu_choi", "")
        if dap == "luon" and du_lieu.get("khoa_luon"):
            self.luon.setdefault(t["ma"], set()).add(du_lieu["khoa_luon"])
        if dap == "tu_choi":
            return dap, ly_do or tu_choi
        return dap, ""

    def dat_tu_duyet(self, muc: int):
        """Nút gạt "Tự duyệt" của dự án. Vừa bật thì các thẻ đang chờ thuộc loại được tự duyệt cũng qua luôn."""
        if muc not in (0, BAT, TRO_LY):
            raise LoiDuAn("Mức tự duyệt không hợp lệ.")
        if muc == self.muc_tu_duyet():
            return
        if muc == TRO_LY and not self.cd["tro_ly_ai"]:
            raise LoiDuAn("Hãy chọn AI cho Trợ lý trong Cài đặt trước rồi mới gạt sang mức Trợ lý.")
        self.db.dat_cd("tu_duyet", muc)
        self.he_thong(("Bạn đã tắt Tự duyệt.",
                       "Bạn đã bật Tự duyệt: lệnh thường trong dự án chạy luôn, việc đã rà soát tự vào dự án chính. Việc nguy hiểm vẫn hỏi bạn.",
                       "Bạn đã bật Tự duyệt mức Trợ lý: như mức Bật, thêm thẻ nào chờ 1 phút mà bạn không thao tác trong app thì Trợ lý đọc rồi quyết thay. "
                       "Xóa tệp hệ thống, tải hay cài phần mềm, gửi dữ liệu ra ngoài, thanh toán, mật khẩu vẫn chờ bạn.")[muc])
        for the in self.ds_the() if muc else []:
            if the["loai"] == "quyen" and self._duoc_luon(the.get("tu_duoc"), the.get("khoa")):
                self.the_quyen(the, {"chon": "cho_phep"})
            elif the["loai"] == "gop":
                self.tu_gop(the)

    def the_quyen(self, the: dict, d: dict):
        o = self._cho_quyen.get(the["id"])
        if o:
            o["kq"] = ({"cho_phep": "cho_phep", "luon": "luon"}.get(d.get("chon"), "tu_choi"), "")
            o["su_kien"].set()
        nhan = {"cho_phep": "cho phép", "luon": "luôn cho phép", "tu_choi": "từ chối"}.get(d.get("chon"), "từ chối")
        self.ghi_hoat_dong(the.get("nguoi", ""), f"{'Trợ lý' if d.get('tro_ly') else 'Bạn'} đã {nhan}: {the.get('chi_tiet', '')[:120]}", "xong" if nhan == "từ chối" else "dang_chay")
        return False  # thẻ tự xóa khi lượt xin quyền kết thúc

    def the_duyet_ke_hoach(self, the: dict, d: dict):
        ok, gop_y = d.get("chon") == "cho_phep", (d.get("ly_do") or "").strip()
        if ok:
            self.duyet_ke_hoach(the.get("chi_tiet", ""))
        thay = bool(d.get("tro_ly"))
        if not thay:  # Trợ lý duyệt thay thì đã có dòng báo riêng
            self.them_tin("tin", "nguoi_dung", "Đã duyệt kế hoạch." if ok else f"Chưa duyệt kế hoạch. {gop_y}".strip(),
                          den=the.get("nguoi", ""))
        o = self._cho_quyen.get(the["id"])
        if o:  # ExitPlanMode của Claude: lượt đang chờ
            o["kq"] = ("cho_phep", "") if ok else ("tu_choi", f"Người dùng chưa duyệt kế hoạch. {gop_y}")
            o["su_kien"].set()
            return False
        self.xoa_the(the["id"])
        self.xep_hang(the["nguoi"], 0, f"{'Người dùng đang vắng, Trợ lý thay mặt' if thay else 'Người dùng'} đã duyệt {the['ngan']}. Giao việc theo kế hoạch, tự quyết các chi tiết bên trong."
                      + (" Cuối mỗi giai đoạn app tự giao người vai Kiểm thử chạy thử cả giai đoạn, bạn không cần giao việc đó."
                         if self.db.lay_cd("thu_giai_doan", True) and self.nguoi_thu() else "") if ok
                      else f"Người dùng chưa duyệt {the['ngan']}. Góp ý: {gop_y or '(không ghi, hãy hỏi lại chỗ chưa ưng)'}",
                      tu_nguoi_dung=not thay)

    # ---------- canh treo ----------
    def _canh_treo(self):
        while not self.da_bo:
            time.sleep(10)
            try:
                self._kiem_treo()
                self.xet_duyet_thay()
            except Exception:
                pass

    def _kiem_treo(self):
        bay_gio = time.monotonic()
        ct = self.cd["canh_treo"]
        for the in [x for x in self.the_tam if x["loai"] == "treo"]:  # AI đã làm tiếp hoặc xong lượt: thẻ hết ý nghĩa
            kn = self.kn.get(the.get("khoa_kn"))
            if not kn or not kn.ban or bay_gio - kn.luc_tin_cuoi < ct["im_phut"] * 60:
                self.xoa_the(the["id"])
        tat_ca = list(self.kn.values()) + [k for k in list(self.ma_kn.values()) if getattr(k, "loai", "") == "mot_luot"]
        for kn in tat_ca:
            if not kn.ban or kn.so_dang_duyet:
                continue
            moi_lan = max(30, ct["im_phut"]) if kn._buoc else ct["im_phut"]  # đang chạy dở một lệnh thì im lâu là thường
            if kn.luc_xin_dung and bay_gio - kn.luc_xin_dung > 30:
                self._tat_han(kn, "Dừng nhẹ không được sau 30 giây, app đã tắt hẳn.")
            elif bay_gio - kn.luc_bat_dau > ct["toi_da_phut"] * 60 and not kn.luc_xin_dung:
                kn.dung_luot()
                self.he_thong(f"Lượt chạy quá {ct['toi_da_phut']} phút, app đã dừng.")
            elif bay_gio - kn.luc_tin_cuoi > moi_lan * 60 * (kn.lan_hoi_im + 1) and getattr(kn, "loai", "") == "thuong":
                kn.lan_hoi_im += 1
                if not any(x["loai"] == "treo" and x.get("khoa_kn") == kn.khoa for x in self.the_tam):
                    t = self.tv(kn.ma_tv)
                    self.them_the("treo", {"nguoi": kn.ma_tv, "khoa_kn": kn.khoa,
                                           "chu": f"{t['ten'] if t else kn.ma_tv} {'chạy một lệnh' if kn._buoc else 'im lặng'} hơn {moi_lan * kn.lan_hoi_im} phút."},
                                  luu=False)

    def _tat_han(self, kn, ly_do: str):
        kn.tat_cung()
        if getattr(kn, "loai", "") == "mot_luot":
            kn.ket_qua = {"loi": ly_do}
            kn.xong_su_kien.set()
            return
        self.kn.pop(kn.khoa, None)
        self.ma_kn.pop(getattr(kn, "ma_rieng", ""), None)
        if self.db and kn.luot_db:
            self.db.chay("UPDATE hang_doi SET ma_luot=NULL WHERE ma_luot=?", (kn.luot_db,))
            self.db.sua("luot", "ma", kn.luot_db, {"ket_thuc": time.time(), "trang_thai": "dung"})
            if kn.ma_viec:
                self.db.chay("UPDATE viec SET khoa_luot=NULL WHERE ma=?", (kn.ma_viec,))
        self.loi_tv[kn.ma_tv] = ("mat_ket_noi", "Đã tắt hẳn. Bấm “Kết nối lại” trong khung chat.")
        self.he_thong(ly_do)
        self.phat_phan("doi")

    def the_treo(self, the: dict, d: dict):
        kn = self.kn.get(the.get("khoa_kn"))
        if kn and d.get("chon") == "dung":
            kn.dung_luot()
        return True

    # ---------- dừng, kết nối lại, tạm dừng ----------
    def lenh_dung(self, d):
        self.can_du_an()
        ma = d.get("ma", "")
        ds = self.ds_tv() if ma == "tat_ca" else [x for x in [self.tv(ma)] if x]
        for t in ds:
            kn = self.kn_dang_chay(t["ma"])
            if kn:
                kn.dung_luot()
            self.db.chay("DELETE FROM hang_doi WHERE thanh_vien=? AND ma_luot IS NULL", (t["ma"],))
            self.tv_dung.add(t["ma"])
            if not t["la_truong_nhom"]:
                self.them_nhac("tn", f"Người dùng đã dừng {t['ten']}. Đừng tự giao lại việc đó khi chưa hỏi người dùng.")
        if ma == "tat_ca":
            self.tam_dung = "nguoi_dung"
            self.xoa_the_loai("tam_dung")
            self.them_the("tam_dung", {"ly_do": "nguoi_dung", "chu": "Bạn đã dừng cả nhóm. Việc đang dở vẫn còn nguyên."}, luu=False)
        self.he_thong("Đã dừng " + ("cả nhóm." if ma == "tat_ca" else (ds[0]["ten"] + ".") if ds else "."))
        self.phat_phan("doi", "du_an")

    def lenh_ket_noi_lai(self, d):
        self.can_du_an()
        t = self.tv(d.get("ma", ""))
        if not t:
            raise LoiDuAn("Không có người này trong đội.")
        dang = self.kn_dang_chay(t["ma"])
        if dang and not d.get("xac_nhan"):
            return {"can_xac_nhan": True, "chu": f"{t['ten']} đang làm. Kết nối lại sẽ dừng lượt này rồi giao lại việc đang dở."}
        for k in list(self.kn.values()):
            if k.ma_tv == t["ma"]:
                self.kn.pop(k.khoa, None)
                self.ma_kn.pop(getattr(k, "ma_rieng", ""), None)
                k.tat_cung()
                if k.luot_db:
                    self.db.chay("UPDATE hang_doi SET ma_luot=NULL WHERE ma_luot=?", (k.luot_db,))
                    self.db.sua("luot", "ma", k.luot_db, {"ket_thuc": time.time(), "trang_thai": "dung"})
                if k.ma_viec:
                    self.db.chay("UPDATE viec SET khoa_luot=NULL WHERE ma=?", (k.ma_viec,))
                    if dang is k:
                        self.them_nhac(k.ma_viec, "Kết nối vừa được mở lại giữa chừng. Hãy xem phần đã làm dở trong thư mục rồi làm tiếp.")
        self.loi_tv.pop(t["ma"], None)
        self.tv_dung.discard(t["ma"])
        mo = [v for v in self._viec_dang_mo_cua(t["ma"]) if v["trang_thai"] in ("dang_lam", "dang_sua_lai")]
        if not t["la_truong_nhom"] and mo and not self.co_dang_cho(t["ma"]):
            self.xep_hang(t["ma"], mo[0]["ma"], f"Làm tiếp việc #{mo[0]['ma']}. Xem phần đã làm trong thư mục, xong thì gọi bao_cao_xong.",
                          day=False)
        self.he_thong(f"Đã kết nối lại {t['ten']}.")
        self.day(t["ma"])
        self.phat_phan("doi")

    def the_tam_dung(self, the: dict, d: dict):
        if the.get("ly_do") == "khoi_dong" and d.get("chon") == "bo":
            self.db.chay("DELETE FROM hang_doi")
            self.he_thong("Đã bỏ các tin chưa gửi. Việc đang dở vẫn còn trên bảng việc; nhắn cho nhóm khi muốn làm tiếp.")
            self.tam_dung = "nguoi_dung"
            self.phat_phan("du_an")
            return True
        if the.get("ly_do") == "nguoi_dung":
            self.tv_dung.clear()
            self.xep_viec_do()
        self.tam_dung, self.dem_noi_bo = "", 0
        self.he_thong("Cho nhóm làm tiếp.")
        self.day_tat_ca()
        return True

    def the_tinh_tien(self, the: dict, d: dict):
        if d.get("chon") == "tiep":
            self.xac_nhan_tien[the["khoa"]] = True
            self.he_thong("Bạn đã đồng ý chạy tiếp (có thể bị tính tiền) tới khi tắt app.")
            self.day_tat_ca()
        return True

    def the_het_luot(self, the: dict, d: dict):
        if str(d.get("chon")).startswith("doi:"):
            self.lenh_doi_nhanh({"ma": the["nguoi"], "ai": d["chon"][4:]})
        else:  # giữ nguyên: thẻ ẩn đi, nút đổi nhỏ vẫn nằm trên ô của người đó
            self.giu_ai.add((the["nguoi"], the["khoa"], the["het"]))
        return True

    def lenh_lap_ke_hoach(self, d):
        self.can_du_an()
        self.db.dat_cd("ke_hoach_duyet", None)
        tn = self.truong_nhom()
        kn = self.kn.get(tn["ma"]) if tn else None
        if kn and not kn.da_dung:
            kn.dat_che_do("plan")
        self.them_nhac("tn", "Người dùng muốn bạn lập kế hoạch lại: trinh_ke_hoach rồi dừng chờ duyệt, chưa giao việc.")
        self.ghi_hoat_dong(tn["ma"], "Đang lập kế hoạch", "xong")
        self.phat_phan("doi")
        return {"chu": "Trưởng nhóm ở chế độ lập kế hoạch: trình kế hoạch cho bạn duyệt trước khi làm."}

    def dat_quyen_sua_truong_nhom(self, co: bool):
        cu = bool(self.db.lay_cd("truong_nhom_sua_code", False))
        self.db.dat_cd("truong_nhom_sua_code", co)
        if cu == co:
            return
        tn = self.truong_nhom()
        kn = self.kn.get(tn["ma"]) if tn else None
        if kn and tn["ai"] == "antigravity" and not kn.da_dung:
            kn.dat_che_do("default" if co else "plan")
        self.them_nhac("tn", "Người dùng vừa " + ("BẬT quyền sửa code của bạn trong dự án chính." if co
                                               else "TẮT quyền sửa code của bạn. Việc sửa code giao cho nhân viên."))
        self.he_thong("Trưởng nhóm " + ("được sửa code." if co else "không sửa code nữa."))
        self.phat_phan("doi")

    # ---------- tin của người dùng ----------
    def lenh_gui_tin(self, d):
        self.can_du_an()
        noi = (d.get("noi_dung") or "").strip()
        if not noi and not d.get("anh"):
            return
        t = self.tv(d.get("den") or "truong_nhom") or self.truong_nhom()
        if not t:
            raise LoiDuAn("Không có người này trong đội.")
        anh = self._luu_anh(d.get("anh") or [])
        noi = noi or "Xem ảnh mình gửi."
        self.ghi_luc_lam_viec()
        chi_hoi = bool(d.get("chi_hoi")) and bool(t["la_truong_nhom"])
        if t["la_truong_nhom"]:
            if not chi_hoi:
                self.het_ke_hoach()
            self.them_tin("tin", "nguoi_dung", ("Hỏi: " if chi_hoi else "") + noi, den=t["ma"], du_lieu={"anh": anh} if anh else None)
            self.xep_hang(t["ma"], 0, noi, tu_nguoi_dung=True, anh=anh, chi_hoi=chi_hoi)
            return
        self.giao_thang(t, noi, anh)

    def thu_muc_anh(self) -> Path:
        return Path(self.du_an["duong_dan"]) / THU_MUC_DU_LIEU / "anh"

    def _luu_anh(self, ds: list) -> list[str]:
        """Ảnh giao diện gửi lên (base64, đã thu nhỏ thành PNG hoặc JPEG). Kiểm hết rồi mới ghi."""
        if not isinstance(ds, list) or len(ds) > 6:
            raise LoiDuAn("Mỗi tin gửi tối đa 6 ảnh.")
        tep = []
        for x in ds:
            try:
                b = base64.b64decode(str(x), validate=True)
            except ValueError:
                b = b""
            duoi = "png" if b.startswith(b"\x89PNG\r\n") else "jpg" if b.startswith(b"\xff\xd8\xff") else ""
            if not duoi or len(b) > 5_000_000:
                raise LoiDuAn("Ảnh không đọc được hoặc quá lớn.")
            tep.append((f"{secrets.token_hex(8)}.{duoi}", b))
        if tep:
            self.thu_muc_anh().mkdir(parents=True, exist_ok=True)
        for ten, b in tep:
            (self.thu_muc_anh() / ten).write_bytes(b)
        return [ten for ten, _ in tep]

    def lenh_nho_phan_vai(self, d):
        self.can_du_an()
        tn = self.truong_nhom()
        chu = "Hãy xem dự án và đề xuất phân vai cho đội bằng công cụ phan_vai (ai làm gì, AI nào)."
        self.them_tin("tin", "nguoi_dung", "Nhờ trưởng nhóm đề xuất phân vai.", den=tn["ma"])
        self.xep_hang(tn["ma"], 0, chu, tu_nguoi_dung=True)

    def lenh_tra_loi_the(self, d):
        self.can_du_an()
        the = self.lay_the(int(d.get("id") or 0))
        if not the:
            raise LoiDuAn("Thẻ này đã được xử lý.")
        ham = getattr(self, "the_" + the["loai"], None)
        if not ham:
            self.xoa_the(the["id"])
            return
        xoa = ham(the, d)
        if xoa is not False and self.lay_the(the["id"]):
            self.xoa_the(the["id"])

    def cap_nhat_ban_giao_chat(self, tra_loi: str):
        """Bản bàn giao của cuộc trò chuyện người dùng – trưởng nhóm: app tự điền, không tóm tắt tự do."""
        nd = self.db.nhieu("SELECT noi_dung FROM tin WHERE nguoi='nguoi_dung' AND den='truong_nhom' ORDER BY id DESC LIMIT 3")
        mo = self.db.nhieu("SELECT ma, tieu_de, trang_thai, nguoi FROM viec WHERE trang_thai NOT IN ('xong','huy') ORDER BY ma")
        hoi = [x for x in self.ds_the() if x["loai"] == "hoi"]
        loi_dan.ghi_ban_giao(self.du_an["duong_dan"], "chat-truong_nhom", {
            "Mục tiêu": "\n".join(f"- {r['noi_dung'][:300]}" for r in reversed(nd)),
            "Việc đã làm gần nhất": (tra_loi or "")[:700],
            "Vướng mắc và quyết định": "\n".join(f"- Đang chờ người dùng trả lời: {h.get('tieu_de') or ''}" for h in hoi),
            "Bước tiếp theo": "\n".join(f"- #{v['ma']} {v['tieu_de']} ({v['trang_thai']}, {v['nguoi'] or 'chưa giao'})" for v in mo),
        })

    def brief_truong_nhom(self) -> str:
        bg = loi_dan.chu_ban_giao(self.du_an["duong_dan"], "chat-truong_nhom")
        return ("(Phiên mới.)" + (f"\nBản bàn giao cuộc trò chuyện trước:\n{bg}" if bg else "")
                + (f"\n\n{nen}" if (nen := loi_dan.chu_nen(self.du_an["duong_dan"], "chat-truong_nhom")) else "")
                + f"\n\nBảng việc hiện tại:\n{self.bang_viec_chu()}")
