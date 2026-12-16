"""Mục đích dự án và đội theo ngành, AI dự phòng khi hết lượt, kỹ năng theo việc."""

import base64
import json
import os
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_luong import NenLuong, git  # noqa: E402

from vanphong import kien_thuc, loi_dan, nganh_nghe, tai_lieu  # noqa: E402
from vanphong.mo_hinh import manh_nhat  # noqa: E402
from vanphong.xet_lenh import xep_loai  # noqa: E402

HET = {"muc": "do", "chu": "Đã hết lượt", "dung": 100, "tinh_tien": False}
GAN = {"muc": "vang", "chu": "Đã dùng 85%", "dung": 85, "tinh_tien": False}
CON = {"muc": "xanh", "chu": "Đã dùng 5%", "mo_lai": 0, "dung": 5, "tinh_tien": False}


class DuPhong(NenLuong):
    def dat(self, ai, d, mo_hinh=""):
        khoa = self.vp.khoa_luot(ai, mo_hinh)
        d = {"mo_lai": time.time() + 3600, **d}
        cu = self.vp.so_luot.lay(khoa)
        self.vp.so_luot.dat(khoa, d)
        self.vp._muc_doi(khoa, cu, d)

    def test_gan_het_hoi_giu_nguyen_van_con_nut_doi(self):
        self.lenh("sua_thanh_vien", ma="laptrinh1", ai_du_phong="codex")
        self.dat("antigravity", GAN)
        t = self.the("het_luot", nguoi="laptrinh1")
        self.assertEqual((t["het"], t["doi_sang"]), (False, ["codex"]))
        self.assertIsNone(self.the("het_luot", nguoi="truong_nhom"), "người dùng AI khác không bị hỏi")
        self.lenh("tra_loi_the", id=t["id"], chon="giu")
        self.vp._the_het_luot("antigravity", GAN)
        self.assertIsNone(self.the("het_luot"), "không hỏi lại")
        o = next(x for x in self.vp.xem_doi() if x["ma"] == "laptrinh1")
        self.assertEqual(o["doi_sang"], ["codex"], "nút đổi nhỏ vẫn còn")
        self.assertFalse(self.vp.so_luot.bi_chan("antigravity"), "gần hết vẫn làm tiếp")
        self.lenh("doi_nhanh", ma="laptrinh1", ai="codex")
        t = self.vp.tv("laptrinh1")
        self.assertEqual((t["ai"], t["ai_goc"]), ("codex", "antigravity"))

    def test_agy_hai_han_muc_rieng(self):
        """Gemini hết lượt thì người chọn Claude trong Antigravity vẫn làm, và ngược lại."""
        self.lenh("sua_thanh_vien", ma="laptrinh1", ai_du_phong="codex", mo_hinh="claude-opus-5-5")
        self.dat("antigravity", HET)
        self.assertIsNone(self.the("het_luot"))
        o = lambda: next(x for x in self.vp.xem_doi() if x["ma"] == "laptrinh1")
        self.assertEqual((o()["luot"]["muc"], o()["doi_sang"]), ("xam", []))
        self.dat("antigravity", GAN, "claude-opus-5-5")
        self.assertIn("Antigravity (Claude, GPT) sắp hết lượt", self.the("het_luot", nguoi="laptrinh1")["chu"])
        # quay về Gemini đã hết: bỏ thẻ cũ, có việc thì tự đổi sang dự phòng
        self.lenh("sua_thanh_vien", ma="laptrinh1", mo_hinh="", muc_nghi="")
        self.assertIsNone(self.the("het_luot"))
        self.giao()
        self.cho(lambda: self.vp.tv("laptrinh1")["ai"] == "codex", mo_ta="đổi sang dự phòng")
        # AI ban đầu quay về theo đúng hạn mức của model đã chọn
        self.assertFalse(self.vp._ai_dung_duoc("antigravity"))
        self.assertTrue(self.vp._ai_dung_duoc("antigravity", "claude-opus-5-5"))

    def test_doi_sang_model_con_luot_thi_gui_tin_dang_cho(self):
        self.dat("antigravity", HET)
        self.giao()
        self.cho(lambda: self.the("het_luot", nguoi="laptrinh1"), mo_ta="hết lượt, không có dự phòng")
        self.lenh("sua_thanh_vien", ma="laptrinh1", mo_hinh="claude-opus-5-5", muc_nghi="")
        self.cho(lambda: self.the("gop", viec=1), mo_ta="làm tiếp bằng model còn lượt")
        self.assertEqual([r["ai"] for r in self.vp.db.nhieu("SELECT DISTINCT ai FROM luot WHERE ma_viec=1")], ["antigravity"])

    def test_het_luot_giua_viec_tu_doi_roi_quay_ve_khi_sang_viec_moi(self):
        self.lenh("sua_thanh_vien", ma="laptrinh1", ai_du_phong="codex", mo_hinh="gemini-x")
        self.dat("antigravity", HET)
        self.assertIsNone(self.the("het_luot"), "có dự phòng thì không cần hỏi")
        self.giao()
        self.cho(lambda: self.the("gop", viec=1), mo_ta="dự phòng làm xong việc")
        self.assertEqual([r["ai"] for r in self.vp.db.nhieu("SELECT DISTINCT ai FROM luot WHERE ma_viec=1")], ["codex"])
        t = self.vp.tv("laptrinh1")
        self.assertEqual((t["ai"], t["ai_goc"], t["mo_hinh"], t["mo_hinh_goc"]), ("codex", "antigravity", "", "gemini-x"))
        self.dat("antigravity", CON)
        self.assertFalse(self.vp._nen_doi_lai(t, 1), "việc đang dở thì giữ AI dự phòng")
        self.lenh("huy_viec", ma=1)
        self.giao(tieu_de="Việc hai")
        self.cho(lambda: self.the("gop", viec=2), mo_ta="việc mới")
        t = self.vp.tv("laptrinh1")
        self.assertEqual((t["ai"], t["ai_goc"], t["mo_hinh"]), ("antigravity", "", "gemini-x"))

    def test_loi_het_luot_giua_luot_thi_doi_va_gui_lai_tin(self):
        self.lenh("sua_thanh_vien", ma="truong_nhom", ai_du_phong="codex")
        self.lenh("gui_tin", den="truong_nhom", noi_dung="#LỖI You have hit your limit")
        self.cho(lambda: self.vp.tv("truong_nhom")["ai"] == "codex", mo_ta="đã đổi")
        self.cho(lambda: self.vp.db.mot("SELECT ma FROM luot WHERE ai='codex'"), mo_ta="tin được gửi lại cho dự phòng")
        # dự phòng cũng hết: dừng và hỏi, không đổi qua đổi lại
        the = self.cho(lambda: self.the("het_luot", nguoi="truong_nhom"), mo_ta="hỏi người dùng")
        self.assertTrue(the["het"])
        self.assertEqual(the["doi_sang"], ["antigravity"])

    def test_khong_dung_ai_ngoai_danh_sach(self):
        self.lenh("du_an_cai_dat", ai_dung=["claude", "antigravity"])
        self.assertFalse(self.vp.xu_ly("sua_thanh_vien", {"ma": "laptrinh1", "ai_du_phong": "codex"})["ok"])
        self.assertFalse(self.vp.xu_ly("du_an_cai_dat", {"ai_dung": ["claude"]})["ok"], "laptrinh1 đang dùng Antigravity")
        self.dat("antigravity", GAN)
        self.assertEqual(self.the("het_luot", nguoi="laptrinh1")["doi_sang"], ["claude"])


