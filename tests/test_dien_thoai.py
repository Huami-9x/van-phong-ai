"""Điều khiển từ điện thoại (docs/thiet-ke/CLOUDFLARE.md): máy chủ đòi mã điện thoại, mã QR, bật/tắt. Kết nối ra ngoài: test_trung_gian.py."""

import json
import unittest
from unittest import mock

from test_buoc_1 import MayChuTest
from test_trung_gian import NoiGia, TrungGianTest
from vanphong import p_dien_thoai
from vanphong.cai_dat import CaiDat

HOST = "van-phong-ai.ten-ban.workers.dev"
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Version/17.0 Mobile/15E148 Safari/604.1"


class DienThoai(MayChuTest):
    def setUp(self):
        super().setUp()
        self.loi.url_app = f"http://127.0.0.1:{self.cong}"
        for p in (mock.patch.object(p_dien_thoai, "NoiTrungGian", NoiGia),
                  mock.patch.object(p_dien_thoai, "_dpapi", lambda ham, b: b[::-1])):
            p.start()
            self.addCleanup(p.stop)
        self.lenh("dien_thoai_dia_chi", dia_chi=HOST)

    def lenh(self, ten, **d):
        return self.loi.xu_ly(ten, d)

    def dt(self, pt, duong, body=None, cookie="", **dau):
        """Yêu cầu từ điện thoại như trung_gian.py gọi vào: Host máy trung gian và X-Forwarded-For."""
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
                         "Host là 127.0.0.1 thì vẫn nhận ra nhờ X-Forwarded-For")
        self.assertFalse(self.lenh("dien_thoai_qr")["ok"])

    def test_bat_quet_qr_roi_dung_duoc(self):
        kq = self.lenh("dien_thoai_bat")
        self.assertTrue(kq["ok"] and kq["bat"], kq)
        self.assertEqual(kq["host"], HOST)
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
        self.assertFalse(self.cd["dien_thoai"]["bat"])
        self.assertEqual(self.dt("GET", "/", None, ck)[0], 403)

    def test_tat_app_dong_cong_nhung_giu_bat(self):
        self.lenh("dien_thoai_bat")
        noi = self.loi.dt_noi
        self.loi.tat_app()
        self.assertTrue(noi._dung.is_set())
        self.assertTrue(self.cd["dien_thoai"]["bat"], "mở lại app thì tự bật lại")

    def test_cai_dat_cu_thoi_tailscale(self):
        self.cd.dat("dien_thoai", {"bat": True, "cach": "moi_noi", "ma_bam": [], "lan_cuoi": None})
        self.loi.dt_khoi_dong()
        tt = self.lenh("dien_thoai")
        self.assertEqual((tt["ok"], tt["host"], tt["da_noi"]), (True, "", False), "chưa có địa chỉ: app vẫn mở được, không nối gì")

    def test_ten_may(self):
        self.assertEqual(p_dien_thoai.ten_may(UA), "iPhone, Safari")
        self.assertEqual(p_dien_thoai.ten_may("Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36"),
                         "Android, Chrome")
        self.assertEqual(p_dien_thoai.ten_may(""), "Không rõ")


del MayChuTest, TrungGianTest  # không chạy lại các bài của lớp cha ở tệp này

if __name__ == "__main__":
    unittest.main()
