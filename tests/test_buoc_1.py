"""Bước 1: cài đặt, dự án (git), máy chủ (mã truy cập, Host, mã một lần), lệnh JSON, khóa mở 2 lần."""

import http.client
import json
import re
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC))

import chay  # noqa: E402
from vanphong import du_an  # noqa: E402
from vanphong.cai_dat import CHU_DE, CaiDat  # noqa: E402
from vanphong.du_an import LoiDuAn  # noqa: E402
from vanphong.loi import VanPhong  # noqa: E402
from vanphong.may_chu import tao_may_chu  # noqa: E402
from vanphong.thong_bao import LocTin  # noqa: E402


class NenTang(unittest.TestCase):
    def setUp(self):
        self._tam = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.goc = Path(self._tam.name)
        self.cd = CaiDat(self.goc / "cai-dat.json")
        self.loi = VanPhong(self.cd)

    def tearDown(self):
        if self.loi.du_an:
            self.loi.dong_du_an(phat=False)  # Windows khóa tệp cơ sở dữ liệu đang mở
        self._tam.cleanup()

    def du_an_git(self, ten="du-an", commit=True) -> Path:
        p = self.goc / ten
        p.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=p, check=True)
        if commit:
            (p / "a.txt").write_text("a", "utf-8")
            du_an.khoi_tao_git(p)
        return p


