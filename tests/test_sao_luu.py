"""Sao lưu (docs/thiet-ke/BO-SUNG-19-12.md bước 1)."""

import json
import sqlite3
import sys
import unittest
import zipfile
from contextlib import closing
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_luong import NenLuong  # noqa: E402

from vanphong import cai_dat, sao_luu  # noqa: E402


class SaoLuu(NenLuong):
    def setUp(self):
        super().setUp()
        self.noi = self.goc / "Đám mây"
        self.noi.mkdir()

    def ban(self):
        return sao_luu.ds_ban(self.noi)

    def test_day_du_va_khong_lo_bi_mat(self):
        app = cai_dat.THU_MUC_DU_LIEU
        (app / "tai-khoan-codex").mkdir(parents=True, exist_ok=True)
        (app / "tai-khoan-codex" / "auth.json").write_text("BI-MAT", "utf-8")
        (app / "deepseek.khoa").write_text("BI-MAT", "utf-8")
        (app / "cai-dat.json").write_text(json.dumps({"tro_ly_ai": "claude", "dien_thoai": {"khoa_may": "BI-MAT"}}), "utf-8")
        dl = self.da / ".van-phong-ai"
        for ten in ("bo-nho/chung/a.md", "luot/nhat-ky.jsonl", "tam/mcp.json"):
            (dl / ten).parent.mkdir(parents=True, exist_ok=True)
            (dl / ten).write_text("nhớ" if "bo-nho" in ten else "BI-MAT", "utf-8")
        self.vp.tl_db  # mở sẵn cơ sở dữ liệu trợ lý
        self.vp.them_tin("tin", "nguoi_dung", "tin vừa ghi, còn nằm trong wal")
        kq = self.lenh("sao_luu", thu_muc=str(self.noi), ngay=True)
        self.assertEqual((kq["loi"], kq["so_ban"], kq["dam_may"]), ("", 1, False))
        with zipfile.ZipFile(self.ban()[0]) as z:
            self.assertIsNone(z.testzip())
            ten = set(z.namelist())
            self.assertLessEqual({"app/cai-dat.json", "app/tro-ly/tro-ly.db", "du-an/1/van-phong.db", "du-an/1/bo-nho/chung/a.md",
                                  "thong-tin.json"}, ten)
            self.assertTrue(any(x.startswith("kho-ky-nang/") for x in ten))
            self.assertEqual([x for x in ten if b"BI-MAT" in z.read(x)], [])
            self.assertFalse([x for x in ten if "luot" in x or "tinh_toan" in x], "không có nhật ký, không có code")
            self.assertEqual(json.loads(z.read("thong-tin.json"))["du_an"][0]["duong_dan"], str(self.da))
            z.extract("du-an/1/van-phong.db", self.goc / "ra")
        with closing(sqlite3.connect(self.goc / "ra" / "du-an" / "1" / "van-phong.db")) as db:
            self.assertTrue(db.execute("SELECT 1 FROM tin WHERE noi_dung LIKE 'tin vừa ghi%'").fetchone())
        self.assertFalse(list((self.noi / sao_luu.TEN_THU_MUC).glob("*.tam")))

    def test_giu_10_ban_va_khong_dung_tep_la(self):
        cha = self.noi / sao_luu.TEN_THU_MUC
        cha.mkdir()
        for i in range(10, 20):
            (cha / f"HM AI Office 2026-01-{i} 08-00-00.zip").write_text("cũ", "utf-8")
        (cha / "cua toi.zip").write_text("x", "utf-8")
        with mock.patch.object(sao_luu, "_them_db", side_effect=sqlite3.DatabaseError("hỏng")):
            self.assertIn("không đọc được", self.lenh("sao_luu", thu_muc=str(self.noi), ngay=True)["loi"])
        self.assertEqual(len(self.ban()), 11, "bản mới thiếu thì chưa xóa bản cũ")
        self.ban()[0].unlink()
        self.lenh("sao_luu", ngay=True)
        self.assertEqual(len(self.ban()), 10)
        self.assertFalse((cha / "HM AI Office 2026-01-10 08-00-00.zip").exists())
        self.assertTrue((cha / "cua toi.zip").exists())

    def test_thu_muc_mat_hoac_khong_hop(self):
        self.lenh("sao_luu", thu_muc=str(self.noi))
        self.noi.rmdir()
        kq = self.lenh("sao_luu", ngay=True)
        self.assertIn("Không thấy thư mục", kq["loi"])
        self.assertEqual(kq["lan_cuoi"], 0)
        self.assertFalse(self.noi.exists(), "không tự tạo lại ở chỗ khác")
        for x in (str(self.da), str(cai_dat.GOC_APP / "docs"), "khong/co", str(self.goc / "mat")):
            self.assertFalse(self.vp.xu_ly("sao_luu", {"thu_muc": x}).get("ok"), x)

    def test_hang_ngay_chi_khi_ranh(self):
        self.lenh("sao_luu", thu_muc=str(self.noi))

        class Het(BaseException):
            pass

        def mot_vong(ban):
            with mock.patch("vanphong.p_them.threading.Thread") as t, mock.patch.object(self.vp, "co_ai_dang_chay", lambda: ban):
                self.vp.sao_luu_hang_ngay()
                chay = t.call_args.kwargs["target"]
                with mock.patch("vanphong.p_them.time.sleep", side_effect=Het), self.assertRaises(Het):
                    chay()
        mot_vong(True)
        self.assertEqual(len(self.ban()), 0)
        mot_vong(False)
        self.assertEqual(len(self.ban()), 1)
        self.ban()[0].unlink()
        mot_vong(False)
        self.assertEqual(len(self.ban()), 0, "trong ngày đã lưu rồi")


if __name__ == "__main__":
    unittest.main()
