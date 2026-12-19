"""Phiếu việc, thư mục riêng theo việc, cổng kiểm tra, gộp vào dự án chính (mục 4)."""

import datetime
import re
import shutil
import threading
import time
from pathlib import Path

from . import cong_kiem, git_viec, kho_vai, kien_thuc, loi_dan
from .du_an import THU_MUC_DU_LIEU, LoiDuAn

MO = ("cho_lam", "dang_lam", "bi_chan", "cho_duyet", "dang_sua_lai")
TEN_TRANG_THAI = {"cho_lam": "chờ làm", "dang_lam": "đang làm", "bi_chan": "bị chặn", "cho_duyet": "chờ duyệt",
                  "dang_sua_lai": "đang sửa lại", "xong": "xong", "huy": "hủy"}
TEP_DUNG_CHUNG = {"package.json", "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "requirements.txt", "pyproject.toml",
                  "setup.py", "setup.cfg", "cargo.toml", "go.mod", ".gitignore", "tsconfig.json", "main.py", "app.py",
                  "index.js", "index.ts", "chay.py", "manage.py", "dockerfile"}
GOI_Y_RA_SOAT_TU = 8


class PhanViec:
    _khoa_phan = threading.Lock()

    # ---------- đọc ----------
    def viec(self, ma) -> dict | None:
        return self.db.mot("SELECT * FROM viec WHERE ma=?", (int(ma or 0),)) if self.db and ma else None

    def nhanh_chinh(self) -> str:
        if not self.du_an.get("nhanh"):
            self.du_an["nhanh"] = git_viec.nhanh_hien_tai(self.du_an["duong_dan"]) or "master"
        return self.du_an["nhanh"]

    def _ly_do_chua_mo(self, v: dict, tat_ca: list[dict]) -> str:
        if v["ket"]:
            return "kẹt"
        theo_ma = {x["ma"]: x for x in tat_ca}
        cho = [m for m in v["bi_chan_boi"] or [] if theo_ma.get(m, {}).get("trang_thai") not in ("xong", "huy")]
        if cho:
            return "chờ " + ", ".join(f"#{m}" for m in cho)
        if v["bi_chan_boi"]:
            return ""  # đã khai cần kết quả của việc nào thì chỉ đợi đúng việc đó, không đợi cả giai đoạn trước
        truoc = [x for x in tat_ca if x["giai_doan"] < v["giai_doan"] and x["trang_thai"] not in ("xong", "huy")]
        if truoc:
            return f"chờ giai đoạn {min(x['giai_doan'] for x in truoc)} xong"
        return ""

    def xem_tien_do(self, db=None) -> dict:
        """Tiến độ của kế hoạch đang làm (chưa có kế hoạch thì cả dự án). Bước chưa giao tính là một việc chưa xong."""
        db = db or self.db
        if not db:
            return {"xong": 0, "mo": 0, "chua_giao": 0, "ket": False, "ten_gd": []}
        moc = db.lay_cd("ke_hoach_duyet")
        ds = db.nhieu("SELECT trang_thai, giai_doan, ket FROM viec WHERE ma>? AND trang_thai!='huy'", (moc or 0,))
        xong = sum(v["trang_thai"] == "xong" for v in ds)
        buoc = db.lay_cd("ke_hoach_buoc", 0) if moc is not None else 0
        return {"xong": xong, "mo": len(ds) - xong, "chua_giao": max(0, buoc - len({v["giai_doan"] for v in ds})),
                "ket": any(v["ket"] and v["trang_thai"] != "xong" for v in ds),
                "ten_gd": self._ten_giai_doan(db, buoc)}

    @staticmethod
    def _ten_giai_doan(db, buoc: int) -> list[str]:
        """Tên ngắn từng giai đoạn, lấy từ mục "Các bước" của kế hoạch đã duyệt. Không khớp số bước thì để trống."""
        m = re.search(r"\n\nCác bước\n(.*?)(?:\n\n|\Z)", db.lay_cd("ke_hoach_chu") or "", re.S)
        ds = re.findall(r"^- (.+)$", m[1], re.M) if m else []
        if len(ds) != buoc:
            return [""] * buoc
        ds = [re.sub(r"^(?:(?:giai đoạn|bước)\s*)?\d+\s*[.:)–-]\s*", "", x.strip(), flags=re.I) for x in ds]
        return [(x.split(": ")[0] if len(x.split(": ")[0]) <= 60 else x)[:80] for x in ds]

    def xem_viec(self) -> list[dict]:
        if not self.db:
            return []
        ds = self.db.nhieu("SELECT * FROM viec ORDER BY giai_doan, ma")
        lam = {r["ma_viec"]: r["giay"] for r in self.db.nhieu("SELECT ma_viec, SUM(COALESCE(ket_thuc, ?) - bat_dau) AS giay FROM luot "
                                                             "WHERE ma_viec IS NOT NULL AND trang_thai!='mat' GROUP BY ma_viec", (time.time(),))}
        kq = []
        for v in ds:
            kq.append({**{k: v[k] for k in ("ma", "tieu_de", "muc_tieu", "tieu_chi", "pham_vi", "linh_vuc", "nguoi", "giai_doan",
                                            "bi_chan_boi", "trang_thai", "so_tra_lai", "nhanh", "tom_tat", "ky_nang", "thu")},
                       "ket": bool(v["ket"]), "giao_thang": bool(v["giao_thang"]), "thu_muc": self.rel(v["thu_muc"] or ""),
                       "cong": cong_kiem.tom_tat(v["cong"]) if isinstance(v["cong"], dict) else "",
                       "cong_dat": v["cong"].get("dat") if isinstance(v["cong"], dict) else None,
                       "chua_mo": self._ly_do_chua_mo(v, ds) if v["trang_thai"] == "cho_lam" else "",
                       "luc_cap_nhat": v["luc_cap_nhat"], "giay_lam": lam.get(v["ma"], 0)})
        return kq

    def bang_viec_chu(self) -> str:
        ds = self.db.nhieu("SELECT * FROM viec WHERE trang_thai NOT IN ('xong','huy') OR luc_cap_nhat > ? ORDER BY giai_doan, ma",
                           (time.time() - 86400,))
        if not ds:
            return "(chưa có việc nào)"
        return "\n".join(f"- #{v['ma']} [giai đoạn {v['giai_doan']}] {v['tieu_de']} — {TEN_TRANG_THAI.get(v['trang_thai'])}"
                         f"{', kẹt' if v['ket'] else ''}, {v['nguoi'] or 'chưa giao'}, phạm vi: {', '.join(v['pham_vi']) or 'không giới hạn'}"
                         for v in ds)

    def brief_thu(self, v: dict) -> str:
        """Người thử chỉ nhận yêu cầu, không nhận lời giải thích của người làm, để thử khách quan."""
        lam = [x for x in self._viec_giai_doan(v["giai_doan"]) if not x["thu"] and x["trang_thai"] == "xong" and x["ma"] < v["ma"]]
        dong = [f"# Việc #{v['ma']}: {v['tieu_de']}",
                "Chạy thử như người dùng thật, trên bản đã gộp mới nhất. Không rà code, không sửa tệp nào; thay đổi trong thư mục này sẽ bị bỏ.",
                f"Kế hoạch người dùng đã duyệt:\n{str(self.db.lay_cd('ke_hoach_chu', '') or '(không ghi)')[:6000]}",
                f"Các việc của giai đoạn {v['giai_doan']} (chỉ thử phần này, phần của giai đoạn sau chưa có là bình thường):\n"
                + "\n".join(f"- #{x['ma']} {x['tieu_de']}: {x['muc_tieu'][:600]}" + "".join(f"\n  - Tiêu chí: {c}" for c in x["tieu_chi"]) for x in lam),
                f"Thư mục làm việc: {v['thu_muc']}", *self._chu_kinh_nghiem(v)]
        if self.lenh_da_duyet():
            dong.append("Lệnh đã được duyệt sẵn (chạy đúng nguyên văn thì không phải xin phép):\n" + "\n".join(f"- {x}" for x in self.lenh_da_duyet()))
        dong.append("Thử từng tiêu chí, thêm vài trường hợp dễ sai (bỏ trống, nhập sai, làm lại hai lần). Xong thì gọi bao_cao_xong với "
                    "dat=true nếu các tiêu chí đều đạt và dùng bình thường không hỏng; không thì dat=false và loi là danh sách, mỗi lỗi ghi: làm gì, mong đợi gì, thấy gì. "
                    "Trường hợp hiếm mà kế hoạch và tiêu chí không nhắc tới thì ghi trong tom_tat là góp ý, không tính là lỗi (mỗi lỗi là thêm một vòng sửa). "
                    "Chỗ nào không thử được thì nói rõ trong tom_tat, đừng tính là đạt.")
        return "\n\n".join(dong)

    def _chu_kinh_nghiem(self, v: dict) -> list[str]:
        t = self.tv(v["nguoi"])
        bai = kien_thuc.chon_kinh_nghiem(self._tep_kn, {kho_vai.khoa(t), kho_vai.CA_DOI},
                                         " ".join([v["tieu_de"], v["muc_tieu"], v["linh_vuc"], *v["tieu_chi"], *v["pham_vi"]])) if t else []
        return ["Kinh nghiệm của vai bạn từ các dự án trước (trái với yêu cầu của việc này thì theo yêu cầu):\n"
                + "\n".join(f"- [{b['ma']}] {b['quy_tac']}" for b in bai)] if bai else []

    def brief_viec(self, v: dict, moi: bool = False) -> str:
        if v["thu"]:
            return self.brief_thu(v)
        bh = kien_thuc.chon_bai_hoc(self.du_an["duong_dan"], v["linh_vuc"], v["pham_vi"])
        dong = [f"# Việc #{v['ma']}: {v['tieu_de']}", f"Mục tiêu: {v['muc_tieu']}"]
        if v["tieu_chi"]:
            dong.append("Tiêu chí xong:\n" + "\n".join(f"- {x}" for x in v["tieu_chi"]))
        dong.append("Phạm vi tệp được sửa:\n" + ("\n".join(f"- {x}" for x in v["pham_vi"]) if v["pham_vi"]
                                                   else "- không giới hạn (việc người dùng giao thẳng); vẫn chỉ sửa trong thư mục này"))
        dong.append(f"Thư mục làm việc: {v['thu_muc']} (nhánh {v['nhanh']})")
        if bh:
            dong.append("Bài học kèm theo (rút ra từ lỗi trước):\n" + "\n".join(f"- [{b['ma']}] {b['quy_tac']}" for b in bh))
        dong += self._chu_kinh_nghiem(v)
        bg = loi_dan.doc_ban_giao(self.du_an["duong_dan"], f"viec-{v['ma']}") if moi else {}
        if bg.get("Việc đã làm gần nhất", "(chưa có)") not in ("", "(chưa có)") or bg.get(loi_dan.TIEN_DO):
            dong.append("Việc này đã làm dở ở phiên trước, tệp vẫn còn trong thư mục. Xem lại phần đã làm rồi làm tiếp từ đó. Bản bàn giao:\n" + loi_dan.chu_ban_giao(self.du_an["duong_dan"], f"viec-{v['ma']}"))
        if moi and (nen := loi_dan.chu_nen(self.du_an["duong_dan"], f"viec-{v['ma']}")):
            dong.append(nen)
        lenh = self.lenh_da_duyet()
        if lenh:
            dong.append("Lệnh kiểm tra đã được duyệt sẵn (chạy đúng nguyên văn thì không phải xin phép):\n"
                        + "\n".join(f"- {x}" for x in lenh))
        dong.append("Xong thì gọi bao_cao_xong. Chưa rõ thì hoi_truong_nhom rồi dừng lượt.")
        return "\n\n".join(dong)

    def lenh_da_duyet(self) -> list[str]:
        lk = self.db.lay_cd("lenh_kiem", {}) or {}
        return [x for x in (lk.get("test"), lk.get("kiem_loi")) if x] if lk.get("da_duyet") else []

    def _don_thu_muc(self, v: dict):
        """Xóa thư mục riêng của việc đã đóng (giữ nhánh). Chưa xóa được thì lần mở app sau thử lại."""
        with self._khoa_moc:
            git_viec.bo_moc(self.du_an["duong_dan"], v["ma"])
            self._tep_chi_muc(v["ma"]).unlink(missing_ok=True)
        if v.get("thu_muc") and Path(v["thu_muc"]).exists():
            if not git_viec.xoa_worktree(self.du_an["duong_dan"], v["thu_muc"]):
                self._ghi_nhat_ky_viec(v["ma"], f"Chưa xóa được thư mục {self.rel(v['thu_muc'])} (đang có chương trình dùng). "
                                                "Lần mở app sau sẽ thử lại.")

    def _ghi_nhat_ky_viec(self, ma: int, chu: str):
        self.them_tin("nhat_ky", "he_thong", chu, ma_viec=ma)

    def _doi_trang_thai(self, ma: int, trang_thai: str, **them):
        self.db.sua("viec", "ma", ma, {"trang_thai": trang_thai, "luc_cap_nhat": time.time(), **them})
        if trang_thai in ("xong", "huy"):
            self.kd_viec_doi(ma, trang_thai)

    # ---------- tạo việc ----------
    def tao_viec(self, nguoi: str, tieu_de: str, muc_tieu: str, tieu_chi: list, pham_vi: list, giai_doan: int = 1,
                 bi_chan_boi: list | None = None, linh_vuc: str = "", giao_thang: bool = False, thu: int = 0) -> int:
        t = self.tv(nguoi)
        if not t or t["la_truong_nhom"]:
            raise LoiDuAn(f"Không có nhân viên mã {nguoi}. Đội: " + ", ".join(x["ma"] for x in self.ds_tv() if not x["la_truong_nhom"]))
        if not (tieu_de or "").strip():
            raise LoiDuAn("Việc cần có tiêu đề.")
        pham_vi = [git_viec._chuan(str(p)) for p in pham_vi or [] if str(p).strip()]
        if not giao_thang and not thu and not pham_vi:
            raise LoiDuAn("Hãy ghi phạm vi tệp được sửa (pham_vi), ví dụ [\"src/auth/**\"].")
        chan = [int(x) for x in bi_chan_boi or []]
        truoc, them = set(), list(chan)  # mọi việc phải xong trước việc này, kể cả gián tiếp
        while them:
            m = them.pop()
            if m not in truoc:
                truoc.add(m)
                them += (self.viec(m) or {}).get("bi_chan_boi") or []
        gd = int(giai_doan or 1)
        for v in self.db.nhieu(f"SELECT * FROM viec WHERE trang_thai IN {MO} AND pham_vi != '[]'"):
            # phải đợi nhau thì không bao giờ sửa cùng lúc; việc không khai bi_chan_boi thì đợi cả giai đoạn trước
            if v["ma"] in truoc or (not chan and v["giai_doan"] < gd) or \
                    (v["trang_thai"] == "cho_lam" and not v["bi_chan_boi"] and v["giai_doan"] > gd):
                continue
            cn = git_viec.chong_nhau(pham_vi, v["pham_vi"])
            if cn:
                raise LoiDuAn(f"Phạm vi chồng với việc đang mở #{v['ma']} ({v['tieu_de']}): {cn[0][0]} ↔ {cn[0][1]}. "
                              "Hãy chia phạm vi không giao nhau, hoặc đặt bi_chan_boi để làm tuần tự sau việc đó.")
        for m in chan:
            if not self.viec(m):
                raise LoiDuAn(f"Không có việc #{m} để chờ.")
        bay_gio = time.time()
        ma = self.db.them("viec", {"tieu_de": tieu_de.strip()[:200], "muc_tieu": (muc_tieu or "").strip()[:4000],
                                   "tieu_chi": [str(x)[:300] for x in tieu_chi or []][:20], "pham_vi": pham_vi[:40],
                                   "linh_vuc": (linh_vuc or "").strip()[:60], "nguoi": nguoi, "giai_doan": max(1, int(giai_doan or 1)),
                                   "bi_chan_boi": chan, "trang_thai": "cho_lam", "giao_thang": int(giao_thang), "thu": thu,
                                   "luc_tao": bay_gio, "luc_cap_nhat": bay_gio})
        loi_dan.ghi_ban_giao(self.du_an["duong_dan"], f"viec-{ma}", {
            "Mục tiêu": muc_tieu, "Tiêu chí xong": "\n".join(f"- {x}" for x in tieu_chi or []) or "(theo yêu cầu)"})
        self.phat_phan("viec", "doi")
        return ma

    def ky_nang_nap(self, t: dict, v: dict | None) -> list[str]:
        """Của cả đội, của người này, và của việc (việc giao từ trước khi có kho theo vai)."""
        return list(dict.fromkeys(self.db.lay_cd("ky_nang_chung", []) + (t["ky_nang"] or []) + (v["ky_nang"] if v else [])))

    def giao_thang(self, t: dict, noi: str, anh: list | None = None):
        """Người dùng nhắn thẳng cho nhân viên (mục 11). Đang có việc thì tin vào việc đó; rảnh thì tạo việc giao thẳng."""
        mo = self._viec_dang_mo_cua(t["ma"])
        uu = next((v for v in mo if v["trang_thai"] in ("dang_lam", "dang_sua_lai")), None) or (mo[0] if mo else None)
        if uu:
            self.them_tin("tin", "nguoi_dung", noi, den=t["ma"], ma_viec=uu["ma"], du_lieu={"anh": anh} if anh else None)
            if uu["trang_thai"] in ("bi_chan", "cho_duyet") and not uu["ket"]:
                self._doi_trang_thai(uu["ma"], "dang_lam")
            self.xep_hang(t["ma"], uu["ma"], f"Người dùng nhắn thẳng cho bạn (việc #{uu['ma']}):\n{noi}", tu_nguoi_dung=True, anh=anh)
            return
        tieu_de = " ".join(noi.split())[:70] + ("…" if len(noi) > 70 else "")
        ma = self.tao_viec(t["ma"], tieu_de, noi, [], [], giai_doan=1, giao_thang=True)
        self.them_tin("tin", "nguoi_dung", noi, den=t["ma"], ma_viec=ma, du_lieu={"anh": anh} if anh else None)
        self.them_nhac("tn", f"Người dùng đã giao thẳng việc #{ma} cho {t['ten']}: {tieu_de}")
        self._nhan(ma, t["ma"], ep=True)
        self.xep_hang(t["ma"], ma, f"Người dùng giao thẳng cho bạn:\n{noi}", tu_nguoi_dung=True, anh=anh)

    # ---------- nhận việc (khóa bằng một lệnh UPDATE có điều kiện) ----------
    def _nhan(self, ma: int, ma_tv: str, ep: bool = False) -> bool:
        cur = self.db.chay("UPDATE viec SET trang_thai='dang_lam', nguoi=?, luc_cap_nhat=? WHERE ma=? AND trang_thai='cho_lam' "
                           "AND khoa_luot IS NULL AND ket=0 AND (nguoi IS NULL OR nguoi=?)", (ma_tv, time.time(), ma, ma_tv))
        if cur.rowcount != 1:
            return False
        try:
            tm, nh = git_viec.tao_worktree(self.du_an["duong_dan"], ma, self.nhanh_chinh())
        except RuntimeError as e:
            self._doi_trang_thai(ma, "cho_lam")
            self.he_thong(str(e), ma_viec=ma)
            return False
        self.db.sua("viec", "ma", ma, {"thu_muc": tm, "nhanh": nh})
        self.chup_moc(ma, "Lúc bắt đầu")
        t = self.tv(ma_tv)
        self._ghi_nhat_ky_viec(ma, f"{t['ten'] if t else ma_tv} nhận việc #{ma}. Thư mục {self.rel(tm)}, nhánh {nh}.")
        if not ep:
            self.xep_hang(ma_tv, ma, f"Bắt đầu việc #{ma}.", day=False)
        self.phat_phan("viec", "doi")
        return True

    def phan_viec(self):
        """Mỗi nhân viên rảnh nhận việc kế tiếp đã mở của mình (giai đoạn trước xong, việc chặn đã xong)."""
        if not self.db or self.tam_dung:
            return
        with self._khoa_phan:
            tat_ca = self.db.nhieu("SELECT * FROM viec ORDER BY giai_doan, ma")
            for t in self.ds_tv():
                if t["la_truong_nhom"] or t["ma"] in self.tv_dung:
                    continue
                if any(v["nguoi"] == t["ma"] and v["trang_thai"] in ("dang_lam", "dang_sua_lai") for v in tat_ca):
                    continue
                for v in tat_ca:
                    if v["nguoi"] == t["ma"] and v["trang_thai"] == "cho_lam" and not self._ly_do_chua_mo(v, tat_ca):
                        if self._nhan(v["ma"], t["ma"]):
                            self.day(t["ma"])
                            break

    # ---------- nhân viên báo xong, hỏi lại ----------
    def bao_cao_xong(self, kn, ts: dict) -> str:
        v = self.viec(kn.ma_viec)
        if not v or v["nguoi"] != kn.ma_tv or v["trang_thai"] not in ("dang_lam", "dang_sua_lai", "bi_chan"):
            raise LoiDuAn("Bạn không có việc nào đang làm để báo xong.")
        if v["thu"]:
            return self._bao_cao_thu(v, ts)
        du_an = self.du_an["duong_dan"]
        loi_dan.ghi_ban_giao(du_an, f"viec-{v['ma']}", {
            "Việc đã làm gần nhất": ts.get("viec_da_lam") or ts.get("tom_tat"), "Vướng mắc và quyết định": ts.get("vuong_mac"),
            "Bước tiếp theo": ts.get("buoc_tiep")})
        try:
            git_viec.commit_tat_ca(v["thu_muc"], f"Việc #{v['ma']}: {(ts.get('tom_tat') or v['tieu_de'])[:200]}")
        except RuntimeError as e:
            raise LoiDuAn(str(e))
        tep = git_viec.tep_doi(du_an, self.nhanh_chinh(), v["nhanh"])
        loi_dan.ghi_ban_giao(du_an, f"viec-{v['ma']}", {"Tệp đã đụng tới": "\n".join(f"- {x}" for x in tep) or "(không đổi tệp nào)"})
        self._doi_trang_thai(v["ma"], "cho_duyet", tom_tat=str(ts.get("tom_tat") or "")[:2000], tep_doi=tep[:200], cong=None)
        noi = (f"Báo cáo việc #{v['ma']}: {ts.get('tom_tat', '')}"
               + (f"\nLệnh đã chạy: {', '.join(ts.get('lenh_da_chay') or [])}" if ts.get("lenh_da_chay") else "")
               + (f"\nKết quả test: {ts.get('ket_qua_test')}" if ts.get("ket_qua_test") else ""))
        self.them_tin("bao_cao", kn.ma_tv, noi, den="truong_nhom", ma_viec=v["ma"], du_lieu=ts)
        self.khong_tien_trien.pop(v["ma"], None)
        self._nen(self._chay_cong, v["ma"])
        return (f"Đã ghi báo cáo và commit việc #{v['ma']} ({len(tep)} tệp đổi). App đang chạy cổng kiểm tra; "
                "kết quả sẽ báo lại nếu cần sửa. Kết thúc lượt ở đây.")

    def hoi_truong_nhom(self, kn, ts: dict) -> str:
        v = self.viec(kn.ma_viec)
        if not v:
            raise LoiDuAn("Bạn chưa có việc.")
        tn = self.truong_nhom()
        chan = ts.get("chan", True) is not False
        if chan:
            self._doi_trang_thai(v["ma"], "bi_chan")
        noi = f"{ts.get('tom_tat', '')}" + (f"\n{ts['chi_tiet']}" if ts.get("chi_tiet") else "") + (
            "\nLựa chọn: " + " / ".join(ts.get("lua_chon") or []) if ts.get("lua_chon") else "")
        self.them_tin("hoi", kn.ma_tv, noi, den=tn["ma"], ma_viec=v["ma"], du_lieu=ts)
        t = self.tv(kn.ma_tv)
        self.xep_hang(tn["ma"], 0, f"{t['ten']} ({t['ma']}) hỏi về việc #{v['ma']} «{v['tieu_de']}»:\n{noi}\n\n"
                                   "Tự quyết và trả lời ngay bằng tra_loi_nhan_vien. Chỉ hoi_nguoi_dung trước nếu thuộc nhóm "
                                   "bắt buộc phải hỏi người dùng (mục 3 trong cách làm).")
        self.phat_phan("viec", "doi")
        return "Đã gửi câu hỏi cho trưởng nhóm. Kết thúc lượt và chờ trả lời." if chan else "Đã gửi câu hỏi, bạn làm tiếp được."

    def tra_loi_nhan_vien(self, ma: int, quyet_dinh: str, ly_do: str = "") -> str:
        v = self.viec(ma)
        if not v or v["trang_thai"] in ("xong", "huy"):
            raise LoiDuAn(f"Không có việc #{ma} đang mở.")
        if v["trang_thai"] == "bi_chan" and not v["ket"]:
            self._doi_trang_thai(ma, "dang_lam")
        tn = self.truong_nhom()
        noi = quyet_dinh + (f"\nLý do: {ly_do}" if ly_do else "")
        self.them_tin("tra_loi", tn["ma"], noi, den=v["nguoi"], ma_viec=ma)
        self.xep_hang(v["nguoi"], ma, f"Trưởng nhóm trả lời về việc #{ma}:\n{noi}\nLàm tiếp việc.")
        return f"Đã gửi câu trả lời cho {v['nguoi']}."

    # ---------- cổng kiểm tra ----------
    def _chay_cong(self, ma: int):
        v = self.viec(ma)
        if not v:
            return
        du_an = self.du_an["duong_dan"]
        tep = git_viec.tep_doi(du_an, self.nhanh_chinh(), v["nhanh"])
        ngoai = git_viec.ngoai_pham_vi(tep, v["pham_vi"])
        lenh = self.db.lay_cd("lenh_kiem", {}) or {}
        self.ghi_hoat_dong(v["nguoi"], f"Cổng kiểm tra việc #{ma}…", "dang_chay")
        kq = cong_kiem.chay_cong(v["thu_muc"], tep, ngoai, lenh)
        if not lenh.get("da_duyet"):
            kq["phan"].append({"ten": "Lệnh test, kiểm lỗi", "dat": True, "ra": "Chưa đặt (xem Cài đặt dự án)"})
        self.db.sua("viec", "ma", ma, {"cong": kq})
        self._ghi_nhat_ky_viec(ma, f"Cổng kiểm tra việc #{ma}: " + ("đạt" if kq["dat"] else "trượt") + "\n" + cong_kiem.tom_tat(kq))
        if not kq["dat"]:
            hong = next(x for x in kq["phan"] if not x["dat"])
            if ngoai:
                quy_tac = f"Chỉ sửa tệp trong phạm vi được giao; tệp {', '.join(ngoai[:3])} nằm ngoài phạm vi. Cần sửa thì hỏi trưởng nhóm trước."
            else:
                quy_tac = f"Chạy `{hong['ten'].split(': ', 1)[-1]}` và sửa cho đạt trước khi báo xong."
            self.tra_lai(ma, "cong", [f"{hong['ten']} không đạt:\n{hong['ra'][-1200:]}"], [], "", quy_tac=quy_tac)
            return
        if v["giao_thang"]:
            self._de_xuat_gop(ma, v["tom_tat"] or v["tieu_de"], [], tu_nhan_vien=True)
            return
        self.dem_ra_soat.pop(ma, None)  # chưa gửi yêu cầu rà soát thì chưa nhắc
        self.xep_ra_soat(ma)
        self.phat_phan("viec", "doi")

    def chu_dang_trong(self) -> str:
        """Câu nhắc trưởng nhóm về những người không có việc nào, để không ai ngồi chơi khi kế hoạch còn phần làm được."""
        ban = {v["nguoi"] for v in self.db.nhieu(f"SELECT nguoi FROM viec WHERE trang_thai IN {MO}")}
        ds = [f"{t['ten']} ({t['ma']}, {t['vai'] or 'nhân viên'})" for t in self.ds_tv() if not t["la_truong_nhom"] and t["ma"] not in ban]
        return f" Đang chưa có việc: {', '.join(ds)}. Kế hoạch còn phần nào làm được ngay thì giao luôn, không tự thêm việc ngoài kế hoạch." if ds else ""

    def xep_ra_soat(self, ma: int, day: bool = True):
        """Gửi trưởng nhóm đủ thông tin để rà soát một việc đã qua cổng kiểm tra."""
        v, du_an = self.viec(ma), self.du_an["duong_dan"]
        kq, tn = v["cong"], self.truong_nhom()
        if not git_viec.tep_doi(du_an, self.nhanh_chinh(), v["nhanh"]):
            noi_dung_doi = "(Nhân viên không đổi tệp nào.)"
        else:
            tk = git_viec.thong_ke(du_an, self.nhanh_chinh(), v["nhanh"])
            noi_dung_doi = ("Tệp đã đổi:\n" + "\n".join(f"- {x['ten']} (+{x['them']} −{x['bot']})" for x in tk)
                            + "\n\nPhần code đã đổi so với nhánh chính:\n```diff\n" + git_viec.diff(du_an, self.nhanh_chinh(), v["nhanh"]) + "\n```")
        self.xep_hang(tn["ma"], 0, (
            f"Việc #{ma} «{v['tieu_de']}» của {v['nguoi']} đã qua cổng kiểm tra tự động.\n"
            f"Mục tiêu: {v['muc_tieu']}\nTiêu chí xong:\n" + "\n".join(f"- {x}" for x in v["tieu_chi"]) +
            f"\nBáo cáo của nhân viên: {v['tom_tat']}\nKết quả cổng:\n{cong_kiem.tom_tat(kq)}\n\n{noi_dung_doi}\n\n"
            "Hãy rà soát. Còn lỗi thì tra_lai_viec (danh sách lỗi cụ thể). Hết lỗi thì de_xuat_gop." + self.chu_dang_trong()), day=day)
        self.dem_ra_soat.setdefault(ma, 0)

    def _cho_ra_soat(self) -> list[dict]:
        """Việc đã báo xong, qua cổng, mà trưởng nhóm chưa kết luận: chưa có thẻ duyệt cho người dùng."""
        co_the = {x.get("viec") for x in self.ds_the() if x["loai"] == "gop"}
        return [v for v in self.db.nhieu("SELECT * FROM viec WHERE trang_thai='cho_duyet' AND giao_thang=0 AND thu=0 AND ket=0 ORDER BY ma")
                if v["ma"] not in co_the and isinstance(v["cong"], dict) and v["cong"].get("dat")]

    def nhac_ra_soat(self):
        """Trưởng nhóm xong lượt mà việc vẫn treo ở "chờ rà soát": nhắc 1 lần, rồi đưa thẻ cho người dùng quyết. Không để việc đứng im."""
        tn = self.truong_nhom()["ma"]
        if (self.tam_dung or tn in self.tv_dung or self.co_dang_cho(tn) or any(x.is_alive() for x in self._luong_gop)
                or any(x["loai"] == "hoi" for x in self.ds_the())):
            return
        nhac = []
        for v in self._cho_ra_soat():
            if v["ma"] not in self.dem_ra_soat:
                continue
            self.dem_ra_soat[v["ma"]] = n = self.dem_ra_soat[v["ma"]] + 1
            if n == 1:
                nhac.append(f"- #{v['ma']} «{v['tieu_de']}», nhánh {v['nhanh']}, thư mục {v['thu_muc']}")
            else:
                self._de_xuat_gop(v["ma"], v["tom_tat"] or v["tieu_de"], ["Trưởng nhóm CHƯA rà soát xong việc này. Nên bấm Trả lại hoặc nhờ rà soát độc lập trước khi đưa vào."])
        if nhac:
            self.xep_hang(tn, 0, "Các việc này vẫn chờ bạn rà soát, app chưa nhận được kết luận:\n" + "\n".join(nhac)
                          + "\nRà từng việc, rồi gọi de_xuat_gop (hết lỗi) hoặc tra_lai_viec (còn lỗi).", day=False)

    def tra_lai(self, ma: int, tu: str, loi: list, can_kiem: list, goi_y: str, quy_tac: str = ""):
        """Trả lại việc cho nhân viên sửa trên cùng nhánh. Quá 3 lần thì báo người dùng và giữ việc ở trạng thái kẹt."""
        v = self.viec(ma)
        if not v or v["trang_thai"] in ("xong", "huy"):
            raise LoiDuAn(f"Không có việc #{ma} đang mở.")
        so = v["so_tra_lai"] + 1
        ten_tu = {"cong": "Cổng kiểm tra", "truong_nhom": "Trưởng nhóm", "nguoi_dung": "Bạn"}.get(tu, tu)
        noi = "\n".join(f"- {x}" for x in loi) + (
            "\nCần kiểm lại: " + ", ".join(can_kiem) if can_kiem else "") + (f"\nGợi ý: {goi_y}" if goi_y else "")
        self.them_tin("tra_lai", tu if tu != "cong" else "he_thong", f"{ten_tu} trả lại việc #{ma} (lần {so}):\n{noi}",
                      den=v["nguoi"], ma_viec=ma)
        kien_thuc.ghi_bai_hoc(self.du_an["duong_dan"], v["linh_vuc"], (loi[0] if loi else "")[:400],
                              f"{ten_tu} trả lại việc #{ma}", quy_tac or ("Tránh lặp lại: " + "; ".join(loi)[:300]),
                              ma_viec=ma, pham_vi=v["pham_vi"], nguon=tu)
        self.xoa_the_loai("gop", viec=ma)
        if tu == "nguoi_dung":
            self.them_nhac("tn", f"Người dùng đã trả lại việc #{ma} «{v['tieu_de']}»: {'; '.join(loi)[:300]}")
        if so > 3:
            self._doi_trang_thai(ma, "bi_chan", so_tra_lai=so, ket=1)
            self.them_the("ket", {"viec": ma, "tieu_de": v["tieu_de"], "nguoi": v["nguoi"],
                                  "chu": f"Việc #{ma} «{v['tieu_de']}» đã bị trả lại {so} lần. Giai đoạn {v['giai_doan']} tạm dừng."})
            self.phat_phan("viec", "doi")
            return
        if so >= 2:  # hướng sửa cũ đã hỏng 2 lần: phiên mới chỉ mang bản tóm tắt, khỏi bám theo cách cũ
            self.nen_som[(v["nguoi"], ma)] = 0
        nang = so == 3 and not v["nang_model"]
        self._doi_trang_thai(ma, "dang_sua_lai", so_tra_lai=so, **({"nang_model": 1} if nang else {}))
        if nang:
            self.he_thong(f"Việc #{ma} đã sửa 2 lần chưa hết lỗi: lần này sửa bằng model mạnh nhất của AI đang làm. "
                          "Việc xong thì về model cũ.", ma_viec=ma)
        self.xep_hang(v["nguoi"], ma, f"{ten_tu} trả lại việc #{ma} (lần {so}). Sửa đúng các lỗi sau trên cùng thư mục rồi báo cáo lại:\n{noi}")
        self.phat_phan("viec", "doi")

    def the_ket(self, the: dict, d: dict):
        ma = the["viec"]
        if d.get("chon") == "huy":
            self.huy_viec(ma)
        else:
            v = self.viec(ma)
            if v and v["ket"]:
                self._doi_trang_thai(ma, "dang_sua_lai", ket=0, so_tra_lai=0)
                self.xep_hang(v["nguoi"], ma, f"Người dùng cho làm tiếp việc #{ma}. Xem lại các lần bị trả lại trước rồi sửa cho đạt.",
                              tu_nguoi_dung=True)
        return True

    # ---------- đề xuất gộp, gộp ----------
    def _de_xuat_gop(self, ma: int, tom_tat: str, canh_bao: list, tu_nhan_vien: bool = False, da_ra_soat: bool = False) -> bool:
        v = self.viec(ma)
        du_an = self.du_an["duong_dan"]
        tk = git_viec.thong_ke(du_an, self.nhanh_chinh(), v["nhanh"])
        if not tk:
            self._xong_viec(ma, None, "Không có tệp nào đổi, không cần gộp.")
            return False
        cb = list(canh_bao or [])
        ngoai = git_viec.ngoai_pham_vi([x["ten"] for x in tk], v["pham_vi"])
        if ngoai:
            cb.append("Tệp ngoài dự kiến: " + ", ".join(ngoai))
        chung = [x["ten"] for x in tk if Path(x["ten"]).name.lower() in TEP_DUNG_CHUNG]
        if chung:
            cb.append("Có tệp dùng chung: " + ", ".join(chung))
        if v["giao_thang"]:
            cb.append("Việc bạn giao thẳng: trưởng nhóm không rà soát.")
        cung_gd = self.db.nhieu("SELECT trang_thai FROM viec WHERE giai_doan=? AND ma!=?", (v["giai_doan"], ma))
        het_gd = all(x["trang_thai"] in ("xong", "huy") for x in cung_gd)
        self.xoa_the_loai("gop", viec=ma)
        the = self.them_the("gop", {"viec": ma, "tieu_de": v["tieu_de"], "nguoi": v["nguoi"], "nhanh": v["nhanh"],
                              "tom_tat": tom_tat, "tep": tk, "canh_bao": cb, "giao_thang": bool(v["giao_thang"]),
                              "da_ra_soat": da_ra_soat, "cong": cong_kiem.tom_tat(v["cong"]) if isinstance(v["cong"], dict) else "",
                              "goi_y_ra_soat": len(tk) >= GOI_Y_RA_SOAT_TU or het_gd})
        if self.muc_tu_duyet() and self.tu_gop(the):
            return True
        self._ghi_nhat_ky_viec(ma, f"Việc #{ma} chờ bạn duyệt để đưa vào dự án chính.")
        return False

    def tu_gop(self, the: dict) -> bool:
        """Nút gạt "Tự duyệt": trưởng nhóm đã rà soát và không có cảnh báo nào thì tự đưa vào dự án chính."""
        if not the.get("da_ra_soat") or the["canh_bao"]:
            return False
        try:
            self.the_gop(the, {"chon": "dua_vao"})
        except LoiDuAn as e:
            self.he_thong(f"Chưa tự đưa việc #{the['viec']} vào được: {e}", ma_viec=the["viec"])
            return False
        self._ghi_nhat_ky_viec(the["viec"], f"Tự duyệt: đang đưa việc #{the['viec']} vào dự án chính.")
        return True

    def de_xuat_gop(self, ma: int, tom_tat: str, canh_bao: list) -> str:
        v = self.viec(ma)
        if not v or v["trang_thai"] != "cho_duyet":
            raise LoiDuAn(f"Việc #{ma} không ở trạng thái chờ duyệt.")
        if not (isinstance(v["cong"], dict) and v["cong"].get("dat")):
            raise LoiDuAn(f"Việc #{ma} chưa qua cổng kiểm tra.")
        if self._de_xuat_gop(ma, tom_tat, canh_bao, da_ra_soat=True):
            return f"Người dùng đã bật Tự duyệt: app đang đưa việc #{ma} vào dự án chính. Kết thúc lượt; app sẽ báo kết quả."
        return f"Đã đưa việc #{ma} cho người dùng duyệt. Người dùng bấm “Đưa vào dự án chính” thì app mới gộp."

    def lenh_xem_diff(self, d):
        self.can_du_an()
        v = self.viec(d.get("ma"))
        if not v or not v.get("nhanh"):
            raise LoiDuAn("Không có việc này.")
        return {"diff": git_viec.diff(self.du_an["duong_dan"], self.nhanh_chinh(), v["nhanh"], toi_da=200000)}

    def the_gop(self, the: dict, d: dict):
        ma, chon = the["viec"], d.get("chon")
        if chon == "ra_soat":
            self.ra_soat_doc_lap(ma)
            return False
        if chon == "tra_lai":
            ly_do = (d.get("ly_do") or "").strip() or "Người dùng chưa đồng ý với thay đổi."
            self.tra_lai(ma, "nguoi_dung", [ly_do], [], "")
            return True
        if chon != "dua_vao":
            return False
        du_an = self.du_an["duong_dan"]
        dang_gop = [x for x in self._luong_gop if x.is_alive()]
        dang = [] if dang_gop else git_viec.chua_commit(du_an)  # đang gộp việc khác thì tới lượt mới xét
        if dang:
            raise LoiDuAn("Dự án chính đang có thay đổi chưa commit (" + ", ".join(dang[:5]) +
                          "). Commit hoặc bỏ các thay đổi đó rồi bấm lại. App không gộp đè lên.")
        self.xoa_the(the["id"])
        self.ghi_hoat_dong(the.get("nguoi", ""), f"Đang gộp việc #{ma}…", "dang_chay")
        self._luong_gop = dang_gop + [self._nen(self._gop, ma)]
        return False

    def cho_gop_xong(self):
        """Đóng dự án hay tắt app giữa lúc gộp: đợi gộp và kiểm tra xong, để trạng thái việc khớp với git."""
        for luong in self._luong_gop:
            luong.join(120)  # shortcut: lệnh test trên nhánh chính chạy quá 2 phút thì thôi đợi, nâng lên khi dự án có test dài

    def _gop(self, ma: int):
        with self._khoa_gop:  # từng việc một: kiểm tra trên nhánh chính và hoàn tác phải đúng việc vừa gộp
            self._gop_that(ma)

    def _gop_that(self, ma: int):
        v = self.viec(ma)
        if not v or v["trang_thai"] != "cho_duyet":
            return
        du_an = self.du_an["duong_dan"]
        dang = git_viec.chua_commit(du_an)
        if dang:
            self._de_xuat_gop(ma, v["tom_tat"], ["Dự án chính đang có thay đổi chưa commit: " + ", ".join(dang[:5])])
            return
        kq, chi_tiet = git_viec.gop(du_an, v["nhanh"], f"Gộp việc #{ma}: {v['tieu_de']} (HM Ai Office)")
        if kq == "xung_dot":
            self._xung_dot(v, chi_tiet)
            return
        if kq != "ok":
            self.he_thong(f"Không gộp được việc #{ma}: {chi_tiet[:500]}", ma_viec=ma)
            self._de_xuat_gop(ma, v["tom_tat"], ["Lần gộp trước không thành công."])
            return
        commit = chi_tiet
        lenh = self.db.lay_cd("lenh_kiem", {}) or {}
        if lenh.get("da_duyet") and (lenh.get("test") or lenh.get("kiem_loi")):
            ck = cong_kiem.chay_cong(du_an, [], [], lenh)
            if not ck["dat"]:
                ok, ra = git_viec.hoan_tac(du_an, commit)
                hong = next(x for x in ck["phan"] if not x["dat"])
                self.he_thong(f"⚠ Gộp việc #{ma} xong nhưng kiểm tra trên nhánh chính không đạt ({hong['ten']}). "
                              + ("App đã hoàn tác lần gộp (git revert)." if ok else f"Hoàn tác không được: {ra[:300]}. Hãy kiểm tra dự án chính."),
                              ma_viec=ma)
                self.them_the("thong_bao", {"chu": f"Việc #{ma} đã được hoàn tác vì kiểm tra trên nhánh chính không đạt. "
                                                   "Việc được mở lại cho nhân viên sửa.", "viec": ma})
                git_viec.cap_nhat_theo_chinh(v["thu_muc"], self.nhanh_chinh(), giu_xung_dot=False)
                self.tra_lai(ma, "cong", [f"Sau khi gộp vào nhánh chính, {hong['ten']} không đạt:\n{hong['ra'][-1200:]}"], [], "",
                             quy_tac=f"Kiểm tra cả phần liên quan trên nhánh chính: chạy `{hong['ten'].split(': ', 1)[-1]}` trước khi báo xong.")
                return
        self._xong_viec(ma, commit, f"Đã đưa việc #{ma} vào dự án chính.")

    def _xung_dot(self, v: dict, tep: list):
        """Xung đột: dự án chính đã được hủy gộp. Cập nhật nhánh của việc theo nhánh chính và để nhân viên sửa."""
        ma = v["ma"]
        kq, ds = git_viec.cap_nhat_theo_chinh(v["thu_muc"], self.nhanh_chinh(), giu_xung_dot=True)
        self.he_thong(f"Gộp việc #{ma} bị xung đột ở: {', '.join(tep[:10])}. Dự án chính giữ nguyên. Việc được trả cho nhân viên sửa xung đột.",
                      ma_viec=ma)
        self.them_nhac("tn", f"Việc #{ma} bị xung đột khi gộp ({', '.join(tep[:5])}); đã trả cho {v['nguoi']} sửa, xong sẽ đưa bạn rà lại.")
        self._doi_trang_thai(ma, "dang_sua_lai")
        self.xep_hang(v["nguoi"], ma, f"Việc #{ma} bị xung đột khi gộp vào dự án chính. App đã gộp nhánh chính mới vào thư mục của bạn; "
                                      f"các tệp còn dấu xung đột: {', '.join(ds or tep)}. Sửa cho đúng cả hai phía, chạy test, rồi báo cáo lại.")

    def _xong_viec(self, ma: int, commit: str | None, chu: str):
        v = self.viec(ma)
        # tắt AI của việc và dọn thư mục trước, rồi mới báo xong (Windows không xóa được thư mục đang dùng)
        self.dong_ket_noi_viec(ma, cho=60)
        self.db.chay("DELETE FROM hang_doi WHERE ma_viec=?", (ma,))
        self._don_thu_muc(v)
        self.them_nhac("tn", f"Việc #{ma} «{v['tieu_de']}» đã xong" + (" và đã vào dự án chính." if commit else "."))
        with self._khoa_phan:  # giai đoạn sau không được mở xen giữa lúc việc này xong và lúc tạo việc chạy thử
            self._doi_trang_thai(ma, "xong", khoa_luot=None)
            dang_thu = self._tao_viec_thu(v["giai_doan"])
        self.them_tin("duyet", "he_thong", chu + (f" (commit {commit[:8]})" if commit else ""), den=v["nguoi"], ma_viec=ma,
                      du_lieu={"commit": commit})
        self.khong_tien_trien.pop(ma, None)
        cung = self.db.nhieu("SELECT trang_thai FROM viec WHERE giai_doan=?", (v["giai_doan"],))
        if not dang_thu and all(x["trang_thai"] in ("xong", "huy") for x in cung):
            con = self.db.mot("SELECT MIN(giai_doan) AS g FROM viec WHERE trang_thai NOT IN ('xong','huy')")
            self.he_thong(f"Giai đoạn {v['giai_doan']} xong." + (f" Mở giai đoạn {con['g']}." if con and (con["g"] or 0) > v["giai_doan"] else ""))
            self.nen_som_truong_nhom()
            if not (con and con["g"]) and self.ke_hoach_da_duyet() and not v["giao_thang"]:
                self.xep_hang(self.truong_nhom()["ma"], 0, f"Giai đoạn {v['giai_doan']} xong, không còn việc nào đang mở. Đối chiếu với kế hoạch người dùng đã duyệt:\n"
                              "- Còn bước chưa làm: giao ngay các việc của giai đoạn kế bằng giao_viec, không hỏi lại và không chờ người dùng nhắn.\n"
                              "- Kết quả vừa rồi làm kế hoạch phải đổi: hỏi người dùng bằng hoi_nguoi_dung, kèm phương án bạn khuyên.\n"
                              "- Hết bước: tổng kết ngắn cho người dùng, không tự thêm việc ngoài kế hoạch.")
        if commit:
            self._bao_anh_huong(ma, commit)
        self.phat_phan("viec", "doi")
        self.phan_viec()

    # ---------- chạy thử cuối giai đoạn (docs/thiet-ke/BO-SUNG-19-12.md, bước 4) ----------
    def _viec_giai_doan(self, gd: int) -> list[dict]:
        moc = self.db.lay_cd("ke_hoach_duyet")
        return [] if moc is None else self.db.nhieu("SELECT * FROM viec WHERE giai_doan=? AND ma>? AND giao_thang=0 ORDER BY ma", (gd, moc))

    def nguoi_thu(self) -> list[dict]:
        return [t for t in self.ds_tv() if not t["la_truong_nhom"] and "kiểm thử" in (t["vai"] or "").lower()]

    def _hang_lam(self, gd: int) -> set:
        return {t["ai"] for x in self._viec_giai_doan(gd) if not x["thu"] and x["trang_thai"] == "xong" and (t := self.tv(x["nguoi"]))}

    def _tao_viec_thu(self, gd: int) -> bool:
        """Giai đoạn vừa hết việc mở và có thay đổi đã vào dự án chính: giao người vai Kiểm thử chạy thử. Tối đa 2 lần mỗi giai đoạn."""
        ds = self._viec_giai_doan(gd)
        thu = [x for x in ds if x["thu"]]
        moi = [x for x in ds if not x["thu"] and x["trang_thai"] == "xong" and x["tep_doi"] and x["ma"] > (thu[-1]["ma"] if thu else 0)]
        if not moi or len(thu) >= 2 or not self.db.lay_cd("thu_giai_doan", True) or \
                self.db.mot("SELECT 1 AS c FROM viec WHERE giai_doan=? AND trang_thai NOT IN ('xong','huy')", (gd,)):
            return False
        doi = self.nguoi_thu()
        duoc = [t for t in doi if self._ai_dung_duoc(t["ai"], t["mo_hinh"] or "") or self._ai_thay(t)]
        if not duoc:
            self.he_thong(f"Giai đoạn {gd} chưa được chạy thử: " + ("AI của người Kiểm thử đang hết lượt hoặc chưa dùng được."
                                                                   if doi else "đội chưa có người vai Kiểm thử."))
            return False
        hang = self._hang_lam(gd)
        t = min(duoc, key=lambda x: x["ai"] in hang)  # ưu tiên người thử khác hãng với người làm
        ma = self.tao_viec(t["ma"], f"Chạy thử giai đoạn {gd}" + (" (lần 2)" if thu else ""),
                           f"Chạy thử phần vừa làm xong của giai đoạn {gd} như người dùng thật, báo đạt hay còn lỗi.",
                           ["Đã thử từng tiêu chí của các việc trong giai đoạn"], [], giai_doan=gd, linh_vuc="kiểm thử", thu=len(thu) + 1)
        self.he_thong(f"Giai đoạn {gd} đã làm xong, {t['ten']} đang chạy thử (việc #{ma}).")
        return True

    def _bao_cao_thu(self, v: dict, ts: dict) -> str:
        loi = ts.get("loi") or []
        loi = [str(x).strip()[:1500] for x in (loi if isinstance(loi, list) else [loi]) if str(x).strip()][:30]
        dat = str(ts.get("dat")).lower()
        if dat not in ("true", "false") or (dat == "false" and not loi):
            raise LoiDuAn("Đây là việc chạy thử: gọi lại bao_cao_xong với dat=true, hoặc dat=false kèm loi là danh sách lỗi cụ thể.")
        gd, t = v["giai_doan"], self.tv(v["nguoi"])
        self.them_tin("bao_cao", v["nguoi"], f"Báo cáo việc #{v['ma']}: {ts.get('tom_tat', '')}" + "".join(f"\n- {x}" for x in loi),
                      den="truong_nhom", ma_viec=v["ma"], du_lieu=ts)
        cong = {"dat": not loi, "phan": [{"ten": "Chạy thử", "dat": not loi, "ra": "\n".join(f"- {x}" for x in loi)}]}
        self._doi_trang_thai(v["ma"], "cho_duyet", tom_tat=str(ts.get("tom_tat") or "")[:2000], cong=cong)
        self.khong_tien_trien.pop(v["ma"], None)
        self.he_thong(f"Chạy thử giai đoạn {gd}: " + (f"còn {len(loi)} lỗi, trưởng nhóm đang xem." if loi else "đạt.")
                      + (f" Người thử và người làm cùng dùng {self.ten_ai(t['ai'])} nên kết quả kém khách quan hơn." if t["ai"] in self._hang_lam(gd) else ""),
                      ma_viec=v["ma"])
        self._sau_bao_cao_thu(self.viec(v["ma"]))
        self.phat_phan("viec", "doi")
        return "Đã ghi kết quả chạy thử. Kết thúc lượt ở đây."

    def _sau_bao_cao_thu(self, v: dict, day: bool = True):
        """Đạt thì đóng việc. Còn lỗi thì giữ việc mở (giai đoạn sau phải chờ) tới khi trưởng nhóm đọc xong, xem dong_viec_thu."""
        if v["cong"]["dat"]:
            self._nen(self._dong_viec_thu, v["ma"])
            return
        gd = v["giai_doan"]
        self.xep_hang(self.truong_nhom()["ma"], 0, (
            f"Chạy thử giai đoạn {gd} (việc #{v['ma']}) còn lỗi:\n{v['cong']['phan'][0]['ra']}\nTóm tắt của người thử: {v['tom_tat']}\n\n"
            f"Người thử chỉ chạy, không đọc code: bạn tự xem nguyên nhân. Ngay lượt này giao việc sửa bằng giao_viec với giai_doan={gd}; "
            "giai đoạn sau chờ tới khi sửa xong. Lỗi nào không cần sửa thì nói rõ lý do cho người dùng, không giao.\n"
            + ("Sửa xong app tự cho thử lại một lần." if v["thu"] < 2 else
               "Đây là lần thử cuối: sửa xong app không tự thử nữa. Nói rõ điều này cho người dùng.")), day=day)

    def dong_viec_thu(self):
        """Trưởng nhóm đã đọc lỗi và giao việc sửa (hoặc quyết không sửa): đóng việc chạy thử. Đang hỏi người dùng thì chờ trả lời."""
        if self.co_dang_cho(self.truong_nhom()["ma"]) or any(x["loai"] == "hoi" for x in self.ds_the()):
            return
        for v in self.db.nhieu("SELECT ma, cong FROM viec WHERE thu>0 AND trang_thai='cho_duyet' AND ket=0"):
            if not v["cong"]["dat"]:
                self._nen(self._dong_viec_thu, v["ma"])

    def _dong_viec_thu(self, ma: int):
        v = self.viec(ma)
        if v and v["trang_thai"] == "cho_duyet":
            self._xong_viec(ma, None, f"Đã đóng việc chạy thử #{ma}.")

    def _bao_anh_huong(self, ma_gop: int, commit: str, mo_dau: str = ""):
        """Báo việc bị ảnh hưởng (ý tưởng từ jcode): việc đang mở cũng đụng các tệp vừa đổi trên nhánh chính."""
        du_an = self.du_an["duong_dan"]
        vua_doi = set(git_viec.tep_cua_commit(du_an, commit))
        if not vua_doi:
            return
        for v in self.db.nhieu(f"SELECT * FROM viec WHERE trang_thai IN ('dang_lam','bi_chan','cho_duyet','dang_sua_lai') AND ma!=?",
                               (ma_gop,)):
            if not v.get("thu_muc") or not Path(v["thu_muc"]).exists():
                continue
            cua_viec = set(git_viec.tep_doi(du_an, self.nhanh_chinh(), v["nhanh"])) | set(git_viec.tep_dang_sua(v["thu_muc"])) \
                | set(v["tep_doc"] or [])
            trung = sorted(vua_doi & cua_viec)
            if not trung:
                continue
            chu = (mo_dau or f"Việc #{ma_gop} vừa vào dự án chính và") + f" đổi {', '.join(trung[:8])}, các tệp này việc #{v['ma']} cũng đụng tới."
            self.them_nhac("tn", chu)
            self._ghi_nhat_ky_viec(v["ma"], chu)
            if self.kn_dang_chay(v["nguoi"]) and self.kn_dang_chay(v["nguoi"]).ma_viec == v["ma"]:
                self.db.sua("viec", "ma", v["ma"], {"can_cap_nhat": 1})
            else:
                self._cap_nhat_nhanh(v)

    def _cap_nhat_nhanh(self, v: dict):
        kq, ds = git_viec.cap_nhat_theo_chinh(v["thu_muc"], self.nhanh_chinh(), giu_xung_dot=False)
        self.db.sua("viec", "ma", v["ma"], {"can_cap_nhat": 0})
        if kq == "ok":
            self._ghi_nhat_ky_viec(v["ma"], f"Đã cập nhật nhánh của việc #{v['ma']} theo nhánh chính mới.")
            self.them_nhac(v["ma"], "Nhánh của bạn vừa được cập nhật theo dự án chính mới (có tệp liên quan tới việc của bạn). Xem lại trước khi làm tiếp.")
        else:
            self._ghi_nhat_ky_viec(v["ma"], f"Chưa cập nhật được nhánh của việc #{v['ma']} ({'xung đột' if kq == 'xung_dot' else 'thư mục đang có thay đổi'}).")
            self.them_nhac(
                v["ma"],
                "Dự án chính vừa đổi các tệp liên quan tới việc của bạn nhưng app chưa cập nhật được nhánh"
                + (f" (xung đột ở {', '.join(ds[:5])})" if kq == "xung_dot" else "") + ". Lưu ý khi sửa; khi gộp có thể phải sửa xung đột.")

    # ---------- sau mỗi lượt của nhân viên: không tiến triển thì chờ lâu dần ----------
    def sau_luot_nhan_vien(self, kn, kq: dict):
        v = self.viec(kn.ma_viec)
        if not v:
            return
        if v["can_cap_nhat"]:
            self._cap_nhat_nhanh(v)
        if v["trang_thai"] not in ("dang_lam", "dang_sua_lai") or kn.goi_cong_cu & {"bao_cao_xong", "hoi_truong_nhom"}:
            self.khong_tien_trien.pop(v["ma"], None)
            return
        if v["giao_thang"] and kn.co_nguoi_dung:
            return  # người dùng đang trao đổi thẳng: không tự nhắc
        sau = self.anh_truoc_luot(kn)
        truoc = kn.truoc or {}
        tien = not (sau.get("trang_thai") == truoc.get("trang_thai") and sau.get("da_lam") == truoc.get("da_lam")
                    and sau.get("tep") == truoc.get("tep") and sau.get("head") == truoc.get("head"))
        n = 0 if tien else self.khong_tien_trien.get(v["ma"], 0) + 1
        self.khong_tien_trien[v["ma"]] = n
        if self.co_dang_cho(kn.ma_tv):
            return
        hom_nay = datetime.date.today().isoformat()
        if self.dem_tu_danh_thuc.get(hom_nay, 0) >= self.cd["tu_danh_thuc_moi_ngay"]:
            if f"tdt:{hom_nay}" not in self._da_bao:
                self._da_bao.add(f"tdt:{hom_nay}")
                self.he_thong("Đã tới giới hạn số lần app tự nhắc AI làm tiếp hôm nay. Nhắn cho nhóm khi muốn làm tiếp.")
            return
        chu = (f"Việc #{v['ma']} chưa xong. Làm tiếp; xong thì gọi bao_cao_xong, chưa rõ thì hoi_truong_nhom rồi dừng lượt.")

        def nhac():
            vv = self.viec(v["ma"])
            if vv and vv["trang_thai"] in ("dang_lam", "dang_sua_lai") and not self.co_dang_cho(kn.ma_tv):
                self.dem_tu_danh_thuc[hom_nay] = self.dem_tu_danh_thuc.get(hom_nay, 0) + 1
                self.xep_hang(kn.ma_tv, v["ma"], chu)
        if n >= 2:  # 2 lượt liền không tiến triển: chờ 2 phút, gấp đôi mỗi lần, tối đa 30 phút
            phut = min(30, 2 * 2 ** (n - 2))
            self._ghi_nhat_ky_viec(v["ma"], f"{n} lượt liền không tiến triển; {phut} phút nữa app mới nhắc lại.")
            self._nen(nhac, sau=phut * 60)
        else:
            nhac()

    # ---------- hủy, kẹt ----------
    def huy_viec(self, ma: int):
        v = self.viec(ma)
        if not v or v["trang_thai"] in ("xong", "huy"):
            raise LoiDuAn("Việc này đã đóng.")
        kn = self.kn_dang_chay(v["nguoi"]) if v["nguoi"] else None
        if kn and kn.ma_viec == ma:
            kn.dung_luot()
        self._doi_trang_thai(ma, "huy", khoa_luot=None)
        self.dong_ket_noi_viec(ma, cho=5)
        self.db.chay("DELETE FROM hang_doi WHERE ma_viec=?", (ma,))
        self._don_thu_muc(v)
        self.xoa_the_loai("gop", viec=ma)
        self.xoa_the_loai("ket", viec=ma)
        self._ghi_nhat_ky_viec(ma, f"Đã hủy việc #{ma}. Nhánh {v['nhanh'] or ''} vẫn giữ lại.")
        self.them_nhac("tn", f"Người dùng đã hủy việc #{ma} «{v['tieu_de']}».")
        self.phat_phan("viec", "doi")
        self.phan_viec()

    def xep_viec_do(self):
        """Việc đang dở mà không còn tin nào chờ gửi thì xếp lời làm tiếp, để mở lại app không bị đứng im."""
        for v in self.db.nhieu("SELECT * FROM viec WHERE trang_thai IN ('dang_lam','dang_sua_lai') AND ket=0 AND giao_thang=0 AND nguoi IS NOT NULL"):
            if not self.db.mot("SELECT id FROM hang_doi WHERE ma_viec=?", (v["ma"],)):
                self.xep_hang(v["nguoi"], v["ma"], f"Làm tiếp việc #{v['ma']} từ chỗ đang dở. Xem phần đã làm trong thư mục, xong thì gọi bao_cao_xong.",
                              day=False)
        dang_cho = self.co_dang_cho(self.truong_nhom()["ma"])
        for v in self.db.nhieu("SELECT * FROM viec WHERE thu>0 AND trang_thai='cho_duyet' AND ket=0"):
            if v["cong"]["dat"] or not dang_cho:  # app tắt trước khi đóng việc, hay trước khi trưởng nhóm đọc
                self._sau_bao_cao_thu(v, day=False)
        for v in self._cho_ra_soat():
            if dang_cho:
                self.dem_ra_soat.setdefault(v["ma"], 0)  # tin cũ còn đó; gửi xong mà chưa kết luận thì sẽ nhắc
            else:
                self.xep_ra_soat(v["ma"], day=False)

    def lenh_huy_viec(self, d):
        self.can_du_an()
        self.huy_viec(int(d.get("ma") or 0))

    def lenh_danh_dau_ket(self, d):
        self.can_du_an()
        v = self.viec(d.get("ma"))
        if not v or v["trang_thai"] in ("xong", "huy"):
            raise LoiDuAn("Việc này đã đóng.")
        kn = self.kn_dang_chay(v["nguoi"]) if v["nguoi"] else None
        if kn and kn.ma_viec == v["ma"]:
            kn.dung_luot()
        self._doi_trang_thai(v["ma"], "bi_chan", ket=1)
        self.db.chay("DELETE FROM hang_doi WHERE ma_viec=? AND ma_luot IS NULL", (v["ma"],))
        self.xoa_the_loai("gop", viec=v["ma"])
        self.them_the("ket", {"viec": v["ma"], "tieu_de": v["tieu_de"], "nguoi": v["nguoi"],
                              "chu": f"Bạn đã đánh dấu việc #{v['ma']} là kẹt. Giai đoạn {v['giai_doan']} tạm dừng."})
        self.phat_phan("viec", "doi")

    def lenh_nhat_ky_viec(self, d):
        self.can_du_an()
        ma = int(d.get("ma") or 0)
        return {"tin": self.db.nhieu("SELECT * FROM tin WHERE ma_viec=? ORDER BY id", (ma,)),
                "ban_giao": loi_dan.doc_ban_giao(self.du_an["duong_dan"], f"viec-{ma}")}

    # ---------- khi mở dự án ----------
    def don_khi_mo(self):
        db = self.db
        bay_gio = time.time()
        db.chay("UPDATE luot SET trang_thai='mat', ket_thuc=? WHERE trang_thai='dang_chay'", (bay_gio,))
        dat_lai = db.nhieu("SELECT ma, tieu_de FROM viec WHERE khoa_luot IS NOT NULL AND trang_thai='dang_lam'")
        db.chay("UPDATE viec SET khoa_luot=NULL WHERE khoa_luot IS NOT NULL")
        for v in dat_lai:
            db.sua("viec", "ma", v["ma"], {"trang_thai": "cho_lam", "luc_cap_nhat": bay_gio})
            self._ghi_nhat_ky_viec(v["ma"], f"App đã tắt giữa lượt; việc #{v['ma']} về chờ làm.")
        db.chay("UPDATE hang_doi SET ma_luot=NULL")
        khoi_phuc = db.lay_cd("vua_khoi_phuc", False)
        if khoi_phuc:
            db.dat_cd("vua_khoi_phuc", False)
            for v in db.nhieu("SELECT ma, nhanh FROM viec WHERE trang_thai='cho_duyet'"):
                if not git_viec.co_nhanh(self.du_an["duong_dan"], v["nhanh"] or git_viec.nhanh_viec(v["ma"])):  # máy mới: phần code đã làm không còn
                    db.sua("viec", "ma", v["ma"], {"trang_thai": "cho_lam", "luc_cap_nhat": bay_gio})
                    self.xoa_the_loai("gop", viec=v["ma"])
        self.xep_viec_do()
        so = db.mot("SELECT COUNT(*) AS n FROM hang_doi")["n"]
        dang = db.mot("SELECT COUNT(*) AS n FROM viec WHERE trang_thai IN ('cho_lam','dang_lam','dang_sua_lai') AND nguoi IS NOT NULL")["n"]
        self.xoa_the_loai("tam_dung")
        if khoi_phuc:
            self.tam_dung = "khoi_dong"
            self.them_the("tam_dung", {"ly_do": "khoi_dong", "chu": "Vừa khôi phục từ bản sao lưu. Việc trên bảng có thể cũ hơn code hiện có: xem lại, hủy việc không cần nữa, rồi cho làm tiếp."}, luu=False)
        elif so or dat_lai:
            self.tam_dung = "khoi_dong"
            self.them_the("tam_dung", {"ly_do": "khoi_dong", "chu": f"📨 Lần trước tắt app còn {so} tin chưa gửi"
                                       + (f" và {dang} việc đang dở" if dang else "") + "."}, luu=False)
        for v in db.nhieu("SELECT * FROM viec WHERE trang_thai IN ('xong','huy') AND thu_muc IS NOT NULL"):
            if Path(v["thu_muc"]).exists():
                self._nen(self._don_thu_muc, v)
        for v in db.nhieu("SELECT ma FROM viec WHERE trang_thai='cho_duyet' AND cong IS NULL"):
            self._nen(self._chay_cong, v["ma"])  # lần trước đóng giữa lúc chạy cổng kiểm tra
        git_viec.git(self.du_an["duong_dan"], "worktree", "prune")

    def kiem_lenh_kiem(self):
        if self.db.lay_cd("lenh_kiem") is not None:
            return
        doan = cong_kiem.doan_lenh(self.du_an["duong_dan"])
        self.db.dat_cd("lenh_kiem", {**doan, "da_duyet": False})
        self.them_the("lenh_kiem", {"test": doan["test"], "kiem_loi": doan["kiem_loi"]})

    def the_lenh_kiem(self, the: dict, d: dict):
        if d.get("chon") == "bo_qua":
            self.db.dat_cd("lenh_kiem", {"test": "", "kiem_loi": "", "da_duyet": True})
        else:
            self.db.dat_cd("lenh_kiem", {"test": str(d.get("test", "")).strip(), "kiem_loi": str(d.get("kiem_loi", "")).strip(),
                                         "da_duyet": True})
        self.phat_phan("du_an")
        return True

    def the_thong_bao(self, the: dict, d: dict):
        return True

    def don_nhat_ky(self):
        ngay = self.cd["giu_nhat_ky_ngay"]
        if not ngay:
            return
        han = (datetime.date.today() - datetime.timedelta(days=ngay)).isoformat()
        goc = Path(self.du_an["duong_dan"]) / THU_MUC_DU_LIEU / "luot"
        for d in goc.glob("*") if goc.is_dir() else []:
            if d.is_dir() and d.name < han:
                shutil.rmtree(d, ignore_errors=True)

    def lenh_chay_build(self, d):
        self.can_du_an()
        lenh = self.db.lay_cd("lenh_build", "")
        if not lenh:
            raise LoiDuAn("Chưa đặt lệnh build (Cài đặt dự án).")

        def chay():
            self.he_thong(f"Đang chạy build: {lenh}")
            ma, ra = cong_kiem.chay_lenh_shell(lenh, self.du_an["duong_dan"], thoi_gian=1800)
            self.he_thong(("✅ Build xong." if ma == 0 else f"❌ Build lỗi (mã {ma}).") + f"\n{ra[-1500:]}")
        self._nen(chay)