class KyNang(NenLuong):
    def test_chi_nap_ky_nang_cua_viec_va_ky_nang_chung(self):
        self.giao(ky_nang=["khong-co"])
        self.cho(lambda: any("Kho không có kỹ năng" in t["noi_dung"] for t in self.vp.db.nhieu("SELECT noi_dung FROM tin")),
                 mo_ta="báo tên sai")
        self.lenh("du_an_cai_dat", ky_nang_chung=["hoi-truoc-lam-sau", "la"])
        self.assertEqual(self.vp.thong_tin_du_an()["ky_nang_chung"], ["hoi-truoc-lam-sau"])
        self.assertNotIn("hoi-truoc-lam-sau", self.vp.kho_cho_viec())
        self.assertIn("ra-soat-git-diff", self.vp.kho_cho_viec())
        self.giao(ky_nang=["ra-soat-git-diff", "hoi-truoc-lam-sau"])
        v = self.cho(lambda: self.viec(1), mo_ta="việc")
        self.assertEqual(v["ky_nang"], ["ra-soat-git-diff"], "kỹ năng chung không tính vào việc")
        t = self.vp.tv("laptrinh1")
        self.assertEqual(self.vp.ky_nang_nap(t, v), ["hoi-truoc-lam-sau", "ra-soat-git-diff"])
        self.assertEqual(self.vp.ky_nang_nap(t, {**v, "ky_nang": []}), ["hoi-truoc-lam-sau"])
        self.cho(lambda: self.the("gop", viec=1), mo_ta="xong")
        nk = list((self.da / ".van-phong-ai" / "luot").rglob("laptrinh1-1-*.jsonl"))
        chu = "".join(f.read_text("utf-8") for f in nk)
        self.assertIn("## Kỹ năng: ra-soat-git-diff", chu)

    def test_sua_ky_nang_truoc_khi_bat_dau(self):
        self.vp.tam_dung = "nguoi_dung"
        ma = self.vp.tao_viec("laptrinh1", "a", "a", [], ["a.txt"])
        self.lenh("sua_ky_nang_viec", ma=ma, ky_nang=["ra-soat-git-diff"])
        self.assertEqual(self.viec(ma)["ky_nang"], ["ra-soat-git-diff"])
        self.vp.db.chay("UPDATE viec SET trang_thai='dang_lam'")
        self.assertFalse(self.vp.xu_ly("sua_ky_nang_viec", {"ma": ma, "ky_nang": []})["ok"])


class LapDoi(NenLuong):
    def tao(self, ten, muc_dich, **them):
        nganh = self.lenh("nganh_nghe", muc_dich=muc_dich)["hop"]
        self.lenh("tao_du_an", **{"thu_muc_cha": str(self.goc), "ten": ten, "muc_dich": muc_dich, "nganh": nganh,
                                  "ai_dung": ["antigravity", "codex"], "ai_truong_nhom": "codex", "ai_du_phong": "antigravity", **them})
        return self.cho(lambda: next((t for t in self.vp.ds_the() if t["loai"] == "lap_doi" and not t["dang"]), None), mo_ta="gợi ý đội")

    def test_tim_nganh(self):
        tep = self.goc / "khong-co.json"
        for chu, ma in (("Đưa website bán giày lên top Google, làm SEO và từ khóa", "seo"), ("chiến dịch quảng cáo Facebook Ads", "marketing"),
                        ("viết app quản lý kho", "phan-mem"), ("trồng hoa lan", ""), ("", "")):
            self.assertEqual(nganh_nghe.tim(tep, chu), ma, chu)

    def test_du_an_seo_lay_san_khong_ton_luot_va_nho_chinh_sua(self):
        the = self.tao("web-seo", "SEO cho website bán giày")
        self.assertEqual(the["nganh"], "seo")
        self.assertEqual([(t["ma"], t["ai"], t["ai_du_phong"]) for t in self.vp.ds_tv()], [("truong_nhom", "codex", "antigravity")])
        self.assertTrue(all({p["ai"], p["ai_du_phong"]} == {"antigravity", "codex"} for p in the["doi"]), "không dùng AI không được chọn")
        doi = the["doi"]
        doi[0]["vai"] = "Trưởng từ khóa"
        doi[3]["chon"] = False
        sai = [dict(doi[0], ai="claude")]
        self.assertFalse(self.vp.xu_ly("tra_loi_the", {"id": the["id"], "chon": "lap", "doi": sai})["ok"])
        self.lenh("tra_loi_the", id=the["id"], chon="lap", doi=doi)
        dau = lambda: [x["noi_dung"] for x in self.vp.db.nhieu("SELECT noi_dung FROM tin WHERE nguoi='nguoi_dung'")]
        self.assertEqual(len(dau()), 1, "lập đội xong thì trưởng nhóm tự bắt đầu")
        self.assertNotIn("tài liệu", dau()[0])
        self.cho(lambda: self.vp.db.mot("SELECT 1 AS c FROM tin WHERE nguoi='truong_nhom'"), mo_ta="trưởng nhóm trả lời")
        self.vp._the_lap_doi("seo", nganh_nghe.ds(self.vp._tep_nganh)["seo"])
        self.lenh("tra_loi_the", id=self.the("lap_doi")["id"], chon="lap", doi=[])
        self.assertEqual(len(dau()), 1, "dự án đang làm thì lập thêm người không gửi lại")
        self.assertEqual([t["vai"] for t in self.vp.ds_tv()][1:], ["Trưởng từ khóa", "Biên tập nội dung SEO", "Chuyên viên SEO kỹ thuật"])
        self.assertIn("SEO cho website bán giày", loi_dan.loi_dan_nhan_vien(
            self.vp.du_an["duong_dan"], {**self.vp.tv("truong_nhom"), "muc_dich": self.vp.db.lay_cd("muc_dich")}, [], False))
        the2 = self.tao("web-seo-2", "SEO shop hoa")
        self.assertEqual((the2["doi"][0]["vai"], the2["doi"][3]["chon"]), ("Trưởng từ khóa", False), "lần sau nhớ chỗ đã sửa")

    def test_nganh_la_hoi_truong_nhom_mot_lan_roi_nho(self):
        goi = []

        def gia(ai, *a, **k):
            goi.append(ai)
            return {"van_ban": "<<<DOI\n" + json.dumps({"nganh": "Trồng trọt", "tu_khoa": ["hoa lan", "cây trồng"], "doi": [
                {"ten": "Kỹ thuật", "vai": "Kỹ sư nông học", "nhiem_vu": "Tư vấn chăm cây"}]}, ensure_ascii=False) + "\nDOI>>>"}
        self.vp._mot_luot = gia
        the = self.tao("vuon-lan", "Lập kế hoạch trồng hoa lan")
        self.assertEqual((goi, the["doi"][0]["vai"]), (["codex"], "Kỹ sư nông học"))
        the = self.tao("vuon-lan-2", "Vườn hoa lan số hai")
        self.assertEqual((len(goi), the["doi"][0]["vai"]), (1, "Kỹ sư nông học"), "không tốn lượt lần hai")

    def test_truong_nhom_tra_loi_hong_thi_dua_doi_chung(self):
        the = self.tao("la", "trồng hoa lan")  # Codex giả không trả khối DOI
        self.assertEqual(the["doi"][0]["vai"], "Người thực hiện")
        self.assertFalse(self.vp._tep_nganh.exists(), "không nhớ đội chung")


