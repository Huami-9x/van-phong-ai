"""Nối qua máy trung gian Cloudflare (docs/thiet-ke/CLOUDFLARE.md): phần trong app, với máy trung gian giả.
Đường đi thật với chương trình trung gian: chạy bằng `wrangler dev`, xem mục "Đã thử" trong tài liệu thiết kế."""

import hashlib
import json
import re
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from test_buoc_1 import MayChuTest
from vanphong import p_dien_thoai
from vanphong.cai_dat import CaiDat
from vanphong.trung_gian import NoiTrungGian

HOST = "van-phong-ai.ten-ban.workers.dev"


class NoiGia(NoiTrungGian):
    """Không mở WebSocket: ghi lại các tin app gửi ra, đưa tin vào bằng _nhan."""
    noi_duoc = True

    def bat(self):
        self.ra, self.co_tin = [], threading.Condition()
        if self.noi_duoc:
            self._khi_noi(None)
        else:
            self._khi_loi(None, type("E", (Exception,), {"status_code": 403})())

    def cho_noi(self, giay):
        return self.da_noi

    def _gui(self, dau, than=b""):
        with self.co_tin:
            self.ra.append((dau, than))
            self.co_tin.notify_all()

    def cho(self, dk, giay=5):
        with self.co_tin:
            return self.co_tin.wait_for(dk, giay)


