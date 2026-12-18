"""Điều khiển từ điện thoại qua Tailscale Serve (docs/thiet-ke/DIEN-THOAI.md): Host Tailscale, mã điện thoại, bật/tắt."""

import json
import unittest
from unittest import mock

from test_buoc_1 import MayChuTest
from vanphong import p_dien_thoai
from vanphong.cai_dat import CaiDat

HOST = "may-nha.tail1234.ts.net"
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Version/17.0 Mobile/15E148 Safari/604.1"


class TailscaleGia:
    """Thay cho lệnh tailscale: ghi lại các lệnh đã gọi."""
    def __init__(self, chay=True):
        self.da_goi, self.chay, self.serve_chua_bat = [], chay, False

    def __call__(self, lenh, thoi_gian=60, **k):
        self.da_goi.append(lenh[1:])
        if lenh[1] == "status":
            return 0, json.dumps({"BackendState": "Running" if self.chay else "NeedsLogin", "Self": {"DNSName": HOST + "."}})
        if self.serve_chua_bat and lenh[1] in ("serve", "funnel"):  # tailscale đứng chờ người dùng bật, app hết giờ chờ
            return -1, ("Command '...' timed out after 30 seconds\nServe is not enabled on your tailnet.\nTo enable, visit:\n\n"
                        "         https://login.tailscale.com/f/serve?node=abc123\n")
        return 0, ""


