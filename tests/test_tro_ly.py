"""Trợ lý của công ty: tóm tắt mọi phòng (không tốn lượt AI), chỗ đặt bong bóng, hỏi đáp bằng AI."""

import json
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

    def test_da_xem_the_thi_nho(self):
        the = self.vp.them_the("hoi", {"nguoi": "truong_nhom"})
        self.assertEqual(self.vp.tl_trang_thai()["da_xem"], [])
        self.lenh("tro_ly_da_xem", khoa=["C:/du-an|1", 5])
        self.assertEqual(self.vp.tl_trang_thai()["da_xem"], ["C:/du-an|1"])
        hai = self.goc / "hai"
        hai.mkdir()
        git(hai, "init", "-q", "-b", "main")
        git(hai, "commit", "-qm", "dau", "--allow-empty")
        self.lenh("mo_du_an", duong_dan=str(hai))
        self.assertEqual(self.phong("du-an")["ma_the"], [the["id"]], "phòng đóng vẫn cho biết mã thẻ để so với đã xem")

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


class BoNho(NenLuong):
    def setUp(self):
        super().setUp()
        self.lenh("tro_ly_chon_ai", ai="claude")

    def tl(self):
        return self.vp.tl_trang_thai()

    def hoi(self, chu):
        n = len(self.tl()["tin"])
        self.lenh("tro_ly_gui", noi_dung=chu)
        self.cho(lambda: not self.tl()["ban"] and len(self.tl()["tin"]) > n + 1, mo_ta="trợ lý trả lời")
        return self.tl()["tin"][n + 1:]

    def ds(self, phan):
        return self.tl()["bo_nho"][phan]["ds"]

    def test_ghi_nho_bao_lai_va_bo_duoc(self):
        tin = self.hoi('#GỌI ghi_nho {"phan": "ban", "noi_dung": "Thích trả lời ngắn"}')
        self.assertEqual(self.ds("ban"), ["Thích trả lời ngắn"])
        bao = next(m for m in tin if m["nguoi"] == "nho")
        self.assertIn("Đã nhớ", bao["noi_dung"])
        self.lenh("tro_ly_hoan_nho", id=bao["id"])
        self.assertEqual(self.ds("ban"), [])
        self.assertTrue(next(m for m in self.tl()["tin"] if m["id"] == bao["id"])["du_lieu"]["da_hoan"])
        self.assertTrue((self.vp.thu_muc_tro_ly() / "ve-ban.md").exists())

    def test_sua_bo_va_hoan_lai(self):
        self.lenh("tro_ly_nho", phan="cong_ty", them="Dự án chính là Sen Tím")
        tin = self.hoi('#GỌI ghi_nho {"phan": "cong_ty", "noi_dung": "Dự án chính là Sen Vàng", "thay_cho": "Dự án chính là Sen Tím"}')
        self.assertEqual(self.ds("cong_ty"), ["Dự án chính là Sen Vàng"])
        self.lenh("tro_ly_hoan_nho", id=next(m for m in tin if m["nguoi"] == "nho")["id"])
        self.assertEqual(self.ds("cong_ty"), ["Dự án chính là Sen Tím"])
        tin = self.hoi('#GỌI bo_nho {"phan": "cong_ty", "dieu": "Dự án chính là Sen Tím"}')
        self.assertEqual(self.ds("cong_ty"), [])
        self.lenh("tro_ly_hoan_nho", id=next(m for m in tin if m["nguoi"] == "nho")["id"])
        self.assertEqual(self.ds("cong_ty"), ["Dự án chính là Sen Tím"])

    def test_day_thi_bat_gop_va_tu_choi_bi_mat(self):
        for i in range(14):
            self.lenh("tro_ly_nho", phan="ban", them=f"Điều thứ {i}: " + "x" * 90)
        self.assertFalse(self.vp.xu_ly("tro_ly_nho", {"phan": "ban", "them": "y" * 200})["ok"])
        tra = self.hoi('#GỌI ghi_nho {"phan": "ban", "noi_dung": "Thêm một điều dài dài dài dài dài dài dài dài dài dài dài dài dài dài"}')
        self.assertIn("đầy", tra[-1]["noi_dung"])
        tra = self.hoi('#GỌI ghi_nho {"phan": "cong_ty", "noi_dung": "Mật khẩu wifi là abc12345"}')
        self.assertIn("mật khẩu", tra[-1]["noi_dung"].lower())
        self.assertNotIn("abc12345", "".join(self.ds("cong_ty")))
        self.assertFalse(self.vp.xu_ly("tro_ly_nho", {"phan": "cong_ty", "them": "key sk-ant-api03-AbCdEf123456789xyzQWERTY"})["ok"])

    def test_doi_ai_van_nho(self):
        self.lenh("tro_ly_nho", phan="ban", them="Tên là Huấn")
        self.hoi("chào")
        self.lenh("tro_ly_chon_ai", ai="codex")
        self.lenh("tro_ly_mo_hinh", mo_hinh="gpt-x", muc_nghi="high")
        self.hoi("chào lần nữa")
        nk = "".join(f.read_text("utf-8") for f in (self.vp.thu_muc_tro_ly() / "nhat-ky").rglob("*.jsonl"))
        self.assertIn("Tên là Huấn", nk.split("khoi_dong")[-1], "kết nối mới (Codex) được nạp bộ nhớ")
        self.assertIn("gpt-x", nk.split("khoi_dong")[-1])
        self.lenh("tro_ly_chon_ai", ai="claude")
        self.assertEqual(self.vp.cd["tro_ly_mo_hinh"], "", "đổi AI thì model về mặc định")

    def test_sua_trong_cai_dat_thi_luot_sau_biet(self):
        self.hoi("chào")
        self.lenh("tro_ly_nho", phan="ban", them="Thích màu xanh")
        self.lenh("tro_ly_nho", phan="ban", sua="Thích màu xanh", thanh="Thích màu tím")
        self.assertEqual(self.ds("ban"), ["Thích màu tím"])
        self.hoi("nhớ gì về mình?")
        nk = "".join(f.read_text("utf-8") for f in (self.vp.thu_muc_tro_ly() / "nhat-ky").rglob("*.jsonl"))
        self.assertIn("Thích màu tím", nk.split("nhớ gì về mình")[0][-3000:])
        self.lenh("tro_ly_nho", phan="ban", bo="Thích màu tím")
        self.assertEqual(self.ds("ban"), [])