class TaiLieuThamKhao(NenLuong):
    KHO = "https://github.com/ai-do/kho"

    def test_trang_con_va_kho_github(self):
        for url, link, dung in (
                ("https://github.com/ai-do/kho/blob/main/a.md", self.KHO, True), ("https://raw.githubusercontent.com/ai-do/kho/HEAD/a.md", self.KHO, True),
                ("https://github.com/ai-do/kho-khac", self.KHO, False), ("https://github.com/ai-do/kho/../khac", self.KHO, False),
                ("https://github.com/ai-do/kho/%2e%2e/khac", self.KHO, False), ("https://github.com/ai-do/kho?lo=bi-mat", self.KHO, False),
                ("https://a@github.com/ai-do/kho", self.KHO, False), ("https://bao.vn/bai?id=1", "https://bao.vn/bai?id=1", True),
                ("https://bao.vn/bai?id=2", "https://bao.vn/bai?id=1", False), ("https://bao.vn.gia.com/", "https://bao.vn/", False)):
            self.assertEqual(tai_lieu.trang_duoc_mo(url, link), dung, url)

    def test_khong_mo_dia_chi_trong_may(self):
        for url in ("http://127.0.0.1:1/", "http://localhost/", "http://[::1]/", "file:///C:/a"):
            with self.assertRaises(tai_lieu.LoiDuAn, msg=url):
                tai_lieu.mo_link(url)

    def test_html_ra_chu(self):
        self.assertEqual(tai_lieu.html_ra_chu("<style>x</style><h2>Đầu</h2><p>Xem <a href='/b'>đây</a><script>1</script>", "https://a.vn/c"),
                         "## Đầu\n\nXem đây (https://a.vn/b)")

    def test_luu_kiem_va_dua_vao_loi_dan(self):
        tm = self.goc / "Tài liệu"
        tm.mkdir()
        sai = lambda nguon, yc="": self.vp.xu_ly("du_an_cai_dat", {"tai_lieu": [{"nguon": nguon, "yeu_cau": yc}]})
        for x in ("khong-phai-link", str(self.goc / "khong-co"), "https://", str(Path.home()), Path.home().anchor):
            self.assertFalse(sai(x)["ok"], x)
        self.assertFalse(sai("", "lấy skill")["ok"], "có yêu cầu mà thiếu nguồn")
        self.lenh("du_an_cai_dat", tai_lieu=[{"nguon": self.KHO, "yeu_cau": "lấy phần skill"}, {"nguon": f'"{tm}"'}, {"nguon": " "}])
        ds = self.vp.thong_tin_du_an()["tai_lieu"]
        self.assertEqual(ds, [{"nguon": self.KHO, "yeu_cau": "lấy phần skill"}, {"nguon": str(tm), "yeu_cau": ""}])
        ld = loi_dan.loi_dan_truong_nhom(str(self.da), {**self.vp.tv("truong_nhom"), "tai_lieu": ds}, [], False, False)
        self.assertIn(f"- {self.KHO}\n  Người dùng muốn: lấy phần skill", ld)

    def test_quyen_doc(self):
        tm = self.goc / "Tài liệu"
        tm.mkdir()
        (tm / "a.md").write_text("xin chào", "utf-8")
        (self.goc / "bi-mat.txt").write_text("x", "utf-8")
        self.lenh("du_an_cai_dat", tai_lieu=[{"nguon": str(tm)}, {"nguon": self.KHO}])
        kn = type("K", (), {"ma_tv": "truong_nhom", "ma_viec": 0, "cwd": str(self.da), "trang_ok": set()})()
        hoi = []
        self.vp._hoi_the = lambda kn, t, d, **k: hoi.append(d["chi_tiet"]) or ("tu_choi", "không")
        quyen = lambda ten, **dv: self.vp._quyet_quyen(kn, {"loai": "claude", "ten": ten, "dau_vao": dv})[0]
        doc = lambda nguon: self.vp.cc_doc_tai_lieu(kn, {}, {"nguon": nguon})
        self.assertEqual(quyen("Read", file_path=str(tm / "a.md")), "cho_phep")
        self.assertEqual(quyen("Write", file_path=str(tm / "a.md")), "tu_choi", "chỉ đọc")
        self.assertEqual(quyen("Read", file_path=str(self.goc / "bi-mat.txt")), "tu_choi")
        self.assertEqual(doc(str(tm / "a.md")), "xin chào")
        self.assertIn("a.md", doc(str(tm)))
        self.assertIn("Không mở được", doc(str(tm / ".." / "bi-mat.txt")))
        self.assertEqual(quyen("mcp__vanphong__doc_tai_lieu", nguon=self.KHO + "/issues"), "cho_phep")
        self.assertEqual(hoi, [])
        self.assertEqual(quyen("mcp__vanphong__doc_tai_lieu", nguon="https://la.vn/"), "tu_choi")
        agy = {"loai": "acp", "kind": "execute", "tc": {"name": "call_mcp_tool", "rawInput": {
            "ServerName": "vanphong", "ToolName": "doc_tai_lieu", "Arguments": {"nguon": "https://la.vn/b"}}}}
        self.vp._quyet_quyen(kn, agy)
        self.assertEqual(hoi, ["https://la.vn/", "https://la.vn/b"])
        self.assertIn("Không mở được", doc("https://la.vn/b"))
        self.vp._hoi_the = lambda *a, **k: ("cho_phep", "")
        quyen("mcp__vanphong__doc_tai_lieu", nguon="https://la.vn/")
        self.assertTrue(self.vp.duoc_mo(kn, "https://la.vn/"))
        self.assertFalse(self.vp.duoc_mo(kn, "https://la.vn/khac"))


