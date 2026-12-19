"""Kinh nghiệm chung theo vai: ghi ở dự án này, người cùng vai ở dự án khác nhận được."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_luong import NenLuong, git  # noqa: E402
from vanphong import kien_thuc, sao_luu  # noqa: E402
from vanphong.du_an import LoiDuAn  # noqa: E402


class KinhNghiem(NenLuong):
    def setUp(self):
        super().setUp()
        self.ma = self.vp.tao_viec("laptrinh1", "Đọc tệp", "x", [], ["a.py"])
        self.vp.db.sua("viec", "ma", self.ma, {"trang_thai": "xong"})

    def ghi(self, quy_tac="Mở tệp chữ thì ghi rõ encoding utf-8", **them):
        ts = {"trieu_chung": "Chữ bị vỡ", "quy_tac": quy_tac, "ma_viec": self.ma, "vai_chung": "lập trình", **them}
        return self.vp.cc_ghi_bai_hoc(None, self.vp.truong_nhom(), ts)

    def ds(self):
        return kien_thuc.ds_kinh_nghiem(self.vp._tep_kn)

    def brief(self, nguoi, tieu_de="Việc mới", tep="moi.py"):
        return self.vp.brief_viec(self.vp.viec(self.vp.tao_viec(nguoi, tieu_de, "x", [], [tep])))

    def test_sang_du_an_khac_dung_vai(self):
        self.assertIn("C-001", self.ghi())
        self.assertTrue(self.vp.db.mot("SELECT 1 AS c FROM tin WHERE noi_dung LIKE '%kinh nghiệm chung C-001%'"), "báo ra phòng chung")
        self.assertFalse(kien_thuc.ds_bai_hoc(str(self.da)))
        b = self.goc / "du-an-b"
        b.mkdir()
        git(b, "init", "-q", "-b", "main")
        (b / "x.txt").write_text("x")
        git(b, "add", "-A")
        git(b, "commit", "-qm", "dau")
        self.lenh("mo_du_an", duong_dan=str(b))
        self.lenh("them_thanh_vien", ten="Thiết kế 1", vai="Thiết kế", ai="claude")
        nhan = self.brief("laptrinh1")
        self.assertIn("encoding utf-8", nhan)
        self.assertNotIn("du-an,", nhan, "tên dự án nguồn không gửi cho AI")
        self.assertNotIn("encoding utf-8", self.brief("thietke1", tep="b.css"))
        self.assertEqual(self.lenh("kien_thuc")["kinh_nghiem"][0]["nguon"], {"du_an": "du-an", "viec": self.ma})

    def test_tu_choi(self):
        moi = self.vp.tao_viec("laptrinh1", "Chưa làm", "x", [], ["b.py"])
        for them, chu in (({"ma_viec": None}, "bằng chứng"), ({"ma_viec": 99}, "bằng chứng"), ({"ma_viec": moi}, "bằng chứng"),
                          ({"vai_chung": "Phi công"}, "Không có vai"), ({"vai_chung": "Trưởng nhóm"}, "Không có vai"),
                          ({"quy_tac": ""}, "quy_tac"), ({"thay_cho": "C-009"}, "C-009"),
                          ({"quy_tac": r"Đừng ghi vào D:\khach\a"}, "đường dẫn"), ({"trieu_chung": "lỗi ở /home/an/x"}, "đường dẫn"),
                          ({"quy_tac": "Hỏi an@vi-du.vn"}, "email"), ({"quy_tac": "Dùng sk-" + "a1" * 10}, "key"),
                          ({"quy_tac": "Trong du-an thì chạy test"}, "tên dự án")):
            with self.assertRaises(LoiDuAn) as e:
                self.ghi(**them)
            self.assertIn(chu, str(e.exception), them)
        self.assertFalse(self.ds())
        self.ghi("Link https://docs.python.org/3/ và/hoặc src/auth/** thì được")

    def test_thay_sua_xoa_va_chon(self):
        self.ghi()
        with self.assertRaises(LoiDuAn):
            self.ghi()
        self.assertIn("C-001", self.ghi("Bài khác"), "nhắc các bài đã có để lần sau thay")
        self.ghi("Luôn ghi encoding utf-8 và newline", thay_cho="C-001")
        self.assertEqual([x["thay_boi"] for x in self.ds()], ["C-003", "", ""])
        self.assertNotIn("C-001", self.brief("laptrinh1"))
        self.lenh("sua_kinh_nghiem", ma="C-002", quy_tac="Kiểm tra thanh toán khi giỏ hàng trống")
        self.assertFalse(self.vp.xu_ly("sua_kinh_nghiem", {"ma": "C-002", "quy_tac": " "})["ok"])
        for i in range(3):
            self.ghi(f"Quy tắc số {i}", vai_chung="Cả đội")
        nhan = self.brief("laptrinh1", "Thanh toán giỏ hàng", "gio.py")
        self.assertIn("C-002", nhan, "bài gần với việc được chọn dù cũ hơn")
        self.assertEqual(nhan.count("[C-"), 3)
        self.lenh("sua_kinh_nghiem", ma="C-002", xoa=True)
        self.assertNotIn("C-002", [x["ma"] for x in self.ds()])

    def test_nam_trong_ban_sao_luu(self):
        self.ghi()
        dl = self.vp._tep_kn.parent
        (self.goc / "noi").mkdir()
        kho = self.goc / "kho"
        tep, hong = sao_luu.tao(str(self.goc / "noi"), dl, kho, [])
        self.assertFalse(hong)
        self.vp._tep_kn.unlink()
        sao_luu.khoi_phuc(tep, dl, kho, [])
        self.assertEqual(self.ds()[0]["ma"], "C-001")


if __name__ == "__main__":
    unittest.main()
