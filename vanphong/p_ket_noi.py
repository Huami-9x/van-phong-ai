"""Kết nối AI, hàng đợi đánh thức, xin quyền, canh treo, hết lượt (mục 4.2, 5, 6, 7, 9)."""

import json
import os
import re
import secrets
import sys
import threading
import time
from pathlib import Path

from . import git_viec, loi_dan
from .du_an import THU_MUC_DU_LIEU, LoiDuAn
from .ket_noi import phan_loai_loi, tao_ket_noi
from .luot_dung import tu_agy_usage, tu_codex, tu_su_kien_claude
from .tai_khoan import env_ai
from .cai_dat import THU_MUC_DU_LIEU as DL_APP
from .tien_ich import chay_lenh
from .tim_lenh import lenh_cho_ai

FILE_MCP = Path(__file__).resolve().parent / "mcp_vanphong.py"
CONG_CU_DOC = {"Read", "Grep", "Glob"}
CONG_CU_SUA = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
GIT_DOI_KHO = re.compile(
    r"\bgit(?:\.exe)?\b(?:\s+-[^\s]+(?:\s+\S+)?)*\s+(commit|checkout|switch|merge|rebase|reset|stash|push|pull|cherry-pick|"
    r"revert|am|apply|tag|worktree|clean|restore|rm|mv|fetch|clone|init|gc|filter-branch|update-ref|config|"
    r"branch\s+(?:-[a-zA-Z]*[dDmMcCf]|--delete|--move|--force))\b", re.I)
KHOI_DU_PHONG = re.compile(r"<<<VANPHONG\s*(\{.*?\})\s*VANPHONG>>>", re.S)
GIO_NGHI_PHIEN = 3600


def _python_cho_mcp() -> str:
    """pythonw.exe không có cửa sổ; máy chủ MCP chạy bằng python.exe cùng thư mục nếu có."""
    p = Path(sys.executable)
    if p.name.lower() == "pythonw.exe" and (p.parent / "python.exe").exists():
        return str(p.parent / "python.exe")
    return sys.executable


def trong(con: str, cha: str) -> bool:
    try:
        a, b = os.path.normcase(os.path.realpath(con)), os.path.normcase(os.path.realpath(cha))
    except (OSError, ValueError):
        return False
    return a == b or a.startswith(b.rstrip("\\/") + os.sep)


