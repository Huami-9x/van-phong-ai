"""Nhiều dự án cùng chạy trong một app: mỗi dự án một văn phòng riêng."""

import json
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_luong import NenLuong, git  # noqa: E402

from vanphong.nhieu_du_an import ToaNha  # noqa: E402


class NhieuDuAn(NenLuong):
    LOI = ToaNha

    def setUp(self):
        super().setUp()
        self.hai = self.goc / "hai"
        self.hai.mkdir()
        (self.hai / "a.txt").write_text("a", "utf-8")
        git(self.hai, "init", "-q", "-b", "main")
        git(self.hai, "add", "-A")
        git(self.hai, "commit", "-qm", "dau")

    def tearDown(self):
        while self.vp.phong:
            self.vp.dong_du_an()
        self.vp = self.vp.sanh
        super().tearDown()

    def _tra_quyen(self):  # người dùng bấm Cho phép ở mọi dự án
        while self.tu_tra_loi_quyen:
            time.sleep(0.1)
            for p in self.vp.cac_phong():
                for t in list(p.the_tam):
                    if t["loai"] in ("quyen", "duyet_ke_hoach"):
                        p.xu_ly("tra_loi_the", {"id": t["id"], "chon": "cho_phep"})

    def phong(self, duong):
        return self.vp.phong[self.vp.khoa(duong)]

    def gan_day(self):
        return {d["ten"]: d for d in self.vp.xu_ly("trang_thai", {})["gan_day"]}

    def test_doi_du_an_thi_du_an_cu_van_chay(self):
        mot = self.phong(self.da)
        mot.ke_hoach_da_duyet = lambda: True
        nghe, bao = self.vp.dang_ky_nghe(), self.vp.nghe_thong_bao()
        # trưởng nhóm dự án một gọi công cụ qua MCP: phải về đúng dự án một dù đang xem dự án hai
        self.lenh("mo_du_an", duong_dan=str(self.hai))
        ts = {"nguoi": "laptrinh1", "tieu_de": "Thêm hàm chia", "muc_tieu": "x", "tieu_chi_xong": ["có"], "pham_vi": ["tinh_toan.py"]}
        self.lenh("gui_tin", den="truong_nhom", noi_dung="#GỌI giao_viec " + json.dumps(ts, ensure_ascii=False), _du_an=str(self.da))
        hai = self.phong(self.hai)
        self.assertIs(self.vp.xem, hai)
        self.cho(lambda: self.gan_day()["du-an"]["chay"], mo_ta="thanh bên báo dự án một đang chạy")
        self.cho(lambda: mot.viec(1), mo_ta="việc tạo ở dự án một")
        self.assertIsNone(hai.viec(1))
        the = self.cho(lambda: next((t for t in mot.ds_the() if t["loai"] in ("gop", "ket")), None), giay=90, mo_ta="dự án một chạy nền tới lúc cần duyệt")
        self.cho(lambda: not self.gan_day()["du-an"]["chay"], mo_ta="hết chạy")
        d = self.gan_day()
        self.assertEqual((d["du-an"]["mo"], d["du-an"]["dang_mo"], d["hai"]["dang_mo"]), (True, False, True))
        self.assertGreaterEqual(d["du-an"]["cho"], 1)
        su_kien = [nghe.get() for _ in range(nghe.qsize())]
        self.assertFalse([e for e in su_kien if e["loai"] == "tin" and "#GỌI" in e["tin"]["noi_dung"]], "màn hình dự án hai không nhận tin của dự án một")
        self.assertTrue([e for e in su_kien if e["loai"] == "gan_day"])
        self.assertTrue(any(tieu_de.startswith("Cần bạn quyết · du-an") for tieu_de, _ in [bao.get() for _ in range(bao.qsize())]))
        # quay lại: cùng một văn phòng, còn nguyên thẻ
        self.lenh("mo_du_an", duong_dan=str(self.da))
        self.assertIs(self.vp.xem, mot)
        self.assertIn(the["id"], [t["id"] for t in self.vp.xu_ly("trang_thai", {})["the"]])

    def test_dong_mot_du_an_khong_anh_huong_du_an_kia(self):
        mot = self.phong(self.da)
        self.lenh("gui_tin", den="truong_nhom", noi_dung="chào")
        self.cho(lambda: mot.kn, mo_ta="dự án một có kết nối")
        self.lenh("mo_du_an", duong_dan=str(self.hai))
        hai = self.phong(self.hai)
        self.assertFalse(self.vp.xu_ly("bo_gan_day", {"duong_dan": str(self.da)})["ok"], "đang mở thì không bỏ khỏi danh sách")
        self.lenh("dong_du_an", duong_dan=str(self.hai))
        self.assertIsNone(hai.du_an)
        self.assertIs(self.vp.xem, mot, "đóng dự án đang xem thì hiện dự án còn mở")
        self.assertTrue(mot.kn and mot.db)
        self.lenh("dong_du_an", duong_dan=str(self.da))
        self.assertIsNone(self.vp.xu_ly("trang_thai", {})["du_an"])
        self.assertFalse(self.vp.xu_ly("gui_tin", {"noi_dung": "x", "_du_an": str(self.da)})["ok"], "dự án đã đóng")
        self.assertEqual(self.vp.cd["du_an_mo"], [])

    def test_mo_lai_app_mo_lai_moi_du_an(self):
        self.lenh("mo_du_an", duong_dan=str(self.hai))
        self.lenh("mo_du_an", duong_dan=str(self.da))
        self.lenh("mo_du_an", duong_dan=str(self.da / ".." / "du-an"))
        self.assertEqual(len(self.vp.phong), 2, "cùng thư mục thì không mở hai lần")
        self.vp.tat_app()
        for p in self.vp.phong.values():
            p.dong_du_an(phat=False)
        moi = ToaNha(self.vp.cd)
        self.vp = moi
        self.assertEqual(sorted(p.du_an["ten"] for p in moi.phong.values()), ["du-an", "hai"])
        self.assertEqual(moi.du_an["ten"], "du-an", "vẫn xem dự án lần trước")

    def test_dung_chung_han_muc_tro_ly_va_cap_nhat_cho_moi_du_an(self):
        mot = self.phong(self.da)
        self.lenh("mo_du_an", duong_dan=str(self.hai))
        hai = self.phong(self.hai)
        self.assertIs(mot.so_luot, hai.so_luot)
        self.assertIs(mot.gioi_han, hai.gioi_han)
        # trợ lý gửi tin thẳng cho phòng đang chạy nền
        sanh = self.vp.sanh
        sanh.tl_db.them("tin_cho", {"duong_dan": str(self.da), "ten_phong": "du-an", "noi_dung": "Viết README", "luc": time.time()})
        the = self.vp.xu_ly("trang_thai", {})["tro_ly"]["tin_cho"][0]
        self.assertTrue(the["dang_mo"])
        self.lenh("tro_ly_tin_cho", id=the["id"], chon="gui")
        self.assertTrue(mot.db.mot("SELECT 1 AS c FROM tin WHERE noi_dung='Viết README'"))
        self.assertFalse(hai.db.mot("SELECT 1 AS c FROM tin WHERE noi_dung='Viết README'"))
        # có AI chạy ở dự án nền thì chưa cho cập nhật
        self.cho(lambda: mot.kn, mo_ta="kết nối")
        next(iter(mot.kn.values())).ban = True
        self.assertFalse(self.vp.xu_ly("cap_nhat_ai", {})["ok"])

    def test_tao_du_an_moi_khong_dong_du_an_dang_chay(self):
        self.lenh("tao_du_an", thu_muc_cha=str(self.goc), ten="ba")
        self.assertEqual(self.vp.du_an["ten"], "ba")
        self.assertTrue(self.phong(self.da).db)


del NenLuong  # unittest không chạy lại các bài của lớp nền ở đây

if __name__ == "__main__":
    unittest.main()
