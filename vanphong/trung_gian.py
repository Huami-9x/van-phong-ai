"""Nối app ra máy trung gian Cloudflare (trung-gian/trung-gian.js, docs/thiet-ke/CLOUDFLARE.md).

App mở một WebSocket ra ngoài. Yêu cầu của điện thoại tới qua đó được gọi lại vào máy chủ 127.0.0.1 của app, kèm
Host và X-Forwarded-For nên may_chu.py vẫn đòi mã điện thoại như thường.
Mỗi tin: một dòng JSON, xuống dòng, rồi nội dung thô (các loại tin ghi ở đầu trung-gian.js).
"""

import http.client
import json
import socket
import threading

from .du_an import LoiDuAn

KHUC = 256 * 1024
BO_DAU = {"connection", "content-length", "transfer-encoding", "date", "server", "keep-alive"}
CHO_NOI_LAI = (2, 5, 15, 30, 60)  # giây


class NoiTrungGian:
    def __init__(self, dia_chi: str, khoa: str, cong: int, host: str, duoc_vao):
        self.url = dia_chi.replace("http", "ws", 1) + "/noi-may-tinh"
        self.khoa, self.cong, self.host, self.duoc_vao = khoa, cong, host, duoc_vao
        self.loi = ""
        self._da_noi, self._dung = threading.Event(), threading.Event()
        self._khoa_ds = threading.Lock()
        self._dang: dict[str, dict] = {}  # yêu cầu đang nhận hoặc đang trả lời
        self._ws = None

    # ---------- kết nối ----------
    def bat(self):
        try:
            import websocket  # noqa: F401
        except ImportError:
            raise LoiDuAn("Thiếu thư viện kết nối. Hãy đóng app, chạy lại cai-dat.bat rồi mở app.") from None
        threading.Thread(target=self._vong, name="trung-gian", daemon=True).start()

    @property
    def da_noi(self) -> bool:
        return self._da_noi.is_set()

    def cho_noi(self, giay: float) -> bool:
        return self._da_noi.wait(giay)

    def dung(self):
        self._dung.set()
        if self._ws:
            self._ws.close()
        self._huy_het()

    def _vong(self):
        import websocket
        lan = 0
        while not self._dung.is_set():
            # Cloudflare chặn User-Agent mặc định của thư viện, nên đặt tên riêng
            self._ws = websocket.WebSocketApp(self.url, header=[f"Authorization: Bearer {self.khoa}", "User-Agent: VanPhongAI"],
                                              on_open=self._khi_noi, on_message=lambda _, tin: self._nhan(tin), on_error=self._khi_loi)
            if self._dung.is_set():
                return
            self._ws.run_forever(ping_interval=30, ping_timeout=10)
            lan = 0 if self._da_noi.is_set() else lan + 1
            self._da_noi.clear()
            self._huy_het()
            self._dung.wait(CHO_NOI_LAI[min(lan, len(CHO_NOI_LAI) - 1)])

    def _khi_noi(self, _):
        self.loi = ""
        self._da_noi.set()

    def _khi_loi(self, _, e):
        ma = getattr(e, "status_code", None)
        self.loi = ("Máy trung gian không nhận khóa của app này. Hãy đưa chương trình lên Cloudflare lại theo câu hướng dẫn mới trong app."
                    if ma == 403 else f"Địa chỉ này không phải máy trung gian của Văn phòng AI (mã {ma})." if ma
                    else "Không nối được tới máy trung gian. Kiểm tra mạng và địa chỉ.")

    # ---------- chuyển yêu cầu ----------
    def _gui(self, dau: dict, than: bytes = b""):
        from websocket import ABNF
        self._ws.send(json.dumps(dau).encode("utf-8") + b"\n" + than, ABNF.OPCODE_BINARY)

    def _nhan(self, tin: bytes):
        dong, _, than = tin.partition(b"\n")
        d = json.loads(dong)
        ma = d["id"]
        if "pt" in d:
            # chưa có mã điện thoại thì không nhận nội dung: người lạ không bắt app giữ dữ liệu lớn được
            if d["pt"] != "GET" and not self.duoc_vao(d["dau"].get("cookie", "")):
                self._gui({"id": ma, "ma": 403, "dau": [["Content-Type", "text/plain"]]})
                self._gui({"id": ma, "het": True})
                return
            with self._khoa_ds:
                self._dang[ma] = {**d, "than": bytearray(), "sock": None}
            return
        yc = self._dang.get(ma)
        if not yc:
            return
        if d.get("than"):
            yc["than"] += than
        elif d.get("het"):
            threading.Thread(target=self._phuc_vu, args=(ma, yc), name="trung-gian-yc", daemon=True).start()
        elif d.get("huy"):
            self._huy(ma)

    def _phuc_vu(self, ma: str, yc: dict):
        kn = http.client.HTTPConnection("127.0.0.1", self.cong)
        da_gui_dau = False
        try:
            if yc["duong"].startswith("/api/noi-bo/"):
                raise ValueError("cửa của AI trên máy")
            kn.connect()
            with self._khoa_ds:
                if ma not in self._dang:
                    return
                yc["sock"] = kn.sock
            kn.request(yc["pt"], yc["duong"], bytes(yc["than"]) if yc["pt"] != "GET" else None, {**yc["dau"], "Host": self.host})
            r = kn.getresponse()
            self._gui({"id": ma, "ma": r.status, "dau": [[k, v] for k, v in r.getheaders() if k.lower() not in BO_DAU]})
            da_gui_dau = True
            while khuc := r.read1(KHUC):  # read1: luồng sự kiện có gì gửi nấy, không đợi đầy
                if ma not in self._dang:
                    return
                self._gui({"id": ma, "than": True}, khuc)
            self._gui({"id": ma, "het": True})
        except Exception:  # mất kết nối, điện thoại đóng trang, app đang tắt
            try:
                if ma in self._dang:
                    if not da_gui_dau:
                        self._gui({"id": ma, "ma": 502, "dau": []})
                    self._gui({"id": ma, "het": True})
            except Exception:
                pass  # kết nối ra ngoài đã đứt: máy trung gian tự báo cho điện thoại
        finally:
            with self._khoa_ds:
                self._dang.pop(ma, None)
            kn.close()

    def _huy(self, ma: str):
        with self._khoa_ds:
            yc = self._dang.pop(ma, None)
        if yc and yc["sock"]:
            try:
                yc["sock"].shutdown(socket.SHUT_RDWR)  # đánh thức luồng đang chờ đọc
            except OSError:
                pass

    def _huy_het(self):
        for ma in list(self._dang):
            self._huy(ma)