class TruongNhomTuQuyet(NenLuong):
    KH = {"tieu_de": "Thêm phép chia", "ban_se_co": "Máy tính chia được, chia cho 0 thì báo lỗi", "cac_buoc": ["Viết hàm, rồi thử"]}

    def setUp(self):
        super().setUp()
        del self.vp.ke_hoach_da_duyet
        self.tu_tra_loi_quyen = "tay"

    def trinh(self):
        self.lenh("gui_tin", den="truong_nhom", noi_dung="#GỌI trinh_ke_hoach " + json.dumps(self.KH, ensure_ascii=False))
        return self.cho(lambda: self.the("duyet_ke_hoach"), mo_ta="thẻ kế hoạch")

    def test_duyet_mot_lan_roi_moi_giao_viec(self):
        self.giao()
        self.cho(lambda: self.vp.db.mot("SELECT 1 AS c FROM tin WHERE noi_dung LIKE '%chưa duyệt kế hoạch%'"), mo_ta="bị chặn")
        self.assertIsNone(self.vp.viec(1))
        t = self.trinh()
        self.assertIn("chia cho 0 thì báo lỗi", t["chi_tiet"])
        self.assertIn("- Viết hàm, rồi thử", t["chi_tiet"])
        self.lenh("tra_loi_the", id=t["id"], chon="tu_choi", ly_do="Thêm nút xóa")
        self.assertFalse(self.vp.ke_hoach_da_duyet())
        self.cho(lambda: self.vp.db.mot("SELECT 1 AS c FROM hang_doi WHERE noi_dung LIKE '%Góp ý: Thêm nút xóa%'"), mo_ta="góp ý")
        self.lenh("tra_loi_the", id=self.trinh()["id"], chon="cho_phep")
        self.lenh("gui_tin", den="truong_nhom", noi_dung="nhớ làm gọn")  # chưa giao việc nào: vẫn giữ lần duyệt
        self.assertTrue(self.vp.ke_hoach_da_duyet())
        self.assertEqual(self.vp._quyet_quyen(type("K", (), {"ma_tv": "truong_nhom", "ma_viec": 0, "cwd": str(self.da)})(),
                                              {"loai": "claude", "ten": "ExitPlanMode", "dau_vao": {}})[0], "cho_phep")
        self.giao()
        self.cho(lambda: self.the("gop", viec=1), mo_ta="làm xong, không hỏi quyền lần nào")
        self.lenh("huy_viec", ma=1)
        self.lenh("gui_tin", den="truong_nhom", noi_dung="làm thêm app khác")
        self.assertFalse(self.vp.ke_hoach_da_duyet(), "yêu cầu mới thì trình kế hoạch mới")

    def test_truong_nhom_claude_khong_dung_bo_duyet_tu_dong(self):
        self.lenh("gui_tin", den="truong_nhom", noi_dung="chào")
        kn = self.cho(lambda: self.vp.kn.get("truong_nhom"), mo_ta="kết nối")
        ts = kn._tham_so()
        self.assertEqual(json.loads(ts[ts.index("--settings") + 1]), {"useAutoModeDuringPlan": False})

    def test_lenh_kiem_da_duyet_khong_phai_hoi(self):
        hoi = []
        self.vp._hoi_the = lambda kn, t, d, **k: (hoi.append(d["chi_tiet"]), ("tu_choi", ""))[1]
        self.lenh("du_an_cai_dat", lenh_kiem={"test": "npm test", "kiem_loi": ""})
        kn = type("K", (), {"ma_tv": "laptrinh1", "ma_viec": 1, "cwd": str(self.da)})()
        claude = lambda l: self.vp._quyet_quyen(kn, {"loai": "claude", "ten": "Bash", "dau_vao": {"command": l}})[0]
        agy = lambda l, **r: self.vp._quyet_quyen(kn, {"loai": "acp", "kind": "execute", "chi_tiet": l,
                                                       "tc": {"rawInput": {"CommandLine": l, **r}}})[0]
        self.assertEqual((claude("npm test"), agy("npm test")), ("cho_phep", "cho_phep"))
        self.assertEqual(hoi, [])
        self.assertEqual((claude("npm test && del x"), agy("npm test; del x"), agy("npm test", Cwd=str(self.goc))), ("tu_choi",) * 3)
        self.assertEqual(len(hoi), 3, "lệnh khác vẫn hỏi người dùng")
        self.vp._xet_lenh = lambda *a: ("", "")
        self.vp.db.dat_cd("lenh_kiem", {"test": "npm test", "da_duyet": False})
        self.assertEqual(claude("npm test"), "tu_choi", "lệnh app đoán mà chưa duyệt")


class XepLoaiLenh(unittest.TestCase):
    G = r"C:\Claude\App lọc âm ,  mic\.van-phong-ai\viec\1"

    def loai(self, mong, *ds):
        for x in ds:
            with self.subTest(lenh=x):
                self.assertEqual(xep_loai(x, self.G)[0], mong, x)

    def test_chi_xem(self):
        self.loai("xem", "python --version; py --list; Get-Command uv -ErrorAction SilentlyContinue | Select-Object Source",
                  "git status --short", "git check-ignore -v .venv/ models/ app.exe .van-phong-ai/", r".venv\Scripts\python.exe -m py_compile tools\a.py",
                  f'cd "{self.G}" && git diff', "cat README.md | head -20")

    def test_thuong(self):
        self.loai("thuong", r".venv\Scripts\python.exe tools\a.py --steps 5", "npm test", "npm install", "python -m pytest",
                  r'uv venv .venv --python 3.13; if ($LASTEXITCODE -eq 0) { uv pip install --python .venv\Scripts\python.exe -e ".[dev]" }',
                  r'.venv\Scripts\python.exe -c "import x; print(x.a)"', f'"{self.G}\\.venv\\Scripts\\python.exe" a.py',
                  "curl http://localhost:8000/", "git diff --output=x.txt", "echo a > b.txt", "cat $(a)", "python a.py",
                  r'"C:\WINDOWS\System32\WindowsPowerShell\v1.0\powershell.exe" -Command "python a.py"',
                  "Kết nối mạng: https://pypi.org\nuv sync", "uv pip install x",
                  "rm -rf build", "npm test; del x", "cmd /c del x", 'bash -c "rm a"', "Remove-Item a", 'python -c "import shutil; shutil.rmtree(1)"')
        # ra ngoài để đọc, để chạy, và tệp tạm của chính lệnh đó
        self.loai("thuong", "type ..\\x", "cat C:/lib/a.txt", "cd D:; dir", "ls ~", "ls /", "cat $env:USERPROFILE\\x", "cat /c/Users/x", "ls \\\\may\\o",
                  f'cat "{self.G}0\\a"', "Get-ItemProperty HKLM:\\SOFTWARE\\x",
                  '$py = "C:\\da\\.van-phong-ai\\viec\\3\\.venv\\Scripts\\python.exe"\nSet-Content "$env:TEMP\\a.py" -Encoding UTF8\n'
                  '& $py -u "$env:TEMP\\a.py" *> "$env:TEMP\\a.log"\nRemove-Item "$env:TEMP\\a.py","$env:TEMP\\a.log" -ErrorAction SilentlyContinue')

    def test_nhay_cam(self):
        self.loai("nhay_cam", "del C:\\x\\a", "Remove-Item $env:TEMP\\*", "Remove-Item $env:TEMP -Recurse", "Remove-Item $env:TEMP\\..\\a", "cd ..; del a", "rm ../a",
                  "$d='C:\\x'; Remove-Item $d", "Get-ChildItem C:\\x | Remove-Item", "echo a > C:\\x\\a", "Copy-Item a D:\\b", "New-Item HKCU:\\x",
                  "type C:\\Users\\a\\Documents\\b.txt", "pip install x", "npm i -g x",
                  "winget install x", "reg add HKCU\\x", "taskkill /im a.exe", "curl https://a.com/x", "curl http://localhost/ https://a.com",
                  "cat .env", "dir env:", "type C:\\Users\\a\\.claude\\x", "powershell -enc " + "A" * 40, "iex $x", "gh repo view", "Kết nối mạng: https://a.com\npython a.py", "")
        self.assertEqual(xep_loai("git status", self.G, r"C:\Claude")[0], "thuong", "chạy ở thư mục khác")
        self.assertEqual(xep_loai("del a", self.G, r"C:\Claude")[0], "nhay_cam", "xóa ở thư mục khác")


