"""Đội: trưởng nhóm và nhân viên (mục 3)."""

import re
import time
from pathlib import Path

from . import kho_vai
from .du_an import LoiDuAn
from .kien_thuc import slug
from .mo_hinh import MUC_NGHI

THU_MUC_ANH_VAI = Path(__file__).resolve().parent.parent / "giao_dien" / "anh-vai"  # bộ ảnh đại diện mặc định
AI_HOP_LE = ("claude", "antigravity", "codex", "deepseek")
VAI_CO_SAN = ["Lập trình", "Kiểm thử", "Thiết kế"]


class PhanDoi:
    # ---------- đọc ----------
    def ds_tv(self) -> list[dict]:
        return self.db.nhieu("SELECT * FROM thanh_vien ORDER BY la_truong_nhom DESC, thu_tu, luc_tao") if self.db else []

    def tv(self, ma: str) -> dict | None:
        return self.db.mot("SELECT * FROM thanh_vien WHERE ma=?", (ma,)) if self.db else None

    def truong_nhom(self) -> dict | None:
        return self.db.mot("SELECT * FROM thanh_vien WHERE la_truong_nhom=1") if self.db else None

    def doi_mac_dinh(self):
        """Đội mặc định khi mở dự án lần đầu: Trưởng nhóm Claude + Lập trình 1 Antigravity (người dùng đã chọn)."""
        if self.db.mot("SELECT 1 AS c FROM thanh_vien"):
            return
        bay_gio = time.time()
        self.db.them("thanh_vien", {"ma": "truong_nhom", "ten": "Trưởng nhóm", "ai": "claude", "vai": "Trưởng nhóm",
                                    "nhiem_vu": "Điều phối, lập kế hoạch, giao việc, rà soát", "la_truong_nhom": 1,
                                    "ky_nang": [], "thu_tu": 0, "luc_tao": bay_gio})
        self.db.them("thanh_vien", {"ma": "laptrinh1", "ten": "Lập trình 1", "ai": "antigravity", "vai": "Lập trình",
                                    "nhiem_vu": "Viết code theo việc được giao", "la_truong_nhom": 0, "ky_nang": [],
                                    "thu_tu": 1, "luc_tao": bay_gio + 0.001})
        self._gan_theo_vai()

    def _viec_dang_mo_cua(self, ma_tv: str) -> list[dict]:
        return self.db.nhieu("SELECT * FROM viec WHERE nguoi=? AND trang_thai IN "
                             "('dang_lam','dang_sua_lai','bi_chan','cho_duyet') ORDER BY luc_cap_nhat DESC", (ma_tv,))

    def trang_thai_tv(self, t: dict) -> tuple[str, str, str]:
        """(mã trạng thái, câu "đang làm gì", thư mục đang làm)."""
        kn = self.kn_dang_chay(t["ma"])
        loi = self.loi_tv.get(t["ma"])
        cho_gio = self.cho_gio.get(t["ma"], 0)
        if not kn and not loi and cho_gio > time.time() and self.co_dang_cho(t["ma"]):
            return "tam_dung", (f"Chờ tới {time.strftime('%H:%M', time.localtime(cho_gio))}: {self.ten_ai(t['ai'])} đã hết số lượt mỗi giờ "
                                "bạn đặt trong Cài đặt. Nhắn cho người này thì làm ngay."), ""
        cho_quyen = any(x["loai"] in ("quyen", "duyet_ke_hoach") and x.get("nguoi") == t["ma"] for x in self.the_tam)
        if t["la_truong_nhom"]:
            if cho_quyen:
                return "xin_quyen", "Đang chờ bạn duyệt.", ""
            if kn:
                return "dang_lam", "Đang trả lời…", ""
            if loi:
                return loi[0], loi[1], ""
            ra_soat = self.db.mot("SELECT ma FROM viec WHERE trang_thai='cho_duyet' AND giao_thang=0 ORDER BY ma")
            if ra_soat and self.co_dang_cho(t["ma"]):
                return "dang_ra_soat", f"Sắp rà soát việc #{ra_soat['ma']}.", ""
            return "ranh", "Sẵn sàng. " + ("Được sửa code." if self.db.lay_cd("truong_nhom_sua_code", False) else "Không sửa code."), ""
        mo = self._viec_dang_mo_cua(t["ma"])
        thu_muc = ""
        if kn and kn.ma_viec:
            v = self.viec(kn.ma_viec)
            thu_muc = self.rel(v["thu_muc"]) if v and v.get("thu_muc") else ""
            st = "xin_quyen" if cho_quyen else ("dang_sua_lai" if v and v["trang_thai"] == "dang_sua_lai" else "dang_lam")
            return st, f"#{kn.ma_viec} {v['tieu_de'] if v else ''}", thu_muc
        if loi:
            return loi[0], loi[1], ""
        for trang_thai, mo_ta in (("dang_sua_lai", "Bị trả lại, chờ sửa"), ("dang_lam", "Đang làm dở"),
                                  ("bi_chan", "Đã hỏi trưởng nhóm, chờ trả lời"), ("cho_duyet", "Đã báo cáo")):
            v = next((x for x in mo if x["trang_thai"] == trang_thai), None)
            if v:
                if v["ket"]:
                    return "bi_chan", f"#{v['ma']} kẹt: bị trả lại nhiều lần, chờ bạn quyết", self.rel(v.get("thu_muc") or "")
                st = "dang_lam" if trang_thai == "dang_lam" else trang_thai
                if trang_thai == "cho_duyet":
                    co_the = any(x["loai"] == "gop" and x.get("viec") == v["ma"] for x in self.ds_the())
                    st, mo_ta = ("cho_duyet", "Đã báo cáo, chờ bạn duyệt") if co_the else ("cho_ra_soat", "Đã báo cáo, chờ trưởng nhóm rà soát")
                if self.ly_do_tam_dung() and trang_thai in ("dang_lam", "dang_sua_lai"):
                    st = "tam_dung"
                return st, f"#{v['ma']} {v['tieu_de']} · {mo_ta}", self.rel(v.get("thu_muc") or "")
        cho = self.db.mot("SELECT ma, tieu_de FROM viec WHERE nguoi=? AND trang_thai='cho_lam' ORDER BY giai_doan, ma",
                          (t["ma"],))
        if cho:
            return "ranh", f"Rảnh. Việc kế tiếp: #{cho['ma']} {cho['tieu_de']} (chờ mở)", ""
        return "ranh", "Rảnh, chờ việc.", ""

    def nhom_luot(self, t: dict) -> list[dict]:
        """Các hạn mức trong tài khoản của người này. Antigravity có hai: Gemini và Claude/GPT."""
        if t["ai"] != "antigravity":
            l = self.luot_cua(t["ai"], t["mo_hinh"] or "")
            return [{"ten": f"{self.ten_ai(t['ai'])} {l['goi']}".strip(), "dang_dung": True, "cua_so": l["cua_so"]}]
        dang = self.khoa_luot("antigravity", t["mo_hinh"] or "")
        return [{"ten": ten, "dang_dung": self.khoa_luot("antigravity", mh) == dang, "cua_so": self.luot_cua("antigravity", mh)["cua_so"]}
                for ten, mh in (("Gemini", ""), ("Claude/GPT", "claude"))]

    def rel(self, duong: str) -> str:
        if not duong or not self.du_an:
            return ""
        goc = self.du_an["duong_dan"].replace("\\", "/").rstrip("/") + "/"
        d = duong.replace("\\", "/")
        return d[len(goc):] if d.lower().startswith(goc.lower()) else d

    def xem_doi(self) -> list[dict]:
        if not self.db:
            return []
        kq = []
        for t in self.ds_tv():
            st, viec, thu_muc = self.trang_thai_tv(t)
            nang = next((k for k in list(self.kn.values()) if k.ma_tv == t["ma"] and getattr(k, "nang", False)), None)
            kq.append({**{k: t[k] for k in ("ma", "ten", "ai", "vai", "nhiem_vu", "ky_nang", "mo_hinh", "muc_nghi", "nguong_token",
                                          "ai_du_phong", "ai_goc", "anh")},
                       "doi_sang": self.doi_sang(t), "ten_mo_hinh": self.ten_mo_hinh(t),
                       "model_nang": self.ten_mo_hinh({"ai": nang.ai, "mo_hinh": nang.mo_hinh, "muc_nghi": nang.muc_nghi}) if nang else "",
                       "id": t["ma"], "la_truong_nhom": bool(t["la_truong_nhom"]), "trang_thai": st, "viec_hien_tai": viec,
                       "thu_muc": thu_muc, "luot": self.luot_cua(t["ai"], t["mo_hinh"] or ""), "chua_doc": self.chua_doc.get(t["ma"], 0),
                       "ket_noi": self.co_ket_noi(t["ma"]), "dang_chay": bool(kn := self.kn_dang_chay(t["ma"])),
                       "bat_dau": kn.luc_gui if kn else 0, "nhom_luot": self.nhom_luot(t),
                       # phiên còn dùng: của trưởng nhóm hoặc việc chưa xong; đang chạy thì lấy số mới nhất
                       "ngu_canh": (self.ngu_canh.get(t["ma"]) if kn else 0) or (self.db.mot(
                           "SELECT tong_token AS n FROM phien WHERE thanh_vien=? AND (ma_viec=0 OR ma_viec IN "
                           "(SELECT ma FROM viec WHERE trang_thai NOT IN ('xong','huy'))) ORDER BY luc_cuoi DESC LIMIT 1", (t["ma"],)) or {}).get("n") or 0,
                       "nguong": t["nguong_token"] or self.cd["nguong_token"],
                       "dem_nguoi": self.dem_nguoi.get(t["ma"], "")})
        return kq

    def xem_luot(self, bay_gio: float | None = None) -> list[dict]:
        """Giờ chạy thật trong ngày cho dòng thời gian. Lượt liền nhau (nghỉ dưới 5 phút) của cùng người, cùng việc gộp thành một thanh."""
        if not self.db:
            return []
        n = time.localtime(bay_gio or time.time())
        dau_ngay = time.mktime((n.tm_year, n.tm_mon, n.tm_mday, 0, 0, 0, 0, 0, -1))
        kq, cuoi = [], {}
        # lượt 'mat' (tắt app giữa chừng): ket_thuc là lúc mở lại app, nên lấy tin cuối người đó gửi trong lượt
        for r in self.db.nhieu(
                "SELECT thanh_vien, ma_viec, ai, bat_dau, trang_thai, CASE WHEN trang_thai='mat' THEN COALESCE((SELECT MAX(luc) FROM tin "
                "WHERE nguoi=thanh_vien AND luc BETWEEN bat_dau AND ket_thuc), bat_dau) ELSE ket_thuc END AS het "
                "FROM luot WHERE ket_thuc IS NULL OR ket_thuc>=? ORDER BY bat_dau", (dau_ngay,)):
            if r["het"] is not None and r["het"] < dau_ngay:
                continue
            t = cuoi.get(r["thanh_vien"])
            if t and (t["viec"], t["ai"]) == (r["ma_viec"], r["ai"]) and t["ket_thuc"] is not None and r["bat_dau"] - t["ket_thuc"] < 300:
                t["ket_thuc"], t["trang_thai"] = r["het"], r["trang_thai"]
                continue
            t = cuoi[r["thanh_vien"]] = {"nguoi": r["thanh_vien"], "viec": r["ma_viec"], "ai": r["ai"], "bat_dau": max(r["bat_dau"], dau_ngay),
                                         "ket_thuc": r["het"], "trang_thai": r["trang_thai"]}
            kq.append(t)
        return kq

    # ---------- chưa đọc ----------
    def dem_chua_doc(self, tin: dict):
        n = tin["nguoi"]
        if n in ("nguoi_dung", "he_thong") or tin["loai"] not in ("tin", "hoi"):
            return
        if tin.get("den") in ("", "nguoi_dung"):
            self.chua_doc[n] = self.chua_doc.get(n, 0) + 1

    def danh_dau_da_doc(self, ma_tv: str):
        self.chua_doc[ma_tv] = 0
        self.phat_phan("doi")

    # ---------- sửa đội ----------
    def _ma_moi(self, vai: str) -> str:
        goc = {"lập trình": "laptrinh", "kiểm thử": "kiemthu", "thiết kế": "thietke"}.get((vai or "").lower().strip()) \
            or slug(vai or "nhanvien", "nhanvien").replace("-", "")[:16] or "nhanvien"
        goc = re.sub(r"\d+$", "", goc) or "nhanvien"
        dung = {t["ma"] for t in self.ds_tv()}
        n = 1
        while f"{goc}{n}" in dung:
            n += 1
        return f"{goc}{n}"

    def _kiem_ai(self, ai: str) -> str:
        if ai not in AI_HOP_LE:
            raise LoiDuAn("AI không hợp lệ (chỉ có Claude, Antigravity, Codex và DeepSeek).")
        if ai not in self.ai_dung():
            raise LoiDuAn(f"Dự án này không dùng {self.ten_ai(ai)}. Muốn dùng thì bật trong Cài đặt dự án.")
        return ai

    def ai_dung(self) -> list[str]:
        """Các AI người dùng cho phép dùng trong dự án này (chưa chọn thì mọi AI theo gói; DeepSeek trả tiền theo token nên phải tự bật)."""
        return self.db.lay_cd("ai_dung", None) or [a for a in AI_HOP_LE if a != "deepseek"]

    def _kiem_du_phong(self, dp, ai: str) -> str:
        return self._kiem_ai(dp) if dp and dp != ai else ""

    @staticmethod
    def _kiem_mo_hinh(d: dict) -> dict:
        muc = d.get("muc_nghi") or ""
        return {"mo_hinh": str(d.get("mo_hinh") or "").strip()[:60], "muc_nghi": muc if muc in MUC_NGHI else ""}

    def lenh_them_thanh_vien(self, d):
        self.can_du_an()
        ten = (d.get("ten") or "").strip()
        vai = (d.get("vai") or "").strip()
        if not ten:
            raise LoiDuAn("Hãy đặt tên cho nhân viên.")
        if len(self.ds_tv()) >= 12:
            raise LoiDuAn("Đội tối đa 12 người.")
        ma = self._ma_moi(vai)
        self.db.them("thanh_vien", {"ma": ma, "ten": ten[:40], "ai": self._kiem_ai(d.get("ai", "claude")), "vai": vai[:40],
                                    "ai_du_phong": self._kiem_du_phong(d.get("ai_du_phong"), d.get("ai", "claude")),
                                    "nhiem_vu": (d.get("nhiem_vu") or "").strip()[:400], "la_truong_nhom": 0, **self._kiem_mo_hinh(d),
                                    "ky_nang": [], "thu_tu": len(self.ds_tv()), "nguoi_dung_tao": 1, "luc_tao": time.time()})
        self.he_thong(f"Đã thêm {ten} ({vai or 'chưa có vai'}).")
        self.chia_ky_nang([ma])
        self.phat_phan("doi")
        return {"ma": ma}

    def lenh_dat_anh(self, d):
        """Ảnh đại diện riêng: chọn trong bộ ảnh có sẵn (chon="vai:<tên>"), tải ảnh lên (tai=base64), hay về mặc định (chon="")."""
        self.can_du_an()
        t = self.tv(d.get("ma", ""))
        if not t:
            raise LoiDuAn("Không có người này trong đội.")
        chon = str(d.get("chon") or "")
        if d.get("tai"):
            chon = "anh:" + self._luu_anh([d["tai"]])[0]
        elif chon and not (re.fullmatch(r"vai:[a-z0-9-]+", chon) and (THU_MUC_ANH_VAI / f"{chon[4:]}.png").is_file()):
            raise LoiDuAn("Không có ảnh này.")
        self.db.chay("UPDATE thanh_vien SET anh=? WHERE ma=?", (chon or None, t["ma"]))
        self.phat_phan("doi")

    def lenh_sua_thanh_vien(self, d):
        self.can_du_an()
        t = self.tv(d.get("ma", ""))
        if not t:
            raise LoiDuAn("Không có người này trong đội.")
        thay = {}
        for k, n in (("ten", 40), ("vai", 40), ("nhiem_vu", 400)):
            if k in d:
                thay[k] = str(d[k] or "").strip()[:n]
        if "ten" in thay and not thay["ten"]:
            raise LoiDuAn("Tên không được để trống.")
        if "nguong_token" in d:
            v = d["nguong_token"]
            thay["nguong_token"] = None if v in (None, "", 0, "0") else min(1_000_000, max(10_000, int(v)))
        if "ky_nang" in d:
            thay["ky_nang"] = [str(x) for x in d["ky_nang"] or []][:12]
        doi_ai = "ai" in d and d["ai"] != t["ai"]
        if doi_ai:
            thay.update(ai=self._kiem_ai(d["ai"]), ai_goc="", mo_hinh_goc="", muc_nghi_goc="")  # tự chọn thì đây là AI chính thức
        if doi_ai or "mo_hinh" in d:  # tên model không dùng chung giữa các hãng: đổi AI mà không chọn thì về mặc định
            thay.update(self._kiem_mo_hinh(d))
        if "ai_du_phong" in d:
            thay["ai_du_phong"] = self._kiem_du_phong(d["ai_du_phong"], d.get("ai") or t["ai"])
        thay["nguoi_dung_tao"] = 1
        doi_vai = kho_vai.khoa({**t, **thay}) != kho_vai.khoa(t)
        if doi_vai:  # bỏ bộ kỹ năng của vai cũ, giữ cái người dùng tự thêm
            cu = kho_vai.cua(self._tep_vai, kho_vai.khoa(t))
            thay["ky_nang"] = [x for x in thay.get("ky_nang", t["ky_nang"] or []) if x not in cu]
        self.db.sua("thanh_vien", "ma", t["ma"], thay)
        if doi_vai:
            self.chia_ky_nang([t["ma"]])
        moi = {**t, **thay}
        if self.khoa_luot_tv(moi) != self.khoa_luot_tv(t):  # sang hạn mức khác: thẻ báo hết lượt cũ không còn đúng
            self.xoa_the_loai("het_luot", nguoi=t["ma"])
        if doi_ai:
            self.doi_ai_tv(t["ma"], d["ai"])
        elif "mo_hinh" in thay and (thay["mo_hinh"], thay["muc_nghi"]) != (t["mo_hinh"] or "", t["muc_nghi"]):
            self.he_thong(f"{t['ten']} đổi model từ lượt sau: {self.ten_mo_hinh(moi) or 'mặc định'}.")
            self.day(t["ma"])  # tin đang chờ vì hết lượt thì model mới chạy được ngay
        self.phat_phan("doi")

    def lenh_xoa_thanh_vien(self, d):
        self.can_du_an()
        t = self.tv(d.get("ma", ""))
        if not t:
            raise LoiDuAn("Không có người này trong đội.")
        if t["la_truong_nhom"]:
            raise LoiDuAn("Không xóa được trưởng nhóm. Muốn đổi AI thì sửa trong ⚙.")
        if self.db.mot("SELECT ma FROM viec WHERE nguoi=? AND trang_thai NOT IN ('xong','huy')", (t["ma"],)):
            raise LoiDuAn("Người này còn việc chưa xong. Hủy hoặc làm xong việc trước.")
        self.dong_ket_noi_tv(t["ma"])
        self.db.chay("DELETE FROM thanh_vien WHERE ma=?", (t["ma"],))
        self.db.chay("DELETE FROM hang_doi WHERE thanh_vien=?", (t["ma"],))
        self.he_thong(f"Đã bỏ {t['ten']} khỏi đội.")
        self.phat_phan("doi")

    def ap_dung_phan_vai(self, doi_moi: list[dict]) -> list[str]:
        """Áp dụng phương án phân vai. Người do người dùng tự sắp thì giữ nguyên."""
        thay, doi_vai = [], []
        hien = {t["ma"]: t for t in self.ds_tv()}
        for p in doi_moi[:12]:
            ma = (p.get("ma") or "").strip()
            ai = p.get("ai") if p.get("ai") in self.ai_dung() else self.ai_dung()[0]
            if ma in hien:
                t = hien[ma]
                if t["nguoi_dung_tao"] or t["la_truong_nhom"]:
                    continue
                self.db.sua("thanh_vien", "ma", ma, {"ten": str(p.get("ten") or t["ten"])[:40],
                                                     "vai": str(p.get("vai") or t["vai"])[:40],
                                                     "nhiem_vu": str(p.get("nhiem_vu") or t["nhiem_vu"])[:400]})
                if ai != t["ai"]:
                    self.db.sua("thanh_vien", "ma", ma, {"ai": ai, "ai_goc": "", "mo_hinh": "", "mo_hinh_goc": "", "muc_nghi": "", "muc_nghi_goc": ""})
                    self.doi_ai_tv(ma, ai)
                thay.append(f"sửa {p.get('ten') or t['ten']}")
                if kho_vai.khoa(self.tv(ma)) != kho_vai.khoa(t):
                    cu = kho_vai.cua(self._tep_vai, kho_vai.khoa(t))
                    self.db.sua("thanh_vien", "ma", ma, {"ky_nang": [x for x in t["ky_nang"] or [] if x not in cu]})
                    doi_vai.append(ma)
            elif len(self.ds_tv()) < 12:
                moi = self._ma_moi(p.get("vai", ""))
                self.db.them("thanh_vien", {"ma": moi, "ten": str(p.get("ten") or moi)[:40], "ai": ai,
                                            "vai": str(p.get("vai") or "")[:40], "nhiem_vu": str(p.get("nhiem_vu") or "")[:400],
                                            "la_truong_nhom": 0, "ky_nang": [], "thu_tu": len(self.ds_tv()),
                                            "luc_tao": time.time()})
                thay.append(f"thêm {p.get('ten') or moi} ({moi})")
                doi_vai.append(moi)
        if doi_vai:
            self.chia_ky_nang(doi_vai)
        self.phat_phan("doi")
        return thay
