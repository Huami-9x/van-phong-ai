"""Nút Cập nhật AI: kết quả từng trường hợp, chờ khi AI đang làm, giữ lượt mới tới khi xong."""

import sys
import threading
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_luong import NenLuong  # noqa: E402
from vanphong import p_them, tim_lenh  # noqa: E402

CLI = '''import pathlib, sys
f = pathlib.Path(__file__).with_suffix(".txt")
ban, kieu = f.read_text().split()
if "--version" in sys.argv:
    print(ban) if ban != "hong" else sys.exit(1)
elif sys.argv[1:] == ["update"]:
    if kieu == "moi": f.write_text("2.0 moi"); print("Successfully updated")
    if kieu == "hong": f.write_text("hong x")
    if kieu == "nhat": print("CLI is up to date (1.0)")
    if kieu == "la": print("Managed by winget")
    if kieu == "loi": print("no network"); sys.exit(1)
'''


class KetQua(NenLuong):
    def dat_cli(self, kieu):
        f = self.goc / "cli.py"
        f.write_text(CLI, "utf-8")
        f.with_suffix(".txt").write_text(f"1.0 {kieu}")
        return {"claude": [sys.executable, str(f)], "antigravity": [sys.executable, str(f)]}

    def test_tung_truong_hop(self):
        for kieu, chu in (("moi", "1.0 → 2.0"), ("nhat", "đã mới nhất (1.0)"), ("loi", "vẫn dùng bản 1.0"),
                          ("la", "Managed by winget"), ("hong", "không chạy được")):
            self.assertIn(chu, tim_lenh.cap_nhat("claude", self.dat_cli(kieu)), kieu)
        with mock.patch.object(tim_lenh, "tim", lambda ten: None):
            self.assertEqual(tim_lenh.cap_nhat("claude", {}), "chưa cài.")

    def test_bam_nut(self):
        self.vp.cd.du_lieu["lenh_ai"].update(self.dat_cli("moi"))
        kq = self.lenh("cap_nhat_ai")["ds"]
        self.assertEqual([x["ten"] for x in kq], ["Claude", "Antigravity"])
        self.assertIn("1.0 → 2.0", kq[0]["chu"])
        self.assertEqual(self.vp.phien_ban_cli["claude"], "2.0")

    def test_dang_lam_thi_bao_cho(self):
        with mock.patch.object(self.vp, "co_ai_dang_chay", lambda: True), mock.patch.object(p_them, "cap_nhat") as cn:
            self.assertIn("Đang có AI", self.vp.xu_ly("cap_nhat_ai", {})["loi"])
        cn.assert_not_called()
        self.assertTrue(self.vp.cho_mo_ai.is_set(), "từ chối xong phải cho AI chạy tiếp")

    def test_tin_gui_luc_cap_nhat_thi_cho_roi_chay(self):
        self.lenh("gui_tin", den="truong_nhom", noi_dung="chào")
        self.cho(lambda: self.vp.kn and not self.vp.co_ai_dang_chay() and self.vp.db.mot("SELECT ma FROM luot WHERE ket_thuc IS NOT NULL"), mo_ta="lượt đầu xong")
        vao, tha = threading.Event(), threading.Event()

        def gia(*_):
            vao.set()
            tha.wait(20)
            return "x"
        with mock.patch.object(p_them, "cap_nhat", gia):
            t = threading.Thread(target=self.vp.xu_ly, args=("cap_nhat_ai", {}))
            t.start()
            self.assertTrue(vao.wait(10))
            self.assertFalse(self.vp.kn, "kết nối nằm chờ phải đóng")
            self.lenh("gui_tin", den="truong_nhom", noi_dung="nữa")
            self.assertIn("cập nhật rồi", self.vp.xu_ly("cap_nhat_ai", {})["loi"])
            self.assertFalse(self.vp.kn, "đang cập nhật thì chưa mở AI")
            tha.set()
            t.join(20)
        self.cho(lambda: self.vp.db.mot("SELECT COUNT(*) AS n FROM luot WHERE ket_thuc IS NOT NULL")["n"] >= 2, mo_ta="lượt sau chạy")


if __name__ == "__main__":
    unittest.main()