class TruongNhomDuyetLenh(NenLuong):
    def test_loc_roi_truong_nhom_duyet(self):
        os.environ["GIA_TN"] = "cho"
        self.vp.tam_dung = "nguoi_dung"
        ma = self.vp.tao_viec("laptrinh1", "Đo tốc độ", "x", [], ["a.py"])
        self.vp.tam_dung = ""
        (self.da / "a.py").write_text("print(1)", "utf-8")
        hoi, tn = [], []
        dap = ["<<<XET\nDUYET: chạy thử\nXET>>>"]
        self.vp._hoi_the = lambda kn, t, d, **k: (hoi.append(d["chi_tiet"]), ("tu_choi", ""))[1]
        self.vp._mot_luot = lambda ai, cwd, ld, tin, *a, **k: (tn.append(tin), {"van_ban": dap[0]})[1]
        kn = type("K", (), {"ma_tv": "laptrinh1", "ma_viec": ma, "cwd": str(self.da), "bi_dung": False, "da_dung": False,
                            "bat_dau_duyet": lambda s: None, "het_duyet": lambda s: None})()
        claude = lambda l: self.vp._quyet_quyen(kn, {"loai": "claude", "ten": "Bash", "dau_vao": {"command": l}})[0]
        agy = lambda l: self.vp._quyet_quyen(kn, {"loai": "acp", "kind": "execute", "chi_tiet": l, "tc": {"rawInput": {"CommandLine": l}}})[0]
        self.assertEqual((claude("git status"), agy("git status")), ("cho_phep",) * 2)
        self.assertEqual((hoi, tn), ([], []), "chỉ xem thì không hỏi ai")
        self.assertEqual((claude("python a.py"), agy("python a.py")), ("cho_phep",) * 2)
        self.assertEqual((len(hoi), len(tn)), (0, 1), "trưởng nhóm duyệt rồi thì không xét lại")
        self.assertIn("print(1)", tn[0])
        (self.da / "a.py").write_text("print(2)", "utf-8")
        claude("python a.py")
        self.assertEqual(len(tn), 2, "script đổi thì xét lại")
        self.vp._nhan(ma, "laptrinh1")
        (Path(self.vp.viec(ma)["thu_muc"]) / "a.py").write_text("sắp xóa", "utf-8")
        self.assertEqual(claude("rm a.py"), "cho_phep")
        self.assertIn("Trước khi xóa: rm a.py", [m["ten"] for m in self.lenh("ds_moc", ma=ma)["moc"]])
        tn.pop()
        with tempfile.TemporaryDirectory() as tam:
            Path(tam, "ngoai.py").write_text("print('ở ngoài')", "utf-8")
            claude(f'python "{tam}\\ngoai.py"')
        self.assertIn("print('ở ngoài')", tn.pop(), "script ở ngoài cũng đưa trưởng nhóm đọc")
        self.assertEqual(claude("taskkill /im a"), "tu_choi")
        self.assertEqual(len(tn), 2, "lệnh nhạy cảm hỏi thẳng người dùng")
        self.assertIn("Vì sao cần bạn quyết: đổi cài đặt máy", hoi[-1])
        for x in ("<<<XET\nHOI: có thu âm\nXET>>>", "đồng ý", dap[0] * 2):  # chuyển cho người dùng, sai mẫu, hai khối
            dap[0], n = x, len(hoi)
            self.assertEqual(claude(f"python b{n}.py"), "tu_choi")
            self.assertEqual(len(hoi), n + 1)
        self.vp._ai_dung_duoc = lambda *a: False
        self.assertEqual(claude("python c.py"), "tu_choi")
        self.assertIn("không duyệt được", hoi[-1])
        n = len(hoi)
        kn.bi_dung = True
        self.assertEqual((claude("python d.py"), len(hoi)), ("tu_choi", n), "đã dừng thì không hiện thẻ")