class HoiDap(NenLuong):
    def setUp(self):
        super().setUp()
        self.lenh("tro_ly_chon_ai", ai="claude")

    def tl(self):
        return self.vp.tl_trang_thai()

    def hoi(self, chu, cho="tro_ly"):
        n = len(self.tl()["tin"])
        self.lenh("tro_ly_gui", noi_dung=chu)
        return self.cho(lambda: not self.tl()["ban"] and len(self.tl()["tin"]) > n + 0 and self.tl()["tin"][-1]["nguoi"] == cho
                        and self.tl()["tin"][-1], mo_ta="trợ lý trả lời")["noi_dung"]

    def test_phai_chon_ai_truoc(self):
        self.lenh("tro_ly_chon_ai", ai="")
        kq = self.vp.xu_ly("tro_ly_gui", {"noi_dung": "chào"})
        self.assertFalse(kq["ok"])
        self.assertIn("Cài đặt", kq["loi"])
        self.assertFalse(self.vp.xu_ly("tro_ly_chon_ai", {"ai": "deepseek"})["ok"])

    def test_cong_cu_tra_cuu(self):
        self.vp.db.them("viec", {"tieu_de": "Nút tắt tiếng", "nguoi": "laptrinh1", "trang_thai": "dang_lam",
                                 "luc_tao": time.time(), "luc_cap_nhat": time.time()})
        self.vp.them_tin("tin", "truong_nhom", "Đã giao việc tắt tiếng cho Lập trình 1")
        self.assertIn("du-an", self.hoi("#GỌI xem_cac_phong {}"))
        self.assertIn("Nút tắt tiếng", self.hoi('#GỌI xem_phong {"ten": "DU-AN"}'))
        self.assertIn("không có phòng", self.hoi('#GỌI xem_phong {"ten": "khác"}').lower())
        self.assertIn("giao việc tắt tiếng", self.hoi('#GỌI tim_trong_phong {"tu_khoa": "tắt tiếng"}'))
        self.assertIn("data-visualization", self.hoi('#GỌI tim_ky_nang {"tu_khoa": "biểu đồ"}'))
        self.assertIn("---", self.hoi('#GỌI doc_ky_nang {"ten": "data-visualization"}'))
        self.assertIn("xem_phong", self.hoi('#GỌI tim_chuyen_cu {"tu_khoa": "DU-AN"}'), "tìm được tin cũ của chính trợ lý")

    def test_chi_xem_khong_sua_khong_chay_lenh(self):
        tep = self.goc / "ngoai.txt"
        self.assertIn("Bị từ chối", self.hoi(f"#SỬA {tep} xin chào"))
        self.assertFalse(tep.exists())
        self.assertIn("Bị từ chối", self.hoi("#LỆNH hostname"))
        self.assertIn("link web", self.hoi("#GỌI doc_tai_lieu " + json.dumps({"nguon": str(tep)})))

    def test_mo_trang_thi_hoi_nguoi_dung(self):
        self.lenh("tro_ly_chon_ai", ai="codex")  # Codex giả xin quyền mỗi lần gọi công cụ, như CLI thật
        self.lenh("tro_ly_gui", noi_dung='#GỌI doc_tai_lieu {"nguon": "https://example.invalid/a"}')
        h = self.cho(lambda: self.tl()["hoi"], mo_ta="hỏi mở trang")
        self.assertEqual(h["url"], "https://example.invalid/a")
        self.lenh("tro_ly_tra_loi", id=h["id"], cho=False)
        self.cho(lambda: not self.tl()["ban"], mo_ta="xong lượt")
        self.assertIn("Bị từ chối", self.tl()["tin"][-1]["noi_dung"])

    def test_nho_chuyen_khi_doi_ai_va_chuyen_moi(self):
        self.hoi("Tên dự án là Sen Tím")
        self.lenh("tro_ly_chon_ai", ai="codex")
        self.lenh("tro_ly_chon_ai", ai="claude")
        self.hoi("#GỌI tim_chuyen_cu {\"tu_khoa\": \"x\"}")
        nk = "".join(f.read_text("utf-8") for f in (self.vp.thu_muc_tro_ly() / "nhat-ky").rglob("*.jsonl"))
        self.assertIn("Sen Tím", nk.split("bat_dau_luot")[-1], "kết nối mới được nạp đoạn chat trước")
        self.lenh("tro_ly_moi")
        self.assertEqual(self.tl()["tin"], [])

    def test_doi_phong_khong_lam_tro_ly_dung(self):
        self.hoi("chào")
        kn = self.vp.tl["kn"]
        hai = self.goc / "hai"
        hai.mkdir()
        git(hai, "init", "-q", "-b", "main")
        git(hai, "commit", "-qm", "d", "--allow-empty")
        self.lenh("mo_du_an", duong_dan=str(hai))
        self.assertIs(self.vp.tl["kn"], kn)
        self.assertIsNone(kn._proc.poll(), "tiến trình vẫn chạy")
        self.hoi("chào lần nữa")

    def test_agy_duoc_chon_kem_canh_bao(self):
        tep = self.goc / "agy.json"
        tep.write_text('{"permissions": {"allow": ["mcp(agy-fast_fast/apply_edits)", "mcp(vanphong/xem_phong)"]}}', "utf-8")
        from vanphong import p_tro_ly
        cu, p_tro_ly.CAI_DAT_AGY = p_tro_ly.CAI_DAT_AGY, tep
        self.addCleanup(setattr, p_tro_ly, "CAI_DAT_AGY", cu)
        agy = next(x for x in self.tl()["ds_ai"] if x["ai"] == "antigravity")
        self.assertIn("agy-fast_fast/apply_edits", agy["canh_bao"])
        self.assertNotIn("vanphong", agy["canh_bao"])
        self.lenh("tro_ly_chon_ai", ai="antigravity")
        self.assertIn("tự mở trang", next(x for x in self.tl()["ds_ai"] if x["ai"] == "codex")["canh_bao"])

    def test_tu_sua_tep_thi_dung_va_bao_do(self):
        self.lenh("tro_ly_chon_ai", ai="antigravity")  # agy giả ghi tệp không xin quyền, như agy thật với apply_edits
        tra = self.hoi("#SỬA lo.txt xin chào\n#NGỦ 5", cho="canh_bao")
        self.assertIn("lo.txt", tra)
        self.assertIn("tự sửa tệp", tra)
        self.assertLess(time.time() - self.tl()["tin"][-2]["luc"], 5, "dừng ngay, không chờ hết lượt")

    def test_de_xuat_ky_nang_bam_luu_moi_vao_kho_va_gan_vai(self):
        from vanphong import kho_vai, kien_thuc
        cu, kien_thuc.KHO_KY_NANG = kien_thuc.KHO_KY_NANG, self.goc / "kho"
        self.addCleanup(setattr, kien_thuc, "KHO_KY_NANG", cu)
        self.assertIn("Lập trình", self.hoi("#GỌI tim_ky_nang {}"), "trợ lý thấy danh sách vai để chọn")
        ts = {"ten": "viet-tai-lieu", "mo_ta": "Viết tài liệu", "noi_dung": "Các bước viết", "vai": ["Lập trình", "Viết báo cáo"]}
        self.assertIn("bấm Lưu", self.hoi("#GỌI de_xuat_ky_nang " + json.dumps(ts, ensure_ascii=False)))
        the = self.tl()["ky_nang"][0]
        self.assertFalse((kien_thuc.KHO_KY_NANG / "viet-tai-lieu").exists(), "chưa bấm thì chưa lưu")
        self.lenh("tro_ly_ky_nang", id=the["id"], chon="luu", vai=["Lập trình"])  # người dùng bỏ một vai
        self.assertIn("Các bước viết", kien_thuc.doc_ky_nang("viet-tai-lieu"))
        self.assertIn("viet-tai-lieu", kho_vai.cua(self.vp._tep_vai, "lap-trinh"))
        self.assertNotIn("viet-tai-lieu", kho_vai.cua(self.vp._tep_vai, "viet-bao-cao"))
        self.assertEqual(self.tl()["ky_nang"], [])
        self.assertIn("Đã lưu", self.tl()["tin"][-1]["noi_dung"])
        self.hoi("#GỌI de_xuat_ky_nang " + json.dumps(ts, ensure_ascii=False))
        the = self.tl()["ky_nang"][0]
        self.assertTrue(the["trung"], "báo sẽ ghi đè kỹ năng cùng tên")
        self.lenh("tro_ly_ky_nang", id=the["id"], chon="bo")
        self.assertEqual(self.tl()["ky_nang"], [])



