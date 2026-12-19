"""Thử cả luồng với Claude và agy giả lập: giao việc, thư mục riêng, cổng kiểm tra, gộp, xung đột, hoàn tác."""

import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC))

from vanphong import cai_dat as cd_mod  # noqa: E402

GIA = GOC / "tests" / "gia"


def git(cwd, *ts):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *ts], cwd=cwd, capture_output=True, text=True)


class NenLuong(unittest.TestCase):
    LOI = None  # lớp lõi khác (test_nhieu_du_an.py)

    def setUp(self):
        self._tam = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.goc = Path(self._tam.name)
        # dữ liệu app (lượt dùng, tài khoản…) vào thư mục tạm
        self._cu = cd_mod.THU_MUC_DU_LIEU
        from vanphong import loi, p_ket_noi, p_lap_doi, p_them
        for m in (cd_mod, loi, p_ket_noi, p_them):
            for ten in ("THU_MUC_DU_LIEU", "DL_APP"):
                if hasattr(m, ten) and ten == "DL_APP" or (m is cd_mod and ten == "THU_MUC_DU_LIEU"):
                    pass
        cd_mod.THU_MUC_DU_LIEU = self.goc / "du-lieu-app"
        loi.THU_MUC_DU_LIEU = cd_mod.THU_MUC_DU_LIEU
        p_ket_noi.DL_APP = cd_mod.THU_MUC_DU_LIEU
        p_them.DL_APP = p_lap_doi.DL_APP = cd_mod.THU_MUC_DU_LIEU
        for k in ("GIA_TN", "GIA_HOI", "GIA_NGOAI", "GIA_AGY_MCP", "GIA_CHAM"):
            os.environ.pop(k, None)
        self.da = self.goc / "du-an"
        self.da.mkdir()
        (self.da / "tinh_toan.py").write_text("def cong(a, b):\n    return a + b\n", "utf-8")
        (self.da / "giao_dien.py").write_text("# giao diện\n", "utf-8")
        git(self.da, "init", "-q", "-b", "main")
        git(self.da, "add", "-A")
        git(self.da, "commit", "-qm", "dau")
        from vanphong.cai_dat import CaiDat
        from vanphong.loi import VanPhong
        from vanphong.may_chu import tao_may_chu
        c = CaiDat(self.goc / "cai-dat.json")
        c.du_lieu["lenh_ai"] = {"claude": [sys.executable, str(GIA / "claude_gia.py")],
                                "antigravity": [sys.executable, str(GIA / "agy_gia.py")],
                                "codex": [sys.executable, str(GIA / "codex_gia.py")]}
        c.du_lieu["gioi_han_moi_gio"] = {}
        self.vp = (self.LOI or VanPhong)(c)
        self.may = tao_may_chu(self.vp, "ma", 0)
        self.vp.url_app = f"http://127.0.0.1:{self.may.server_address[1]}"
        threading.Thread(target=self.may.serve_forever, daemon=True).start()
        self.lenh("mo_du_an", duong_dan=str(self.da))
        # duyệt lệnh kiểm: chỉ cần import được
        self.lenh("du_an_cai_dat", lenh_kiem={"test": f'"{sys.executable}" -B -c "import tinh_toan"', "kiem_loi": ""})
        self.vp.ke_hoach_da_duyet = lambda: True  # bài về duyệt kế hoạch thì xóa dòng này
        self.tu_tra_loi_quyen = True
        threading.Thread(target=self._tra_quyen, daemon=True).start()

    def tearDown(self):
        self.tu_tra_loi_quyen = False
        self.vp.dong_du_an(phat=False)  # tắt kết nối, đóng cơ sở dữ liệu (Windows khóa tệp đang mở)
        self.may.shutdown()
        self.may.server_close()
        time.sleep(1)
        from vanphong import loi, p_ket_noi, p_lap_doi, p_them
        cd_mod.THU_MUC_DU_LIEU = loi.THU_MUC_DU_LIEU = p_ket_noi.DL_APP = p_them.DL_APP = p_lap_doi.DL_APP = self._cu
        self._tam.cleanup()

    def _tra_quyen(self):
        while self.tu_tra_loi_quyen:
            time.sleep(0.1)
            if not self.vp.db:
                continue
            for t in list(self.vp.the_tam):
                if t["loai"] in ("quyen", "duyet_ke_hoach") and self.tu_tra_loi_quyen != "tay":
                    self.vp.xu_ly("tra_loi_the", {"id": t["id"], "chon": "cho_phep"})

    def lenh(self, _lenh, **d):
        kq = self.vp.xu_ly(_lenh, d)
        self.assertTrue(kq.get("ok"), kq)
        return kq

    def cho(self, dk, giay=40, mo_ta=""):
        het = time.time() + giay
        while time.time() < het:
            kq = dk()
            if kq:
                return kq
            time.sleep(0.15)
        self.fail(f"Hết giờ chờ: {mo_ta}\nTin: " + "\n".join(f"{t['nguoi']}→{t['den']}: {t['noi_dung'][:200]}"
                                                              for t in self.vp.db.nhieu("SELECT * FROM tin ORDER BY id")))

    def the(self, loai, **dk):
        return next((t for t in self.vp.ds_the() if t["loai"] == loai and all(t.get(k) == v for k, v in dk.items())), None)

    def giao(self, nguoi="laptrinh1", pham_vi=("tinh_toan.py",), tieu_de="Thêm hàm chia", **them):
        ts = {"nguoi": nguoi, "tieu_de": tieu_de, "muc_tieu": "Thêm chia(a, b)", "tieu_chi_xong": ["có hàm chia"],
              "pham_vi": list(pham_vi), **them}
        self.lenh("gui_tin", den="truong_nhom", noi_dung="#GỌI giao_viec " + json.dumps(ts, ensure_ascii=False))

    def viec(self, ma):
        return self.vp.viec(ma)