class MocVaTienDo(NenLuong):
    def tao(self, ai="claude"):
        os.environ["GIA_TN"] = "cho"
        self.vp.tam_dung = "nguoi_dung"
        self.lenh("sua_thanh_vien", ma="laptrinh1", ai=ai)
        ma = self.vp.tao_viec("laptrinh1", "Sửa tính toán", "x", [], ["**"])
        self.vp.tam_dung = ""
        self.assertTrue(self.vp._nhan(ma, "laptrinh1"))
        self.vp.db.chay("DELETE FROM hang_doi")
        return ma, Path(self.vp.viec(ma)["thu_muc"])

    def test_quay_lai_roi_lay_lai(self):
        ma, tm = self.tao()
        goc = (tm / "tinh_toan.py").read_bytes()
        (tm / "tinh_toan.py").write_text("cach 1\n", "utf-8")
        self.vp.luu_tien_do("laptrinh1", ma, "**Xong cách 1**\nchi tiết")
        self.vp.luu_tien_do("laptrinh1", ma, "không đổi gì")  # tệp y nguyên: không thêm mốc
        (tm / "tinh_toan.py").unlink()
        (tm / "mới có dấu.py").write_text("cach 2\n", "utf-8")
        self.vp.luu_tien_do("laptrinh1", ma, "Cách 2")
        ds = self.lenh("ds_moc", ma=ma)["moc"]
        self.assertEqual([m["ten"] for m in ds], ["Cách 2", "Xong cách 1", "Lúc bắt đầu"])
        self.assertEqual(sorted(ds[0]["tep"]), ["mới có dấu.py", "tinh_toan.py"])
        self.assertIn("Tệp đã đổi: mới có dấu.py, tinh_toan.py", (self.da / ".van-phong-ai" / "ban-giao" / f"viec-{ma}.md").read_text("utf-8"))
        (tm / "dở.py").write_text("chưa chụp\n", "utf-8")
        self.assertTrue(self.lenh("quay_lai", ma=ma, id=ds[1]["id"])["ok"])
        self.assertEqual(((tm / "tinh_toan.py").read_text("utf-8"), (tm / "dở.py").exists(), (tm / "mới có dấu.py").exists()), ("cach 1\n", False, False))
        self.assertIn("laptrinh1", self.vp.tv_dung, "dừng lại chờ hướng mới")
        self.assertIn("đừng làm lại hướng cũ", self.vp.xem_nhac(ma)[-1])
        ds = self.lenh("ds_moc", ma=ma)["moc"]
        self.assertTrue(ds[0]["ten"].startswith("Trước khi quay lại"))
        self.assertTrue(self.lenh("quay_lai", ma=ma, id=ds[0]["id"])["ok"])
        self.assertEqual((tm / "dở.py").read_text("utf-8"), "chưa chụp\n", "đổi ý thì lấy lại được")
        self.assertTrue(self.lenh("quay_lai", ma=ma, id=ds[-1]["id"])["ok"])
        self.assertEqual((tm / "tinh_toan.py").read_bytes(), goc)
        self.assertFalse(self.vp.xu_ly("quay_lai", {"ma": ma, "id": "HEAD"})["ok"], "chỉ nhận mốc trong danh sách")
        self.assertEqual(git(tm, "branch", "--show-current").stdout.strip(), f"vp/viec-{ma}")

    def test_du_an_chinh_quay_lai_khong_mat_lich_su(self):
        (self.da / "b.py").write_text("b\n", "utf-8")
        git(self.da, "add", "-A"), git(self.da, "commit", "-qm", "Gộp việc #9 (Văn phòng AI)")
        ds = self.lenh("ds_moc")["moc"]
        self.assertEqual([m["ten"] for m in ds], ["Gộp việc #9", "dau"])
        (self.da / "giao_dien.py").write_text("đang sửa\n", "utf-8")
        self.assertFalse(self.vp.xu_ly("quay_lai", {"id": ds[1]["id"]})["ok"], "có thay đổi chưa lưu thì không đè")
        git(self.da, "checkout", "--", "giao_dien.py")
        self.assertTrue(self.lenh("quay_lai", id=ds[1]["id"])["ok"])
        self.assertFalse((self.da / "b.py").exists())
        self.assertIn("Gộp việc #9", self.vp.xem_nhac("tn")[-1])
        self.assertTrue(self.lenh("quay_lai", id=ds[0]["id"])["ok"])
        self.assertTrue((self.da / "b.py").exists())

    def test_mat_dien_giua_luot_thi_lam_tiep(self):
        ma, tm = self.tao()
        (tm / "tinh_toan.py").write_text("dang do\n", "utf-8")
        self.vp.ghi_hoat_dong("laptrinh1", "Sửa tinh_toan.py")
        self.vp.luu_tien_do("laptrinh1", ma)
        self.lenh("mo_du_an", duong_dan=str(self.da))
        t = self.the("tam_dung", ly_do="khoi_dong")
        self.assertIsNotNone(t, "việc dở mà không còn tin chờ vẫn phải hỏi làm tiếp")
        bg = self.vp.brief_viec(self.vp.viec(ma), moi=True)
        self.assertIn("- Sửa tinh_toan.py", bg)
        self.assertEqual((tm / "tinh_toan.py").read_text("utf-8"), "dang do\n")
        self.lenh("tra_loi_the", id=t["id"], chon="tiep")
        self.cho(lambda: self.vp.viec(ma)["trang_thai"] == "cho_duyet", mo_ta="làm tiếp tới khi báo xong")

    def test_dung_ca_nhom_roi_bam_lam_tiep(self):
        ma, _ = self.tao()
        self.assertEqual([m["ten"] for m in self.lenh("ds_moc", ma=ma)["moc"]], ["Lúc bắt đầu"], "xong gọn trong một lượt vẫn quay về đầu được")
        self.lenh("dung", ma="tat_ca")
        self.lenh("tra_loi_the", id=self.the("tam_dung", ly_do="nguoi_dung")["id"], chon="tiep")
        self.cho(lambda: self.vp.viec(ma)["trang_thai"] == "cho_duyet", mo_ta="nhân viên làm tiếp")


class DuongDanCoDauPhay(NenLuong):
    def test_chan_thu_muc_moi_va_bao_cho_du_an_cu(self):
        cha = Path(self.da).parent
        x = cha / "lọc âm, mới"
        x.mkdir()
        dang_mo = self.vp.du_an["duong_dan"]
        for lenh, d in (("mo_du_an", {"duong_dan": str(x)}), ("tao_du_an", {"thu_muc_cha": str(x), "ten": "tên thường"})):
            kq = self.vp.xu_ly(lenh, d)
            self.assertFalse(kq["ok"], lenh)
            self.assertIn("dấu phẩy", kq["loi"])
        self.assertEqual(self.vp.du_an["duong_dan"], dang_mo, "không mở được thì giữ nguyên dự án đang mở")
        self.assertEqual(list(x.iterdir()), [])
        git(x, "init", "-q")
        (x / ".van-phong-ai").mkdir()  # đang làm dở từ trước
        self.lenh("mo_du_an", duong_dan=str(x))
        for tv in self.vp.ds_tv():
            self.assertIn("QT_PLUGIN_PATH", loi_dan._phan_chung(str(x), tv, self.vp.ds_tv(), False))
        self.assertNotIn("QT_PLUGIN_PATH", loi_dan._phan_chung(str(self.da), tv, self.vp.ds_tv(), False))


