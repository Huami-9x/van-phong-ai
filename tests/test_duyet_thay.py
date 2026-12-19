"""Nút gạt "Tự duyệt" mức 3: Trợ lý quyết thay khi người dùng vắng 1 phút, việc nhạy cảm thì khóa cứng."""

import sys
import threading
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_luong import NenLuong  # noqa: E402

from vanphong.xet_lenh import khoa_cung  # noqa: E402

G = r"C:\du-an\x"


class KhoaCung(unittest.TestCase):
    def test_viec_nhay_cam_khoa_mic_camera_thi_khong(self):
        for l in ("python thu_mic.py", "ffmpeg -f dshow -i audio=Mic a.wav", "npm install", "taskkill /im node.exe", "Stop-Process -Name node", "echo x > C:\\khac\\a",
                  '& "C:\\Program Files\\Chrome\\chrome.exe" --headless a.html > C:\\khac\\a.txt'):
            self.assertEqual(khoa_cung(l, G, "", []), "", l)
        for l in ("winget install a", "pip install numpy", "winget uninstall a", "curl -o a.zip https://a.com/a.zip", "curl -d @a https://a.com", "scp a x@y:",
                  "gh release upload a", "reg add HKCU\\a", "del C:\\Windows\\a.dll", "echo x > C:\\Windows\\a", 'echo x > "C:\\Program Files\\a\\a.exe"', "Remove-Item -Recurse $p", "type .env",
                  "taskkill /im a; shutdown /s", "curl https://api.stripe.com/v1/charges", "type C:\\Users\\a\\Documents\\b.txt"):
            self.assertTrue(khoa_cung(l, G, "", []), l)

    def test_don_thu_muc_tam_do_chinh_lenh_tao_thi_tro_ly_xet(self):
        """Antigravity thật mở Edge ẩn để soi trang rồi dọn hồ sơ tạm; khóa cứng thì cả đội đứng chờ."""
        tao = '$t = Join-Path $env:TEMP ("edge_chk_" + [guid]::NewGuid().ToString(\'N\'))\n& "$env:ProgramFiles\\Edge\\msedge.exe" --user-data-dir=$t\n'
        xoa = "Remove-Item -Recurse -Force $t -ErrorAction SilentlyContinue"
        self.assertEqual(khoa_cung(tao + xoa, G, "", []), "")
        for l in (tao + "$t = 'C:\\Windows'\n" + xoa, tao + "Remove-Item -Recurse $t\\..\\..", tao + "Remove-Item -Recurse $t, C:\\Windows",
                  "$env:TEMP = 'C:\\Users'\n" + tao + xoa, tao.replace('"edge_chk_"', '"..\\"') + xoa, tao + "Remove-Item -Recurse $x", xoa,
                  tao + "foreach ($t in gci C:\\) { " + xoa + " }", tao + "Set-Variable t C:\\Windows\n" + xoa):
            self.assertTrue(khoa_cung(l, G, "", []), l)

    def test_soi_script_lenh_goi(self):
        self.assertEqual(khoa_cung("python a.py", G, "", [("a.py", "sounddevice.rec(1)")]), "")
        for nd in ("requests.post(u, f)", "urlretrieve(u)", "os.system('winget install a')"):
            self.assertIn("a.py", khoa_cung("python a.py", G, "", [("a.py", nd)]), nd)