class NhoPhong(NenLuong):
    def setUp(self):
        super().setUp()
        self.lenh("tro_ly_chon_ai", ai="claude")

    def tl(self):
        return self.vp.tl_trang_thai()

    def hoi(self, chu):
        n = len(self.tl()["tin"])
        self.lenh("tro_ly_gui", noi_dung=chu)
        self.cho(lambda: not self.tl()["ban"] and len(self.tl()["tin"]) > n + 1, mo_ta="trợ lý trả lời")
        return self.tl()["tin"][-1]["noi_dung"]

    def soan(self, phong, noi):
        return self.hoi("#GỌI soan_tin " + json.dumps({"phong": phong, "noi_dung": noi}, ensure_ascii=False))

    def test_phong_dang_mo_bam_gui_moi_toi_truong_nhom(self):
        self.assertIn("bấm Gửi", self.soan("du-an", "Làm thêm nút tắt tiếng"))
        the = self.tl()["tin_cho"][0]
        self.assertTrue(the["dang_mo"])
        self.assertFalse(self.vp.db.mot("SELECT 1 AS c FROM tin WHERE noi_dung LIKE '%nút tắt tiếng%'"), "chưa bấm thì chưa gửi")
        self.lenh("tro_ly_tin_cho", id=the["id"], chon="sua", noi_dung="Làm thêm nút tắt tiếng mic")
        self.lenh("tro_ly_tin_cho", id=the["id"], chon="gui")
        m = self.vp.db.mot("SELECT * FROM tin WHERE nguoi='nguoi_dung' ORDER BY id DESC")
        self.assertEqual((m["noi_dung"], m["den"]), ("Làm thêm nút tắt tiếng mic", "truong_nhom"))
        self.assertEqual(self.tl()["tin_cho"], [])
        self.assertIn("Đã gửi", self.tl()["tin"][-1]["noi_dung"])

    def test_phong_dong_thi_cho_mo_phong_moi_hoi_lai(self):
        hai = self.goc / "hai"
        hai.mkdir()
        git(hai, "init", "-q", "-b", "main")
        git(hai, "commit", "-qm", "d", "--allow-empty")
        self.lenh("mo_du_an", duong_dan=str(hai))
        self.assertIn("không có phòng", self.soan("phòng-lạ", "x").lower())
        self.soan("du-an", "Viết README")
        the = self.tl()["tin_cho"][0]
        self.assertFalse(the["dang_mo"])
        self.lenh("tro_ly_tin_cho", id=the["id"], chon="gui")
        self.assertEqual(self.tl()["tin_cho"][0]["trang_thai"], "cho_mo", "phòng đóng: giữ lại chờ")
        self.assertFalse(self.vp.db.mot("SELECT 1 AS c FROM tin WHERE noi_dung='Viết README'"))
        self.lenh("mo_du_an", duong_dan=str(self.da))
        the = self.tl()["tin_cho"][0]
        self.assertTrue(the["dang_mo"])
        self.lenh("tro_ly_tin_cho", id=the["id"], chon="gui")
        self.assertTrue(self.vp.db.mot("SELECT 1 AS c FROM tin WHERE noi_dung='Viết README' AND nguoi='nguoi_dung'"))
        self.soan("du-an", "Việc bỏ")
        self.lenh("tro_ly_tin_cho", id=self.tl()["tin_cho"][0]["id"], chon="bo")
        self.assertEqual(self.tl()["tin_cho"], [])


if __name__ == "__main__":
    unittest.main()