class GuiAnh(NenLuong):
    ANH = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"0" * 2_500_000).decode()

    def test_ba_ai_deu_nhan_anh(self):
        mo = lambda duong, gui=None, **h: urllib.request.urlopen(urllib.request.Request(
            self.vp.url_app + duong, headers=h, data=json.dumps(gui).encode() if gui else None)).read()
        for ai in ("claude", "antigravity", "codex"):
            with self.subTest(ai=ai):
                self.lenh("sua_thanh_vien", ma="truong_nhom", ai=ai)
                self.assertTrue(json.loads(mo("/api/lenh", {"lenh": "gui_tin", "den": "truong_nhom", "noi_dung": "", "anh": [self.ANH]}, **{"X-Token": "ma"}))["ok"])
                self.cho(lambda: self.vp.db.mot("SELECT id FROM tin WHERE nguoi='truong_nhom' AND noi_dung LIKE ?", (f"%{ai} giả thấy 1 ảnh%",)), mo_ta="AI thấy ảnh")
        ten = self.vp.db.mot("SELECT du_lieu FROM tin WHERE nguoi='nguoi_dung' ORDER BY id DESC LIMIT 1")["du_lieu"]["anh"][0]
        self.assertEqual(len(mo("/anh/" + ten, Cookie="vanphong=ma")), 2_500_008)
        for duong, h in (("/anh/" + ten, {}), ("/anh/..%2Fvan-phong.db", {"Cookie": "vanphong=ma"})):
            with self.assertRaises(urllib.error.HTTPError):
                mo(duong, **h)

    def test_khong_nhan_tep_khong_phai_anh(self):
        self.assertFalse(self.vp.xu_ly("gui_tin", {"den": "truong_nhom", "noi_dung": "x", "anh": [base64.b64encode(b"MZ123").decode()]})["ok"])
        self.assertFalse((self.da / ".van-phong-ai" / "anh").exists())