class CaiDatTest(NenTang):
    def test_mac_dinh_va_ghi_doc_lai(self):
        self.assertEqual(self.cd["giao_dien"]["chu_de_sang"], "van_phong_sang")
        self.assertEqual(self.cd["giao_dien"]["chu_de_toi"], "van_phong_toi")
        self.cd.cap_nhat_giao_dien({"che_do": "toi", "chu_de_toi": "reu_rung", "thu_gon_thanh_ben": True})
        moi = CaiDat(self.goc / "cai-dat.json")
        self.assertEqual(moi["giao_dien"], {"che_do": "toi", "chu_de_sang": "van_phong_sang",
                                            "chu_de_toi": "reu_rung", "bo_cuc": "van_phong", "thu_gon_thanh_ben": True, "sap_xep_du_an": "co_dinh",
                                            "thong_bao": {"taskbar": True, "noi": True, "tin": True},
                                        "tro_ly": {"an": False, "phai": True, "y": 0.55}})
        self.assertTrue(CaiDat(self.goc / "chua-co.json")["giao_dien"]["thu_gon_thanh_ben"], "bố cục mẫu G: thanh bên thu gọn sẵn")

    def test_chu_de_nao_cung_du_mau_va_hinh(self):
        gd = GOC / "giao_dien"
        css, js = (gd / "css/chu-de.css").read_text("utf-8"), (gd / "js/chu-de.js").read_text("utf-8")
        sang = lambda m: sum(h * (v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4)
                             for h, v in zip((.2126, .7152, .0722), (int(m[i:i + 2], 16) / 255 for i in (0, 2, 4))))
        for ma in CHU_DE:
            khoi = re.search(r'\[data-chu-de="%s"\]\s*\{(.*?)\}' % ma, css, re.S)
            self.assertTrue(khoi and re.search(r"\b%s: \[" % ma, js), ma)
            mau = dict(re.findall(r"--([\w-]+): #(\w{6})", khoi[1]))
            for chu, nen in (("chu", "nen"), ("chu-mo", "nen"), ("chu-mo", "mat"), ("tren-nhan", "nhan")):
                a, b = sorted((sang(mau[chu]), sang(mau[nen])))
                self.assertGreaterEqual((b + .05) / (a + .05), 4.5, f"{ma}: --{chu} trên --{nen} khó đọc")
        for hinh in re.findall(r'url\("/tinh/([^"]+)"', (gd / "css/kieu-trung-hoa.css").read_text("utf-8")):
            self.assertTrue((gd / hinh).is_file(), hinh)

    def test_tu_choi_gia_tri_sai(self):
        gd = self.cd.cap_nhat_giao_dien({"che_do": "tim", "chu_de_sang": "reu_rung", "chu_de_toi": "khong_co",
                                         "thu_gon_thanh_ben": "co"})
        self.assertEqual(gd["che_do"], "he_thong")
        self.assertEqual(gd["chu_de_sang"], "van_phong_sang", "chủ đề tối không được đặt cho chế độ sáng")
        self.assertEqual(gd["chu_de_toi"], "van_phong_toi")
        self.assertTrue(gd["thu_gon_thanh_ben"])

    def test_chon_bo_cuc(self):
        (self.goc / "cu.json").write_text('{"giao_dien": {"che_do": "toi"}}', "utf-8")
        cu = CaiDat(self.goc / "cu.json")
        self.assertEqual(cu["giao_dien"]["bo_cuc"], "van_phong", "cài đặt cũ chưa có khóa này thì giữ bố cục đang dùng")
        self.assertEqual(cu.cap_nhat_giao_dien({"bo_cuc": "dong_gio"})["bo_cuc"], "dong_gio")
        self.assertEqual(cu.cap_nhat_giao_dien({"bo_cuc": "la"})["bo_cuc"], "dong_gio")
        for bc in ("co_dien", "tro_chuyen", "so_do", "van_phong"):
            self.assertEqual(cu.cap_nhat_giao_dien({"bo_cuc": bc})["bo_cuc"], bc)
        self.assertEqual(CaiDat(self.goc / "cu.json")["giao_dien"]["che_do"], "toi", "đổi bố cục không đụng sáng tối")

    def test_cai_dat_thong_bao(self):
        (self.goc / "cu.json").write_text('{"giao_dien": {"che_do": "toi"}}', "utf-8")
        cu = CaiDat(self.goc / "cu.json")
        self.assertEqual(cu["giao_dien"]["thong_bao"], {"taskbar": True, "noi": True, "tin": True})
        self.assertEqual(cu.cap_nhat_giao_dien({"thong_bao": {"noi": False, "tin": "x", "la": True}})["thong_bao"],
                         {"taskbar": True, "noi": False, "tin": True})

    def test_chon_tin_dang_bao(self):
        class Loi:
            cd = CaiDat(self.goc / "tb.json")
            the = [{"id": 1, "loai": "treo", "chu": "cũ"}]
            ds_the = lambda s: s.the  # noqa: E731
            tv = lambda s, ma: {"ten": "Trưởng nhóm"}  # noqa: E731
        loi = Loi()
        loc = LocTin(loi)
        the = lambda *ds: loc.xem({"loai": "phan", "du_lieu": {"the": list(ds)}})  # noqa: E731
        tin = lambda **k: loc.xem({"loai": "tin", "tin": {"loai": "tin", "nguoi": "truong_nhom", "den": "", "noi_dung": "Xong.", **k}})  # noqa: E731
        quyen = {"id": 2, "loai": "quyen", "ngan": "Lập trình 1 xin chạy lệnh"}
        self.assertIsNone(the(loi.the[0]), "thẻ có sẵn lúc mở app")
        self.assertEqual(the(loi.the[0], quyen), ("Cần bạn quyết", "Lập trình 1 xin chạy lệnh"))
        self.assertIsNone(the(loi.the[0], quyen), "mỗi thẻ báo một lần")
        self.assertIsNone(the({"id": 3, "loai": "lap_doi", "dang": True}), "đang soạn đội")
        self.assertEqual(the({"id": 4, "loai": "gop", "viec": 7, "tieu_de": "Giỏ"})[1], "Đưa việc #7 “Giỏ” vào dự án chính?")
        loi.the = [{"id": 5, "loai": "treo", "chu": "x"}]
        loc.xem({"loai": "tai_lai"})
        self.assertIsNone(the(loi.the[0]), "mở dự án khác không báo lại thẻ cũ")
        self.assertIsNone(loc.xem({"loai": "phan", "du_lieu": {"doi": []}}))
        self.assertEqual(tin(), ("Trưởng nhóm nhắn bạn", "Xong."))
        for k in ({"nguoi": "nguoi_dung"}, {"nguoi": "he_thong"}, {"den": "laptrinh1"}, {"loai": "bao_cao"}):
            self.assertIsNone(tin(**k), k)
        loi.cd.cap_nhat_giao_dien({"thong_bao": {"tin": False}})
        self.assertIsNone(tin())

    def test_cai_dat_chung_co_gioi_han(self):
        self.cd.cap_nhat_chung({"toi_da_luot_noi_bo": 999, "canh_treo": {"im_phut": 0, "toi_da_phut": 9999},
                                "giu_nhat_ky_ngay": -5, "gioi_han_moi_gio": {"antigravity": "30", "claude": "x"}})
        self.assertEqual(self.cd["toi_da_luot_noi_bo"], 50)
        self.assertEqual(self.cd["canh_treo"], {"im_phut": 1, "toi_da_phut": 600})
        self.assertEqual(self.cd["giu_nhat_ky_ngay"], 0)
        self.assertEqual(self.cd["gioi_han_moi_gio"], {"antigravity": 30})

    def test_tep_cai_dat_hong_thi_dung_mac_dinh(self):
        (self.goc / "hong.json").write_text("{không phải json", "utf-8")
        self.assertEqual(CaiDat(self.goc / "hong.json")["toi_da_luot_noi_bo"], 8)