class PhanKetNoi:
    def _khoi_tao_ket_noi(self):
        self.kn: dict = {}            # khóa kết nối -> KetNoi
        self.ma_kn: dict = {}         # mã riêng của kết nối (cho máy chủ MCP) -> KetNoi
        self.loi_tv: dict = {}        # mã thành viên -> (trạng thái, câu)
        self.chua_doc: dict = {}
        self.ngu_canh: dict = {}
        self.dem_nguoi: dict = {}
        self.dem_noi_bo = 0
        self.tam_dung = ""            # "" | "noi_bo" | "khoi_dong" | "nguoi_dung"
        self.tv_dung: set = set()     # người dùng bấm dừng: không tự đánh thức người này
        self.xac_nhan_tien: dict = {}
        self.luon: dict = {}          # mã thành viên -> tập khóa "luôn cho phép"
        self._khoa_nhac = threading.Lock()
        self._luong_gop: list = []
        self.khong_tien_trien: dict = {}
        self.dem_tu_danh_thuc: dict = {}
        self._cho_quyen: dict = {}
        self._khoa_tv: dict = {}
        self._da_bao: set = set()
        self._luc_hoi_agy = 0.0
        threading.Thread(target=self._canh_treo, daemon=True).start()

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

    def khoa_luot(self, ai: str) -> str:
        if ai == "claude":
            tk = self.db.lay_cd("tai_khoan_claude", "") if self.db else ""
            return f"claude:{tk}"
        return ai

    def luot_cua(self, ai: str) -> dict:
        d = self.so_luot.lay(self.khoa_luot(ai))
        return {"muc": d.get("muc", "xam"), "chu": d.get("chu", "Chưa có số liệu")}

    def ly_do_tam_dung(self) -> str:
        return {"noi_bo": f"Các AI đã trao đổi {self.cd['toi_da_luot_noi_bo']} lượt liền không có bạn",
                "khoi_dong": "Lần trước tắt app còn việc dở, chờ bạn quyết", "nguoi_dung": "Bạn đã dừng cả nhóm"
                }.get(self.tam_dung, "")

    # ---------- hàng đợi ----------
    def xep_hang(self, ma_tv: str, ma_viec: int, noi_dung: str, tu_nguoi_dung: bool = False, day: bool = True):
        if not self.db or not noi_dung.strip():
            return
        self.db.them("hang_doi", {"thanh_vien": ma_tv, "ma_viec": int(ma_viec or 0), "noi_dung": noi_dung,
                                  "tu_nguoi_dung": int(tu_nguoi_dung), "luc": time.time()})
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
        threading.Thread(target=self._day_mot, args=(ma_tv,), daemon=True).start()

    def day_tat_ca(self):
        for t in self.ds_tv():
            self.day(t["ma"])
        self.phan_viec()

    def _day_mot(self, ma_tv: str):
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
        dong = [r for r in dong if r["ma_viec"] == ma_viec]
        co_nd = any(r["tu_nguoi_dung"] for r in dong)
        if not co_nd and (self.tam_dung or ma_tv in self.tv_dung):
            return
        if ma_viec and not co_nd:
            v = self.viec(ma_viec)
            if not v or v["trang_thai"] in ("xong", "huy") or v["ket"]:
                db.chay("DELETE FROM hang_doi WHERE thanh_vien=? AND ma_viec=? AND ma_luot IS NULL", (ma_tv, ma_viec))
                return
        kl = self.khoa_luot(t["ai"])
        sl = self.so_luot.lay(kl)
        if sl.get("tinh_tien") and not self.xac_nhan_tien.get(kl):
            if not any(x["loai"] == "tinh_tien" and x.get("khoa") == kl for x in self.ds_the()):
                self.them_the("tinh_tien", {"khoa": kl, "ai": t["ai"], "chu": sl.get("chu", "")}, luu=False)
            return
        if not co_nd and self.so_luot.bi_chan(kl):
            self._the_het_luot(t["ai"], sl)
            return
        duoc, phut = self.gioi_han.cho_phep(t["ai"])
        if not duoc:
            khoa_bao = f"gh:{t['ai']}:{int(time.time() // 600)}"
            if khoa_bao not in self._da_bao:
                self._da_bao.add(khoa_bao)
                self.he_thong(f"{self.ten_ai(t['ai'])} đã dùng hết số lượt cho phép trong 60 phút. "
                              f"Việc của {t['ten']} sẽ tự gửi sau khoảng {phut} phút.")
            threading.Timer(phut * 60, self.day, args=(ma_tv,)).start()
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
        try:
            kn = self._lay_kn(t, ma_viec)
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
        ma_luot = secrets.token_hex(6)
        db.chay(f"UPDATE hang_doi SET ma_luot=? WHERE id IN ({','.join(str(r['id']) for r in dong)})", (ma_luot,))
        db.them("luot", {"ma": ma_luot, "ma_viec": ma_viec or None, "thanh_vien": ma_tv, "ai": t["ai"],
                         "bat_dau": time.time(), "trang_thai": "dang_chay"})
        if ma_viec:
            db.chay("UPDATE viec SET khoa_luot=? WHERE ma=?", (ma_luot, ma_viec))
        kn.luot_db, kn.co_nguoi_dung, kn.goi_cong_cu = ma_luot, co_nd, set()
        kn.so_nhac = len(nhac)  # lượt xong mới bỏ, lượt lỗi thì gửi lại
        kn.truoc = self.anh_truoc_luot(kn)
        kn.gui("\n\n---\n\n".join(phan))
        self.phat_phan("doi")

    # ---------- mở kết nối và phiên ----------
    def _ly_do_lam_moi(self, t: dict, ph: dict) -> str:
        """Ngữ cảnh quá dài hoặc nghỉ quá lâu thì mở phiên mới kèm bản bàn giao, kể cả khi kết nối còn mở."""
        nguong = min(t["nguong_token"] or self.cd["nguong_token"], 1_000_000)
        nghi = 300 if self.so_luot.lay(self.khoa_luot(t["ai"])).get("tinh_tien") else GIO_NGHI_PHIEN
        if ph["tong_token"] > nguong:
            return f"ngữ cảnh đã {ph['tong_token']:,} token, vượt ngưỡng {nguong:,}".replace(",", ".")
        if time.time() - ph["luc_cuoi"] > nghi:
            return f"phiên nghỉ quá {nghi // 60} phút"
        return ""

    def _lay_kn(self, t: dict, ma_viec: int):
        khoa = t["ma"] if not ma_viec else f"{t['ma']}:{ma_viec}"
        kn = self.kn.get(khoa)
        ph = self.db.mot("SELECT * FROM phien WHERE thanh_vien=? AND ma_viec=?", (t["ma"], ma_viec))
        if kn and not kn.da_dung and not (ph and self._ly_do_lam_moi(t, ph)):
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
        if t["la_truong_nhom"]:
            ld = loi_dan.loi_dan_truong_nhom(du_an, t, doi, bool(self.db.lay_cd("truong_nhom_sua_code", False)), khong_mcp)
            bam = loi_dan.bam(loi_dan.loi_dan_truong_nhom(du_an, t, doi, False, khong_mcp))
        else:
            ld = loi_dan.loi_dan_nhan_vien(du_an, t, doi, khong_mcp)
            bam = loi_dan.bam(ld)
        tk = self.db.lay_cd("tai_khoan_claude", "") if t["ai"] == "claude" else ""
        tiep, ly_do = None, ""
        if ph:
            if ph["ai"] != t["ai"]:
                ly_do = "đổi AI"
            elif ph["tai_khoan"] != tk:
                ly_do = "đổi tài khoản Claude"
            elif ph["mo_hinh"] != (t["mo_hinh"] or ""):
                ly_do = "đổi model"
            elif ph["bam_loi_dan"] != bam:
                ly_do = "đổi lời dặn"
            else:
                ly_do = self._ly_do_lam_moi(t, ph)
                tiep = None if ly_do else ph["ma_phien"]
            if ly_do:
                self.db.chay("DELETE FROM phien WHERE thanh_vien=? AND ma_viec=?", (t["ma"], ma_viec))
                self.he_thong(f"Mở phiên mới cho {t['ten']} kèm bản bàn giao ({ly_do}).", ma_viec=ma_viec or None)
        ma_rieng = secrets.token_urlsafe(18)
        mcp = {"command": _python_cho_mcp(), "args": [str(FILE_MCP)],
               "env": {"VP_URL": self.url_app, "VP_MA": ma_rieng, "VP_VAI": "truong_nhom" if t["la_truong_nhom"] else "nhan_vien",
                       "PYTHONIOENCODING": "utf-8"}}
        dl = Path(du_an) / THU_MUC_DU_LIEU
        kn = tao_ket_noi(khoa, t["ai"], lenh, cwd, ld, self, thu_muc_nk=dl / "luot", tiep_phien=tiep,
                         la_truong_nhom=bool(t["la_truong_nhom"]), mcp=mcp,
                         env_them=env_ai(DL_APP, t["ai"], tk),
                         mo_hinh=t["mo_hinh"] or "", thu_muc_tam=dl / "tam")
        kn.ma_tv, kn.ma_viec, kn.ma_rieng, kn.loai = t["ma"], ma_viec, ma_rieng, "thuong"
        kn.bam, kn.tai_khoan, kn.phien_moi, kn.luot_db = bam, tk, tiep is None, ""
        kn.co_nguoi_dung, kn.goi_cong_cu, kn.truoc = False, set(), {}
        self.ma_kn[ma_rieng] = kn
        try:
            kn.start()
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
                    while k.ban and time.time() < het:
                        time.sleep(0.1)
                    if k.ban and k.luot_db:  # AI không chịu dừng: tắt hẳn, đừng để lượt treo ở "đang chạy"
                        self.db.sua("luot", "ma", k.luot_db, {"ket_thuc": time.time(), "trang_thai": "dung"})
                    self.kn.pop(k.khoa, None)
                    self.ma_kn.pop(getattr(k, "ma_rieng", ""), None)
                    k.dong()
                else:
                    self._dong_kn(k)

    def tat_moi_ket_noi(self):
        for k in list(self.kn.values()):
            self.kn.pop(k.khoa, None)
            k.tat_cung()
        self.kn, self.ma_kn = {}, {}
        for o in list(self._cho_quyen.values()):
            o["kq"] = ("tu_choi", "App đang tắt.")
            o["su_kien"].set()

    def doi_ai_tv(self, ma_tv: str, ai: str):
        """Đổi AI ngồi ghế này: tắt kết nối, phiên mới kèm bàn giao; việc đang dở giữ lại và gửi sau."""
        self.dong_ket_noi_tv(ma_tv)
        if self.db:
            self.db.chay("UPDATE hang_doi SET ma_luot=NULL WHERE thanh_vien=?", (ma_tv,))
            self.db.chay("DELETE FROM phien WHERE thanh_vien=?", (ma_tv,))
        t = self.tv(ma_tv)
        self.loi_tv.pop(ma_tv, None)
        if t:
            self.he_thong(f"{t['ten']} giờ dùng {self.ten_ai(ai)}. Phiên mới sẽ đọc bản bàn giao rồi làm tiếp.")
        self.day(ma_tv)

    @staticmethod
    def ten_ai(ai: str) -> str:
        return {"claude": "Claude", "antigravity": "Antigravity", "codex": "Codex"}.get(ai, ai)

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

    def kn_hoat_dong(self, kn, chu, loai, doc=None, sua=None):
        if getattr(kn, "loai", "") == "mot_luot":
            return
        if chu:
            self.ghi_hoat_dong(kn.ma_tv, chu, loai or "dang_chay")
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
        d = tu_codex(info) if kn.ai == "codex" else tu_su_kien_claude(info)
        if d["muc"] == "xam":
            return
        kl = self.khoa_luot(kn.ai)
        cu = self.so_luot.lay(kl)
        self.so_luot.dat(kl, d)
        if d["muc"] in ("vang", "do") and cu.get("muc") not in ("vang", "do"):
            self._the_het_luot(kn.ai, d)
        if d.get("tinh_tien") and not cu.get("tinh_tien"):
            self.he_thong("Tài khoản Claude đang dùng lượt mua thêm: chạy tiếp có thể bị tính tiền. App sẽ hỏi bạn trước mỗi lần chạy.")
        self.phat_phan("doi")

    def _the_het_luot(self, ai: str, d: dict):
        if any(x["loai"] == "het_luot" and x.get("ai") == ai for x in self.ds_the()):
            return
        tn = self.truong_nhom()
        self.them_the("het_luot", {"ai": ai, "chu": f"{self.ten_ai(ai)} " + (
            "đã hết lượt" if d.get("muc") == "do" else "sắp hết lượt") + (
            f", mở lại lúc {d['chu'].split('lúc ')[-1]}" if "lúc" in d.get("chu", "") else ""),
            "la_truong_nhom": bool(tn and tn["ai"] == ai)}, luu=False)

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
            self.loi_tv[kn.ma_tv] = ("mat_ket_noi", "Kết nối đã ngắt. Bấm “Kết nối lại” trong cửa sổ chat.")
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
        if kq["loi"] and t:
            loai = phan_loai_loi(kq["loi"])
            if loai == "het_han_muc":
                kl = self.khoa_luot(t["ai"])
                if self.so_luot.lay(kl).get("muc") != "do":
                    self.so_luot.dat(kl, {"muc": "do", "chu": "Đã hết lượt", "trang_thai": "rejected", "mo_lai": 0,
                                          "dung": None, "tinh_tien": False})
                self._the_het_luot(t["ai"], self.so_luot.lay(kl))
            self.loi_tv[t["ma"]] = ("loi", f"Lượt vừa rồi lỗi: {kq['loi'][:200]}")
            self.he_thong(f"{t['ten']} gặp lỗi: {kq['loi'][:400]}", ma_viec=kn.ma_viec or None)
        if loi_cong_cu and t:
            self.xep_hang(t["ma"], kn.ma_viec, "App báo lỗi khi chạy công cụ:\n" + "\n".join(loi_cong_cu), day=False)
        if t and t["ai"] == "antigravity":
            self.kiem_sau_agy(kn)
            if time.time() - self._luc_hoi_agy > 300:
                self._luc_hoi_agy = time.time()
                threading.Thread(target=self._hoi_agy_usage, daemon=True).start()
        if t and t["la_truong_nhom"]:
            self.cap_nhat_ban_giao_chat(van_ban)
        elif t and kn.ma_viec and not kq["loi"]:
            self.sau_luot_nhan_vien(kn, kq)
        self.phat_phan("doi", "viec")
        if not kq["loi"]:
            self.day(kn.ma_tv)
        self.phan_viec()

    def _hoi_agy_usage(self):
        try:
            lenh = lenh_cho_ai("antigravity", self.cd["lenh_ai"])
        except FileNotFoundError:
            return
        for ts in (["usage"], ["usage", "--json"]):
            ma, ra = chay_lenh(lenh + ts, thoi_gian=20)
            if ma == 0 and ra.strip():
                d = tu_agy_usage(ra)
                if d["muc"] != "xam":
                    cu = self.so_luot.lay("antigravity")
                    self.so_luot.dat("antigravity", d)
                    if d["muc"] in ("vang", "do") and cu.get("muc") not in ("vang", "do"):
                        self._the_het_luot("antigravity", d)
                    self.phat_phan("doi")
                return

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
        dap, ly_do = self._quyet_quyen(kn, {"loai": "claude", "ten": ten, "dau_vao": dau_vao or {}})
        return {"cho_phep": dap in ("cho_phep", "luon"), "ly_do": ly_do}

    def kn_xin_quyen(self, kn, yc: dict):
        return self._quyet_quyen(kn, yc)

    def _quyet_quyen(self, kn, yc: dict) -> tuple[str, str]:
        if getattr(kn, "chinh_sach", None):
            return kn.chinh_sach(yc)
        t = self.tv(kn.ma_tv)
        if not t:
            return "tu_choi", "Người này không còn trong đội."
        ten, dv = yc.get("ten", ""), yc.get("dau_vao") or {}
        luon = self.luon.setdefault(t["ma"], set())
        if yc["loai"] == "claude":
            if ten.startswith("mcp__vanphong__"):
                return "cho_phep", ""
            if ten == "ExitPlanMode":
                return self._hoi_the(kn, t, {"loai": "duyet_ke_hoach", "ngan": f"{t['ten']} trình kế hoạch",
                                             "chi_tiet": str(dv.get("plan") or "")[:20000]},
                                     tu_choi="Người dùng chưa duyệt kế hoạch. Hãy hỏi lại người dùng hoặc sửa kế hoạch.")
            duong = str(dv.get("file_path") or dv.get("notebook_path") or dv.get("path") or "")
            tuyet_doi = duong if (not duong or os.path.isabs(duong)) else os.path.join(kn.cwd, duong)
            du_an = self.du_an["duong_dan"]
            if ten in CONG_CU_DOC:
                if not duong or trong(tuyet_doi, kn.cwd) or trong(tuyet_doi, str(Path(du_an) / THU_MUC_DU_LIEU / "bo-nho")):
                    return "cho_phep", ""
                return "tu_choi", "Chỉ đọc trong thư mục làm việc của bạn và thư mục bộ nhớ của dự án."
            if ten in CONG_CU_SUA:
                if t["la_truong_nhom"]:
                    if not self.db.lay_cd("truong_nhom_sua_code", False):
                        return "tu_choi", "Trưởng nhóm chưa được sửa code. Hãy giao việc này cho nhân viên bằng giao_viec."
                    if not trong(tuyet_doi, du_an) or trong(tuyet_doi, str(Path(du_an) / THU_MUC_DU_LIEU)):
                        return "tu_choi", "Chỉ được sửa tệp trong dự án (không sửa thư mục .van-phong-ai)."
                    if "sua_tep" in luon:
                        return "cho_phep", ""
                    return self._hoi_the(kn, t, {"loai": "quyen", "ngan": f"{t['ten']} ({self.ten_ai(t['ai'])}) xin sửa tệp",
                                                 "chi_tiet": self.rel(tuyet_doi), "co_luon": True, "khoa_luon": "sua_tep",
                                                 "nhan_luon": "Luôn cho phép sửa tệp trong dự án"})
                v = self.viec(kn.ma_viec) if kn.ma_viec else None
                if not v or not trong(tuyet_doi, kn.cwd):
                    return "tu_choi", f"Chỉ được sửa tệp trong thư mục của việc ({kn.cwd})."
                rel = os.path.relpath(tuyet_doi, kn.cwd).replace("\\", "/")
                if git_viec.ngoai_pham_vi([rel], v["pham_vi"]):
                    return "tu_choi", (f"Tệp {rel} nằm ngoài phạm vi được giao ({', '.join(v['pham_vi'])}). "
                                       "Nếu thật sự cần sửa, hãy hỏi trưởng nhóm bằng hoi_truong_nhom.")
                if "sua_tep" in luon:
                    return "cho_phep", ""
                return self._hoi_the(kn, t, {"loai": "quyen", "ngan": f"{t['ten']} ({self.ten_ai(t['ai'])}) xin sửa tệp",
                                             "chi_tiet": f"{rel}\n(việc #{kn.ma_viec})", "co_luon": True, "khoa_luon": "sua_tep",
                                             "nhan_luon": "Luôn cho phép sửa tệp trong thư mục của mình"})
            if ten in ("Bash", "PowerShell"):
                lenh = str(dv.get("command") or "")
                if GIT_DOI_KHO.search(lenh):
                    return "tu_choi", "Không chạy lệnh git làm đổi kho. App tự commit khi bạn báo xong, và chỉ app mới gộp."
                if "lenh:" + lenh in luon:
                    return "cho_phep", ""
                return self._hoi_the(kn, t, {"loai": "quyen", "ngan": f"{t['ten']} ({self.ten_ai(t['ai'])}) xin chạy lệnh",
                                             "chi_tiet": lenh[:4000] + (f"\n\nLý do AI nêu: {yc['ly_do'][:500]}" if yc.get("ly_do") else ""),
                                             "co_luon": True, "khoa_luon": "lenh:" + lenh,
                                             "nhan_luon": "Luôn cho phép lệnh này"})
            return self._hoi_the(kn, t, {"loai": "quyen", "ngan": f"{t['ten']} xin dùng {ten}",
                                         "chi_tiet": str(dv)[:2000], "co_luon": False})
        # ACP (agy 1.5.31): xin quyền cả khi sửa tệp và khi gọi công cụ MCP (đã thử 15/12/2026)
        tc = yc.get("tc") or {}
        ri = tc.get("rawInput") if isinstance(tc.get("rawInput"), dict) else {}
        if tc.get("name") == "call_mcp_tool" or "ServerName" in ri:
            if ri.get("ServerName") == "vanphong":
                return "cho_phep", ""
            return "tu_choi", "Chỉ dùng công cụ của máy chủ vanphong."
        kind = yc.get("kind") or ""
        duong_ds = [vt.get("path") for vt in tc.get("locations") or [] if vt.get("path")] or \
            [str(ri[k]) for k in ("Path", "path", "file_path") if ri.get(k)]
        if kind in ("edit", "delete", "move", "read") and duong_ds:
            ten_gia = "Read" if kind == "read" else "Write"
            for d in duong_ds:
                dap, ly_do = self._quyet_quyen(kn, {"loai": "claude", "ten": ten_gia, "dau_vao": {"file_path": d}}) \
                    if not getattr(kn, "chinh_sach", None) else kn.chinh_sach({"loai": "claude", "ten": ten_gia,
                                                                                "dau_vao": {"file_path": d}})
                if dap == "tu_choi":
                    return dap, ly_do
            return "cho_phep", ""
        chi_tiet = yc.get("chi_tiet", "")
        if GIT_DOI_KHO.search(chi_tiet):
            return "tu_choi", "Không chạy lệnh git làm đổi kho."
        khoa_luon = f"acp:{yc.get('ngan', '')}\n{chi_tiet}"  # có tên công cụ: chi tiết trống không được mở cho mọi công cụ
        if khoa_luon in luon:
            return "cho_phep", ""
        return self._hoi_the(kn, t, {"loai": "quyen", "ngan": f"{t['ten']} (Antigravity): {yc.get('ngan', '')}",
                                     "chi_tiet": chi_tiet[:4000], "co_luon": True, "khoa_luon": khoa_luon,
                                     "nhan_luon": "Luôn cho phép lệnh này"})

    def _hoi_the(self, kn, t: dict, du_lieu: dict, tu_choi: str = "Người dùng đã từ chối. Đừng thử lại cách tương tự; hãy báo lại.") -> tuple[str, str]:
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

    def the_quyen(self, the: dict, d: dict):
        o = self._cho_quyen.get(the["id"])
        if o:
            o["kq"] = ({"cho_phep": "cho_phep", "luon": "luon"}.get(d.get("chon"), "tu_choi"), "")
            o["su_kien"].set()
        nhan = {"cho_phep": "cho phép", "luon": "luôn cho phép", "tu_choi": "từ chối"}.get(d.get("chon"), "từ chối")
        self.ghi_hoat_dong(the.get("nguoi", ""), f"Bạn đã {nhan}: {the.get('chi_tiet', '')[:120]}", "xong")
        return False  # thẻ tự xóa khi lượt xin quyền kết thúc

    def the_duyet_ke_hoach(self, the: dict, d: dict):
        o = self._cho_quyen.get(the["id"])
        if o:
            ok = d.get("chon") == "cho_phep"
            o["kq"] = ("cho_phep", "") if ok else ("tu_choi", "Người dùng chưa duyệt kế hoạch. " + (d.get("ly_do") or ""))
            o["su_kien"].set()
            self.them_tin("tin", "nguoi_dung", "Đã duyệt kế hoạch." if ok else "Chưa duyệt kế hoạch." +
                          (f" {d.get('ly_do')}" if d.get("ly_do") else ""), den=the.get("nguoi", ""))
        return False

    # ---------- canh treo ----------
    def _canh_treo(self):
        while True:
            time.sleep(10)
            try:
                self._kiem_treo()
            except Exception:
                pass

    def _kiem_treo(self):
        bay_gio = time.monotonic()
        ct = self.cd["canh_treo"]
        tat_ca = list(self.kn.values()) + [k for k in list(self.ma_kn.values()) if getattr(k, "loai", "") == "mot_luot"]
        for kn in tat_ca:
            if not kn.ban or kn.so_dang_duyet:
                continue
            if kn.luc_xin_dung and bay_gio - kn.luc_xin_dung > 30:
                self._tat_han(kn, "Dừng nhẹ không được sau 30 giây, app đã tắt hẳn.")
            elif bay_gio - kn.luc_bat_dau > ct["toi_da_phut"] * 60 and not kn.luc_xin_dung:
                kn.dung_luot()
                self.he_thong(f"Lượt chạy quá {ct['toi_da_phut']} phút, app đã dừng.")
            elif bay_gio - kn.luc_tin_cuoi > ct["im_phut"] * 60 * (kn.lan_hoi_im + 1) and getattr(kn, "loai", "") == "thuong":
                kn.lan_hoi_im += 1
                if not any(x["loai"] == "treo" and x.get("khoa_kn") == kn.khoa for x in self.the_tam):
                    t = self.tv(kn.ma_tv)
                    self.them_the("treo", {"nguoi": kn.ma_tv, "khoa_kn": kn.khoa,
                                           "chu": f"{t['ten'] if t else kn.ma_tv} im lặng hơn {ct['im_phut'] * kn.lan_hoi_im} phút."},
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
        self.loi_tv[kn.ma_tv] = ("mat_ket_noi", "Đã tắt hẳn. Bấm “Kết nối lại” trong cửa sổ chat.")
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
            return True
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
        if d.get("chon") == "doi_truong_nhom":
            tn = self.truong_nhom()
            if tn:
                moi = "antigravity" if tn["ai"] == "claude" else "claude"
                self.db.sua("thanh_vien", "ma", tn["ma"], {"ai": moi})
                self.doi_ai_tv(tn["ma"], moi)
        return True

    def lenh_lap_ke_hoach(self, d):
        self.can_du_an()
        tn = self.truong_nhom()
        kn = self.kn.get(tn["ma"]) if tn else None
        if kn and not kn.da_dung:
            kn.dat_che_do("plan")
        if tn["ai"] == "codex":  # Codex không có chế độ kế hoạch riêng: dặn kèm lượt sau
            self.them_nhac("tn", "Người dùng muốn bạn lập kế hoạch trước: trình kế hoạch rồi dừng chờ người dùng đồng ý, chưa giao việc.")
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
        if not noi:
            return
        t = self.tv(d.get("den") or "truong_nhom") or self.truong_nhom()
        if not t:
            raise LoiDuAn("Không có người này trong đội.")
        if t["la_truong_nhom"]:
            self.them_tin("tin", "nguoi_dung", noi, den=t["ma"])
            self.xep_hang(t["ma"], 0, noi, tu_nguoi_dung=True)
            return
        self.giao_thang(t, noi)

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
                + f"\n\nBảng việc hiện tại:\n{self.bang_viec_chu()}")
