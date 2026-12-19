"""Sao lưu (docs/thiet-ke/BO-SUNG-19-12.md bước 1)."""

import json
import sqlite3
import sys
import time
import unittest
import zipfile
from contextlib import closing
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_luong import NenLuong, git  # noqa: E402

from vanphong import cai_dat, sao_luu  # noqa: E402


class NenSaoLuu(NenLuong):
    def setUp(self):
        super().setUp()
        self.noi = self.goc / "Đám mây"
        self.noi.mkdir()

    def ban(self):
        return sao_luu.ds_ban(self.noi)


class SaoLuu(NenSaoLuu):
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
                with mock.patch("vanphong.p_them.time", mock.Mock(wraps=time, sleep=mock.Mock(side_effect=Het))), self.assertRaises(Het):
                    chay()
        mot_vong(True)
        self.assertEqual(len(self.ban()), 0)
        mot_vong(False)
        self.assertEqual(len(self.ban()), 1)
        self.ban()[0].unlink()
        mot_vong(False)
        self.assertEqual(len(self.ban()), 0, "trong ngày đã lưu rồi")


class KhoiPhuc(NenSaoLuu):
    def setUp(self):
        super().setUp()
        kho = self.goc / "kho"
        (kho / "ky-a").mkdir(parents=True)
        (kho / "ky-a" / "SKILL.md").write_text("a", "utf-8")
        v = mock.patch("vanphong.kien_thuc.KHO_KY_NANG", kho)
        v.start()
        self.addCleanup(v.stop)
        self.kho, self.nho = kho, self.da / ".van-phong-ai" / "bo-nho" / "chung"
        self.nho.mkdir(parents=True, exist_ok=True)
        (self.nho / "a.md").write_text("cũ", "utf-8")
        self.vp.them_tin("tin", "nguoi_dung", "tin cũ")
        self.vp.tl_db.them("tin", {"chuyen": 1, "nguoi": "nguoi_dung", "noi_dung": "hỏi cũ", "luc": 1})
        self.lenh("sao_luu", thu_muc=str(self.noi), ngay=True)
        self.ten = self.ban()[0].name
        (self.nho / "a.md").write_text("mới", "utf-8")
        (self.nho / "b.md").write_text("mới", "utf-8")
        self.vp.them_tin("tin", "nguoi_dung", "tin mới")

    def co_tin(self, chu):
        return bool(self.vp.db.mot("SELECT id FROM tin WHERE noi_dung=?", (chu,)))

    def test_ve_nhu_cu_roi_quay_lai_duoc(self):
        self.vp.cd.dat("toi_da_luot_noi_bo", 20)
        self.vp.cd.dat("dien_thoai", {"bat": False, "ma_bam": ["x"], "lan_cuoi": None, "dia_chi": "", "khoa_may": ""})
        git(self.da, "branch", "vp/viec-7")
        (self.kho / "ky-a" / "SKILL.md").unlink()
        (self.kho / "ky-a").rmdir()
        self.assertEqual(self.lenh("khoi_phuc", ten=self.ten, xem=True)["du_an"], [{"ten": "du-an", "ve": str(self.da)}])
        self.assertTrue(self.co_tin("tin mới"), "mới xem thì chưa đổi gì")
        self.assertIn("du-an", self.lenh("khoi_phuc", ten=self.ten)["chu"])
        self.assertTrue(self.co_tin("tin cũ"))
        self.assertFalse(self.co_tin("tin mới"))
        self.assertEqual([(f.name, f.read_text("utf-8")) for f in self.nho.iterdir()], [("a.md", "cũ")])
        self.assertTrue((self.kho / "ky-a" / "SKILL.md").exists())
        self.assertEqual(self.vp.cd["dien_thoai"]["ma_bam"], ["x"], "điện thoại đã ghép với máy này vẫn giữ")
        self.assertEqual(self.vp.tl_db.mot("SELECT noi_dung FROM tin")["noi_dung"], "hỏi cũ")
        self.assertEqual(self.vp.tam_dung, "khoi_dong", "không tự cho AI chạy tiếp việc cũ")
        self.assertEqual(self.vp.tao_viec("laptrinh1", "x", "", [], ["a/**"]), 8, "không dùng lại nhánh vp/viec-7 còn sót")
        truoc = sao_luu.ds_ban(self.noi, sao_luu.TEN_TRUOC)
        self.assertEqual((len(truoc), len(self.ban())), (1, 1))
        self.lenh("khoi_phuc", ten=truoc[0].name)
        self.assertTrue(self.co_tin("tin mới"))
        self.assertTrue((self.nho / "b.md").exists())
        self.assertFalse(list(self.da.glob(".van-phong-ai/khoi-phuc.tam")))

    def test_ban_luu_truoc_dang_chon_khong_bi_de_hay_don_mat(self):
        noi = self.ban()[0].parent
        tot = self.ban()[0].read_bytes()
        self.ban()[0].unlink()
        ten = [f"HM AI Office truoc khoi phuc 2026-01-0{i} 01-01-01.zip" for i in (1, 2, 3)]
        for x in ten:
            (noi / x).write_bytes(tot)
        self.lenh("khoi_phuc", ten=ten[0])  # cũ nhất trong 3 bản được giữ
        self.assertTrue(self.co_tin("tin cũ"))
        self.assertFalse(self.co_tin("tin mới"))
        self.vp.them_tin("tin", "nguoi_dung", "tin mới")
        that, trung = time.strftime, [ten[2]]
        with mock.patch.object(sao_luu.time, "strftime", lambda *a: trung.pop() if trung else that(*a)):  # trùng giây
            self.lenh("khoi_phuc", ten=ten[2])
        self.assertFalse(trung)
        self.assertFalse(self.co_tin("tin mới"))
        self.assertEqual((noi / ten[2]).read_bytes(), tot)

    def test_loi_giua_chung_thi_con_nguyen(self):
        that = sao_luu.os.replace

        def hong(tu, toi):
            if Path(tu).parent.name == "khoi-phuc.tam" and Path(tu).name == "bo-nho":
                raise PermissionError("tệp đang bị khóa")
            return that(tu, toi)
        with mock.patch.object(sao_luu.os, "replace", hong):
            kq = self.vp.xu_ly("khoi_phuc", {"ten": self.ten})
        self.assertFalse(kq["ok"])
        self.assertIn("vẫn như cũ", kq["loi"])
        self.assertTrue(self.co_tin("tin mới"), "dự án mở lại với dữ liệu đang dùng")
        self.assertEqual((self.nho / "a.md").read_text("utf-8"), "mới")

    def test_tu_choi_tep_hong_va_duong_dan_la(self):
        tep = self.ban()[0]
        tot = tep.read_bytes()
        for la in ("../ra-ngoai.txt", "app/deepseek.khoa", "du-an/1/bo-nho/../../x", "du-an/1/bo-nho/C:x", "C:/x"):
            tep.write_bytes(tot)
            with zipfile.ZipFile(tep, "a") as z:
                z.writestr(la, "x")
            self.assertIn("không đúng kiểu", self.vp.xu_ly("khoi_phuc", {"ten": self.ten})["loi"], la)
        for hong in (tot[:len(tot) // 2], b"khong phai zip"):
            tep.write_bytes(hong)
            self.assertFalse(self.vp.xu_ly("khoi_phuc", {"ten": self.ten})["ok"])
        tep.write_bytes(tot)
        with mock.patch.object(self.vp, "co_ai_dang_chay", lambda: True):
            self.assertIn("Đang có AI", self.vp.xu_ly("khoi_phuc", {"ten": self.ten})["loi"])
        self.assertFalse(self.vp.xu_ly("khoi_phuc", {"ten": "../x.zip"})["ok"])
        self.assertTrue(self.co_tin("tin mới"))

    def test_may_moi_khac_duong_dan(self):
        self.vp.dong_du_an(phat=False)
        moi = self.goc / "cho-khac" / "du-an"
        moi.parent.mkdir()
        git(self.goc, "clone", "-q", str(self.da), str(moi))
        self.da.rename(self.goc / "da-mat")
        self.assertEqual(self.lenh("khoi_phuc", ten=self.ten, xem=True)["du_an"][0]["ve"], "")
        self.assertIn("Bỏ qua", self.lenh("khoi_phuc", ten=self.ten)["chu"])
        self.lenh("mo_du_an", duong_dan=str(moi))
        self.lenh("khoi_phuc", ten=self.ten)
        self.assertTrue(self.co_tin("tin cũ"))


if __name__ == "__main__":
    unittest.main()