class DuAnTest(NenTang):
    def test_khoi_tao_git_va_bo_qua_thu_muc_du_lieu(self):
        p = self.goc / "chua-git"
        p.mkdir()
        (p / "ma.py").write_text("print(1)", "utf-8")
        self.assertFalse(du_an.thong_tin(str(p))["co_git"])
        du_an.khoi_tao_git(p)
        tt = du_an.thong_tin(str(p))
        self.assertTrue(tt["co_git"] and tt["co_commit"])
        (p / ".van-phong-ai" / "x.txt").write_text("x", "utf-8")
        trang_thai = subprocess.run(["git", "status", "--porcelain"], cwd=p, capture_output=True, text=True).stdout
        self.assertEqual(trang_thai.strip(), "", "git không được thấy .van-phong-ai")
        self.assertIn("/.van-phong-ai/", (p / ".git" / "info" / "exclude").read_text("utf-8"))
        self.assertFalse((p / ".gitignore").exists(), "không đụng tệp của người dùng")
        du_an.chuan_bi_du_lieu(p)  # gọi lại không thêm dòng trùng
        self.assertEqual((p / ".git" / "info" / "exclude").read_text("utf-8").count("/.van-phong-ai/"), 1)

    def test_thu_muc_con_cua_kho_git_khong_tinh_la_co_git(self):
        p = self.du_an_git()
        (p / "con").mkdir()
        self.assertFalse(du_an.thong_tin(str(p / "con"))["co_git"])

    def test_tao_du_an_moi(self):
        duong = du_an.tao_du_an_moi(str(self.goc), "Dự án mới")
        tt = du_an.thong_tin(duong)
        self.assertTrue(tt["co_git"] and tt["co_commit"])
        self.assertEqual(Path(duong).name, "du-an-moi", "thư mục không dấu")
        self.assertEqual((Path(duong) / "README.md").read_text("utf-8"), "# Dự án mới\n")

    def test_ten_du_an_sai(self):
        for ten, chu in (("", "đặt tên"), ("a/b", "không được chứa"), ("con", "Windows"), ("NUL", "Windows")):
            with self.subTest(ten=ten):
                with self.assertRaises(LoiDuAn) as kq:
                    du_an.tao_du_an_moi(str(self.goc), ten)
                self.assertIn(chu, str(kq.exception))
        du_an.tao_du_an_moi(str(self.goc), "trung")
        with self.assertRaises(LoiDuAn):
            du_an.tao_du_an_moi(str(self.goc), "trung")
        with self.assertRaises(LoiDuAn):
            du_an.tao_du_an_moi(str(self.goc / "khong-co"), "x")