class DangLamGi(NenLuong):
    def test_cong_cu_xong_thi_ve_suy_nghi(self):
        """Ba loại kết nối đều báo công cụ bắt đầu, và báo đang suy nghĩ khi công cụ cuối cùng xong."""
        from vanphong.ket_noi import KetNoiAgy, KetNoiClaude, KetNoiCodex
        cc = lambda id_, lenh: {"type": "tool_use", "id": id_, "name": "Bash", "input": {"command": lenh, "description": "Chạy thử"}}
        kq = lambda id_: {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": id_}]}}
        acp = lambda **u: {"method": "session/update", "params": {"update": {"toolCallId": "1", **u}}}
        cdx = lambda pt, **m: {"method": pt, "params": {"threadId": None, "item": {"id": "1", "type": "commandExecution", "command": "npm test", **m}}}
        for lop, ham, ds, mong in (
                (KetNoiClaude, "_xu_ly", [{"type": "assistant", "message": {"content": [cc("1", "a"), cc("2", "b")]}}, kq("1"), kq("2"), kq("la")],
                 ["Chạy lệnh: Chạy thử", "Chạy lệnh: Chạy thử", "Đang suy nghĩ"]),
                (KetNoiAgy, "_thong_bao", [acp(sessionUpdate="tool_call", kind="read", title="File ../../x/a.py"), acp(sessionUpdate="tool_call_update", status="in_progress"),
                                           acp(sessionUpdate="tool_call_update", status="completed")], ["Đọc: a.py", "Đang suy nghĩ"]),
                (KetNoiCodex, "_thong_bao", [cdx("item/started"), cdx("item/completed", status="failed")],
                 ["Chạy lệnh: npm test", "Không thành công: npm test", "Đang suy nghĩ"])):
            with self.subTest(lop=lop.__name__):
                hd = []
                nghe = type("N", (), {"kn_hoat_dong": lambda s, kn, chu, *a, **k: chu and hd.append(chu)})()
                kn = lop("x", "x", [], ".", "", nghe)
                kn._loai_cc, kn._tieu_de_cc = {}, {}
                for x in ds:
                    getattr(kn, ham)(x)
                self.assertEqual(hd, mong)

    def test_gio_bat_dau_va_hai_nhom_han_muc(self):
        o = lambda ma: next(x for x in self.vp.xem_doi() if x["ma"] == ma)
        self.assertEqual(o("truong_nhom")["bat_dau"], 0)
        self.lenh("sua_thanh_vien", ma="laptrinh1", ai="antigravity", mo_hinh="claude-opus-5-5")
        self.assertEqual([(n["ten"], n["dang_dung"]) for n in o("laptrinh1")["nhom_luot"]], [("Gemini", False), ("Claude/GPT", True)])
        self.assertEqual(len(o("truong_nhom")["nhom_luot"]), 1)
        self.lenh("gui_tin", den="truong_nhom", noi_dung="#NGỦ 3")
        self.cho(lambda: o("truong_nhom")["dang_chay"], mo_ta="đang chạy")
        self.assertAlmostEqual(o("truong_nhom")["bat_dau"], time.time(), delta=3)


class TienDo(NenLuong):
    def test_tien_do_tinh_ca_buoc_chua_giao(self):
        xem = lambda: tuple(self.vp.xem_tien_do().values())
        self.assertEqual(xem(), (0, 0, 0, False))
        them = lambda gd, tt, **k: self.vp.db.them("viec", {"tieu_de": "x", "giai_doan": gd, "trang_thai": tt, "luc_tao": 1, "luc_cap_nhat": 1, **k})
        them(1, "xong")
        self.assertEqual(xem(), (1, 0, 0, False), "chưa có kế hoạch thì tính cả dự án")
        self.vp.cc_trinh_ke_hoach(None, self.vp.truong_nhom(), {"ban_se_co": "app", "cac_buoc": ["a", "b", "c"]})
        self.vp.duyet_ke_hoach()
        self.assertEqual(xem(), (0, 0, 3, False), "kế hoạch mới đếm lại từ đầu")
        them(1, "xong"); them(1, "huy"); them(2, "bi_chan", ket=1)
        self.assertEqual(xem(), (1, 1, 1, True))


class ChonMoHinh(NenLuong):
    def test_danh_sach_model_ba_ai(self):
        ds = {a: [(m["ma"], m["ten"], [x["ma"] for x in m["muc"]]) for m in self.lenh("ds_mo_hinh", ai=a)["ds"]]
              for a in ("claude", "antigravity", "codex")}
        self.assertEqual(ds["claude"][0], ("opus", "Opus 5.5", ["low", "high"]))
        self.assertEqual(ds["antigravity"], [("gemini-x", "Gemini X", ["low", "high"]), ("gemini-pro-orchestrator", "Orchestrator (Carbon)", [])])
        self.assertEqual(ds["codex"], [("gpt-x", "GPT-X", ["medium"])])

    def test_doi_model_khi_dang_ket_noi(self):
        self.lenh("ds_mo_hinh", ai="claude")
        kn = lambda: next((k for k in self.vp.kn.values() if k.ma_tv == "truong_nhom" and not k.ban and not k.da_dung), None)
        self.lenh("gui_tin", den="truong_nhom", noi_dung="chào")
        cu = self.cho(kn)
        self.cho(lambda: self.vp.db.mot("SELECT 1 AS c FROM phien WHERE thanh_vien='truong_nhom'"))
        self.assertNotIn("--model", cu._proc.args)
        # chỉ đổi mức suy nghĩ: mở lại tiến trình nhưng giữ nguyên phiên
        self.lenh("sua_thanh_vien", ma="truong_nhom", mo_hinh="", muc_nghi="high")
        self.lenh("gui_tin", den="truong_nhom", noi_dung="chào 2")
        k2 = self.cho(lambda: kn() if kn() is not cu else None)
        self.assertEqual(k2._proc.args[k2._proc.args.index("--effort") + 1], "high")
        self.assertIn("--resume", k2._proc.args)
        self.lenh("sua_thanh_vien", ma="truong_nhom", mo_hinh="opus", muc_nghi="high")
        self.assertEqual(self.vp.xem_doi()[0]["ten_mo_hinh"], "Opus 5.5 · Cao")
        self.lenh("gui_tin", den="truong_nhom", noi_dung="chào 3")
        k3 = self.cho(lambda: kn() if kn() not in (cu, k2) else None)
        self.assertEqual(k3._proc.args[k3._proc.args.index("--model") + 1], "opus")
        self.assertNotIn("--resume", k3._proc.args)
        # đổi sang AI khác thì bỏ model của AI cũ; mức lạ bị bỏ qua
        self.lenh("sua_thanh_vien", ma="truong_nhom", ai="codex")
        t = self.vp.tv("truong_nhom")
        self.assertEqual((t["mo_hinh"], t["muc_nghi"]), ("", ""))
        self.lenh("sua_thanh_vien", ma="truong_nhom", mo_hinh="gpt-x", muc_nghi="--bay")
        self.assertEqual(self.vp.tv("truong_nhom")["muc_nghi"], "")

    def test_chon_model_manh_nhat(self):
        m = lambda ma, *muc: {"ma": ma, "ten": ma, "muc": [{"ma": x} for x in muc]}
        cl = [m("opus", "low", "high", "max"), m("fable", "low", "high", "max"), m("haiku")]
        agy = [m("gemini-4-neon", "high"), m("gemini-4-carbon", "low", "high"), m("gemini-pro-orchestrator-carbon"), m("claude-opus-5-5", "high")]
        chon = lambda *a: tuple((manh_nhat(*a) or {"": None}).values())
        self.assertEqual(chon("claude", cl, "", ""), ("opus", "high"), "không tự chuyển sang Fable vì tốn tiền ngoài gói")
        self.assertEqual(chon("claude", cl, "haiku", "max"), ("opus", "high"))
        self.assertEqual(chon("claude", cl, "fable", "high"), ("fable", "max"), "đang mạnh nhất thì nghĩ kỹ hơn")
        self.assertEqual(chon("claude", cl, "fable", "max"), (None,))
        self.assertEqual(chon("antigravity", agy, "gemini-4-neon", "high"), ("gemini-4-carbon", "high"))
        self.assertEqual(chon("antigravity", agy, "claude-sonnet-5-5", ""), ("claude-opus-5-5", "high"), "giữ nhóm hạn mức")
        self.assertEqual(chon("antigravity", agy, "gemini-pro-orchestrator-carbon", ""), (None,))
        self.assertEqual(chon("codex", [m("gpt-x")], "", ""), (None,))

    def test_sua_2_lan_chua_het_thi_nang_model(self):
        os.environ["GIA_TN"] = "cho"
        self.lenh("sua_thanh_vien", ma="laptrinh1", ai="claude", mo_hinh="haiku", muc_nghi="")
        self.vp.tao_viec("laptrinh1", "Việc khó", "x", [], ["a.txt"])
        self.vp.phan_viec()
        ma = self.vp.db.mot("SELECT ma FROM viec")["ma"]
        ranh = lambda: self.vp.db.mot("SELECT 1 AS c FROM luot WHERE ma_viec=? AND trang_thai!='dang_chay'", (ma,)) and not self.vp.kn_dang_chay("laptrinh1")
        kn = lambda: next((k for k in self.vp.kn.values() if k.ma_viec == ma and not k.da_dung), None)
        self.cho(ranh, mo_ta="lượt đầu")
        for lan in (1, 2, 3):
            n = self.vp.db.mot("SELECT COUNT(*) AS n FROM luot")["n"]
            self.vp.tra_lai(ma, "truong_nhom", ["còn lỗi"], [], "")
            self.cho(lambda: self.vp.db.mot("SELECT COUNT(*) AS n FROM luot")["n"] > n and ranh(), mo_ta=f"sửa lần {lan}")
            if lan < 3:
                self.assertEqual(kn().mo_hinh, "haiku")
        self.cho(lambda: kn() and kn().mo_hinh == "opus" and ranh(), mo_ta="lượt sửa bằng model mạnh")
        t = next(x for x in self.vp.xem_doi() if x["ma"] == "laptrinh1")
        self.assertEqual((t["mo_hinh"], t["model_nang"]), ("haiku", "Opus 5.5 · Cao"), "model đã chọn giữ nguyên")
        # model mạnh không chạy được: sửa tiếp bằng model cũ, tin đang gửi không mất
        k = kn()
        self.vp.db.them("hang_doi", {"thanh_vien": "laptrinh1", "ma_viec": ma, "noi_dung": "sửa tiếp", "luc": time.time(), "ma_luot": k.luot_db})
        cu = dict(self.vp.so_luot.lay("claude:"))
        self.vp.kn_gioi_han(k, {"status": "rejected", "rateLimitType": "seven_day"})
        self.assertEqual(self.vp.so_luot.lay("claude:"), cu, "model mạnh hết lượt riêng không làm cả Claude bị coi là hết")
        self.vp.kn_xong(k, {"usage": {}, "bi_dung": False, "loi": "model not available", "van_ban": "", "tu_choi": []})
        self.cho(lambda: kn() and kn().mo_hinh == "haiku" and ranh(), mo_ta="về model cũ")
        self.cho(lambda: not self.vp.db.mot("SELECT 1 AS c FROM hang_doi WHERE noi_dung='sửa tiếp'"), mo_ta="gửi lại tin")
        # việc xong thì hết dấu nâng
        self.vp.huy_viec(ma)
        self.assertEqual(next(x for x in self.vp.xem_doi() if x["ma"] == "laptrinh1")["model_nang"], "")

    def test_agy_nhan_model_va_muc(self):
        nk = lambda: "".join(f.read_text("utf-8") for f in (self.da / ".van-phong-ai" / "luot").rglob("laptrinh1*.jsonl"))
        self.lenh("sua_thanh_vien", ma="laptrinh1", mo_hinh="gemini-x", muc_nghi="low")
        self.lenh("gui_tin", den="laptrinh1", noi_dung="chào")
        self.cho(lambda: '"configId": "thought_level", "value": "low"' in nk())
        self.assertIn('"configId": "model", "value": "gemini-x"', nk())
        self.assertNotIn("khong_dat_duoc", nk())


if __name__ == "__main__":
    unittest.main()
