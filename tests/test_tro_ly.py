"""Trợ lý của công ty: tóm tắt mọi phòng (không tốn lượt AI), chỗ đặt bong bóng."""

import sqlite3
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_luong import NenLuong, git  # noqa: E402

from vanphong.csdl import CSDL  # noqa: E402


class TroLy(NenLuong):
    def phong(self, ten):
        return next(p for p in self.lenh("tro_ly_tien_do")["phong"] if p["ten"] == ten)

    def them_viec(self, **d):
        return self.vp.db.them("viec", {"tieu_de": "Việc", "nguoi": "laptrinh1", "trang_thai": "xong",
                                        "luc_tao": time.time(), "luc_cap_nhat": time.time(), **d})

    def test_phong_dang_mo_va_phong_da_dong(self):
        self.them_viec()
        self.them_viec(tieu_de="Nút tắt tiếng", trang_thai="dang_lam")
        self.them_viec(trang_thai="huy")
        self.vp.them_tin("tin", "nguoi_dung", "chào")
        self.vp.them_the("hoi", {"nguoi": "truong_nhom"})
        self.vp.them_the("quyen", {"nguoi": "laptrinh1"}, luu=False)
        p = self.phong("du-an")
        self.assertEqual((p["dang_mo"], p["xong"], p["tong"], p["cho"]), (True, 1, 2, 2))
        self.assertEqual(p["viec"], [{"ma": 2, "tieu_de": "Nút tắt tiếng", "nguoi": "Lập trình 1", "trang_thai": "đang làm", "ket": False}])

        hai = self.goc / "Phòng hai"
        hai.mkdir()
        git(hai, "init", "-q", "-b", "main")
        git(hai, "commit", "-qm", "dau", "--allow-empty")
        self.lenh("mo_du_an", duong_dan=str(hai))
        p = self.phong("du-an")
        self.assertEqual((p["dang_mo"], p["xong"], p["tong"], p["cho"]), (False, 1, 2, 1), "thẻ xin quyền mất khi đóng phòng")
        self.assertGreater(p["luc"], 0)
        self.assertEqual(self.phong("Phòng hai")["tong"], 0)
        self.assertTrue(self.vp.du_an["duong_dan"].endswith("Phòng hai"), "xem phòng khác không làm đổi phòng đang mở")

    def test_phong_mat_thu_muc_hoac_hong_du_lieu(self):
        hong = self.goc / "hong"
        (hong / ".van-phong-ai").mkdir(parents=True)
        (hong / ".van-phong-ai" / "van-phong.db").write_text("không phải cơ sở dữ liệu" * 50, "utf-8")
        moi = self.goc / "moi"
        moi.mkdir()
        self.vp.cd.dat("du_an_gan_day", [str(self.goc / "mat"), str(hong), str(moi), str(self.da)])
        self.assertEqual(self.phong("mat")["loi"], "Không tìm thấy thư mục.")
        self.assertEqual(self.phong("hong")["loi"], "Không đọc được dữ liệu của phòng này.")
        self.assertEqual(self.phong("moi")["tong"], 0)
        self.assertEqual(list(moi.iterdir()), [], "chỉ xem, không tạo tệp")
        self.assertEqual(self.phong("du-an")["loi"], "")

    def test_chi_doc_thi_khong_ghi_duoc(self):
        db = CSDL(self.vp.db.duong, chi_doc=True)
        self.addCleanup(db.dong)
        with self.assertRaises(sqlite3.OperationalError):
            db.dat_cd("x", 1)

    def test_nho_cho_dat_bong_bong(self):
        gd = self.lenh("giao_dien", tro_ly={"an": True, "phai": False, "y": 0.25})["giao_dien"]["tro_ly"]
        self.assertEqual(gd, {"an": True, "phai": False, "y": 0.25})
        for hong in ({"y": 5}, {"y": "x"}, {"y": True}, {"phai": 1}, "x"):
            self.assertEqual(self.lenh("giao_dien", tro_ly=hong)["giao_dien"]["tro_ly"], gd, hong)
        self.assertEqual(self.lenh("giao_dien", tro_ly={"an": False})["giao_dien"]["tro_ly"], {**gd, "an": False})


if __name__ == "__main__":
    unittest.main()