class LoiTest(NenTang):
    def test_mo_du_an_chua_git_hien_the_tao_git(self):
        p = self.goc / "chua-git"
        p.mkdir()
        self.assertTrue(self.loi.xu_ly("mo_du_an", {"duong_dan": str(p)})["ok"])
        self.assertEqual(self.loi.ds_the()[0]["loai"], "git")
        self.assertFalse((p / ".van-phong-ai").exists(), "chưa có git thì chưa tạo thư mục dữ liệu")
        self.assertTrue(self.loi.xu_ly("khoi_tao_git", {})["ok"])
        self.assertTrue(self.loi.du_an["co_git"])
        self.assertFalse(any(t["loai"] == "git" for t in self.loi.ds_the()))

    def test_gan_day_va_mo_lai_app(self):
        a, b = self.du_an_git("a"), self.du_an_git("b")
        self.loi.xu_ly("mo_du_an", {"duong_dan": str(a)})
        self.loi.xu_ly("mo_du_an", {"duong_dan": str(b)})
        self.loi.xu_ly("mo_du_an", {"duong_dan": str(a)})
        ten = lambda: [d["ten"] for d in self.loi.trang_thai()["gan_day"]]
        self.assertEqual(ten(), ["b", "a"], "mở lại thì giữ nguyên chỗ")
        self.loi.xu_ly("giao_dien", {"sap_xep_du_an": "a_z"})
        self.assertEqual(ten(), ["a", "b"])
        self.loi.xu_ly("ghim_du_an", {"duong_dan": str(b), "ghim": True})
        self.assertEqual(ten(), ["b", "a"], "ghim luôn ở trên")
        self.loi.xu_ly("ghim_du_an", {"duong_dan": str(b), "ghim": False})
        self.loi.xu_ly("giao_dien", {"sap_xep_du_an": "moi_nhat"})
        self.assertEqual(ten(), ["b", "a"])
        self.loi.ghi_luc_lam_viec()  # người dùng nhắn tin trong a
        self.assertEqual(ten(), ["a", "b"])
        self.loi.xu_ly("giao_dien", {"sap_xep_du_an": "co_dinh"})
        self.assertEqual(ten(), ["b", "a"])
        mo_lai = VanPhong(CaiDat(self.goc / "cai-dat.json"))
        self.assertEqual(mo_lai.du_an["ten"], "a")
        self.loi.xu_ly("bo_gan_day", {"duong_dan": str(b)})
        self.assertEqual([d["ten"] for d in self.loi.trang_thai()["gan_day"]], ["a"])

    def test_thu_muc_khong_con_thi_bao(self):
        kq = self.loi.xu_ly("mo_du_an", {"duong_dan": str(self.goc / "khong-co")})
        self.assertEqual(kq, {"ok": False, "loi": "Thư mục không tồn tại."})

    def test_doi_mac_dinh_va_them_toi_da_12(self):
        self.loi.xu_ly("mo_du_an", {"duong_dan": str(self.du_an_git())})
        self.assertEqual([(t["ma"], t["ai"]) for t in self.loi.ds_tv()],
                         [("truong_nhom", "claude"), ("laptrinh1", "antigravity")])
        for i in range(10):
            kq = self.loi.xu_ly("them_thanh_vien", {"ten": f"NV {i}", "vai": "Lập trình", "ai": "claude"})
            self.assertTrue(kq["ok"], kq)
        self.assertEqual(self.loi.ds_tv()[-1]["ma"], "laptrinh11")
        self.assertFalse(self.loi.xu_ly("them_thanh_vien", {"ten": "x", "vai": "y"})["ok"])
        self.assertFalse(self.loi.xu_ly("xoa_thanh_vien", {"ma": "truong_nhom"})["ok"])
        self.assertTrue(self.loi.xu_ly("xoa_thanh_vien", {"ma": "laptrinh11"})["ok"])

    def test_gui_tin_va_lenh_sai(self):
        self.assertFalse(self.loi.xu_ly("gui_tin", {"noi_dung": "chào"})["ok"], "chưa mở dự án")
        self.loi.xu_ly("mo_du_an", {"duong_dan": str(self.du_an_git())})
        self.assertFalse(self.loi.xu_ly("lenh_la", {})["ok"])
        self.assertFalse(self.loi.xu_ly("__init__", {})["ok"])
        self.assertFalse(self.loi.xu_ly("tra_loi_the", {"id": "abc"})["ok"])

    def test_doan_lenh_kiem_va_the_duyet(self):
        p = self.du_an_git()
        (p / "tests").mkdir()
        (p / "tests" / "test_a.py").write_text("", "utf-8")
        subprocess.run(["git", "add", "-A"], cwd=p)
        self.loi.xu_ly("mo_du_an", {"duong_dan": str(p)})
        the = next(t for t in self.loi.ds_the() if t["loai"] == "lenh_kiem")
        self.assertEqual(the["test"], "python -B -m unittest discover -s tests")
        self.loi.xu_ly("tra_loi_the", {"id": the["id"], "chon": "duyet", "test": "python -B -m unittest", "kiem_loi": ""})
        self.assertEqual(self.loi.db.lay_cd("lenh_kiem")["da_duyet"], True)


