"""Phòng Kiểm định (docs/thiet-ke/KIEM-DINH.md), bước 2: kế hoạch xong thì hỏi, các AI rà toàn dự án, trưởng nhóm kiểm định gộp lỗi."""
import os
import unittest

from test_luong import NenLuong


class KiemDinh(NenLuong):
    def ke_hoach_xong(self):
        self.vp.duyet_ke_hoach("Bạn sẽ có\nhàm cộng đúng")
        ma = self.vp.tao_viec("laptrinh1", "Sửa hàm cộng", "x", [], ["tinh_toan.py"])
        self.vp._doi_trang_thai(ma, "xong")
        return ma

    def the(self):
        return next((x for x in self.vp.ds_the() if x["loai"] == "kiem_dinh"), None)

    def test_ke_hoach_xong_thi_hoi_roi_ra_va_gop(self):
        os.environ["GIA_TN"] = "cho"
        self.assertTrue(self.vp.db.lay_cd("ke_hoach_moc") is None)
        self.ke_hoach_xong()
        self.assertTrue(self.vp.db.lay_cd("ke_hoach_moc"), "duyệt kế hoạch thì lưu mốc commit")
        self.vp.xep_hang("truong_nhom", 0, "Giai đoạn 1 xong, tổng kết.")
        the = self.cho(self.the, mo_ta="thẻ hỏi kiểm định")
        self.assertEqual(the["ai"], ["claude", "antigravity", "codex"])
        self.vp.kd_xet_hoi()
        self.assertEqual(len([x for x in self.vp.ds_the() if x["loai"] == "kiem_dinh"]), 1, "mỗi kế hoạch chỉ hỏi một lần")

        self.lenh("tra_loi_the", id=the["id"], chon="kiem_dinh")
        kd = lambda: self.vp.db.mot("SELECT * FROM kiem_dinh ORDER BY id DESC")
        self.cho(lambda: kd() and kd()["trang_thai"] not in ("dang_ra", "dang_gop"), giay=90, mo_ta="rà và gộp xong")
        self.assertEqual(kd()["truong_kd"], "antigravity", "khác hãng với trưởng nhóm dự án (Claude)")
        nguoi = {r["ai"]: r["trang_thai"] for r in self.vp.db.nhieu("SELECT * FROM kd_nguoi_ra WHERE kd=?", (kd()["id"],))}
        self.assertEqual(nguoi, {"claude": "xong", "antigravity": "xong", "codex": "xong"})
        loi = self.vp.db.nhieu("SELECT * FROM kd_loi WHERE kd=? ORDER BY id", (kd()["id"],))
        chung = [x for x in loi if "cộng sai" in x["mo_ta"]]
        self.assertEqual(len(chung), 1, "ba người cùng tìm ra thì gộp thành một lỗi")
        self.assertEqual((chung[0]["muc"], sorted(chung[0]["nguoi_tim"].split(", "))), ("nghiêm trọng", ["antigravity", "claude", "codex"]))
        bo = [x for x in loi if x["trang_thai"] == "loai"]
        self.assertEqual([x["mo_ta"] for x in bo], ["lỗi riêng của claude"])
        self.assertIn("giữ chỗ", self.vp.db.mot("SELECT noi_dung FROM kd_trao_doi WHERE loi=?", (bo[0]["id"],))["noi_dung"])
        sot = sorted(x["mo_ta"] for x in loi if x["trang_thai"] != "loai" and "riêng" in x["mo_ta"])
        self.assertEqual(sot, ["lỗi riêng của antigravity", "lỗi riêng của codex"], "trưởng kiểm định quên lỗi nào thì vẫn giữ lại")

    def test_nguoi_ra_tra_sai_mau_thi_tinh_la_hong(self):
        os.environ["GIA_TN"], os.environ["GIA_KD_HONG"] = "cho", "codex"
        self.addCleanup(os.environ.pop, "GIA_KD_HONG", None)
        self.ke_hoach_xong()
        self.vp.kd_xet_hoi()
        self.lenh("tra_loi_the", id=self.the()["id"], chon="kiem_dinh")
        kd = lambda: self.vp.db.mot("SELECT * FROM kiem_dinh ORDER BY id DESC")
        self.cho(lambda: kd() and kd()["trang_thai"] not in ("dang_ra", "dang_gop"), giay=90, mo_ta="rà và gộp xong")
        r = self.vp.db.mot("SELECT * FROM kd_nguoi_ra WHERE ai='codex'")
        self.assertEqual(r["trang_thai"], "loi")
        self.assertTrue(self.vp.db.mot("SELECT 1 AS c FROM tin WHERE noi_dung LIKE '%Codex không rà được%không đúng mẫu%'"))

    def ban_xong(self, tn="cho"):
        """Kế hoạch xong → bấm Kiểm định → chờ bàn lỗi xong (trưởng nhóm giả trả lời, trưởng kiểm định giả rút hoặc giữ)."""
        os.environ["GIA_TN"] = tn
        self.ke_hoach_xong()
        self.vp.kd_xet_hoi()
        self.lenh("tra_loi_the", id=self.the()["id"], chon="kiem_dinh")
        kd = lambda: self.vp.db.mot("SELECT * FROM kiem_dinh ORDER BY id DESC")
        self.cho(lambda: kd() and kd()["trang_thai"] in ("cho_ban", "cho_sua", "xong"), giay=120, mo_ta="bàn lỗi xong")
        loi = {x["mo_ta"]: x for x in self.vp.db.nhieu("SELECT * FROM kd_loi WHERE kd=? AND trang_thai!='loai'", (kd()["id"],))}
        return kd(), {("cong" if "cộng sai" in k else k.rsplit(" ", 1)[-1]): v for k, v in loi.items()}

    def trao_doi(self, loi, ben):
        return [r["noi_dung"] for r in self.vp.db.nhieu("SELECT * FROM kd_trao_doi WHERE loi=? AND ben=? ORDER BY id", (loi["id"], ben))]

    def test_ban_loi_dong_y_rut_va_nhac(self):
        kd, loi = self.ban_xong()
        self.assertEqual({k: v["trang_thai"] for k, v in loi.items()},
                         {"cong": "se_sua", "antigravity": "bac_bo", "codex": "cho_ban"})
        self.assertEqual(self.trao_doi(loi["cong"], "du_an"), ["Đồng ý: Thêm kiểm tra đầu vào"])
        self.assertEqual(self.trao_doi(loi["antigravity"], "kiem_dinh"), ["Rút: đồng ý"])
        self.assertIn("không trả lời", self.trao_doi(loi["codex"], "app")[0], "nhắc một lần rồi mới hỏi bạn")
        self.assertEqual(kd["trang_thai"], "cho_ban")
        the = next(x for x in self.vp.ds_the() if x["loai"] == "kd_cho_ban")
        self.assertEqual([x["ma"] for x in the["loi"]], [loi["codex"]["id"]])
        self.lenh("tra_loi_the", id=the["id"], loi=loi["codex"]["id"], chon="sua")
        self.assertEqual(self.vp.db.mot("SELECT trang_thai FROM kd_loi WHERE id=?", (loi["codex"]["id"],))["trang_thai"], "se_sua")
        self.assertFalse([x for x in self.vp.ds_the() if x["loai"] == "kd_cho_ban"])
        self.assertEqual(self.vp.db.mot("SELECT trang_thai FROM kiem_dinh WHERE id=?", (kd["id"],))["trang_thai"], "cho_sua")

    def test_trang_kiem_dinh(self):
        kd, loi = self.ban_xong()
        r = self.vp.xu_ly("kiem_dinh", {})
        self.assertTrue(r["ok"])
        dot = r["dot"][0]
        self.assertEqual((dot["id"], dot["trang_thai"], dot["truong_kd"]), (kd["id"], "cho_ban", "antigravity"))
        self.assertEqual(sorted(x["ai"] for x in dot["nguoi_ra"]), ["antigravity", "claude", "codex"])
        theo = {x["id"]: x for x in dot["loi"]}
        self.assertEqual(len(dot["loi"]), 4, "kể cả lỗi bỏ lúc gộp")
        self.assertEqual([x["ben"] for x in theo[loi["antigravity"]["id"]]["trao_doi"]], ["du_an", "kiem_dinh"])
        self.lenh("kd_quyet", loi=loi["codex"]["id"], chon="bo_qua")
        self.assertEqual(self.vp.db.mot("SELECT trang_thai FROM kd_loi WHERE id=?", (loi["codex"]["id"],))["trang_thai"], "bo_qua")
        self.assertFalse([x for x in self.vp.ds_the() if x["loai"] == "kd_cho_ban"], "quyết ở trang thì thẻ cũng xong")
        self.assertFalse(self.vp.xu_ly("kd_quyet", {"loi": loi["codex"]["id"], "chon": "sua"})["ok"], "đã quyết rồi thì báo")

    def test_ba_vong_chua_thong_nhat_thi_hoi_ban(self):
        os.environ["GIA_KD_GIU"] = "1"
        self.addCleanup(os.environ.pop, "GIA_KD_GIU", None)
        kd, loi = self.ban_xong()
        ag = loi["antigravity"]
        self.assertEqual((ag["trang_thai"], ag["vong"]), ("cho_ban", 3))
        self.assertEqual(len(self.trao_doi(ag, "du_an")), 3)
        self.assertEqual(len(self.trao_doi(ag, "kiem_dinh")), 3)
        the = next(x for x in self.vp.ds_the() if x["loai"] == "kd_cho_ban")
        self.assertEqual(sorted(x["ma"] for x in the["loi"]), sorted([ag["id"], loi["codex"]["id"]]))
        self.lenh("tra_loi_the", id=the["id"], loi=ag["id"], chon="bo_qua")
        the = next(x for x in self.vp.ds_the() if x["loai"] == "kd_cho_ban")
        self.assertEqual([x["ma"] for x in the["loi"]], [loi["codex"]["id"]], "còn lỗi chờ thì giữ thẻ")
        self.assertEqual(self.vp.db.mot("SELECT trang_thai FROM kd_loi WHERE id=?", (ag["id"],))["trang_thai"], "bo_qua")

    def test_truong_kiem_dinh_tra_loi_sai_mau_thi_hoi_ban(self):
        os.environ["GIA_KD_RAC"] = "1"
        self.addCleanup(os.environ.pop, "GIA_KD_RAC", None)
        kd, loi = self.ban_xong()
        self.assertEqual((loi["antigravity"]["trang_thai"], loi["antigravity"]["vong"]), ("cho_ban", 1), "không tốn thêm vòng")
        self.assertIn("Tôi đã xem", self.trao_doi(loi["antigravity"], "app")[0])

    def test_doc_dong_xet(self):
        from vanphong.p_kiem_dinh import doc_xet
        import unicodedata
        self.assertEqual(doc_xet("- **RÚT** **K12** | đúng\n* GIỮ [K3]: vẫn lỗi\n- rút K4 — ok\nlinh tinh"),
                         {12: ("RÚT", "đúng"), 3: ("GIỮ", "vẫn lỗi"), 4: ("RÚT", "ok")})
        self.assertEqual(doc_xet(unicodedata.normalize("NFD", "- GIỮ K7 | x")), {7: ("GIỮ", "x")})

    def toi_kiem_lai(self):
        """Bàn xong (lỗi codex bạn chọn Sửa) → trưởng nhóm giao sửa lỗi "cộng sai", quên lỗi codex → gộp việc sửa → thẻ kiểm lại."""
        self.vp.cd.du_lieu["toi_da_luot_noi_bo"] = 50  # cả đợt nhiều lượt AI nói với nhau; ngoài đời quá ngưỡng thì bạn bấm làm tiếp
        kd, loi = self.ban_xong("duyet")
        the = next(x for x in self.vp.ds_the() if x["loai"] == "kd_cho_ban")
        self.lenh("tra_loi_the", id=the["id"], loi=loi["codex"]["id"], chon="sua")
        mot = lambda ma: self.vp.db.mot("SELECT * FROM kd_loi WHERE id=?", (ma,))
        self.cho(lambda: mot(loi["cong"]["id"])["trang_thai"] == "dang_sua", mo_ta="giao sửa")
        ma_viec = mot(loi["cong"]["id"])["viec"]
        self.cho(lambda: mot(loi["codex"]["id"])["nhac"] == 1, mo_ta="nhắc giao lỗi còn sót")
        gop = self.cho(lambda: NenLuong.the(self, "gop", viec=ma_viec), giay=90, mo_ta="thẻ gộp việc sửa")
        self.assertIn("K", self.viec(ma_viec)["muc_tieu"])
        self.lenh("tra_loi_the", id=gop["id"], chon="dua_vao")
        the = self.cho(lambda: next((x for x in self.vp.ds_the() if x["loai"] == "kd_kiem_lai"), None), giay=60, mo_ta="thẻ kiểm lại")
        self.assertEqual(mot(loi["cong"]["id"])["trang_thai"], "da_sua")
        self.assertEqual([x["ma"] for x in the["da_sua"]], [loi["cong"]["id"]])
        self.assertEqual([x["ma"] for x in the["chua_giao"]], [loi["codex"]["id"]], "lỗi trưởng nhóm quên giao ghi trong thẻ")
        return kd, loi, the, mot, ma_viec

    def test_giao_sua_roi_kiem_lai_dat(self):
        kd, loi, the, mot, _ = self.toi_kiem_lai()
        self.lenh("tra_loi_the", id=the["id"], chon="kiem_lai")
        self.cho(lambda: mot(loi["cong"]["id"])["trang_thai"] == "dat", giay=60, mo_ta="kiểm lại đạt")
        self.assertEqual(self.trao_doi(loi["cong"], "kiem_lai"), ["Đạt: đã sửa đúng"])
        the = self.cho(lambda: next((x for x in self.vp.ds_the() if x["loai"] == "kd_kiem_lai"), None), giay=60, mo_ta="thẻ còn lỗi chưa giao")
        self.assertEqual(the["da_sua"], [])
        self.lenh("tra_loi_the", id=the["id"], chon="khong")
        self.assertEqual(self.vp.db.mot("SELECT trang_thai FROM kiem_dinh WHERE id=?", (kd["id"],))["trang_thai"], "xong")

    def test_kiem_lai_chua_dat_thi_ban_lai(self):
        os.environ["GIA_KD_CHUA"] = "1"
        self.addCleanup(os.environ.pop, "GIA_KD_CHUA", None)
        kd, loi, the, mot, ma_viec = self.toi_kiem_lai()
        self.lenh("tra_loi_the", id=the["id"], chon="kiem_lai")
        self.cho(lambda: self.trao_doi(loi["cong"], "kiem_lai"), giay=60, mo_ta="kiểm lại")
        self.assertEqual(self.trao_doi(loi["cong"], "kiem_lai"), ["Chưa đạt: còn thiếu kiểm đầu vào"])
        self.cho(lambda: mot(loi["cong"]["id"])["viec"] not in (None, ma_viec), giay=60, mo_ta="bàn lại rồi giao sửa lần 2")
        self.assertEqual(self.trao_doi(loi["cong"], "du_an")[-1], "Đồng ý: Thêm kiểm tra đầu vào", "trưởng nhóm được trả lời lại")
        self.assertEqual(mot(loi["cong"]["id"])["vong"], 1, "bàn lại từ vòng 1")

    def test_khong_hoi_khi_con_viec_mo_hoac_khong_kiem(self):
        os.environ["GIA_TN"] = "cho"
        self.ke_hoach_xong()
        ma = self.vp.tao_viec("laptrinh1", "Việc còn mở", "x", [], ["giao_dien.py"])
        self.vp.kd_xet_hoi()
        self.assertIsNone(self.the(), "còn việc mở thì chưa xong kế hoạch")
        self.vp._doi_trang_thai(ma, "huy")
        self.vp.kd_xet_hoi()
        self.lenh("tra_loi_the", id=self.the()["id"], chon="khong")
        self.assertIsNone(self.vp.db.mot("SELECT 1 AS c FROM kiem_dinh"))
        self.vp.kd_xet_hoi()
        self.assertIsNone(self.the(), "đã trả lời thì không hỏi lại cho kế hoạch này")


if __name__ == "__main__":
    unittest.main()
