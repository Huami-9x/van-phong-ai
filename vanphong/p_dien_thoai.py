"""Điều khiển từ điện thoại qua Tailscale Serve (docs/thiet-ke/DIEN-THOAI.md).

App vẫn chỉ nghe ở 127.0.0.1; Tailscale nhận kết nối rồi chuyển vào. Người dùng chọn cách:
- "rieng": `tailscale serve`, chỉ máy trong mạng Tailscale của họ (điện thoại phải bật Tailscale);
- "moi_noi": `tailscale funnel`, mở ra Internet, điện thoại không cần cài gì; ai không có mã điện thoại thì bị chặn hết.
Điện thoại vào bằng mã QR dùng một lần, sau đó nhớ bằng mã điện thoại (app chỉ lưu bản băm).
"""

import hashlib
import json
import os
import re
import secrets
import shutil
import time
from urllib.parse import urlparse

from .du_an import LoiDuAn
from .tien_ich import chay_lenh


def lenh_tailscale() -> str | None:
    tep = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Tailscale", "tailscale.exe")
    return shutil.which("tailscale") or (tep if os.path.isfile(tep) else None)


def _bam(ma: str) -> str:
    return hashlib.sha256(ma.encode("utf-8")).hexdigest()


def ten_may(ua: str) -> str:
    """Tên dễ hiểu từ User-Agent, để người dùng nhận ra thiết bị lạ."""
    may = next((t for m, t in (("iPhone", "iPhone"), ("iPad", "iPad"), ("Android", "Android"), ("Windows", "Windows"),
                               ("Macintosh", "Mac")) if m in ua), "")
    tr = next((t for m, t in (("SamsungBrowser", "Samsung Internet"), ("Edg", "Edge"), ("Firefox", "Firefox"),
                              ("FxiOS", "Firefox"), ("CriOS", "Chrome"), ("Chrome", "Chrome"), ("Safari", "Safari"))
               if m in ua), "")
    return ", ".join(x for x in (may, tr) if x) or "Không rõ"


class PhanDienThoai:
    dt_host = ""  # tên máy Tailscale đang mở cổng; rỗng = tắt
    dt_link_bat = ""  # Tailscale đòi người dùng bật Serve / Funnel cho mạng của họ: link để bật
    dt_lenh = ""  # "serve" hoặc "funnel": lệnh đã mở cổng, để đóng đúng lệnh

    def _dt(self) -> dict:
        return {"bat": False, "cach": "rieng", "ma_bam": [], "lan_cuoi": None, **(self.cd.get("dien_thoai") or {})}

    def _dt_ghi(self, **thay):
        self.cd.dat("dien_thoai", {**self._dt(), **thay})

    def _tailscale(self, *ts) -> str:
        lenh = lenh_tailscale()
        if not lenh:
            raise LoiDuAn("Chưa cài Tailscale trên máy này. Cài từ tailscale.com, đăng nhập, rồi bấm Bật lại.")
        ma, ra = chay_lenh([lenh, *ts], thoi_gian=30)
        if ma != 0:
            raise LoiDuAn(f"Lệnh Tailscale báo lỗi: {ra[-500:]}")
        return ra

    def _dt_mo_cong(self):
        try:
            tt = json.loads(self._tailscale("status", "--json"))
        except ValueError:
            tt = {}
        ten = ((tt.get("Self") or {}).get("DNSName") or "").rstrip(".")
        if tt.get("BackendState") != "Running" or not ten:
            raise LoiDuAn("Tailscale chưa đăng nhập hoặc đang tắt. Mở Tailscale trên máy tính, đăng nhập, rồi bấm Bật lại.")
        lenh = "funnel" if self._dt()["cach"] == "moi_noi" else "serve"
        try:
            self._tailscale(lenh, "--bg", "--https=443", f"http://127.0.0.1:{urlparse(self.url_app).port}")
        except LoiDuAn as e:
            # chưa bật Serve / Funnel thì lệnh đứng chờ người dùng mở link, app hết giờ chờ
            link = re.search(r"https://login\.tailscale\.com/\S+", str(e))
            if not link:
                raise
            self.dt_link_bat = link.group(0)
            raise LoiDuAn(f"Mạng Tailscale của bạn chưa bật tính năng {lenh.capitalize()}. Mở link này, bấm bật, rồi bật lại ở đây: "
                          + self.dt_link_bat) from None
        self.dt_host, self.dt_link_bat, self.dt_lenh = ten, "", lenh

    def _dt_dong_cong(self):
        if self.dt_host:
            self.dt_host = ""
            try:
                self._tailscale(self.dt_lenh or "serve", "--https=443", "off")
            except LoiDuAn:
                pass  # app vẫn chặn mọi yêu cầu qua cổng khi dt_host rỗng

    def dt_khoi_dong(self):
        """Mở app: người dùng đã bật trước đó thì mở lại cổng (cổng của app đổi mỗi lần mở)."""
        if self._dt()["bat"]:
            try:
                self._dt_mo_cong()
            except LoiDuAn:
                pass  # Cài đặt hiện "đã bật nhưng chưa nối được"

    def dt_dung(self, ma: str) -> bool:
        h = _bam(ma)
        return any(secrets.compare_digest(h, x) for x in self._dt()["ma_bam"])

    def dt_tao_ma(self) -> str:
        ma = secrets.token_urlsafe(32)
        self._dt_ghi(ma_bam=self._dt()["ma_bam"] + [_bam(ma)])
        return ma

    def dt_ghi_vao(self, ua: str):
        self._dt_ghi(lan_cuoi={"luc": time.time(), "may": ten_may(ua or "")})

    # ---------- lệnh giao diện ----------
    def lenh_dien_thoai(self, d=None):
        dt = self._dt()
        return {"bat": dt["bat"], "cach": dt["cach"], "host": self.dt_host, "so_may": len(dt["ma_bam"]), "lan_cuoi": dt["lan_cuoi"],
                "link_bat": self.dt_link_bat}

    def lenh_dien_thoai_bat(self, d):
        self._dt_mo_cong()
        self._dt_ghi(bat=True)
        return self.lenh_dien_thoai()

    def lenh_dien_thoai_tat(self, d):
        self._dt_dong_cong()
        self._dt_ghi(bat=False)
        return self.lenh_dien_thoai()

    def lenh_dien_thoai_cach(self, d):
        if d.get("cach") not in ("rieng", "moi_noi"):
            raise LoiDuAn("Cách nối không hợp lệ.")
        self._dt_ghi(cach=d["cach"])
        if self.dt_host:  # đang bật: mở lại cổng theo cách mới
            self._dt_dong_cong()
            self._dt_mo_cong()
        return self.lenh_dien_thoai()

    def lenh_dien_thoai_qr(self, d):
        if not self.dt_host:
            raise LoiDuAn("Hãy bật điều khiển từ điện thoại trước.")
        return {"link": f"https://{self.dt_host}/?ma={self.tao_ma_mot_lan()}"}

    def lenh_dien_thoai_doi_ma(self, d):
        self._dt_ghi(ma_bam=[], lan_cuoi=None)
        return self.lenh_dien_thoai()