class LuongChinh(NenLuong):
    def test_tu_giao_viec_toi_dua_vao_du_an_chinh(self):
        self.assertEqual([t["ma"] for t in self.vp.ds_tv()], ["truong_nhom", "laptrinh1"])
        self.giao()
        gop = self.cho(lambda: self.the("gop", viec=1), mo_ta="thẻ gộp")
        v = self.viec(1)
        self.assertEqual(v["trang_thai"], "cho_duyet")
        self.assertTrue(v["cong"]["dat"])
        self.assertIn(".van-phong-ai", v["thu_muc"])
        self.assertEqual(v["nhanh"], "vp/viec-1")
        # dự án chính chưa đổi trước khi bấm
        self.assertNotIn("agy giả", (self.da / "tinh_toan.py").read_text("utf-8"))
        self.assertEqual([x["ten"] for x in gop["tep"]], ["tinh_toan.py"])
        self.lenh("tra_loi_the", id=gop["id"], chon="dua_vao")
        self.cho(lambda: self.viec(1)["trang_thai"] == "xong", mo_ta="việc xong")
        self.assertIn("agy giả", (self.da / "tinh_toan.py").read_text("utf-8"))
        self.assertFalse(Path(v["thu_muc"]).exists(), "worktree đã dọn")
        self.assertEqual(git(self.da, "status", "--porcelain").stdout.strip(), "")
        loai = [t["loai"] for t in self.vp.db.nhieu("SELECT loai FROM tin WHERE ma_viec=1")]
        for x in ("giao_viec", "bao_cao", "duyet"):
            self.assertIn(x, loai)

    def test_pham_vi_chong_nhau_bi_tu_choi(self):
        os.environ["GIA_TN"] = "cho"  # trưởng nhóm không tự duyệt
        self.giao()
        self.cho(lambda: self.viec(1), mo_ta="việc 1")
        self.lenh("gui_tin", den="truong_nhom", noi_dung="#GỌI giao_viec " + json.dumps(
            {"nguoi": "laptrinh1", "tieu_de": "x", "muc_tieu": "x", "tieu_chi_xong": [], "pham_vi": ["*.py"]}))
        self.cho(lambda: any("chồng" in t["noi_dung"] for t in self.vp.db.nhieu("SELECT noi_dung FROM tin")), mo_ta="báo chồng")
        self.assertIsNone(self.viec(2))

    def test_cong_tra_lai_khi_sua_ngoai_pham_vi(self):
        os.environ["GIA_NGOAI"] = "1"
        self.giao()
        self.cho(lambda: self.viec(1) and self.viec(1)["so_tra_lai"] >= 1, mo_ta="bị trả lại")
        tl = self.vp.db.mot("SELECT noi_dung FROM tin WHERE loai='tra_lai'")
        self.assertIn("ngoai_pham_vi.txt", tl["noi_dung"])
        from vanphong import kien_thuc
        self.assertTrue(any("phạm vi" in b["quy_tac"] for b in kien_thuc.ds_bai_hoc(str(self.da))), "bài học tầng 1")
        gop = self.cho(lambda: self.the("gop", viec=1), mo_ta="sửa lại rồi qua cổng")
        self.assertEqual([x["ten"] for x in gop["tep"]], ["tinh_toan.py"])

    def test_nhan_vien_hoi_truong_nhom(self):
        os.environ["GIA_HOI"] = "1"
        self.giao()
        self.cho(lambda: self.vp.db.mot("SELECT id FROM tin WHERE loai='hoi'"), mo_ta="câu hỏi")
        self.cho(lambda: self.vp.db.mot("SELECT id FROM tin WHERE loai='tra_loi'"), mo_ta="trả lời")
        self.cho(lambda: self.the("gop", viec=1), mo_ta="làm xong sau khi được trả lời")

    def test_nhan_vien_claude_tu_sua_tep_trong_pham_vi(self):
        self.lenh("them_thanh_vien", ten="Kiểm thử 1", vai="Kiểm thử", ai="claude")
        self.tu_tra_loi_quyen = "tay"
        self.giao(nguoi="kiemthu1", pham_vi=["test_tinh_toan.py"], tieu_de="Viết test")
        self.cho(lambda: self.the("gop", viec=1) or self.the("quyen"), mo_ta="gộp")
        self.assertIsNone(self.the("quyen"), "không phải bấm cho phép")

    def test_claude_sua_ngoai_thu_muc_va_git_doi_kho_bi_tu_choi_tu_dong(self):
        kn = type("K", (), {})()
        kn.ma_tv, kn.ma_viec, kn.cwd, kn.khoa = "laptrinh1", 0, str(self.da), "x"
        self.vp.db.them("viec", {"tieu_de": "t", "trang_thai": "dang_lam", "pham_vi": ["a.py"], "nguoi": "laptrinh1",
                                 "luc_tao": 1, "luc_cap_nhat": 1, "thu_muc": str(self.da / ".van-phong-ai/viec/1")})
        kn.ma_viec = 1
        kn.cwd = str(self.da / ".van-phong-ai" / "viec" / "1")
        q = self.vp._quyet_quyen
        self.assertEqual(q(kn, {"loai": "claude", "ten": "Write", "dau_vao": {"file_path": str(self.da / "a.py")}})[0], "tu_choi")
        self.assertEqual(q(kn, {"loai": "claude", "ten": "Write", "dau_vao": {"file_path": "b.py"}})[0], "tu_choi")
        for lenh in ("git commit -m x", "git checkout main", "git -C . merge vp/x", "git branch -D a", "git push"):
            self.assertEqual(q(kn, {"loai": "claude", "ten": "Bash", "dau_vao": {"command": lenh}})[0], "tu_choi", lenh)
        tn = type("K", (), {})()
        tn.ma_tv, tn.ma_viec, tn.cwd, tn.khoa = "truong_nhom", 0, str(self.da), "y"
        dap, ly = q(tn, {"loai": "claude", "ten": "Edit", "dau_vao": {"file_path": str(self.da / "a.py")}})
        self.assertEqual(dap, "tu_choi")
        self.assertIn("chưa được sửa code", ly)
        self.assertEqual(q(tn, {"loai": "claude", "ten": "mcp__vanphong__giao_viec", "dau_vao": {}})[0], "cho_phep")
        # agy 1.5.31: xin quyền khi sửa tệp và khi gọi công cụ MCP
        mcp = {"loai": "acp", "kind": "execute", "tc": {"name": "call_mcp_tool", "rawInput": {"ServerName": "vanphong", "ToolName": "bao_cao_xong"}}}
        self.assertEqual(q(kn, mcp)[0], "cho_phep")
        mcp["tc"]["rawInput"]["ServerName"] = "la"
        self.assertEqual(q(kn, mcp)[0], "tu_choi")
        ngoai = {"loai": "acp", "kind": "edit", "tc": {"locations": [{"path": str(self.da / "a.py")}]}}
        self.assertEqual(q(kn, ngoai)[0], "tu_choi", "sửa ở dự án chính")
        sai_pv = {"loai": "acp", "kind": "edit", "tc": {"locations": [{"path": kn.cwd + "/b.py"}]}}
        self.assertEqual(q(kn, sai_pv)[0], "tu_choi", "ngoài phạm vi")
        dung = {"loai": "acp", "kind": "edit", "tc": {"locations": [{"path": kn.cwd + "/a.py"}]}}
        self.assertEqual(q(kn, dung)[0], "cho_phep")

    def test_xung_dot_khi_gop_tra_cho_nhan_vien(self):
        self.giao()
        gop = self.cho(lambda: self.the("gop", viec=1), mo_ta="thẻ gộp")
        # ai đó sửa dự án chính đúng tệp đó
        (self.da / "tinh_toan.py").write_text("def cong(a, b):\n    return b + a\n# sửa tay\n", "utf-8")
        git(self.da, "commit", "-qam", "sửa tay")
        self.lenh("tra_loi_the", id=gop["id"], chon="dua_vao")
        self.cho(lambda: self.vp.db.mot("SELECT id FROM tin WHERE noi_dung LIKE '%xung đột%'"), mo_ta="báo xung đột")
        self.assertEqual(git(self.da, "status", "--porcelain").stdout.strip(), "", "dự án chính không bị để dở")
        gop2 = self.cho(lambda: self.the("gop", viec=1), mo_ta="đề xuất gộp lại sau khi sửa xung đột")
        self.lenh("tra_loi_the", id=gop2["id"], chon="dua_vao")
        self.cho(lambda: self.viec(1)["trang_thai"] == "xong", mo_ta="xong")
        nd = (self.da / "tinh_toan.py").read_text("utf-8")
        self.assertNotIn("<<<<<<<", nd)
        self.assertIn("sửa tay", nd)

    def test_kiem_tren_nhanh_chinh_hong_thi_hoan_tac(self):
        self.lenh("du_an_cai_dat", lenh_kiem={"test": f'"{sys.executable}" -c "import os,sys; sys.exit(1 if os.path.exists(\'khoa.txt\') else 0)"',
                                              "kiem_loi": ""})
        self.giao()
        gop = self.cho(lambda: self.the("gop", viec=1), mo_ta="thẻ gộp")
        (self.da / "khoa.txt").write_text("x", "utf-8")
        git(self.da, "add", "khoa.txt")
        git(self.da, "commit", "-qm", "khóa")
        self.lenh("tra_loi_the", id=gop["id"], chon="dua_vao")
        self.cho(lambda: self.vp.db.mot("SELECT id FROM tin WHERE noi_dung LIKE '%hoàn tác%'"), mo_ta="hoàn tác")
        self.assertNotIn("agy giả", (self.da / "tinh_toan.py").read_text("utf-8"))
        self.assertIn("Revert", git(self.da, "log", "-1", "--format=%s").stdout)
        self.cho(lambda: self.viec(1)["so_tra_lai"] == 1, mo_ta="trả lại việc")  # app báo tin trước, trả lại sau

    def test_giai_doan_sau_chi_mo_khi_giai_doan_truoc_xong(self):
        os.environ["GIA_TN"] = "cho"
        self.lenh("them_thanh_vien", ten="Lập trình 2", vai="Lập trình", ai="antigravity")
        self.giao(giai_doan=1)
        self.cho(lambda: self.viec(1), mo_ta="việc 1")
        self.giao(nguoi="laptrinh2", pham_vi=["giao_dien.py"], tieu_de="Giao diện", giai_doan=2)
        self.cho(lambda: self.viec(2), mo_ta="việc 2")
        time.sleep(1.5)
        self.assertEqual(self.viec(2)["trang_thai"], "cho_lam")
        v2 = next(x for x in self.vp.xem_viec() if x["ma"] == 2)
        self.assertIn("giai đoạn 1", v2["chua_mo"])

    def test_chi_doi_dung_viec_can_ket_qua(self):
        self.lenh("them_thanh_vien", ten="Lập trình 2", vai="Lập trình", ai="antigravity")
        tao = lambda nguoi, tep, gd, doi=(): self.vp.tao_viec(nguoi, tep, "x", [], [tep], gd, list(doi))
        ly_do = lambda ma: self.vp._ly_do_chua_mo(self.viec(ma), self.vp.db.nhieu("SELECT * FROM viec"))
        a, b = tao("laptrinh1", "a.py", 1), tao("laptrinh2", "b.py", 1)
        c, d = tao("laptrinh1", "c.py", 2, [a]), tao("laptrinh2", "d.py", 2)
        self.assertEqual((ly_do(c), ly_do(d)), (f"chờ #{a}", "chờ giai đoạn 1 xong"))
        self.vp.db.sua("viec", "ma", a, {"trang_thai": "xong"})
        self.assertEqual((ly_do(c), ly_do(d)), ("", "chờ giai đoạn 1 xong"), "#b chưa xong nhưng việc c không cần nó")

    def test_phan_viec_truoc_cho_ca_tep_lam_tuan_tu(self):
        tao = lambda tep, gd=1, doi=(): self.vp.tao_viec("laptrinh1", tep, "x", [], [tep], gd, list(doi))
        a = tao("a.py")
        tao("a.py", doi=[tao("a.py", doi=[a])])  # nối đuôi nhau, không bao giờ sửa cùng lúc
        tao("a.py", gd=2)  # không khai gì thì đợi cả giai đoạn 1
        with self.assertRaisesRegex(Exception, "chồng"):
            tao("a.py", gd=2, doi=[a])  # chỉ đợi a nên có thể chạy cùng lúc với việc thứ ba

    def test_nhac_truong_nhom_ai_con_trong_viec(self):
        self.lenh("them_thanh_vien", ten="Lập trình 2", vai="Lập trình", ai="antigravity")
        self.vp.phan_viec = lambda: None
        ts = {"nguoi": "laptrinh1", "tieu_de": "A", "muc_tieu": "x", "tieu_chi_xong": ["x"], "pham_vi": ["a.py"]}
        kq = self.vp.cc_giao_viec(None, self.vp.truong_nhom(), ts)
        self.assertIn("laptrinh2", kq)
        kq = self.vp.cc_giao_viec(None, self.vp.truong_nhom(), {**ts, "nguoi": "laptrinh2", "pham_vi": ["b.py"]})
        self.assertNotIn("chưa có việc", kq)

    def test_bao_viec_bi_anh_huong(self):
        os.environ["GIA_TN"] = "cho"
        self.lenh("them_thanh_vien", ten="Lập trình 2", vai="Lập trình", ai="antigravity")
        self.giao()
        self.giao(nguoi="laptrinh2", pham_vi=["giao_dien.py"], tieu_de="Giao diện")
        self.cho(lambda: self.viec(2) and self.viec(2)["trang_thai"] == "cho_duyet" and self.viec(1)["trang_thai"] == "cho_duyet",
                 mo_ta="cả hai chờ duyệt")
        self.vp.db.sua("viec", "ma", 2, {"tep_doc": ["tinh_toan.py"]})
        self.vp.de_xuat_gop(1, "ok", [])
        gop = self.the("gop", viec=1)
        self.lenh("tra_loi_the", id=gop["id"], chon="dua_vao")
        self.cho(lambda: self.viec(1)["trang_thai"] == "xong", mo_ta="việc 1 xong")
        self.cho(lambda: self.vp.db.mot("SELECT id FROM tin WHERE ma_viec=2 AND noi_dung LIKE '%cũng đụng%'"), mo_ta="báo ảnh hưởng")
        self.assertTrue(any("việc #2" in x for x in self.vp.xem_nhac("tn")))
        tep = Path(self.viec(2)["thu_muc"]) / "tinh_toan.py"
        self.cho(lambda: "agy giả, việc 1" in tep.read_text("utf-8"), mo_ta="đã cập nhật nhánh")

    def test_giao_thang_cho_nhan_vien(self):
        self.lenh("gui_tin", den="laptrinh1", noi_dung="Sửa giúp tệp ghi chú")
        gop = self.cho(lambda: self.the("gop", viec=1), mo_ta="việc giao thẳng chờ gộp")
        self.assertTrue(gop["giao_thang"])
        self.assertTrue(any("giao thẳng" in x for x in self.vp.xem_nhac("tn")))
        self.assertIsNone(self.vp.db.mot("SELECT ma FROM luot WHERE thanh_vien='truong_nhom'"), "trưởng nhóm không bị gọi")

    def test_viec_khong_doi_tep_van_nhan_du_cau_tra_loi(self):
        self.lenh("sua_thanh_vien", ma="laptrinh1", ai="claude")
        self.lenh("gui_tin", den="laptrinh1", noi_dung='#GỌI bao_cao_xong {"tom_tat": "Có 1 hàm"}\n#NGỦ 1.5')
        self.cho(lambda: self.viec(1) and self.viec(1)["trang_thai"] == "xong", mo_ta="việc xong")
        l = self.vp.db.mot("SELECT * FROM luot WHERE ma_viec=1")
        self.assertEqual(l["trang_thai"], "xong")
        self.assertGreater(l["token"], 0)
        self.cho(lambda: self.vp.db.mot("SELECT id FROM tin WHERE nguoi='laptrinh1' AND den='nguoi_dung'"), mo_ta="câu trả lời cuối")

    def test_huy_viec_giua_luot_khong_de_luot_treo(self):
        os.environ["GIA_CHAM"] = "20"
        self.lenh("sua_thanh_vien", ma="laptrinh1", ai="claude")
        self.lenh("gui_tin", den="laptrinh1", noi_dung="Sửa giúp tệp ghi chú")
        self.cho(lambda: self.vp.kn_dang_chay("laptrinh1"), mo_ta="đang chạy")
        time.sleep(1)
        self.lenh("huy_viec", ma=1)
        self.assertEqual(self.vp.db.mot("SELECT trang_thai FROM luot WHERE ma_viec=1")["trang_thai"], "dung")
        self.assertEqual(self.viec(1)["trang_thai"], "huy")

    def test_mo_lai_app_con_tin_cho_hien_the(self):
        self.vp.db.them("hang_doi", {"thanh_vien": "truong_nhom", "ma_viec": 0, "noi_dung": "chào", "tu_nguoi_dung": 1,
                                     "luc": time.time()})
        self.lenh("mo_du_an", duong_dan=str(self.da))
        t = self.the("tam_dung", ly_do="khoi_dong")
        self.assertIn("1 tin chưa gửi", t["chu"])
        time.sleep(0.6)
        self.assertIsNone(self.vp.db.mot("SELECT ma FROM luot"), "không tự gửi")
        self.lenh("tra_loi_the", id=t["id"], chon="tiep")
        self.cho(lambda: self.vp.db.mot("SELECT id FROM tin WHERE nguoi='truong_nhom'"), mo_ta="gửi tiếp")

    def test_ke_hoach_va_het_luot(self):
        del self.vp.ke_hoach_da_duyet
        self.tu_tra_loi_quyen = "tay"
        self.lenh("gui_tin", den="truong_nhom", noi_dung="#KẾ_HOẠCH 1. Làm A\n#GIỚI_HẠN allowed_warning")
        q = self.cho(lambda: self.the("duyet_ke_hoach"), mo_ta="thẻ duyệt kế hoạch")
        self.assertIn("Làm A", q["chi_tiet"])
        self.lenh("tra_loi_the", id=q["id"], chon="cho_phep")
        self.cho(lambda: self.the("het_luot", ai="claude"), mo_ta="thẻ hết lượt")
        d = next(x for x in self.vp.xem_doi() if x["ma"] == "truong_nhom")
        self.assertEqual(d["luot"]["muc"], "vang")
        self.assertIn("85%", d["luot"]["chu"])

    def test_hien_ca_luot_5_gio_va_tuan(self):
        from vanphong.luot_dung import tu_agy_usage, tu_codex, tu_su_kien_claude
        sau = int(time.time()) + 3600
        iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(sau))
        mau = {
            "claude:": tu_su_kien_claude({"status": "allowed", "unifiedWindows": {
                "seven_day": {"utilization": 0.73, "resetsAt": sau}, "five_hour": {"utilization": 0.39, "resetsAt": sau}}}),
            "antigravity": tu_agy_usage(f"Gemini\tWeekly Limit Remaining\t62%\t{iso}\nGemini\tFive Hour Limit Remaining\t98%\t{iso}\n"
                                        "Claude and GPT models\tWeekly Limit Remaining\t9%\t\n")["antigravity"],
            "codex": tu_codex({"primary": {"usedPercent": 5, "windowDurationMins": 300, "resetsAt": sau},
                               "secondary": {"usedPercent": 40, "windowDurationMins": 10080, "resetsAt": sau}})}
        for (khoa, d), (nam, tuan) in zip(mau.items(), ((39, 73), (2, 38), (5, 40))):
            with self.subTest(khoa=khoa):
                self.vp.so_luot.dat(khoa, d)
                l = self.vp.luot_cua(khoa.rstrip(":"))
                self.assertEqual([(c["ten"], c["dung"]) for c in l["cua_so"]], [("5 giờ", nam), ("tuần", tuan)])
                self.assertTrue(all(c["gio"] for c in l["cua_so"]))
                self.assertAlmostEqual(l["luc"], time.time(), delta=5)
        # đã qua giờ mở lại: không hiện phần trăm cũ như số hiện tại
        self.vp.so_luot.dat("codex", tu_codex({"primary": {"usedPercent": 60, "windowDurationMins": 300, "resetsAt": sau - 7200}}))
        self.assertEqual([c["dung"] for c in self.vp.luot_cua("codex")["cua_so"]], [None])
        # số lưu từ bản cũ chưa có từng cửa sổ
        self.vp.so_luot.dat("codex", {"muc": "xanh", "chu": "Đã dùng 73% lượt tuần, mở lại lúc 00:00", "dung": 73, "mo_lai": sau})
        self.assertEqual([(c["ten"], c["dung"]) for c in self.vp.luot_cua("codex")["cua_so"]], [("tuần", 73)])

    def test_lam_moi_luot_agy(self):
        self.lenh("sua_thanh_vien", ma="laptrinh1", ai="antigravity")
        self.assertTrue(self.lenh("xem_han_muc", ma="laptrinh1")["cap_nhat"])
        self.assertEqual(self.vp.so_luot.lay("antigravity")["dung"], 42)
        self.vp.cd.du_lieu["lenh_ai"]["antigravity"] = [sys.executable, "-c", "raise SystemExit(1)"]
        self.assertFalse(self.lenh("xem_han_muc", ma="laptrinh1")["cap_nhat"])

    def test_tu_lam_moi_han_muc(self):
        """Người dùng dùng AI ở ngoài app thì số trong app vẫn đổi theo, nhưng không hỏi dồn dập."""
        self.lenh("sua_thanh_vien", ma="laptrinh1", ai="antigravity")
        lan = []
        self.vp._hoi_agy_usage, self.vp._hoi_claude_usage = lambda: lan.append("agy"), lambda: lan.append("claude")
        self.vp._luc_hoi.clear()
        for _ in range(3):
            self.lenh("lam_moi_han_muc")
        self.cho(lambda: len(lan) >= 2, mo_ta="đã hỏi")
        time.sleep(.3)
        self.assertEqual(sorted(lan), ["agy", "claude"])
        self.vp._luc_hoi = {k: v - 60 for k, v in self.vp._luc_hoi.items()}
        self.lenh("lam_moi_han_muc")
        self.cho(lambda: len(lan) == 4, mo_ta="một phút sau hỏi lại")

    def test_xem_han_muc_claude(self):
        self.assertEqual(self.lenh("xem_han_muc", ma="truong_nhom")["phan"], [])  # chưa kết nối: chỉ có hạn mức
        l = self.vp.luot_cua("claude")
        self.assertEqual((l["goi"], [(c["ten"], c["dung"], c["dai"]) for c in l["cua_so"]]),
                         ("Pro", [("5 giờ", 58, 18000), ("tuần", 76, 604800)]))
        self.lenh("gui_tin", den="truong_nhom", noi_dung="chào")
        self.cho(lambda: self.vp.ngu_canh.get("truong_nhom"), mo_ta="xong lượt")
        self.assertEqual(self.lenh("xem_han_muc", ma="truong_nhom")["phan"],
                         [{"ten": "Tin nhắn", "so": 9000}, {"ten": "Lời dặn của app và hệ thống", "so": 2400}])

    def test_mo_du_an_hoi_lai_so_het_han(self):
        cu = {"muc": "xanh", "chu": "", "mo_lai": 0, "dung": 64,
              "cua_so": [{"ten": "5 giờ", "dung": 64, "mo_lai": time.time() - 60}]}
        self.vp.so_luot.dat("claude:", cu)
        self.lenh("mo_du_an", duong_dan=self.vp.du_an["duong_dan"])
        self.cho(lambda: [c["dung"] for c in self.vp.luot_cua("claude")["cua_so"]] == [58, 76], mo_ta="số mới của Claude")
        self.assertFalse(self.vp.luot_cua("antigravity")["cua_so"])  # chưa từng có số thì không tự hỏi

    def test_claude_usage_giu_mau(self):
        from vanphong.luot_dung import tu_claude_usage
        def muc(dung, cu): return tu_claude_usage({"rate_limits": {"five_hour": {"utilization": dung}}}, {"trang_thai": cu})["muc"]
        self.assertEqual([muc(76, "allowed_warning"), muc(76, "allowed"), muc(95, "allowed"), muc(100, "allowed"), muc(10, "rejected")],
                         ["vang", "xanh", "vang", "do", "xanh"])
        self.assertEqual(tu_claude_usage({}, {})["muc"], "xam")
        d = tu_claude_usage({"rate_limits": {"five_hour": {"utilization": 100, "utilization_precise": 99.1,
                                                          "resets_at": "2099-12-15T18:39:59.912+00:00"}}}, {})
        self.assertEqual((d["muc"], d["dung"], d["mo_lai"] % 60), ("vang", 99, 0))

    def test_dung_va_ket_noi_lai(self):
        os.environ["GIA_CHAM"] = "20"
        self.lenh("gui_tin", den="truong_nhom", noi_dung="làm chậm")
        self.cho(lambda: self.vp.kn_dang_chay("truong_nhom"), mo_ta="đang chạy")
        self.lenh("dung", ma="truong_nhom")
        self.cho(lambda: not self.vp.kn_dang_chay("truong_nhom"), mo_ta="đã dừng")
        os.environ.pop("GIA_CHAM")
        kq = self.lenh("ket_noi_lai", ma="truong_nhom")
        self.assertFalse(kq.get("can_xac_nhan"))


