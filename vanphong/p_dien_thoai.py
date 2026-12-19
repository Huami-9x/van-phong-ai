"""Điều khiển từ điện thoại qua Cloudflare (docs/thiet-ke/CLOUDFLARE.md).

App vẫn chỉ nghe ở 127.0.0.1 và tự nối ra máy trung gian trong tài khoản Cloudflare của người dùng (trung_gian.py).
Điện thoại vào bằng mã QR dùng một lần, sau đó nhớ bằng mã điện thoại (app chỉ lưu bản băm); ai không có mã thì bị chặn hết.
"""

import base64
import hashlib
import re
import secrets
import time
from http.cookies import CookieError, SimpleCookie
from urllib.parse import urlparse

from .cai_dat import GOC_APP
from .deepseek import _dpapi
from .du_an import LoiDuAn
from .trung_gian import NoiTrungGian


# Câu người dùng chép cho một AI bất kỳ. Chỉ có bản băm của khóa, không có bí mật nào.
HUONG_DAN_CLOUDFLARE = """\
Hãy hướng dẫn tôi từng bước đưa "máy trung gian" của app HM Ai Office lên tài khoản Cloudflare miễn phí của tôi, để điều khiển app từ điện thoại.

Cách làm việc với tôi:
- Tôi không rành kỹ thuật. Nói tiếng Việt, mỗi lần chỉ một bước, chờ tôi báo kết quả rồi mới sang bước sau.
- Tôi tự đăng nhập Cloudflare trên trình duyệt. Đừng hỏi mật khẩu, mã xác nhận hay API token của tôi.
- Chỉ dùng gói Free. Nếu trang nào đòi thẻ thanh toán hoặc nâng gói thì bảo tôi dừng lại.
- Chương trình đã viết sẵn trong thư mục bên dưới. Đừng sửa hay viết lại.
- Nếu bạn chạy được lệnh trên máy tôi thì hỏi tôi trước khi chạy. Nếu không thì đưa từng lệnh để tôi dán vào PowerShell.

Các bước:
1. Kiểm tra máy Windows của tôi có Node.js chưa: node -v
   Chưa có thì chỉ tôi cài bản LTS từ https://nodejs.org, rồi mở lại PowerShell. Node.js chỉ cần lúc cài đặt này.
2. Nếu tôi chưa có tài khoản Cloudflare: chỉ tôi tạo ở https://dash.cloudflare.com/sign-up và xác nhận email. Không cần mua tên miền.
3. Vào thư mục chương trình:
   cd "{thu_muc}"
4. Đăng nhập (trình duyệt sẽ mở ra, tôi tự bấm cho phép):
   npx.cmd --yes wrangler@4 login
5. Đưa chương trình lên:
   npx.cmd --yes wrangler@4 deploy --var BAM_KHOA:{bam}
   - Nếu nó hỏi đăng ký tên miền con workers.dev thì chọn có, rồi đặt một tên ngắn không dấu. Nhắc tôi: tên này nằm trong địa chỉ, ai có địa chỉ đều thấy.
   - Nếu nó báo "Could not automatically register ... as your workers.dev subdomain" (hay gặp khi AI chạy lệnh thay tôi): bảo tôi mở https://dash.cloudflare.com, vào Compute, Workers & Pages một lần, rồi chạy lại lệnh. Vẫn lỗi thì chép hai tệp trung-gian.js và wrangler.jsonc sang một thư mục mới có tên khác, rồi chạy lại lệnh trong thư mục đó.
6. Lệnh trên in ra một địa chỉ dạng https://van-phong-ai.<tên của tôi>.workers.dev. Bảo tôi chép địa chỉ đó, vào app HM Ai Office, mở Cài đặt, mục "Điều khiển từ điện thoại", dán vào ô địa chỉ, bấm Lưu địa chỉ, rồi bật điều khiển. Địa chỉ mới tạo có thể phải chờ vài phút mới dùng được.

Nếu có lỗi, hỏi tôi nguyên văn dòng báo lỗi rồi mới chỉ cách sửa.
"""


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
    dt_host = ""  # tên máy trung gian đang nối; rỗng = tắt
    dt_noi = None  # kết nối ra máy trung gian Cloudflare

    def _dt(self) -> dict:
        return {"bat": False, "ma_bam": [], "lan_cuoi": None, "dia_chi": "", "khoa_may": "",
                **(self.cd.get("dien_thoai") or {})}

    def _dt_ghi(self, **thay):
        self.cd.dat("dien_thoai", {**self._dt(), **thay})

    def _dt_khoa(self) -> str:
        """Khóa để app vào máy trung gian: Windows mã hóa, chỉ bản băm được đưa lên Cloudflare."""
        giu = self._dt()["khoa_may"]
        if giu:
            try:
                return _dpapi("CryptUnprotectData", base64.b64decode(giu)).decode("ascii")
            except (LoiDuAn, ValueError):
                pass  # của máy khác: tạo khóa mới
        khoa = secrets.token_urlsafe(32)
        self._dt_ghi(khoa_may=base64.b64encode(_dpapi("CryptProtectData", khoa.encode("ascii"))).decode("ascii"))
        return khoa

    def _dt_duoc_vao(self, cookie: str) -> bool:
        try:
            c = SimpleCookie(cookie).get("vanphong_dt")
        except CookieError:
            return False
        return bool(c) and self.dt_dung(c.value)

    def _dt_mo_cong(self, cho: bool = True):
        """cho: đợi tới khi nối xong; lúc mở app thì không đợi, cứ để nối ngầm."""
        self._dt_dong_cong()  # bấm bật hai lần: không để lại kết nối cũ
        dia_chi = self._dt()["dia_chi"]
        if not dia_chi:
            raise LoiDuAn("Hãy dán địa chỉ Cloudflare trước.")
        noi = NoiTrungGian(dia_chi, self._dt_khoa(), urlparse(self.url_app).port, urlparse(dia_chi).netloc, self._dt_duoc_vao)
        noi.bat()
        if cho and not noi.cho_noi(15):
            noi.dung()
            raise LoiDuAn(noi.loi or "Máy trung gian không trả lời. Kiểm tra mạng và địa chỉ.")
        self.dt_noi, self.dt_host = noi, noi.host

    def _dt_dong_cong(self):
        if self.dt_noi:
            self.dt_noi.dung()
            self.dt_noi, self.dt_host = None, ""

    def dt_khoi_dong(self):
        """Mở app: người dùng đã bật trước đó thì mở lại cổng (cổng của app đổi mỗi lần mở)."""
        if self._dt()["bat"]:
            try:
                self._dt_mo_cong(cho=False)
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
        return {"bat": dt["bat"], "host": self.dt_host, "so_may": len(dt["ma_bam"]), "lan_cuoi": dt["lan_cuoi"],
                "dia_chi": dt["dia_chi"],
                "da_noi": bool(self.dt_noi and self.dt_noi.da_noi), "loi_noi": self.dt_noi.loi if self.dt_noi else ""}

    def lenh_dien_thoai_bat(self, d):
        self._dt_mo_cong()
        self._dt_ghi(bat=True)
        return self.lenh_dien_thoai()

    def lenh_dien_thoai_tat(self, d):
        self._dt_dong_cong()
        self._dt_ghi(bat=False)
        return self.lenh_dien_thoai()

    def lenh_dien_thoai_dia_chi(self, d):
        chu = str(d.get("dia_chi") or "").strip()
        u = urlparse(chu if "://" in chu else "https://" + chu)
        if u.scheme != "https" or not re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", u.netloc.lower()):
            raise LoiDuAn("Địa chỉ không đúng. Địa chỉ Cloudflare có dạng https://van-phong-ai.ten-ban.workers.dev")
        self._dt_ghi(dia_chi=f"https://{u.netloc.lower()}")
        if self._dt()["bat"]:
            self._dt_mo_cong()
        return self.lenh_dien_thoai()

    def lenh_dien_thoai_huong_dan(self, d):
        return {"cau": HUONG_DAN_CLOUDFLARE.format(thu_muc=GOC_APP / "trung-gian", bam=_bam(self._dt_khoa()))}

    def lenh_dien_thoai_qr(self, d):
        if not self.dt_host:
            raise LoiDuAn("Hãy bật điều khiển từ điện thoại trước.")
        return {"link": f"https://{self.dt_host}/?ma={(self.toa or self).tao_ma_mot_lan()}"}

    def lenh_dien_thoai_doi_ma(self, d):
        self._dt_ghi(ma_bam=[], lan_cuoi=None)
        return self.lenh_dien_thoai()