class TrungGianTest(MayChuTest):
    def setUp(self):
        super().setUp()
        self.loi.url_app = f"http://127.0.0.1:{self.cong}"
        for p in (mock.patch.object(p_dien_thoai, "NoiTrungGian", NoiGia),
                  mock.patch.object(p_dien_thoai, "lenh_tailscale", lambda: None),
                  mock.patch.object(p_dien_thoai, "_dpapi", lambda ham, b: b[::-1])):
            p.start()
            self.addCleanup(p.stop)
        self.so = 0

    def lenh(self, ten, **d):
        return self.loi.xu_ly(ten, d)

    def bat(self) -> NoiGia:
        self.lenh("dien_thoai_cach", cach="cloudflare")
        self.lenh("dien_thoai_dia_chi", dia_chi=f" https://{HOST}/ ")
        kq = self.lenh("dien_thoai_bat")
        self.assertTrue(kq["ok"] and kq["bat"] and kq["da_noi"], kq)
        self.assertEqual(kq["host"], HOST)
        return self.loi.dt_noi

    def mo_yc(self, pt, duong, cookie="", than=b"", **dau) -> str:
        self.so += 1
        ma, noi = f"yc{self.so}", self.loi.dt_noi
        dau["x-forwarded-for"] = "1.2.3.4"
        if cookie:
            dau["cookie"] = cookie
        gui = lambda d, t=b"": noi._nhan(json.dumps({"id": ma, **d}).encode() + b"\n" + t)
        gui({"pt": pt, "duong": duong, "dau": dau})
        for i in range(0, len(than), 10):  # nội dung tới thành nhiều khúc, có cả ký tự xuống dòng
            gui({"than": True}, than[i:i + 10])
        gui({"het": True})
        return ma

    def yc(self, *a, **k):
        noi, ma = self.loi.dt_noi, self.mo_yc(*a, **k)
        self.assertTrue(noi.cho(lambda: any(d == {"id": ma, "het": True} for d, _ in noi.ra)), "không có trả lời")
        tin = [(d, t) for d, t in noi.ra if d["id"] == ma]
        return tin[0][0]["ma"], {k.lower(): v for k, v in tin[0][0]["dau"]}, b"".join(t for _, t in tin[1:]).decode("utf-8", "replace")

    def quet_qr(self) -> str:
        link = self.lenh("dien_thoai_qr")["link"]
        self.assertTrue(link.startswith(f"https://{HOST}/?ma="), link)
        tt, dau, _ = self.yc("GET", link[len(f"https://{HOST}"):])
        self.assertEqual((tt, dau.get("location")), (303, "/"))
        return dau["set-cookie"].split(";")[0]

    def test_quet_qr_roi_xem_va_ra_lenh(self):
        self.bat()
        self.assertEqual(self.yc("GET", "/")[0], 403, "chưa quét QR")
        ck = self.quet_qr()
        tt, _, html = self.yc("GET", "/", ck)
        self.assertEqual(tt, 200)
        self.assertIn('content="ma-dung"', html)
        tt, _, body = self.yc("POST", "/api/lenh", ck, json.dumps({"lenh": "trang_thai"}, indent=1).encode(), **{"x-token": "ma-dung"})
        self.assertEqual(tt, 200)
        self.assertEqual(len(json.loads(body)["chu_de"]), 10)
        self.lenh("dien_thoai_doi_ma")
        self.assertEqual(self.yc("GET", "/", ck)[0], 403, "đổi mã thì điện thoại cũ bị chặn")

    def test_nguoi_la_khong_gui_duoc_gi(self):
        noi = self.bat()
        for ck in ("", "vanphong_dt=bua", "vanphong=ma-dung"):
            self.assertEqual(self.yc("POST", "/api/lenh", ck, b"x" * 50, **{"x-token": "ma-dung"})[0], 403)
        self.assertEqual(noi._dang, {}, "không giữ dữ liệu của người lạ")
        ck = self.quet_qr()
        self.assertEqual(self.yc("POST", "/api/noi-bo/mcp", ck, b"{}")[0], 502, "cửa của AI không mở ra ngoài")

    def test_luong_su_kien_va_dong_trang(self):
        noi = self.bat()
        ck = self.quet_qr()
        truoc = self.loi.so_nguoi_nghe
        ma = self.mo_yc("GET", "/api/su-kien?t=ma-dung", ck)
        han = time.time() + 5
        while self.loi.so_nguoi_nghe == truoc and time.time() < han:
            time.sleep(0.02)
        self.loi._phat({"loai": "thu-nghiem"})
        self.assertTrue(noi.cho(lambda: any(d["id"] == ma and b"thu-nghiem" in t for d, t in noi.ra)), "sự kiện phải tới ngay")
        noi._nhan(json.dumps({"id": ma, "huy": True}).encode() + b"\n")
        han = time.time() + 5
        while noi._dang and time.time() < han:
            time.sleep(0.02)
        self.assertEqual(noi._dang, {})

    def test_dia_chi_va_khoa(self):
        self.lenh("dien_thoai_cach", cach="cloudflare")
        self.assertIn("dán địa chỉ", self.lenh("dien_thoai_bat")["loi"])
        for sai in ("", "abc", "http://a.workers.dev", "https://a.b@c.d", "https://a.workers.dev:99", "file:///c:/x"):
            self.assertFalse(self.lenh("dien_thoai_dia_chi", dia_chi=sai)["ok"], sai)
        noi = self.bat()
        khoa = noi.khoa
        self.assertGreaterEqual(len(khoa), 43)
        self.assertNotIn(khoa, self.cd.duong.read_text("utf-8"), "không ghi khóa dạng chữ thường ra đĩa")
        self.assertNotIn(khoa, json.dumps(self.lenh("dien_thoai")))
        self.assertEqual(self.loi._dt_khoa(), khoa, "mở app lại vẫn khóa cũ")
        self.assertEqual(CaiDat(self.cd.duong)["dien_thoai"]["dia_chi"], f"https://{HOST}")

    def test_cau_huong_dan(self):
        chu = self.lenh("dien_thoai_huong_dan")["cau"]
        khoa = self.loi._dt_khoa()
        self.assertIn("BAM_KHOA:" + hashlib.sha256(khoa.encode()).hexdigest(), chu)
        self.assertNotIn(khoa, chu, "câu hướng dẫn đưa cho AI nào cũng được nên không có bí mật")
        thu_muc = Path(re.search(r'cd "(.+)"', chu).group(1))
        self.assertTrue((thu_muc / "wrangler.jsonc").is_file() and (thu_muc / "trung-gian.js").is_file())
        self.assertEqual(self.bat().khoa, khoa, "khóa trong câu hướng dẫn là khóa app dùng để nối")

    def test_dang_bat_ma_chua_co_dia_chi(self):
        self.loi._dt_ghi(bat=True, cach="cloudflare")  # đang bật kiểu khác rồi chuyển sang Cloudflare
        self.assertTrue(self.lenh("dien_thoai_dia_chi", dia_chi=HOST)["da_noi"], "dán địa chỉ xong thì nối luôn")

    def test_sai_khoa_thi_bao_va_khong_bat(self):
        with mock.patch.object(NoiGia, "noi_duoc", False):
            self.lenh("dien_thoai_cach", cach="cloudflare")
            self.lenh("dien_thoai_dia_chi", dia_chi=HOST)
            self.assertIn("không nhận khóa", self.lenh("dien_thoai_bat")["loi"])
            tt = self.lenh("dien_thoai")
            self.assertEqual((tt["bat"], tt["host"]), (False, ""))

    def test_tat(self):
        noi = self.bat()
        self.lenh("dien_thoai_bat")  # bấm bật lần nữa: kết nối cũ phải đóng
        self.assertTrue(noi._dung.is_set())
        moi = self.loi.dt_noi
        kq = self.lenh("dien_thoai_tat")
        self.assertEqual((kq["bat"], kq["host"], kq["da_noi"]), (False, "", False))
        self.assertTrue(moi._dung.is_set())
        self.assertIsNone(self.loi.dt_noi)


del MayChuTest

if __name__ == "__main__":
    unittest.main()