class Codex(NenLuong):
    def setUp(self):
        super().setUp()
        self.lenh("sua_thanh_vien", ma="laptrinh1", ai="codex")

    def test_giao_viec_toi_gop(self):
        self.giao()
        self.cho(lambda: self.the("gop", viec=1), mo_ta="thẻ gộp")
        l = self.cho(lambda: self.vp.db.mot("SELECT * FROM luot WHERE ma_viec=1 AND trang_thai='xong'"), mo_ta="lượt xong")
        self.assertEqual(l["token"], 2 * 9000)
        self.assertEqual(self.vp.db.mot("SELECT tong_token FROM phien WHERE thanh_vien='laptrinh1'")["tong_token"], 9500)
        self.assertNotIn("Để mình làm", l["tom_tat"], "chỉ lấy câu trả lời cuối")
        self.assertEqual(self.vp.so_luot.lay("codex")["dung"], 1)
        self.assertIn("30 ngày", self.vp.so_luot.lay("codex")["chu"])

    def test_xin_quyen(self):
        self.tu_tra_loi_quyen = "tay"
        ngoai = self.goc / "ngoai.txt"
        self.lenh("gui_tin", den="laptrinh1", noi_dung=f"#LỆNH taskkill /im ngoai\n#LỆNH git push\n#SỬA {ngoai} x")
        the = self.cho(lambda: self.the("quyen"), mo_ta="thẻ xin quyền")
        self.assertIn("taskkill /im ngoai", the["chi_tiet"])
        self.assertIn("Cần ra ngoài", the["chi_tiet"])
        self.tu_tra_loi_quyen = True  # lời nhắn nằm hai lần trong phiếu việc nên còn thẻ thứ hai
        l = self.cho(lambda: self.vp.db.mot("SELECT * FROM luot WHERE thanh_vien='laptrinh1' AND trang_thai='xong'"), mo_ta="lượt xong")
        self.assertIn("Đã chạy taskkill /im ngoai", l["tom_tat"])
        self.assertIn("Bị từ chối git push", l["tom_tat"])
        self.assertIn("Sửa: decline", l["tom_tat"])
        self.assertFalse(ngoai.exists())

    def test_dung_luot_roi_mo_lai_phien(self):
        self.lenh("sua_thanh_vien", ma="truong_nhom", ai="codex")
        self.lenh("gui_tin", den="truong_nhom", noi_dung="#NGỦ 30")
        self.cho(lambda: self.vp.kn_dang_chay("truong_nhom"), mo_ta="đang chạy")
        self.lenh("dung", ma="truong_nhom")
        self.cho(lambda: self.vp.db.mot("SELECT ma FROM luot WHERE trang_thai='dung'"), giay=10, mo_ta="đã dừng")
        ma = self.vp.db.mot("SELECT ma_phien FROM phien WHERE thanh_vien='truong_nhom'")["ma_phien"]
        self.vp.dong_ket_noi_tv("truong_nhom")
        self.lenh("gui_tin", den="truong_nhom", noi_dung="chào")
        self.cho(lambda: self.vp.db.mot("SELECT ma FROM luot WHERE trang_thai='xong'"), mo_ta="trả lời")
        self.assertEqual(self.vp.db.mot("SELECT ma_phien FROM phien WHERE thanh_vien='truong_nhom'")["ma_phien"], ma)

    def test_het_luot(self):
        self.lenh("gui_tin", den="laptrinh1", noi_dung="#LỖI You have hit your limit")
        self.cho(lambda: self.the("het_luot", ai="codex"), mo_ta="thẻ hết lượt")