class DienThoai(MayChuTest):
    def setUp(self):
        super().setUp()
        self.loi.url_app = f"http://127.0.0.1:{self.cong}"
        self.ts = TailscaleGia()
        for p in (mock.patch.object(p_dien_thoai, "chay_lenh", self.ts),
                  mock.patch.object(p_dien_thoai, "lenh_tailscale", lambda: "tailscale")):
            p.start()
            self.addCleanup(p.stop)

    def lenh(self, ten, **d):
        return self.loi.xu_ly(ten, d)

    def dt(self, pt, duong, body=None, cookie="", **dau):
        """Yêu cầu từ điện thoại: Tailscale Serve chuyển vào, giữ Host tên máy và thêm X-Forwarded-For."""
        dau.setdefault("Host", HOST)
        dau.setdefault("X-Forwarded-For", "100.64.0.2")
        dau.setdefault("User-Agent", UA)
        if cookie:
            dau["Cookie"] = cookie
        return self.goi(pt, duong, body, **dau)

    def quet_qr(self) -> str:
        link = self.lenh("dien_thoai_qr")["link"]
        self.assertTrue(link.startswith(f"https://{HOST}/?ma="), link)
        tt, dau, _ = self.dt("GET", link[len(f"https://{HOST}"):])
        self.assertEqual((tt, dau.get("Location")), (303, "/"))
        ck = dau["Set-Cookie"]
        for co in ("vanphong_dt=", "HttpOnly", "Secure", "Max-Age="):
            self.assertIn(co, ck)
        return ck.split(";")[0]

    def test_tat_thi_dien_thoai_khong_vao_duoc(self):
        self.assertFalse(self.lenh("dien_thoai")["bat"])
        self.assertEqual(self.dt("GET", "/?t=ma-dung")[0], 403)
        self.assertEqual(self.dt("GET", "/?t=ma-dung", Host=f"127.0.0.1:{self.cong}")[0], 403,
                         "Serve đổi Host thành 127.0.0.1 thì vẫn nhận ra nhờ X-Forwarded-For")
        self.assertFalse(self.lenh("dien_thoai_qr")["ok"])

    def test_bat_quet_qr_roi_dung_duoc(self):
        kq = self.lenh("dien_thoai_bat")
        self.assertTrue(kq["ok"] and kq["bat"], kq)
        self.assertEqual(kq["host"], HOST)
        self.assertIn(["serve", "--bg", "--https=443", f"http://127.0.0.1:{self.cong}"], self.ts.da_goi)
        self.assertTrue(self.cd["dien_thoai"]["bat"])
        # chưa quét: có mã giao diện cũng không vào được
        self.assertEqual(self.dt("GET", "/?t=ma-dung")[0], 403)
        self.assertEqual(self.dt("POST", "/api/lenh", json.dumps({"lenh": "trang_thai"}), **{"X-Token": "ma-dung"})[0], 403)
        ck = self.quet_qr()
        tt, _, html = self.dt("GET", "/", None, ck)
        self.assertEqual(tt, 200)
        self.assertIn('content="ma-dung"', html)
        self.assertEqual(self.dt("POST", "/api/lenh", json.dumps({"lenh": "trang_thai"}), ck, **{"X-Token": "ma-dung"})[0], 200)
        self.assertEqual(self.dt("POST", "/api/lenh", "{}", ck)[0], 403, "cookie điện thoại không thay được mã giao diện")
        self.assertEqual(self.dt("GET", "/", None, "vanphong_dt=bua")[0], 403)
        lan = self.lenh("dien_thoai")
        self.assertEqual(lan["so_may"], 1)
        self.assertEqual(lan["lan_cuoi"]["may"], "iPhone, Safari")
        # máy tính vẫn dùng như cũ
        self.assertEqual(self.goi("GET", "/?t=ma-dung")[0], 200)

    def test_ma_dien_thoai_chi_luu_ban_bam_va_nho_qua_lan_mo_lai(self):
        self.lenh("dien_thoai_bat")
        ck = self.quet_qr()
        ma = ck.split("=", 1)[1]
        tep = self.cd.duong.read_text("utf-8")
        self.assertNotIn(ma, tep)
        # mở lại app: cài đặt đọc lại từ tệp, cổng mới
        self.loi.cd = CaiDat(self.cd.duong)
        self.loi.dt_host = ""
        self.loi.dt_khoi_dong()
        self.assertEqual(self.loi.dt_host, HOST)
        self.assertEqual(self.dt("GET", "/", None, ck)[0], 200)

    def test_doi_ma_day_moi_dien_thoai_ra_ngay(self):
        self.lenh("dien_thoai_bat")
        ck1, ck2 = self.quet_qr(), self.quet_qr()
        self.assertEqual(self.lenh("dien_thoai")["so_may"], 2)
        self.lenh("dien_thoai_doi_ma")
        for ck in (ck1, ck2):
            self.assertEqual(self.dt("GET", "/", None, ck)[0], 403)
            self.assertEqual(self.dt("POST", "/api/lenh", "{}", ck, **{"X-Token": "ma-dung"})[0], 403)
        self.assertEqual(self.lenh("dien_thoai")["so_may"], 0)

    def test_tat_thi_dong_cong_va_chan(self):
        self.lenh("dien_thoai_bat")
        ck = self.quet_qr()
        self.lenh("dien_thoai_tat")
        self.assertIn(["serve", "--https=443", "off"], self.ts.da_goi)
        self.assertFalse(self.cd["dien_thoai"]["bat"])
        self.assertEqual(self.dt("GET", "/", None, ck)[0], 403)

    def test_tat_app_dong_cong_nhung_giu_bat(self):
        self.lenh("dien_thoai_bat")
        self.loi.tat_app()
        self.assertIn(["serve", "--https=443", "off"], self.ts.da_goi)
        self.assertTrue(self.cd["dien_thoai"]["bat"], "mở lại app thì tự bật lại")

    def test_chua_cai_hoac_chua_dang_nhap_tailscale(self):
        with mock.patch.object(p_dien_thoai, "lenh_tailscale", lambda: None):
            kq = self.lenh("dien_thoai_bat")
        self.assertFalse(kq["ok"])
        self.assertIn("Chưa cài Tailscale", kq["loi"])
        self.ts.chay = False
        kq = self.lenh("dien_thoai_bat")
        self.assertFalse(kq["ok"])
        self.assertIn("chưa đăng nhập", kq["loi"])
        self.assertFalse(self.cd["dien_thoai"]["bat"])

    def test_serve_chua_bat_thi_hien_link(self):
        self.ts.serve_chua_bat = True
        kq = self.lenh("dien_thoai_bat")
        self.assertFalse(kq["ok"])
        self.assertIn("https://login.tailscale.com/f/serve?node=abc123", kq["loi"])
        tt = self.lenh("dien_thoai")
        self.assertFalse(tt["bat"])
        self.assertEqual(tt["link_bat"], "https://login.tailscale.com/f/serve?node=abc123")
        self.ts.serve_chua_bat = False
        tt = self.lenh("dien_thoai_bat")
        self.assertTrue(tt["bat"])
        self.assertEqual(tt["link_bat"], "", "bật được rồi thì bỏ link")

    def test_mo_tu_moi_noi_dung_funnel(self):
        self.assertEqual(self.lenh("dien_thoai")["cach"], "rieng", "mặc định chỉ mạng riêng")
        self.assertFalse(self.lenh("dien_thoai_cach", cach="bua")["ok"])
        self.lenh("dien_thoai_cach", cach="moi_noi")
        kq = self.lenh("dien_thoai_bat")
        self.assertTrue(kq["bat"])
        self.assertIn(["funnel", "--bg", "--https=443", f"http://127.0.0.1:{self.cong}"], self.ts.da_goi)
        self.assertNotIn("serve", [x[0] for x in self.ts.da_goi])
        ck = self.quet_qr()
        self.assertEqual(self.dt("GET", "/", None, ck)[0], 200)
        self.assertEqual(self.dt("GET", "/tinh/js/app.js")[0], 403, "người ngoài không có mã thì không thấy gì")
        # đổi cách khi đang bật: đóng funnel, mở serve, điện thoại đã vào vẫn dùng được
        self.ts.da_goi.clear()
        kq = self.lenh("dien_thoai_cach", cach="rieng")
        goi = [x for x in self.ts.da_goi if x[0] != "status"]
        self.assertEqual(goi, [["funnel", "--https=443", "off"], ["serve", "--bg", "--https=443", f"http://127.0.0.1:{self.cong}"]])
        self.assertEqual((kq["cach"], kq["bat"], kq["host"]), ("rieng", True, HOST))
        self.assertEqual(self.dt("GET", "/", None, ck)[0], 200)
        self.assertEqual(CaiDat(self.cd.duong)["dien_thoai"]["cach"], "rieng")

    def test_funnel_chua_bat_thi_hien_link(self):
        self.lenh("dien_thoai_cach", cach="moi_noi")
        self.ts.serve_chua_bat = True
        kq = self.lenh("dien_thoai_bat")
        self.assertIn("Funnel", kq["loi"])
        self.assertTrue(self.lenh("dien_thoai")["link_bat"])

    def test_ten_may(self):
        self.assertEqual(p_dien_thoai.ten_may(UA), "iPhone, Safari")
        self.assertEqual(p_dien_thoai.ten_may("Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36"),
                         "Android, Chrome")
        self.assertEqual(p_dien_thoai.ten_may(""), "Không rõ")


del MayChuTest  # không chạy lại các bài của lớp cha ở tệp này

if __name__ == "__main__":
    unittest.main()
