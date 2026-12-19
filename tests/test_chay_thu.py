"""Chạy thử cuối giai đoạn: tự tạo việc, giai đoạn sau phải chờ, còn lỗi thì sửa và thử lại đúng một lần."""

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_luong import NenLuong  # noqa: E402


class ChayThu(NenLuong):
    def setUp(self):
        super().setUp()
        self.vp.duyet_ke_hoach("Bạn sẽ có\nmáy tính biết chia")
        self.lenh("them_thanh_vien", ten="Kiểm thử 1", vai="Kiểm thử", ai="claude")
        os.environ["GIA_THU"] = "dat"
        self.addCleanup(os.environ.pop, "GIA_THU", None)

    def xong(self, pham_vi="tinh_toan.py", gd=1):
        """Một việc đã làm xong và có tệp vào dự án chính, không cần chạy AI."""
        ma = self.vp.tao_viec("laptrinh1", f"Sửa {pham_vi}", "Thêm chia", ["chia được"], [pham_vi], giai_doan=gd)
        self.vp.db.sua("viec", "ma", ma, {"trang_thai": "cho_duyet", "tep_doi": [pham_vi], "cong": {"dat": True, "phan": []}})
        self.vp._xong_viec(ma, None, "xong")
        return ma

    def ds_thu(self):
        return self.vp.db.nhieu("SELECT * FROM viec WHERE thu>0 ORDER BY ma")

    def co_tin(self, chu):
        return self.vp.db.mot("SELECT * FROM tin WHERE noi_dung LIKE ?", (f"%{chu}%",))

    def test_dat_thi_mo_giai_doan_sau(self):
        os.environ["GIA_THU"] = "sua"  # thử sửa tệp: phải bị chặn
        sau = self.vp.tao_viec("laptrinh1", "Sau", "x", [], ["giao_dien.py"], giai_doan=2)
        self.xong()
        self.assertEqual([(v["thu"], v["nguoi"], v["giai_doan"]) for v in self.ds_thu()], [(1, "kiemthu1", 1)])
        self.cho(lambda: self.ds_thu()[0]["trang_thai"] == "xong", mo_ta="thử xong")
        self.assertTrue(self.co_tin("Chạy thử giai đoạn 1: đạt"))
        bat_dau = self.cho(lambda: self.vp.db.mot("SELECT MIN(luc) AS l FROM tin WHERE ma_viec=?", (sau,))["l"], mo_ta="giai đoạn 2 mở")
        self.assertGreater(bat_dau, self.co_tin("Chạy thử giai đoạn 1: đạt")["luc"], "giai đoạn 2 phải chờ thử xong")
        self.assertEqual(len(self.ds_thu()), 1, "đạt rồi thì không thử nữa")

    def test_con_loi_thi_giu_giai_doan_va_thu_lai_mot_lan(self):
        os.environ["GIA_THU"] = "loi"
        sau = self.vp.tao_viec("laptrinh1", "Sau", "x", [], ["tinh_toan.py"], giai_doan=2)
        that, self.vp._day_that = self.vp._day_that, lambda ma: None if ma == "truong_nhom" else that(ma)  # trưởng nhóm chưa đọc
        self.xong("a.py")
        self.cho(lambda: self.ds_thu()[0]["trang_thai"] == "cho_duyet", mo_ta="báo lỗi")
        self.assertTrue(self.co_tin("còn 1 lỗi"))
        self.vp.dong_viec_thu()
        self.vp.phan_viec()
        self.assertEqual((self.ds_thu()[0]["trang_thai"], self.viec(sau)["trang_thai"]), ("cho_duyet", "cho_lam"))
        tin = self.vp.db.mot("SELECT noi_dung FROM hang_doi WHERE thanh_vien='truong_nhom'")["noi_dung"]
        self.assertIn("Bấm Chia thì lỗi", tin)
        self.assertIn("giai_doan=1", tin)
        # trưởng nhóm giao việc sửa cùng giai đoạn, chồng tệp với việc giai đoạn 2 vẫn được
        self.vp.db.chay("DELETE FROM hang_doi WHERE thanh_vien='truong_nhom'")
        self.vp.tv_dung.add("laptrinh1")
        sua = self.vp.tao_viec("laptrinh1", "Sửa lỗi", "x", [], ["tinh_toan.py"], giai_doan=1)
        self.vp.dong_viec_thu()
        self.cho(lambda: self.ds_thu()[0]["trang_thai"] == "xong", mo_ta="đóng lần 1")
        self.assertEqual(len(self.ds_thu()), 1, "còn việc sửa thì chưa thử lại")
        self.vp.db.sua("viec", "ma", sua, {"trang_thai": "cho_duyet", "tep_doi": ["tinh_toan.py"]})
        self.vp._xong_viec(sua, None, "xong")
        self.cho(lambda: len(self.ds_thu()) == 2 and self.ds_thu()[1]["trang_thai"] == "cho_duyet", mo_ta="thử lần 2")
        self.assertIn("lần thử cuối", self.vp.db.mot("SELECT noi_dung FROM hang_doi WHERE thanh_vien='truong_nhom'")["noi_dung"])
        self.vp.db.chay("DELETE FROM hang_doi WHERE thanh_vien='truong_nhom'")
        self.vp.dong_viec_thu()
        self.cho(lambda: self.ds_thu()[1]["trang_thai"] == "xong", mo_ta="đóng lần 2")
        self.xong("b.py")
        self.assertEqual(len(self.ds_thu()), 2, "không thử lần 3")

    def test_truong_nhom_that_doc_xong_thi_dong(self):
        os.environ["GIA_THU"] = "loi"
        self.xong()
        self.cho(lambda: self.ds_thu()[0]["trang_thai"] == "xong", mo_ta="trưởng nhóm đọc rồi đóng")
        self.assertTrue(self.vp.db.mot("SELECT 1 AS c FROM luot WHERE thanh_vien='truong_nhom'"))

    def test_luc_bo_qua(self):
        self.vp.giao_thang(self.vp.tv("laptrinh1"), "x")
        thang = self.vp.db.mot("SELECT ma FROM viec WHERE giao_thang=1")["ma"]
        self.vp._xong_viec(thang, None, "xong")
        self.lenh("du_an_cai_dat", thu_giai_doan=False)
        self.xong("a.py", 1)
        self.lenh("du_an_cai_dat", thu_giai_doan=True)
        self.assertFalse(self.co_tin("chưa được chạy thử"))
        ai_dung, self.vp._ai_dung_duoc = self.vp._ai_dung_duoc, lambda *a: False
        self.xong("b.py", 2)
        self.assertTrue(self.co_tin("hết lượt hoặc chưa dùng được"))
        self.vp._ai_dung_duoc = ai_dung
        self.lenh("xoa_thanh_vien", ma="kiemthu1")
        self.xong("c.py", 3)
        self.assertTrue(self.co_tin("chưa có người vai Kiểm thử"))
        self.assertFalse(self.ds_thu())

    def test_bao_cao_thieu_ket_luan(self):
        v = {"ma": 1, "thu": 1}
        for ts in ({}, {"dat": False}, {"dat": "false", "loi": []}):
            with self.assertRaises(Exception) as e:
                self.vp._bao_cao_thu(v, ts)
            self.assertIn("dat=true", str(e.exception))


if __name__ == "__main__":
    unittest.main()