class BuocBayToiMuoi(NenLuong):
    def test_ra_soat_doc_lap_khac_hang(self):
        os.environ["GIA_TN"] = "cho"
        self.giao()
        self.cho(lambda: self.viec(1) and self.viec(1)["trang_thai"] == "cho_duyet" and self.viec(1)["cong"], mo_ta="chờ duyệt")
        self.vp.de_xuat_gop(1, "ok", [])
        gop = self.the("gop", viec=1)
        self.lenh("tra_loi_the", id=gop["id"], chon="ra_soat")
        self.cho(lambda: self.vp.db.mot("SELECT id FROM tin WHERE noi_dung LIKE 'Người rà độc lập (Claude) nhận xét%'"),
                 mo_ta="nhận xét của người rà")
        self.assertEqual(self.the("gop", viec=1)["ra_soat"], "xong")
        self.cho(lambda: self.vp.db.mot("SELECT ma FROM luot WHERE thanh_vien='truong_nhom' AND tom_tat LIKE '%Người rà%' "
                                        "OR thanh_vien='truong_nhom'"), mo_ta="trưởng nhóm nhận nhận xét")

    def test_tu_nang_cap_chi_ap_dung_khi_tot_hon(self):
        from vanphong import kien_thuc
        kien_thuc.ghi_bai_hoc(str(self.da), "chung", "Sửa ngoài phạm vi", "", "Chỉ sửa trong phạm vi")
        for i in range(2):
            kien_thuc.ghi_bai_thu(str(self.da), {"ten": f"Bài {i}", "muc_tieu": "Tạo tệp ket_qua.txt", "pham_vi": ["ket_qua.txt"],
                                                 "lenh_kiem": f'"{sys.executable}" -c "import os,sys; sys.exit(0 if os.path.exists(\'ket_qua.txt\') else 1)"'})
        kq = self.lenh("nang_cap")
        self.assertTrue(kq["can_xac_nhan"])
        self.assertIn("5 lượt", kq["chu"])
        self.lenh("nang_cap", xac_nhan=True)
        the = self.cho(lambda: self.the("nang_cap"), giay=90, mo_ta="thẻ đề xuất nâng cấp")
        self.assertEqual((the["diem_cu"], the["diem_moi"]), (0, 2))
        self.assertFalse(list((self.da / ".van-phong-ai" / "thu").glob("*/*")), "thư mục thử đã dọn")
        self.lenh("tra_loi_the", id=the["id"], chon="ap_dung")
        self.assertIn("QUY TẮC MỚI", kien_thuc.loi_dan_them(str(self.da))["nhan_vien"])
        self.assertEqual(len(kien_thuc.lich_su_nang_cap(str(self.da))), 2)

    def test_bo_nho_va_bai_hoc_kem_vao_giao_viec(self):
        from vanphong import kien_thuc
        kien_thuc.ghi_bai_hoc(str(self.da), "tinh-toan", "Quên chia cho 0", "", "Luôn kiểm tra chia cho 0", pham_vi=["tinh_toan.py"])
        self.lenh("gui_tin", den="truong_nhom", noi_dung='#GỌI ghi_bo_nho {"pham_vi": "chung", "tep": "Quy ước", "mo_ta": "quy ước đặt tên", "noi_dung": "snake_case"}')
        self.cho(lambda: (self.da / ".van-phong-ai/bo-nho/chung/quy-uoc.md").exists(), mo_ta="ghi bộ nhớ")
        self.giao(linh_vuc="tinh-toan")
        self.cho(lambda: self.viec(1) and self.viec(1)["trang_thai"] != "cho_lam", mo_ta="nhận việc")
        v = self.viec(1)
        brief = self.vp.brief_viec(v)
        self.assertIn("Luôn kiểm tra chia cho 0", brief)
        from vanphong import loi_dan
        ld = loi_dan.loi_dan_nhan_vien(str(self.da), self.vp.tv("laptrinh1"), self.vp.ds_tv(), True)
        self.assertIn("quy-uoc.md: quy ước đặt tên", ld)
        self.assertIn("<<<VANPHONG", ld)
        kt = self.lenh("kien_thuc")
        self.assertEqual(kt["bo_nho"][0]["noi_dung"].strip(), "snake_case")

    def test_tai_khoan_va_ky_nang(self):
        kq = self.lenh("tai_khoan")
        self.assertTrue(kq["claude"][0]["da_dang_nhap"])
        self.assertIn("ban@vi-du.vn", kq["claude"][0]["mo_ta"])
        kn = self.lenh("ky_nang")
        self.assertLessEqual({"hoi-truoc-lam-sau", "ra-soat-git-diff"}, {k["ten"] for k in kn["kho"]})
        self.lenh("sua_thanh_vien", ma="laptrinh1", ky_nang=["ra-soat-git-diff"])
        from vanphong import loi_dan
        ld = loi_dan.loi_dan_nhan_vien(str(self.da), self.vp.tv("laptrinh1"), self.vp.ds_tv(), False)
        self.assertIn("- ra-soat-git-diff: ", ld)
        self.assertNotIn("Đọc lại mục tiêu", ld, "chỉ nạp mục lục")


