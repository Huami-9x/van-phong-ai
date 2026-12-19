"""Công cụ MCP `vanphong` (mục 8). AI không ghi thẳng vào cơ sở dữ liệu: máy chủ MCP chuyển về đây, lõi kiểm rồi ghi."""

import time

from . import kien_thuc, tai_lieu
from .du_an import LoiDuAn, git

CHI_TRUONG_NHOM = {"giao_viec", "tra_loi_nhan_vien", "tra_lai_viec", "de_xuat_gop", "hoi_nguoi_dung", "trinh_ke_hoach", "xem_bang_viec",
                   "ghi_bai_hoc", "phan_vai", "de_xuat_ky_nang", "ghi_bai_thu", "tra_loi_kiem_dinh"}
KHONG_KHI_HOI = {"giao_viec", "tra_lai_viec", "de_xuat_gop", "trinh_ke_hoach", "phan_vai"}
CHI_NHAN_VIEN = {"nhan_viec", "bao_cao_xong", "hoi_truong_nhom"}


def _ds(x) -> list:
    if isinstance(x, list):
        return [str(i) for i in x if str(i).strip()]
    if isinstance(x, str) and x.strip():
        return [s.strip() for s in x.replace("\n", ",").split(",") if s.strip()]
    return []


class PhanMCP:
    def xu_ly_mcp(self, ma_rieng: str, cong_cu: str, ts: dict) -> dict:
        kn = self.ma_kn.get(ma_rieng)
        if kn and getattr(kn, "loai", "") == "tro_ly":
            return self.cc_tro_ly(kn, cong_cu, ts or {})
        if not kn or getattr(kn, "loai", "") != "thuong":
            return {"text": "Kết nối không hợp lệ hoặc đã đóng.", "loi": True}
        self.dem_mcp = getattr(self, "dem_mcp", {})
        self.dem_mcp[kn.ma_tv] = self.dem_mcp.get(kn.ma_tv, 0) + 1  # để biết AI có gọi qua MCP thật không
        kq = self.trong_the_he(kn.nghe.the_he, self.goi_cong_cu, kn, cong_cu, ts or {})
        return kq if isinstance(kq, dict) else {"text": kq[1], "loi": True}

    def goi_cong_cu(self, kn, ten: str, ts: dict) -> dict:
        if not self.db:
            return {"text": "Chưa mở dự án.", "loi": True}
        t = self.tv(kn.ma_tv)
        if not t:
            return {"text": "Bạn không còn trong đội.", "loi": True}
        if ten in CHI_TRUONG_NHOM and not t["la_truong_nhom"]:
            return {"text": f"Chỉ trưởng nhóm mới dùng {ten}.", "loi": True}
        if ten in CHI_NHAN_VIEN and t["la_truong_nhom"]:
            return {"text": f"{ten} là công cụ của nhân viên.", "loi": True}
        if getattr(kn, "chi_hoi", False) and ten in KHONG_KHI_HOI:
            return {"text": "Người dùng chỉ đang hỏi. Trả lời bằng lời và nêu phương án, chưa làm gì; họ bảo làm thì mới làm.", "loi": True}
        ham = getattr(self, "cc_" + ten, None) if ten.isidentifier() else None
        if not ham:
            return {"text": f"Không có công cụ {ten}.", "loi": True}
        if getattr(kn, "nen", False):
            return {"text": "Đang nén ngữ cảnh: chỉ viết bản tóm tắt, không dùng công cụ.", "loi": True}
        kn.goi_cong_cu.add(ten)
        try:
            return {"text": ham(kn, t, ts) or "Xong.", "loi": False}
        except LoiDuAn as e:
            return {"text": str(e), "loi": True}
        except (TypeError, ValueError, KeyError) as e:
            return {"text": f"Tham số không hợp lệ: {e}", "loi": True}

    # ---------- trưởng nhóm ----------
    def ke_hoach_da_duyet(self) -> bool:
        return self.db.lay_cd("ke_hoach_duyet") is not None

    def duyet_ke_hoach(self, chu: str = ""):
        """Nhớ mã việc lớn nhất lúc duyệt: việc có mã lớn hơn là việc của kế hoạch này. Nhớ cả nội dung và commit làm mốc cho phòng Kiểm định."""
        self.db.dat_cd("ke_hoach_duyet", self.db.mot("SELECT COALESCE(MAX(ma), 0) AS m FROM viec")["m"])
        self.db.dat_cd("ke_hoach_chu", chu)
        self.db.dat_cd("ke_hoach_moc", git(self.du_an["duong_dan"], "rev-parse", self.nhanh_chinh())[1].strip() or None)
        self.nen_som_truong_nhom()
        self.phat_phan("viec")

    def het_ke_hoach(self):
        """Người dùng nhắn yêu cầu mới khi mọi việc của kế hoạch cũ đã đóng: phải trình kế hoạch mới."""
        if self.ke_hoach_da_duyet() and self.db.mot("SELECT 1 AS c FROM viec WHERE ma>?", (self.db.lay_cd("ke_hoach_duyet"),)) and \
                not self.db.mot("SELECT 1 AS c FROM viec WHERE trang_thai NOT IN ('xong','huy')"):
            self.db.dat_cd("ke_hoach_duyet", None)

    def cc_trinh_ke_hoach(self, kn, t, ts):
        co, buoc = str(ts.get("ban_se_co") or "").strip(), ts.get("cac_buoc")
        if not co or not buoc:
            raise LoiDuAn("Kế hoạch cần ban_se_co và cac_buoc.")

        def muc(ten, ds):  # không dùng _ds: câu chữ có dấu phẩy
            ds = [str(x) for x in (ds if isinstance(ds, list) else [ds]) if str(x or "").strip()]
            return f"\n\n{ten}\n" + "\n".join(f"- {x}" for x in ds) if ds else ""
        self.xoa_the_loai("duyet_ke_hoach", nguoi=t["ma"])  # bản mới thay bản cũ
        self.db.dat_cd("ke_hoach_duyet", None)
        self.db.dat_cd("ke_hoach_buoc", len(buoc) if isinstance(buoc, list) else 1)
        tieu_de = str(ts.get("tieu_de") or "").strip().removeprefix("Kế hoạch:").strip()[:200]
        chu = (f"Bạn sẽ có\n{co}" + muc("Các bước", buoc) + muc("Không làm", ts.get("khong_lam"))
               + muc("Trưởng nhóm tự quyết", ts.get("tu_quyet")) + muc("Rủi ro", ts.get("rui_ro")))[:20000]
        self.them_tin("tin", t["ma"], f"Kế hoạch: {tieu_de}\n\n{chu}", den="nguoi_dung")
        self.them_the("duyet_ke_hoach", {"nguoi": t["ma"], "ngan": f"Kế hoạch: {tieu_de}", "chi_tiet": chu})
        return "Đã gửi kế hoạch cho người dùng duyệt. Kết thúc lượt; kết quả sẽ đến ở lượt sau."

    def cc_giao_viec(self, kn, t, ts):
        if not self.ke_hoach_da_duyet():
            raise LoiDuAn("Người dùng chưa duyệt kế hoạch. Còn chỗ chưa rõ thì hoi_nguoi_dung; rõ rồi thì trinh_ke_hoach, "
                          "kết thúc lượt và chờ người dùng bấm Duyệt kế hoạch.")
        ma = self.tao_viec(str(ts.get("nguoi", "")).strip(), str(ts.get("tieu_de", "")), str(ts.get("muc_tieu", "")),
                           _ds(ts.get("tieu_chi_xong")), _ds(ts.get("pham_vi")), int(ts.get("giai_doan") or 1),
                           [int(x) for x in ts.get("bi_chan_boi") or [] if str(x).strip().lstrip("#").isdigit()],
                           str(ts.get("linh_vuc") or ""))
        v = self.viec(ma)
        nv = self.tv(v["nguoi"])
        self.them_tin("giao_viec", t["ma"], f"{v['tieu_de']}\n{v['muc_tieu']}\nPhạm vi: {', '.join(v['pham_vi'])}"
                      + (f"\nGiai đoạn {v['giai_doan']}" if v["giai_doan"] > 1 else ""), den=v["nguoi"], ma_viec=ma)
        gan = self.kd_gan_viec(ma, ts.get("loi_kiem_dinh"))
        self.phan_viec()
        mo = self._ly_do_chua_mo(v, self.db.nhieu("SELECT * FROM viec"))
        return f"Đã tạo việc #{ma} cho {nv['ten']}." + gan + (f" Việc chưa mở ({mo}), sẽ tự mở khi đủ điều kiện." if mo else "") + self.chu_dang_trong()

    def cc_tra_loi_nhan_vien(self, kn, t, ts):
        return self.tra_loi_nhan_vien(int(ts["ma_viec"]), str(ts.get("quyet_dinh", "")), str(ts.get("ly_do") or ""))

    def cc_tra_lai_viec(self, kn, t, ts):
        ma = int(ts["ma_viec"])
        v = self.viec(ma)
        if not v or v["trang_thai"] != "cho_duyet":
            raise LoiDuAn(f"Việc #{ma} không ở trạng thái chờ duyệt.")
        loi = _ds(ts.get("loi"))
        if not loi:
            raise LoiDuAn("Hãy ghi danh sách lỗi cụ thể.")
        self.tra_lai(ma, "truong_nhom", loi, _ds(ts.get("can_kiem_lai")), str(ts.get("goi_y") or ""))
        return f"Đã trả việc #{ma} cho {v['nguoi']} sửa."

    def cc_de_xuat_gop(self, kn, t, ts):
        return self.de_xuat_gop(int(ts["ma_viec"]), str(ts.get("tom_tat", "")), _ds(ts.get("canh_bao")))

    def cc_hoi_nguoi_dung(self, kn, t, ts):
        cau = []
        for c in ts.get("cau_hoi") or []:
            lc = [{"nhan": str(x.get("nhan", ""))[:200], "mo_ta": str(x.get("mo_ta") or "")[:300],
                   "khuyen_dung": bool(x.get("khuyen_dung"))} for x in c.get("lua_chon") or [] if x.get("nhan")]
            if c.get("hoi") and lc:
                cau.append({"hoi": str(c["hoi"])[:500], "nhieu": bool(c.get("nhieu")), "lua_chon": lc[:6]})
        if not cau:
            raise LoiDuAn("Cần ít nhất một câu hỏi có lựa chọn.")
        self.them_the("hoi", {"nguoi": t["ma"], "tieu_de": str(ts.get("tieu_de") or "")[:200], "cau_hoi": cau[:8]})
        self.them_tin("hoi", t["ma"], (ts.get("tieu_de") or "Câu hỏi cho bạn") + "\n" + "\n".join(f"- {c['hoi']}" for c in cau),
                      den="nguoi_dung")
        return "Đã gửi câu hỏi cho người dùng. Kết thúc lượt; câu trả lời sẽ đến ở lượt sau."

    def the_hoi(self, the: dict, d: dict):
        dong = []
        for i, cau in enumerate(the["cau_hoi"]):
            tl = (d.get("tra_loi") or [])[i] if i < len(d.get("tra_loi") or []) else {}
            nhan = [cau["lua_chon"][j]["nhan"] for j in tl.get("chon") or [] if 0 <= j < len(cau["lua_chon"])]
            if (tl.get("khac") or "").strip():
                nhan.append("Khác: " + tl["khac"].strip())
            dong.append(f"{cau['hoi']} → {', '.join(nhan) or '(bỏ qua, trưởng nhóm tự chọn)'}")
        chu = "\n".join(dong)
        nguoi = the.get("nguoi", "truong_nhom")
        thay = bool(d.get("tro_ly"))  # Trợ lý chọn thay: không ghi là lời người dùng
        self.them_tin("tra_loi", "he_thong" if thay else "nguoi_dung", ("Trợ lý trả lời thay bạn:\n" if thay else "") + chu, den=nguoi)
        self.xep_hang(nguoi, 0, f"{'Người dùng đang vắng, Trợ lý chọn thay phương án khuyên dùng của' if thay else 'Người dùng trả lời'} {('«' + the['tieu_de'] + '»') if the.get('tieu_de') else 'câu hỏi'}:\n{chu}",
                      tu_nguoi_dung=not thay)
        return True

    def cc_xem_bang_viec(self, kn, t, ts):
        return self.bang_viec_chu()

    def cc_ghi_bai_hoc(self, kn, t, ts):
        v = self.viec(ts.get("ma_viec")) if ts.get("ma_viec") else None
        if str(ts.get("vai_chung") or "").strip():
            return self.ghi_kinh_nghiem(ts, v)
        b = kien_thuc.ghi_bai_hoc(self.du_an["duong_dan"], str(ts.get("linh_vuc") or (v["linh_vuc"] if v else "")),
                                  str(ts.get("trieu_chung", "")), str(ts.get("nguyen_nhan") or ""), str(ts.get("quy_tac", "")),
                                  ma_viec=v["ma"] if v else None, pham_vi=v["pham_vi"] if v else [], nguon="truong_nhom")
        return f"Đã ghi bài học {b['ma']}."

    def cc_phan_vai(self, kn, t, ts):
        doi = [x for x in ts.get("doi") or [] if isinstance(x, dict) and x.get("ten")]
        if not doi:
            raise LoiDuAn("Cần danh sách đội.")
        if self.db.lay_cd("tu_phan_vai", False):
            thay = self.ap_dung_phan_vai(doi)
            self.he_thong("Trưởng nhóm đã tự sắp đội: " + ("; ".join(thay) or "không đổi gì") + ". Người bạn tự sắp được giữ nguyên.")
            return "Đã áp dụng (công tắc Tự phân vai đang bật). Người dùng tự sắp thì giữ nguyên: " + ("; ".join(thay) or "không đổi gì")
        self.them_the("phan_vai", {"nguoi": t["ma"], "doi": doi[:12], "ly_do": str(ts.get("ly_do") or "")[:600]})
        return "Đã gửi phương án phân vai cho người dùng duyệt. Kết thúc lượt."

    def the_phan_vai(self, the: dict, d: dict):
        if d.get("chon") == "ap_dung":
            thay = self.ap_dung_phan_vai(the["doi"])
            chu = "Đã áp dụng phân vai: " + ("; ".join(thay) or "không đổi gì") + "."
        else:
            chu = "Người dùng giữ đội hiện tại."
        self.he_thong(chu)
        self.them_nhac("tn", chu)
        return True

    def cc_doc_tai_lieu(self, kn, t, ts):
        nguon = str(ts.get("nguon") or "").strip()
        if not self.duoc_mo(kn, nguon):
            return "Không mở được: chỉ mở tài liệu tham khảo người dùng đã ghi. Cần trang khác thì nhờ người dùng thêm trong Cài đặt dự án."
        return tai_lieu.mo(nguon, int(ts.get("tu") or 0))

    def cc_de_xuat_ky_nang(self, kn, t, ts):
        self.them_the("ky_nang", {"nguoi": t["ma"], "ten": str(ts.get("ten", ""))[:60], "mo_ta": str(ts.get("mo_ta", ""))[:300],
                                  "noi_dung": str(ts.get("noi_dung", ""))[:20000], "vai": _ds(ts.get("vai"))[:6]})
        return "Đã gửi kỹ năng cho người dùng xem. Người dùng bấm “Lưu vào kho” thì mới lưu."

    def the_ky_nang(self, the: dict, d: dict):
        if d.get("chon") == "luu":
            s = kien_thuc.luu_ky_nang(the["ten"], the["mo_ta"], the["noi_dung"])
            nguoi = self.phat_ky_nang(s, the.get("vai") or [])
            self.he_thong(f"Đã lưu kỹ năng “{s}” vào Kho kỹ năng" + (f", gắn cho {', '.join(nguoi)}." if nguoi else ". Chưa gắn vai nào."))
        return True

    def cc_ghi_bai_thu(self, kn, t, ts):
        if not ts.get("muc_tieu") or not ts.get("lenh_kiem"):
            raise LoiDuAn("Bài thử cần muc_tieu và lenh_kiem.")
        tm = ts.get("tep_mau") if isinstance(ts.get("tep_mau"), dict) else {}
        ten = kien_thuc.ghi_bai_thu(self.du_an["duong_dan"], {**ts, "pham_vi": _ds(ts.get("pham_vi")),
                                                              "tep_mau": {str(k): str(v) for k, v in tm.items()}})
        return f"Đã ghi bài thử {ten}."

    # ---------- nhân viên ----------
    def cc_nhan_viec(self, kn, t, ts):
        v = self.viec(kn.ma_viec)
        if not v:
            return "Bạn chưa có việc."
        return self.brief_viec(v)

    def cc_bao_cao_xong(self, kn, t, ts):
        return self.bao_cao_xong(kn, {**ts, "lenh_da_chay": _ds(ts.get("lenh_da_chay"))})

    def cc_hoi_truong_nhom(self, kn, t, ts):
        return self.hoi_truong_nhom(kn, {**ts, "lua_chon": _ds(ts.get("lua_chon"))})

    # ---------- chung ----------
    def cc_tim_lich_su(self, kn, t, ts):
        dk, ts_sql = [], []
        if ts.get("tu_khoa"):
            dk.append("noi_dung LIKE ?")
            ts_sql.append(f"%{ts['tu_khoa']}%")
        if ts.get("ma_viec"):
            dk.append("ma_viec=?")
            ts_sql.append(int(ts["ma_viec"]))
        if ts.get("ngay"):
            try:
                d0 = time.mktime(time.strptime(str(ts["ngay"])[:10], "%Y-%m-%d"))
            except ValueError:
                raise LoiDuAn("Ngày phải dạng YYYY-MM-DD.")
            dk.append("luc BETWEEN ? AND ?")
            ts_sql += [d0, d0 + 86400]
        if not dk:
            raise LoiDuAn("Cho ít nhất một trong: tu_khoa, ma_viec, ngay.")
        ds = self.db.nhieu(f"SELECT * FROM tin WHERE {' AND '.join(dk)} ORDER BY id DESC LIMIT 20", ts_sql)
        if not ds:
            return "Không tìm thấy."
        kq, dai = [], 0
        for r in reversed(ds):
            dong = f"[{time.strftime('%d/%m %H:%M', time.localtime(r['luc']))}] {r['nguoi']}→{r['den'] or 'phòng'}" \
                   + (f" (#{r['ma_viec']})" if r["ma_viec"] else "") + f": {r['noi_dung'][:600]}"
            dai += len(dong)
            if dai > 6000:
                break
            kq.append(dong)
        return "\n".join(kq)

    def cc_doc_ky_nang(self, kn, t, ts):
        ten = kien_thuc.slug(str(ts.get("ten") or ""), "")
        co = self.ky_nang_nap(t, self.viec(kn.ma_viec) if kn.ma_viec else None)
        if ten not in co:
            raise LoiDuAn("Kỹ năng này không thuộc vai của bạn. Bạn có: " + (", ".join(co) or "(chưa có)") + ".")
        nd = kien_thuc.doc_ky_nang(ten, str(ts.get("tep") or ""))
        if not nd:
            raise LoiDuAn("Không có tệp này trong kỹ năng.")
        return nd[:30000]

    def cc_ghi_ky_nang(self, kn, t, ts):
        ten, mo_ta, nd = (str(ts.get(k) or "").strip() for k in ("ten", "mo_ta", "noi_dung"))
        if not ten or not mo_ta or not nd:
            raise LoiDuAn("Cần đủ ten, mo_ta (khi nào dùng) và noi_dung (các bước).")
        if len(nd) > 8000:
            raise LoiDuAn("Kỹ năng dài quá 8.000 chữ cái. Rút gọn còn các bước và lệnh chính.")
        try:
            script = kien_thuc.kiem_script(ts.get("tep") or {})
        except ValueError as e:
            raise LoiDuAn(str(e)) from e
        kho = kien_thuc.kho_rieng(self.du_an["duong_dan"], t["ma"])
        co = {k["ten"] for k in kien_thuc.ds_ky_nang(kho)}
        if kien_thuc.slug(ten, "ky-nang") not in co and len(co) >= 30:
            raise LoiDuAn("Kho riêng đã có 30 kỹ năng. Ghi đè hoặc gộp vào cái gần giống nhất.")
        s = kien_thuc.luu_ky_nang(ten, mo_ta, nd, kho)
        kien_thuc.luu_script(kho / s, script)
        self.he_thong(f"{t['ten']} {'cập nhật' if s in co else 'tự đúc kết'} kỹ năng riêng “{s}”{' kèm script ' + ', '.join(script) if script else ''}: {mo_ta[:200]}", ma_viec=kn.ma_viec or None)
        return f"Đã ghi {s} vào kho riêng của bạn. Phiên sau có sẵn trong mục lục." + "".join(
            f"\nChạy lại bằng: {f}" for f in kien_thuc.ds_script(kho / s) if f.name in script)

    def cc_ghi_bo_nho(self, kn, t, ts):
        pv = "chung" if ts.get("pham_vi") == "chung" else "rieng"
        ten = kien_thuc.ghi_bo_nho(self.du_an["duong_dan"], pv, t["ma"], str(ts.get("tep", "")), str(ts.get("mo_ta", "")),
                                   str(ts.get("noi_dung", "")), str(ts.get("thay_cho") or ""))
        return f"Đã ghi {ten} vào bộ nhớ {'chung' if pv == 'chung' else 'riêng'}."
