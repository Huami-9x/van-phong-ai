"""Máy chủ HTTP cục bộ (chỉ 127.0.0.1): phục vụ giao diện, nhận lệnh JSON, đẩy sự kiện qua SSE.

- Mã giao diện (`token`) đi trong tiêu đề X-Token (SSE dùng ?t=).
- Mở bằng trình duyệt: dùng mã một lần (`tao_ma_mot_lan`) đổi thành cookie HttpOnly, vì dòng lệnh
  của trình duyệt thì chương trình khác đọc được.
- Kiểm tra Host để trang web lạ trỏ tên miền về 127.0.0.1 không gọi được.
- Điện thoại (qua Tailscale Serve, xem p_dien_thoai.py): mọi yêu cầu phải có thêm cookie mã điện thoại đúng.
"""

import json
import mimetypes
import queue
import re
import secrets
import threading
import time
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

THU_MUC_GIAO_DIEN = Path(__file__).resolve().parent.parent / "giao_dien"
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("font/ttf", ".ttf")
mimetypes.add_type("image/svg+xml", ".svg")


class MayChu(ThreadingHTTPServer):
    allow_reuse_address = False  # trên Windows, True cho phép hai bản app mở chung một cổng
    daemon_threads = True


def tao_may_chu(loi, token: str, cong: int = 0) -> MayChu:
    ma_mot_lan: dict[str, float] = {}
    khoa_ma = threading.Lock()
    COOKIE = f"vanphong={token}; HttpOnly; SameSite=Strict; Path=/"
    # Lax: link quét từ camera là điều hướng từ ngoài vào, Strict có thể không gửi cookie
    COOKIE_DT = "vanphong_dt={}; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=31536000"

    def tao_ma_mot_lan(song: float = 120) -> str:
        ma = secrets.token_urlsafe(18)
        with khoa_ma:
            ma_mot_lan[ma] = time.monotonic() + song
        return ma

    class XuLy(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def _gui(self, ma: int, body: bytes, kieu: str, them: dict | None = None):
            self.send_response(ma)
            self.send_header("Content-Type", kieu)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            if self.close_connection:
                self.send_header("Connection", "close")
            for k, v in (them or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def _json(self, du_lieu, ma=200):
            self._gui(ma, json.dumps(du_lieu, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

        def _dung_may(self) -> bool:
            cong_nghe = self.server.server_address[1]
            host = self.headers.get("Host")
            return host in (f"127.0.0.1:{cong_nghe}", f"localhost:{cong_nghe}") or bool(loi.dt_host) and host == loi.dt_host

        def _qua_dt(self) -> bool:
            # Tailscale Serve thêm X-Forwarded-For; cửa sổ trên máy không có, trang web lạ không tự thêm được (cần CORS)
            return self.headers.get("Host") == loi.dt_host or "X-Forwarded-For" in self.headers

        def _cookie(self, ten: str) -> str:
            try:
                c = SimpleCookie(self.headers.get("Cookie") or "").get(ten)
            except Exception:
                return ""
            return c.value if c else ""

        def _chan_dt(self) -> bool:
            """Yêu cầu đến từ điện thoại mà điều khiển từ điện thoại đang tắt, hoặc thiếu / sai mã điện thoại."""
            if not self._qua_dt():
                return False
            if not loi.dt_host:
                self._json({"loi": "Điều khiển từ điện thoại đang tắt."}, 403)
                return True
            ma = self._cookie("vanphong_dt")
            if not (ma and loi.dt_dung(ma)):
                self._json({"loi": "Điện thoại này chưa được cho vào. Trên máy tính, vào Cài đặt, bấm Mở trên điện thoại rồi quét mã QR."}, 403)
                return True
            return False

        def _dung_token(self, qs=None) -> bool:
            t = self.headers.get("X-Token") or ((qs or {}).get("t") or [""])[0]
            return bool(t) and secrets.compare_digest(t, token)

        def _dung_cookie(self) -> bool:
            c = self._cookie("vanphong")
            return bool(c) and secrets.compare_digest(c, token)

        # ---------- GET ----------
        def do_GET(self):
            u = urlparse(self.path)
            qs = parse_qs(u.query)
            if not self._dung_may():
                return self._json({"loi": "Sai địa chỉ máy chủ"}, 403)
            if self._qua_dt() and u.path == "/" and qs.get("ma") and loi.dt_host:
                return self._doi_ma(qs["ma"][0], dt=True)
            if self._chan_dt():
                return
            if self._qua_dt() and u.path == "/":
                loi.dt_ghi_vao(self.headers.get("User-Agent") or "")
                return self._trang_chu()
            if u.path == "/":
                if qs.get("ma"):
                    return self._doi_ma(qs["ma"][0])
                if not (self._dung_token(qs) or self._dung_cookie()):
                    return self._json({"loi": "Hãy mở app bằng biểu tượng Văn phòng AI trên Desktop."}, 403)
                return self._trang_chu()
            if u.path == "/favicon.ico":
                return self._gui(204, b"", "image/x-icon")
            if u.path.startswith("/tinh/"):
                return self._tinh(u.path[len("/tinh/"):])
            if u.path.startswith("/anh/") and self._dung_cookie():
                return self._anh(u.path[len("/anh/"):])
            if not self._dung_token(qs):
                return self._json({"loi": "Sai mã truy cập"}, 403)
            if u.path == "/api/su-kien":
                return self._su_kien()
            self._json({"loi": "Không có"}, 404)

        def _doi_ma(self, ma: str, dt: bool = False):
            with khoa_ma:
                het = ma_mot_lan.pop(ma, 0)
            if het < time.monotonic():
                return self._json({"loi": "Mã QR đã dùng rồi hoặc hết hạn. Bấm Mở trên điện thoại để lấy mã mới." if dt
                                   else "Mã mở app đã dùng rồi hoặc hết hạn. Hãy mở lại app bằng biểu tượng."}, 403)
            self._gui(303, b"", "text/plain", {"Location": "/", "Set-Cookie": COOKIE_DT.format(loi.dt_tao_ma()) if dt else COOKIE})

        def _trang_chu(self):
            html = (THU_MUC_GIAO_DIEN / "index.html").read_text("utf-8").replace("__MA_GIAO_DIEN__", token)
            self._gui(200, html.encode("utf-8"), "text/html; charset=utf-8", {"Set-Cookie": COOKIE})  # thẻ img không gửi được X-Token

        def _tinh(self, ten: str):
            f = (THU_MUC_GIAO_DIEN / ten).resolve()
            if THU_MUC_GIAO_DIEN not in f.parents or not f.is_file():
                return self._json({"loi": "Không có"}, 404)
            kieu = mimetypes.guess_type(str(f))[0] or "application/octet-stream"
            if kieu.startswith("text/"):
                kieu += "; charset=utf-8"
            self._gui(200, f.read_bytes(), kieu)

        def _anh(self, ten: str):
            f = loi.thu_muc_anh() / ten if loi.du_an and re.fullmatch(r"[0-9a-f]{16}\.(?:png|jpg)", ten) else None
            if not f or not f.is_file():
                return self._json({"loi": "Không có"}, 404)
            self._gui(200, f.read_bytes(), "image/png" if ten.endswith("png") else "image/jpeg")

        def _su_kien(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            q = loi.dang_ky_nghe()
            try:
                self.wfile.write(b": ket noi\n\n")
                self.wfile.flush()
                while True:
                    try:
                        ev = q.get(timeout=15)
                        dong = "data: " + json.dumps(ev, ensure_ascii=False) + "\n\n"
                    except queue.Empty:
                        dong = ": giu ket noi\n\n"
                    self.wfile.write(dong.encode("utf-8"))
                    self.wfile.flush()
            except OSError:
                pass
            finally:
                loi.huy_nghe(q)
                self.close_connection = True

        # ---------- POST: một cửa cho mọi lệnh ----------
        def do_POST(self):
            duong = urlparse(self.path).path
            # đọc hết phần thân trước khi trả lời: phần còn sót sẽ bị hiểu nhầm là yêu cầu kế tiếp trên cùng kết nối
            dai = self.headers.get("Content-Length") or "0"
            toi_da = 45_000_000 if duong == "/api/lenh" and self._dung_token() else 2_000_000  # tin có thể kèm ảnh
            if not dai.isdecimal() or int(dai) > toi_da:
                self.close_connection = True
                return self._json({"loi": "Dữ liệu quá lớn"}, 413) if dai.isdecimal() else \
                    self._json({"loi": "Dữ liệu gửi lên không hợp lệ."}, 400)
            than = self.rfile.read(int(dai))
            if not self._dung_may():
                return self._json({"loi": "Sai địa chỉ máy chủ"}, 403)
            if self._chan_dt():
                return
            noi_bo = duong.startswith("/api/noi-bo/")
            ma_kn = self.headers.get("X-Ma-Ket-Noi") or ""
            # AI chỉ có mã riêng của kết nối: dùng được cho xin quyền và công cụ MCP, không gọi được lệnh của giao diện
            if noi_bo and not (ma_kn and ma_kn in loi.ma_kn):
                return self._json({"loi": "Sai mã kết nối"}, 403)
            if not noi_bo and not self._dung_token():
                return self._json({"loi": "Sai mã truy cập"}, 403)
            if duong not in ("/api/lenh", "/api/noi-bo/mcp", "/api/noi-bo/xin-quyen"):
                return self._json({"loi": "Không có"}, 404)
            try:
                d = json.loads(than.decode("utf-8") or "{}")
            except ValueError:
                return self._json({"ok": False, "loi": "Dữ liệu gửi lên không hợp lệ."}, 400)
            if not isinstance(d, dict):
                return self._json({"ok": False, "loi": "Dữ liệu gửi lên không hợp lệ."}, 400)
            if duong == "/api/noi-bo/mcp":
                return self._json(loi.xu_ly_mcp(ma_kn, str(d.get("cong_cu", "")), d.get("tham_so") or {}))
            if duong == "/api/noi-bo/xin-quyen":
                return self._json(loi.xu_ly_xin_quyen(ma_kn, str(d.get("tool_name", "")), d.get("input") or {}))
            self._json(loi.xu_ly(str(d.pop("lenh", "")), d))

    may = MayChu(("127.0.0.1", cong), XuLy)
    may.tao_ma_mot_lan = loi.tao_ma_mot_lan = tao_ma_mot_lan  # loi: tạo mã QR cho điện thoại
    return may