class PhienVaBanGiao(NenLuong):
    def test_luot_loi_thi_ghi_chu_gui_lai(self):
        self.vp.them_nhac("tn", "Việc #9 đã xong")
        self.lenh("gui_tin", den="truong_nhom", noi_dung="#LỖI máy chủ bận")
        self.cho(lambda: self.vp.db.mot("SELECT ma FROM luot WHERE trang_thai='loi'"), mo_ta="lượt lỗi")
        self.cho(lambda: not self.vp.kn_dang_chay("truong_nhom"), mo_ta="xong lượt")
        self.assertEqual(self.vp.xem_nhac("tn"), ["Việc #9 đã xong"])
        self.vp.db.chay("DELETE FROM hang_doi")
        self.lenh("gui_tin", den="truong_nhom", noi_dung="#NGỦ 1.5")
        self.cho(lambda: self.vp.kn_dang_chay("truong_nhom"), mo_ta="đang chạy")
        self.vp.them_nhac("tn", "Ghi chú tới giữa lượt")
        self.cho(lambda: self.vp.xem_nhac("tn") == ["Ghi chú tới giữa lượt"], mo_ta="chỉ bỏ ghi chú đã gửi")

    def test_dong_du_an_cho_gop_xong(self):
        from vanphong import git_viec
        self.giao()
        gop = self.cho(lambda: self.the("gop", viec=1), mo_ta="thẻ gộp")
        self.cho(lambda: not self.vp.kn_dang_chay("truong_nhom"), mo_ta="trưởng nhóm xong lượt")
        that = git_viec.gop

        def gop_cham(*a):
            time.sleep(1.5)
            return that(*a)
        git_viec.gop = gop_cham
        self.addCleanup(setattr, git_viec, "gop", that)
        self.lenh("tra_loi_the", id=gop["id"], chon="dua_vao")
        self.lenh("mo_du_an", duong_dan=str(self.da))  # đóng rồi mở lại ngay khi đang gộp
        self.assertEqual(self.viec(1)["trang_thai"], "xong")
        self.assertIn("agy giả", (self.da / "tinh_toan.py").read_text("utf-8"))

    def test_ghi_chu_con_nguyen_sau_khi_mo_lai_app(self):
        self.giao()
        gop = self.cho(lambda: self.the("gop", viec=1), mo_ta="thẻ gộp")
        self.cho(lambda: not self.vp.kn_dang_chay("truong_nhom"), mo_ta="trưởng nhóm xong lượt")
        self.vp.ke_hoach_da_duyet = lambda: False  # hết kế hoạch thì app không gọi trưởng nhóm dậy, ghi chú nằm chờ
        self.lenh("tra_loi_the", id=gop["id"], chon="dua_vao")
        self.cho(lambda: self.viec(1)["trang_thai"] == "xong", mo_ta="việc xong")
        self.cho(lambda: any("đã vào dự án chính" in x for x in self.vp.xem_nhac("tn")), mo_ta="ghi chú")
        self.cho(lambda: not any("_gop" in t.name for t in threading.enumerate()), mo_ta="gộp xong hẳn")
        self.vp.them_nhac(7, "Nhánh vừa được cập nhật")
        self.lenh("mo_du_an", duong_dan=str(self.da))  # đóng rồi mở lại cơ sở dữ liệu như khi mở lại app
        self.assertEqual(self.vp.xem_nhac(7), ["Nhánh vừa được cập nhật"])
        self.lenh("gui_tin", den="truong_nhom", noi_dung="xong chưa")
        self.cho(lambda: not self.vp.xem_nhac("tn"), mo_ta="ghi chú đã gửi")
        nk = self.da / ".van-phong-ai" / "luot"
        self.cho(lambda: any("Cập nhật từ app" in f.read_text("utf-8") and "đã vào dự án chính" in f.read_text("utf-8")
                             for f in nk.rglob("truong_nhom-*.jsonl")), mo_ta="trưởng nhóm nhận ghi chú")

    def test_the_quyen_agy_hien_tham_so_va_luon_chi_cho_dung_lenh_do(self):
        from types import SimpleNamespace
        from vanphong.ket_noi import KetNoiAgy
        self.assertEqual(KetNoiAgy._chi_tiet({"rawInput": {"command": "dir", "cwd": "x"}}), "dir")
        kn = SimpleNamespace(ma_tv="laptrinh1", ma_viec=0, cwd=str(self.da), khoa="laptrinh1", loai="thuong", chinh_sach=None,
                             bat_dau_duyet=lambda: None, het_duyet=lambda: None)
        da_hoi = []

        def hoi_the(kn, t, du_lieu, *a):
            da_hoi.append(du_lieu)
            self.vp.luon.setdefault(t["ma"], set()).add(du_lieu["khoa_luon"])  # người dùng bấm "Luôn cho phép"
            return "cho_phep", ""
        self.vp._hoi_the = hoi_the

        def xin(ten, ri):
            tc = {"name": ten, "kind": "other", "title": "Run " + ten, "rawInput": ri}
            return self.vp._quyet_quyen(kn, {"loai": "acp", "kind": "other", "tc": tc, "ngan": "Run " + ten,
                                             "chi_tiet": KetNoiAgy._chi_tiet(tc)})
        xin("tim", {"path": "a", "queries": [{"pattern": "status --short"}]})
        self.assertIn("status --short", da_hoi[0]["chi_tiet"])
        xin("tim", {"path": "a", "queries": [{"pattern": "status --short"}]})
        self.assertEqual(len(da_hoi), 1, "đúng lệnh đã luôn cho phép thì không hỏi lại")
        xin("tim", {"path": "a", "queries": [{"pattern": "khác"}]})
        xin("cong_cu_a", {})
        xin("cong_cu_b", {})
        self.assertEqual(len(da_hoi), 4)

    def test_dem_nguoi_bao_dung_ly_do_nghi_lau(self):
        self.lenh("gui_tin", den="truong_nhom", noi_dung="chào")
        self.cho(lambda: self.vp.db.mot("SELECT ma FROM luot WHERE trang_thai='xong'"), mo_ta="lượt 1")
        # nghỉ 10 phút, lượt trước có ngữ cảnh lớn hơn hẳn phần đọc được từ bộ nhớ đệm
        self.vp.db.chay("UPDATE phien SET luc_cuoi=?, dem_truoc=50000", (time.time() - 600,))
        self.vp.tat_moi_ket_noi()
        self.lenh("gui_tin", den="truong_nhom", noi_dung="làm tiếp")
        self.cho(lambda: self.vp.db.mot("SELECT COUNT(*) n FROM luot WHERE trang_thai='xong'")["n"] == 2, mo_ta="lượt 2")
        self.cho(lambda: self.vp.dem_nguoi.get("truong_nhom"), mo_ta="cảnh báo nguội", giay=5)
        self.assertEqual(self.vp.dem_nguoi["truong_nhom"], "nghỉ quá lâu")

    def _hai_luot_khong_tat_app(self, giua=lambda: None):
        for i, noi in enumerate(("một", "hai"), 1):
            self.lenh("gui_tin", den="truong_nhom", noi_dung=noi)
            self.cho(lambda: self.vp.db.mot("SELECT COUNT(*) n FROM luot WHERE trang_thai='xong'")["n"] >= i
                     and not self.vp.co_dang_cho("truong_nhom") and not self.vp.kn_dang_chay("truong_nhom"), mo_ta=f"lượt {i}")
            self.cho(lambda: self.vp.db.mot("SELECT tong_token n FROM phien")["n"], mo_ta="ghi số ngữ cảnh")
            if i == 1:
                cu = self.vp.db.mot("SELECT ma_phien FROM phien")["ma_phien"]
                giua()
        return cu, self.vp.db.mot("SELECT ma_phien FROM phien")["ma_phien"]

    def test_vuot_nguong_thi_lam_moi_ngay_khi_app_dang_mo(self):
        for ai, so in (("claude", 10650), ("antigravity", 12000)):
            with self.subTest(ai=ai):
                self.vp.db.chay("DELETE FROM luot")
                self.vp.db.chay("DELETE FROM tin")
                self.lenh("sua_thanh_vien", ma="truong_nhom", ai=ai, nguong_token=10000)
                cu, moi = self._hai_luot_khong_tat_app()
                self.assertEqual(self.vp.db.mot("SELECT tong_token n FROM phien")["n"], so)
                self.assertNotEqual(cu, moi)
                self.assertTrue(self.vp.db.mot("SELECT id FROM tin WHERE noi_dung LIKE '%đã nén ngữ cảnh%'"))

    def test_chua_vuot_nguong_thi_giu_phien(self):
        cu, moi = self._hai_luot_khong_tat_app()
        self.assertEqual(cu, moi)

    def test_nghi_qua_mot_gio_thi_lam_moi_khi_app_dang_mo(self):
        cu, moi = self._hai_luot_khong_tat_app(
            lambda: self.vp.db.chay("UPDATE phien SET luc_cuoi=?", (time.time() - 3700,)))
        self.assertNotEqual(cu, moi)

    def test_nguong_token_mo_phien_moi(self):
        self.lenh("sua_thanh_vien", ma="truong_nhom", nguong_token=10000)
        self.lenh("gui_tin", den="truong_nhom", noi_dung="một")
        self.cho(lambda: self.vp.db.mot("SELECT id FROM tin WHERE nguoi='truong_nhom'"), mo_ta="trả lời 1")
        self.cho(lambda: not self.vp.kn_dang_chay("truong_nhom"), mo_ta="xong lượt")
        ph = self.vp.db.mot("SELECT * FROM phien WHERE thanh_vien='truong_nhom'")
        self.assertEqual(ph["tong_token"], 10650)
        self.vp.dong_ket_noi_tv("truong_nhom")
        time.sleep(0.5)
        self.lenh("gui_tin", den="truong_nhom", noi_dung="hai")
        self.cho(lambda: self.vp.db.mot("SELECT id FROM tin WHERE noi_dung LIKE '%đã nén ngữ cảnh%'"), mo_ta="phiên mới")
        from vanphong import loi_dan
        self.assertTrue(Path(loi_dan.tep_ban_giao(str(self.da), "chat-truong_nhom")).exists())


if __name__ == "__main__":
    unittest.main()
