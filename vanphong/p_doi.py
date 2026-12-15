"""Đội: trưởng nhóm và nhân viên (mục 3)."""

import re
import time

from .du_an import LoiDuAn
from .kien_thuc import slug

AI_HOP_LE = ("claude", "antigravity", "codex")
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
                                    "ky_nang": ["hoi-truoc-lam-sau", "ra-soat-git-diff"], "thu_tu": 0, "luc_tao": bay_gio})
        self.db.them("thanh_vien", {"ma": "laptrinh1", "ten": "Lập trình 1", "ai": "antigravity", "vai": "Lập trình",
                                    "nhiem_vu": "Viết code theo việc được giao", "la_truong_nhom": 0, "ky_nang": [],
                                    "thu_tu": 1, "luc_tao": bay_gio + 0.001})

    def _viec_dang_mo_cua(self, ma_tv: str) -> list[dict]:
        return self.db.nhieu("SELECT * FROM viec WHERE nguoi=? AND trang_thai IN "
                             "('dang_lam','dang_sua_lai','bi_chan','cho_duyet') ORDER BY luc_cap_nhat DESC", (ma_tv,))

    def trang_thai_tv(self, t: dict) -> tuple[str, str, str]:
        """(mã trạng thái, câu "đang làm gì", thư mục đang làm)."""
        kn = self.kn_dang_chay(t["ma"])
        loi = self.loi_tv.get(t["ma"])
        cho_quyen = any(x["loai"] in ("quyen", "duyet_ke_hoach") and x.get("nguoi") == t["ma"] for x in self.the_tam)
        if t["la_truong_nhom"]:
            if cho_quyen:
                return "xin_quyen", "Đang chờ bạn duyệt.", ""
            if kn:
                hd = self._hd_cuoi(t["ma"])
                return "dang_lam", hd or "Đang trả lời…", ""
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
            hd = self._hd_cuoi(t["ma"])
            st = "xin_quyen" if cho_quyen else ("dang_sua_lai" if v and v["trang_thai"] == "dang_sua_lai" else "dang_lam")
            return st, f"#{kn.ma_viec} {v['tieu_de'] if v else ''}" + (f" · {hd}" if hd else ""), thu_muc
        if loi:
            return loi[0], loi[1], ""
        for trang_thai, mo_ta in (("dang_sua_lai", "Bị trả lại, chờ sửa"), ("dang_lam", "Đang làm dở"),
                                  ("bi_chan", "Đã hỏi trưởng nhóm, chờ trả lời"), ("cho_duyet", "Đã báo cáo, chờ duyệt")):
            v = next((x for x in mo if x["trang_thai"] == trang_thai), None)
            if v:
                if v["ket"]:
                    return "bi_chan", f"#{v['ma']} kẹt: bị trả lại nhiều lần, chờ bạn quyết", self.rel(v.get("thu_muc") or "")
                st = "dang_lam" if trang_thai == "dang_lam" else trang_thai
                if self.ly_do_tam_dung() and trang_thai in ("dang_lam", "dang_sua_lai"):
                    st = "tam_dung"
                return st, f"#{v['ma']} {v['tieu_de']} · {mo_ta}", self.rel(v.get("thu_muc") or "")
        cho = self.db.mot("SELECT ma, tieu_de FROM viec WHERE nguoi=? AND trang_thai='cho_lam' ORDER BY giai_doan, ma",
                          (t["ma"],))
        if cho:
            return "ranh", f"Rảnh. Việc kế tiếp: #{cho['ma']} {cho['tieu_de']} (chờ mở)", ""
        return "ranh", "Rảnh, chờ việc.", ""

    def _hd_cuoi(self, ma_tv: str) -> str:
        dq = self.hoat_dong.get(ma_tv)
        if not dq:
            return ""
        x = dq[-1]
        return x["chu"] if time.time() - x["luc"] < 600 else ""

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
            kq.append({**{k: t[k] for k in ("ma", "ten", "ai", "vai", "nhiem_vu", "ky_nang", "mo_hinh", "nguong_token")},
                       "id": t["ma"], "la_truong_nhom": bool(t["la_truong_nhom"]), "trang_thai": st, "viec_hien_tai": viec,
                       "thu_muc": thu_muc, "luot": self.luot_cua(t["ai"]), "chua_doc": self.chua_doc.get(t["ma"], 0),
                       "ket_noi": self.co_ket_noi(t["ma"]), "dang_chay": bool(self.kn_dang_chay(t["ma"])),
                       "ngu_canh": self.ngu_canh.get(t["ma"], 0),
                       "nguong": t["nguong_token"] or self.cd["nguong_token"],
                       "dem_nguoi": self.dem_nguoi.get(t["ma"], "")})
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
            raise LoiDuAn("AI không hợp lệ (chỉ có Claude, Antigravity và Codex ở bản này).")
        return ai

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
                                    "nhiem_vu": (d.get("nhiem_vu") or "").strip()[:400], "la_truong_nhom": 0,
                                    "ky_nang": [], "thu_tu": len(self.ds_tv()), "nguoi_dung_tao": 1, "luc_tao": time.time()})
        self.he_thong(f"Đã thêm {ten} ({vai or 'chưa có vai'}).")
        self.phat_phan("doi")
        return {"ma": ma}

    def lenh_sua_thanh_vien(self, d):
        self.can_du_an()
        t = self.tv(d.get("ma", ""))
        if not t:
            raise LoiDuAn("Không có người này trong đội.")
        thay = {}
        for k, n in (("ten", 40), ("vai", 40), ("nhiem_vu", 400), ("mo_hinh", 60)):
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
            thay["ai"] = self._kiem_ai(d["ai"])
        thay["nguoi_dung_tao"] = 1
        self.db.sua("thanh_vien", "ma", t["ma"], thay)
        if doi_ai:
            self.doi_ai_tv(t["ma"], d["ai"])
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
        thay = []
        hien = {t["ma"]: t for t in self.ds_tv()}
        for p in doi_moi[:12]:
            ma = (p.get("ma") or "").strip()
            ai = p.get("ai") if p.get("ai") in AI_HOP_LE else "claude"
            if ma in hien:
                t = hien[ma]
                if t["nguoi_dung_tao"] or t["la_truong_nhom"]:
                    continue
                self.db.sua("thanh_vien", "ma", ma, {"ten": str(p.get("ten") or t["ten"])[:40],
                                                     "vai": str(p.get("vai") or t["vai"])[:40],
                                                     "nhiem_vu": str(p.get("nhiem_vu") or t["nhiem_vu"])[:400]})
                if ai != t["ai"]:
                    self.db.sua("thanh_vien", "ma", ma, {"ai": ai})
                    self.doi_ai_tv(ma, ai)
                thay.append(f"sửa {p.get('ten') or t['ten']}")
            elif len(self.ds_tv()) < 12:
                moi = self._ma_moi(p.get("vai", ""))
                self.db.them("thanh_vien", {"ma": moi, "ten": str(p.get("ten") or moi)[:40], "ai": ai,
                                            "vai": str(p.get("vai") or "")[:40], "nhiem_vu": str(p.get("nhiem_vu") or "")[:400],
                                            "la_truong_nhom": 0, "ky_nang": [], "thu_tu": len(self.ds_tv()),
                                            "luc_tao": time.time()})
                thay.append(f"thêm {p.get('ten') or moi} ({moi})")
        self.phat_phan("doi")
        return thay
