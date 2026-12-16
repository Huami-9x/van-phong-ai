"""Các lỗi Antigravity rà ra ngày 15/12/2026: mỗi bài tái hiện một lỗi."""

import http.client
import os
import sys
import threading
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_luong import NenLuong, git  # noqa: E402

from vanphong import cong_kiem, git_viec  # noqa: E402


class DuAnVaGop(NenLuong):
    def _du_an_2(self):
        b = self.goc / "du-an-2"
        b.mkdir()
        (b / "a.txt").write_text("a", "utf-8")
        git(b, "init", "-q", "-b", "main")
        git(b, "add", "-A")
        git(b, "commit", "-qm", "dau")
        return b

    def test_doi_du_an_giua_cong_kiem_khong_ghi_nham(self):
        os.environ["GIA_TN"] = "cho"
        that, vao, ra, loi = cong_kiem.chay_cong, threading.Event(), threading.Event(), []

        def cham(*a):
            vao.set()
            ra.wait(20)
            return that(*a)
        cong_kiem.chay_cong = cham
        self.addCleanup(setattr, cong_kiem, "chay_cong", that)
        cu = threading.excepthook
        threading.excepthook = lambda x: loi.append(repr(x.exc_value))
        self.addCleanup(setattr, threading, "excepthook", cu)
        self.giao()
        self.assertTrue(vao.wait(40), "cổng kiểm tra đang chạy")
        self.lenh("mo_du_an", duong_dan=str(self._du_an_2()))
        so = self.vp.db.mot("SELECT COUNT(*) n FROM tin")["n"]
        ra.set()
        time.sleep(2)
        self.assertEqual(self.vp.db.mot("SELECT COUNT(*) n FROM tin")["n"], so, "không ghi sang dự án mới")
        self.assertEqual(self.vp.db.nhieu("SELECT * FROM hang_doi"), [])
        self.assertEqual(loi, [])
        # mở lại dự án cũ: cổng bị bỏ dở được chạy lại
        self.lenh("mo_du_an", duong_dan=str(self.da))
        self.cho(lambda: self.viec(1)["cong"], mo_ta="cổng chạy lại")

    def test_luon_cho_phep_khong_theo_sang_du_an_khac(self):
        self.vp.luon["truong_nhom"] = {"sua_tep"}
        self.lenh("mo_du_an", duong_dan=str(self._du_an_2()))
        self.assertEqual(self.vp.luon, {})

    def test_gop_hai_viec_lan_luot(self):
        self.lenh("them_thanh_vien", ten="LT2", vai="Lập trình", ai="antigravity")
        self.giao()
        self.giao(nguoi="laptrinh2", pham_vi=["giao_dien.py"], tieu_de="Giao diện")
        g1 = self.cho(lambda: self.the("gop", viec=1), mo_ta="gộp 1")
        g2 = self.cho(lambda: self.the("gop", viec=2), mo_ta="gộp 2")
        that, dang, nhieu_nhat = git_viec.gop, [0], [0]

        def cham(*a):
            dang[0] += 1
            nhieu_nhat[0] = max(nhieu_nhat[0], dang[0])
            time.sleep(1)
            try:
                return that(*a)
            finally:
                dang[0] -= 1
        git_viec.gop = cham
        self.addCleanup(setattr, git_viec, "gop", that)
        self.lenh("tra_loi_the", id=g1["id"], chon="dua_vao")
        self.lenh("tra_loi_the", id=g2["id"], chon="dua_vao")
        self.cho(lambda: all(self.viec(i)["trang_thai"] == "xong" for i in (1, 2)), mo_ta="cả hai xong")
        self.assertEqual(nhieu_nhat[0], 1)

    def test_danh_dau_ket_thi_bo_the_gop(self):
        self.giao()
        self.cho(lambda: self.the("gop", viec=1), mo_ta="gộp")
        self.lenh("danh_dau_ket", ma=1)
        self.assertIsNone(self.the("gop", viec=1))

    def test_tin_cua_viec_da_dong_khong_chan_viec_khac(self):
        self.vp.tam_dung = "nguoi_dung"
        for i, ten in enumerate(("a.txt", "b.txt")):
            self.vp.tao_viec("laptrinh1", ten, "x", [], [ten])
        self.vp.db.chay("UPDATE viec SET trang_thai='huy' WHERE ma=1")
        self.vp.db.chay("UPDATE viec SET trang_thai='dang_lam' WHERE ma=2")
        for ma in (1, 2):
            self.vp.xep_hang("laptrinh1", ma, f"tin {ma}", day=False)
        self.vp.tam_dung = ""
        self.vp._day_mot("laptrinh1")
        self.assertTrue(self.vp.db.mot("SELECT ma FROM luot WHERE ma_viec=2"))


