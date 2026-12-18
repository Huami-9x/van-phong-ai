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
        self.cho(lambda: kd() and kd()["trang_thai"] == "dang_ban", giay=90, mo_ta="rà và gộp xong")
        self.assertEqual(kd()["truong_kd"], "antigravity", "khác hãng với trưởng nhóm dự án (Claude)")
        nguoi = {r["ai"]: r["trang_thai"] for r in self.vp.db.nhieu("SELECT * FROM kd_nguoi_ra WHERE kd=?", (kd()["id"],))}
        self.assertEqual(nguoi, {"claude": "xong", "antigravity": "xong", "codex": "xong"})
        loi = self.vp.db.nhieu("SELECT * FROM kd_loi WHERE kd=? ORDER BY id", (kd()["id"],))
        chung = [x for x in loi if "cộng sai" in x["mo_ta"]]
        self.assertEqual(len(chung), 1, "ba người cùng tìm ra thì gộp thành một lỗi")
        self.assertEqual((chung[0]["muc"], chung[0]["trang_thai"], sorted(chung[0]["nguoi_tim"].split(", "))),
                         ("nghiêm trọng", "dang_ban", ["antigravity", "claude", "codex"]))
        bo = [x for x in loi if x["trang_thai"] == "loai"]
        self.assertEqual([x["mo_ta"] for x in bo], ["lỗi riêng của claude"])
        self.assertIn("giữ chỗ", self.vp.db.mot("SELECT noi_dung FROM kd_trao_doi WHERE loi=?", (bo[0]["id"],))["noi_dung"])
        sot = sorted(x["mo_ta"] for x in loi if x["trang_thai"] == "dang_ban" and "riêng" in x["mo_ta"])
        self.assertEqual(sot, ["lỗi riêng của antigravity", "lỗi riêng của codex"], "trưởng kiểm định quên lỗi nào thì vẫn giữ lại")

    def test_nguoi_ra_tra_sai_mau_thi_tinh_la_hong(self):
        os.environ["GIA_TN"], os.environ["GIA_KD_HONG"] = "cho", "codex"
        self.addCleanup(os.environ.pop, "GIA_KD_HONG", None)
        self.ke_hoach_xong()
        self.vp.kd_xet_hoi()
        self.lenh("tra_loi_the", id=self.the()["id"], chon="kiem_dinh")
        kd = lambda: self.vp.db.mot("SELECT * FROM kiem_dinh ORDER BY id DESC")
        self.cho(lambda: kd() and kd()["trang_thai"] == "dang_ban", giay=90, mo_ta="rà và gộp xong")
        r = self.vp.db.mot("SELECT * FROM kd_nguoi_ra WHERE ai='codex'")
        self.assertEqual(r["trang_thai"], "loi")
        self.assertTrue(self.vp.db.mot("SELECT 1 AS c FROM tin WHERE noi_dung LIKE '%Codex không rà được%không đúng mẫu%'"))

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