class MayChuTest(NenTang):
    def setUp(self):
        super().setUp()
        self.may = tao_may_chu(self.loi, "ma-dung", 0)
        self.cong = self.may.server_address[1]
        threading.Thread(target=self.may.serve_forever, daemon=True).start()

    def tearDown(self):
        self.may.shutdown()
        self.may.server_close()
        super().tearDown()

    def goi(self, pt, duong, body=None, **dau):
        c = http.client.HTTPConnection("127.0.0.1", self.cong, timeout=5)
        dau.setdefault("Host", f"127.0.0.1:{self.cong}")
        c.request(pt, duong, body=body, headers=dau)
        r = c.getresponse()
        kq = (r.status, dict(r.getheaders()), r.read().decode("utf-8", "replace"))
        c.close()
        return kq

    def test_trang_chu_can_ma_va_dung_host(self):
        self.assertEqual(self.goi("GET", "/")[0], 403)
        ma, _, html = self.goi("GET", "/?t=ma-dung")
        self.assertEqual(ma, 200)
        self.assertIn('content="ma-dung"', html)
        self.assertEqual(self.goi("GET", "/?t=ma-dung", Host="trang-la.example")[0], 403)
        self.assertEqual(self.goi("GET", "/?t=sai")[0], 403)

    def test_lenh_json(self):
        ma, _, body = self.goi("POST", "/api/lenh", json.dumps({"lenh": "trang_thai"}), **{"X-Token": "ma-dung"})
        self.assertEqual(ma, 200)
        self.assertEqual(len(json.loads(body)["chu_de"]), len(CHU_DE))
        self.assertEqual(self.goi("POST", "/api/noi-bo/mcp", "{}", **{"X-Ma-Ket-Noi": "bua"})[0], 403, "mã kết nối giả")
        self.assertEqual(self.goi("POST", "/api/noi-bo/mcp", "{}", **{"X-Token": "ma-dung"})[0], 403,
                         "mã giao diện không dùng được cho cửa của AI")
        self.assertEqual(self.goi("POST", "/api/lenh", "{}")[0], 403, "thiếu mã")
        self.assertEqual(self.goi("POST", "/api/lenh", "khong phai json", **{"X-Token": "ma-dung"})[0], 400)
        self.assertEqual(self.goi("POST", "/api/lenh", "[1]", **{"X-Token": "ma-dung"})[0], 400)
        self.assertEqual(self.goi("POST", "/api/khac", "{}", **{"X-Token": "ma-dung"})[0], 404)

    def test_ma_mot_lan_cho_trinh_duyet(self):
        ma = self.may.tao_ma_mot_lan()
        tt, dau, _ = self.goi("GET", f"/?ma={ma}")
        self.assertEqual((tt, dau.get("Location")), (303, "/"))
        cookie = dau["Set-Cookie"]
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Strict", cookie)
        self.assertEqual(self.goi("GET", f"/?ma={ma}")[0], 403, "mã dùng lần hai")
        self.assertEqual(self.goi("GET", "/", Cookie=cookie.split(";")[0])[0], 200)
        self.assertEqual(self.goi("POST", "/api/lenh", "{}", Cookie=cookie.split(";")[0])[0], 403,
                         "cookie chỉ mở trang, không gọi lệnh được")
        self.assertEqual(self.goi("GET", f"/?ma={self.may.tao_ma_mot_lan(song=-1)}")[0], 403, "mã hết hạn")

    def test_tep_tinh_khong_ra_ngoai_giao_dien(self):
        self.assertEqual(self.goi("GET", "/tinh/js/app.js")[0], 200)
        self.assertEqual(self.goi("GET", "/tinh/../vanphong/loi.py")[0], 404)
        self.assertEqual(self.goi("GET", "/tinh/%2e%2e/chay.py")[0], 404)

    def test_hai_may_chu_khong_chung_cong(self):
        with self.assertRaises(OSError):
            tao_may_chu(self.loi, "x", self.cong)


class MoHaiLanTest(unittest.TestCase):
    def test_khoa_chi_mot_ban(self):
        with tempfile.TemporaryDirectory() as tam:
            tep = Path(tam) / "k.khoa"
            mot = chay.giu_khoa(tep)
            self.assertIsNotNone(mot)
            ma = subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, {str(GOC)!r}); import chay; "
                                 f"print(chay.giu_khoa(__import__('pathlib').Path({str(tep)!r})) is None)"],
                                capture_output=True, text=True)
            self.assertEqual(ma.stdout.strip(), "True", ma.stderr)
            mot.close()


if __name__ == "__main__":
    unittest.main()