class DuyetThay(NenLuong):
    def setUp(self):
        super().setUp()
        self.tu_tra_loi_quyen = "tay"
        self.vp.cd.dat("tro_ly_ai", "claude")
        self.doc, self.dap = [], "DUYET: hợp lý"
        self.vp._mot_luot = lambda ai, cwd, ld, tin, *a, **k: (self.doc.append(tin), {"van_ban": f"<<<XET\n{self.dap}\nXET>>>"})[1]
        self.kn = type("K", (), {"ma_tv": "truong_nhom", "ma_viec": 0, "cwd": str(self.da), "bi_dung": False, "da_dung": False, "khoa": "k",
                                 "bat_dau_duyet": lambda s: None, "het_duyet": lambda s: None})()

    def xin(self, lenh):
        kq = []
        yc = {"loai": "acp", "kind": "execute", "chi_tiet": lenh, "tc": {"rawInput": {"CommandLine": lenh}}}
        threading.Thread(target=lambda: kq.append(self.vp._quyet_quyen(self.kn, yc)[0]), daemon=True).start()
        return kq

    def vang(self):
        """Người dùng vắng và mọi thẻ đã chờ đủ lâu."""
        self.vp.xet_duyet_thay()  # thấy thẻ lần đầu
        self.vp.luc_co_mat -= 100
        self.vp.the_thay = {k: v - 100 for k, v in self.vp.the_thay.items()}
        self.vp.xet_duyet_thay()
        self.cho(lambda: not self.vp.dang_duyet_thay, mo_ta="Trợ lý xét xong")

    def test_ba_muc_va_phai_chon_ai_tro_ly(self):
        self.vp.cd.dat("tro_ly_ai", "")
        self.assertFalse(self.vp.xu_ly("du_an_cai_dat", {"tu_duyet": 2})["ok"])
        self.vp.cd.dat("tro_ly_ai", "claude")
        for m in (1, 2, 0):
            self.lenh("du_an_cai_dat", tu_duyet=m)
            self.assertEqual(self.vp.thong_tin_du_an()["tu_duyet"], m)
        self.vp.db.dat_cd("tu_duyet", True)
        self.assertEqual(self.vp.thong_tin_du_an()["tu_duyet"], 1, "dự án cũ đang bật")

    def test_lenh_thuong_chay_luon_tai_phan_mem_thi_cho_nguoi_dung(self):
        self.lenh("du_an_cai_dat", tu_duyet=2)
        kq = self.xin("python b.py")
        self.cho(lambda: kq == ["cho_phep"], mo_ta="lệnh thường chạy luôn")
        self.doc.clear()
        kq = self.xin("pip install numpy")
        the = self.cho(lambda: self.the("quyen"), mo_ta="tải phần mềm thì hỏi")
        self.assertTrue(the["khoa"])
        self.vang()
        self.assertEqual((kq, self.doc), ([], []), "khóa cứng: không tới tay Trợ lý")
        self.lenh("du_an_cai_dat", tu_duyet=1)
        self.cho(lambda: kq == ["cho_phep"], mo_ta="mức 2 giữ như cũ")

    def test_truong_nhom_ra_soat_thi_tro_ly_doc_dung_du_lieu_app_thi_khoa(self):
        t = self.vp.tv("truong_nhom")
        self.assertEqual(self.vp._khoa_cung(self.kn, t, 'W=.van-phong-ai/viec/1\ncp "$W/index.html" "$S/a.html"\ncat > "$S/b.html"'), "")
        for l in ("echo x > .van-phong-ai/van-phong.db", "rm -rf .van-phong-ai/viec/1", "cp a .git/config"):
            self.assertTrue(self.vp._khoa_cung(self.kn, t, l), l)

    def test_vang_mot_phut_thi_tro_ly_duyet(self):
        self.lenh("du_an_cai_dat", tu_duyet=2)
        kq = self.xin("taskkill /im node.exe")
        the = self.cho(lambda: self.the("quyen"), mo_ta="thẻ")
        self.vp.xet_duyet_thay()
        self.vp.the_thay[the["id"]] -= 100
        self.lenh("co_mat")
        self.vp.xet_duyet_thay()
        self.assertFalse(self.vp.dang_duyet_thay, "còn thao tác trong app thì không giành duyệt")
        self.vang()
        self.cho(lambda: kq == ["cho_phep"], mo_ta="duyệt thay")
        self.assertIn("taskkill", self.doc[0])
        self.assertTrue(self.vp.db.mot("SELECT 1 AS c FROM tin WHERE noi_dung LIKE '%Trợ lý đã duyệt thay%'"))

    def test_khong_chac_thi_de_lai_va_khong_hoi_lai(self):
        self.dap = "HOI: không rõ"
        self.lenh("du_an_cai_dat", tu_duyet=2)
        kq = self.xin("taskkill /im node.exe")
        self.cho(lambda: self.the("quyen"), mo_ta="thẻ")
        self.vang()
        self.vang()
        self.assertEqual((kq, len(self.doc)), ([], 1))
        self.assertTrue(self.the("quyen"), "thẻ vẫn chờ người dùng")

    def test_nguoi_dung_quay_lai_giua_luc_doc_thi_thoi(self):
        self.lenh("du_an_cai_dat", tu_duyet=2)
        kq = self.xin("taskkill /im node.exe")
        self.cho(lambda: self.the("quyen"), mo_ta="thẻ")
        self.vp._mot_luot = lambda *a, **k: (self.lenh("co_mat"), {"van_ban": "<<<XET\nDUYET: ổn\nXET>>>"})[1]
        self.vang()
        time.sleep(.3)
        self.assertEqual(kq, [])

    def test_cau_hoi_ke_hoach_va_gioi_han_noi_bo(self):
        self.lenh("du_an_cai_dat", tu_duyet=2)
        gui = []
        self.vp.xep_hang = lambda ma, v, nd, tu_nguoi_dung=False, **k: gui.append((nd, tu_nguoi_dung))
        lc = [{"nhan": "A", "mo_ta": "", "khuyen_dung": False}, {"nhan": "B", "mo_ta": "", "khuyen_dung": True}]
        self.vp.them_the("hoi", {"nguoi": "truong_nhom", "tieu_de": "Màu", "cau_hoi": [{"hoi": "Màu nào?", "nhieu": False, "lua_chon": lc}]})
        self.vang()
        self.assertIn("Màu nào? → B", gui[0][0])
        self.vp.them_the("hoi", {"nguoi": "truong_nhom", "tieu_de": "Tên", "cau_hoi": [{"hoi": "Tên gì?", "nhieu": False, "lua_chon": lc[:1]}]})
        self.vang()
        self.assertEqual(len(gui), 1, "không có phương án khuyên dùng thì chờ người dùng")
        self.assertEqual(self.doc, [], "câu hỏi không tốn lượt AI")
        self.vp.them_the("duyet_ke_hoach", {"nguoi": "truong_nhom", "ngan": "Kế hoạch: web", "chi_tiet": "1. Làm trang"})
        self.vang()
        self.assertIn("1. Làm trang", self.doc[0])
        self.assertIsNone(self.the("duyet_ke_hoach"))
        self.assertEqual([x[1] for x in gui], [False, False], "không tính là người dùng nhắn: giới hạn lượt nội bộ vẫn dừng được nhóm")
        self.assertFalse(self.vp.db.mot("SELECT 1 AS c FROM tin WHERE nguoi='nguoi_dung'"), "không ghi thành lời người dùng")

    def test_viec_co_canh_bao_tro_ly_dua_vao(self):
        self.giao()
        self.cho(lambda: self.the("gop", viec=1), mo_ta="thẻ gộp")
        self.cho(lambda: not self.vp.kn_dang_chay("truong_nhom"), mo_ta="đề xuất gộp xong hẳn rồi mới gạt")
        self.vp.sua_the(self.the("gop")["id"], {"canh_bao": ["Có tệp dùng chung"]})
        self.lenh("du_an_cai_dat", tu_duyet=2)
        time.sleep(.5)
        self.assertTrue(self.the("gop"), "có cảnh báo thì mức 2 không tự đưa vào")
        self.vang()
        self.cho(lambda: self.viec(1)["trang_thai"] == "xong", mo_ta="Trợ lý đưa vào")
        self.assertIn("Có tệp dùng chung", self.doc[-1])


del NenLuong

if __name__ == "__main__":
    unittest.main()