class Quyen(NenLuong):
    def _kn(self, ma_tv, cwd, ma_viec=0):
        kn = type("K", (), {})()
        kn.ma_tv, kn.ma_viec, kn.cwd, kn.khoa = ma_tv, ma_viec, str(cwd), "x"
        return kn

    def _acp(self, kind, duong=None, **ri):
        return {"loai": "acp", "kind": kind, "ngan": "x", "chi_tiet": "",
                "tc": {"locations": [{"path": str(duong)}] if duong else [], "rawInput": ri}}

    def test_khong_ai_sua_duoc_thu_muc_git(self):
        self.vp.db.dat_cd("truong_nhom_sua_code", True)
        self.vp.luon["truong_nhom"] = {"sua_tep"}
        kn = self._kn("truong_nhom", self.da)
        for d in (self.da / ".git" / "hooks" / "pre-commit", self.da / ".GIT" / "config", ".git"):
            self.assertEqual(self.vp._quyet_quyen(kn, {"loai": "claude", "ten": "Write", "dau_vao": {"file_path": str(d)}})[0],
                             "tu_choi", d)
        self.assertEqual(self.vp._quyet_quyen(kn, self._acp("edit", self.da / ".git" / "config"))[0], "tu_choi")
        self.assertEqual(self.vp._quyet_quyen(kn, {"loai": "claude", "ten": "Write",
                                                   "dau_vao": {"file_path": str(self.da / "a.py")}})[0], "cho_phep")

    def test_agy_khoa_duong_dan_khac(self):
        kn = self._kn("truong_nhom", self.da)
        self.assertEqual(self.vp._quyet_quyen(kn, self._acp("edit", TargetFile=str(self.da / "a.py")))[0], "tu_choi")

    def test_luot_chi_doc_va_bai_thu_voi_agy(self):
        kn = self._kn("", self.da)
        kn.chinh_sach = self.vp._chinh_sach_chi_doc(str(self.da))
        hoi = lambda yc: self.vp._quyet_quyen(kn, yc)[0]  # noqa: E731
        self.assertEqual(hoi(self._acp("read", self.da / "tinh_toan.py")), "cho_phep")
        self.assertEqual(hoi(self._acp("read", self.goc / "bi-mat.txt")), "tu_choi")
        self.assertEqual(hoi(self._acp("edit", self.da / "tinh_toan.py")), "tu_choi")
        self.assertEqual(hoi(self._acp("execute", CommandLine="dir")), "tu_choi")
        self.assertEqual(hoi({"loai": "claude", "ten": "Read", "dau_vao": {"file_path": str(self.goc / "x")}}), "tu_choi")
        kn.chinh_sach = self.vp._chinh_sach_bai_thu(str(self.da))
        self.assertEqual(hoi(self._acp("edit", self.da / "moi.py")), "cho_phep")
        self.assertEqual(hoi(self._acp("edit", self.goc / "moi.py")), "tu_choi")
        self.assertEqual(hoi(self._acp("execute", CommandLine="dir")), "tu_choi")


class KetNoiVaMayChu(NenLuong):
    def test_dong_ket_noi_khong_de_lai_tep_va_tien_trinh(self):
        self.lenh("gui_tin", den="truong_nhom", noi_dung="chào")
        self.cho(lambda: self.vp.db.mot("SELECT ma FROM luot WHERE trang_thai='xong'"), mo_ta="xong lượt")
        kn = self.vp.kn["truong_nhom"]
        kn.tat_cung()
        self.assertIsNotNone(kn._proc.returncode, "đã thu hồi tiến trình")
        kn.ghi_nk("loi", "dòng tới muộn")
        self.assertFalse(kn._nk, "không mở lại nhật ký")
        self.cho(lambda: kn._proc.stdin.closed and kn._proc.stdout.closed and kn._proc.stderr.closed, giay=5, mo_ta="đóng ống")

    def test_tra_loi_som_khong_lam_hong_yeu_cau_sau(self):
        h = http.client.HTTPConnection("127.0.0.1", self.may.server_address[1], timeout=5)
        self.addCleanup(h.close)
        for _ in range(2):
            h.request("POST", "/api/lenh", body=b'{"a": 1}', headers={"X-Token": "sai"})
            r = h.getresponse()
            self.assertEqual((r.status, r.read()[:1]), (403, b"{"))
        for dai in ("-1", "abc"):
            h.request("POST", "/api/lenh", headers={"X-Token": "ma", "Content-Length": dai})
            r = h.getresponse()
            r.read()
            self.assertEqual(r.status, 400)


if __name__ == "__main__":
    unittest.main()
