"""Báo ra ngoài cửa sổ app khi có việc chờ người dùng: làm sáng biểu tượng trên thanh tác vụ và thông báo nổi của Windows.

Chỉ báo khi cửa sổ app không ở trước mặt. Chỉ có trong cửa sổ riêng (pywebview), mở bằng trình duyệt thì không có."""

import ctypes
import threading

KHONG_PHAI_AI = ("nguoi_dung", "he_thong")


def chu_the(t: dict) -> str:
    if t["loai"] == "gop":
        return f"Đưa việc #{t['viec']} “{t['tieu_de']}” vào dự án chính?"
    if t["loai"] == "ket":
        return f"Việc #{t['viec']} “{t['tieu_de']}” bị kẹt."
    if t["loai"] == "hoi" and t.get("cau_hoi"):
        return str(t["cau_hoi"][0].get("hoi") or "AI hỏi bạn một câu.")
    return t.get("ngan") or t.get("chu") or "Có việc đang chờ bạn quyết."


class LocTin:
    """Chọn sự kiện đáng báo: thẻ mới cần người dùng quyết, tin AI nhắn cho người dùng."""

    def __init__(self, loi):
        self.loi = loi
        self.da_thay = {t["id"] for t in loi.ds_the()}

    def xem(self, ev: dict) -> tuple[str, str] | None:
        if ev["loai"] == "tai_lai":  # dự án khác: mã thẻ đánh lại từ đầu
            self.da_thay = {t["id"] for t in self.loi.ds_the()}
        elif ev["loai"] == "phan" and "the" in ev["du_lieu"]:
            the = [t for t in ev["du_lieu"]["the"] if not t.get("dang")]  # lap_doi đang soạn thì chưa cần quyết
            moi = [t for t in the if t["id"] not in self.da_thay]
            self.da_thay = {t["id"] for t in the}
            if moi:
                return "Cần bạn quyết", chu_the(moi[-1])
        elif ev["loai"] == "tin" and self.loi.cd["giao_dien"]["thong_bao"]["tin"]:
            m = ev["tin"]  # câu hỏi (loai "hoi") đã có thẻ riêng
            if m["loai"] == "tin" and m["nguoi"] not in KHONG_PHAI_AI and m["den"] in ("", "nguoi_dung"):
                t = self.loi.tv(m["nguoi"])
                return f"{t['ten'] if t else 'AI'} nhắn bạn", m["noi_dung"]
        return None


def lam_sang(hwnd: int):
    """Biểu tượng trên thanh tác vụ nháy rồi sáng tới khi người dùng mở cửa sổ."""
    from ctypes import wintypes

    class Nhay(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.UINT), ("hwnd", wintypes.HWND), ("dwFlags", wintypes.DWORD),
                    ("uCount", wintypes.UINT), ("dwTimeout", wintypes.DWORD)]
    n = Nhay(ctypes.sizeof(Nhay), hwnd, 0x2 | 0xC, 0, 0)  # FLASHW_TRAY | FLASHW_TIMERNOFG
    ctypes.windll.user32.FlashWindowEx(ctypes.byref(n))


class CuaSo:
    """Cửa sổ WinForms của pywebview. Biểu tượng cạnh đồng hồ chỉ hiện khi có thông báo, mở app thì cất đi."""

    def __init__(self, cua_so, ten: str, logo: str):
        from System import Action
        from System.Drawing import Icon
        from System.Windows.Forms import FormWindowState, NotifyIcon, ToolTipIcon
        self.form, self.ten, self._viec = cua_so.native, ten, Action
        self._thuong, self._thu_nho = FormWindowState.Normal, FormWindowState.Minimized
        self._khong_hinh = getattr(ToolTipIcon, "None")

        def tao():
            self.bieu_tuong = NotifyIcon()
            self.bieu_tuong.Icon, self.bieu_tuong.Text = Icon(logo), ten
            self.bieu_tuong.BalloonTipClicked += lambda *_: self.mo_ra()
            self.bieu_tuong.Click += lambda *_: self.mo_ra()
            self.form.Activated += lambda *_: self._cat()
            self.form.FormClosed += lambda *_: self.bieu_tuong.Dispose()
            self.hwnd = self.form.Handle.ToInt64()
        self.form.Invoke(Action(tao))

    def _cat(self):
        self.bieu_tuong.Visible = False

    def mo_ra(self):
        if self.form.WindowState == self._thu_nho:
            self.form.WindowState = self._thuong
        self.form.Activate()
        self._cat()

    def dang_truoc_mat(self) -> bool:
        return ctypes.windll.user32.GetForegroundWindow() == self.hwnd

    def bao(self, tieu_de: str, chu: str, cach: dict):
        if cach["taskbar"]:
            lam_sang(self.hwnd)
        if cach["noi"]:
            def hien():
                self.bieu_tuong.Visible = True
                self.bieu_tuong.ShowBalloonTip(10000, tieu_de[:60], chu[:200] or " ", self._khong_hinh)
            self.form.BeginInvoke(self._viec(hien))


def theo_doi(loi, cua_so, ten: str, logo: str):
    """Chạy ngầm suốt lúc cửa sổ app mở."""
    def chay():
        cua_so.events.shown.wait()
        cs = CuaSo(cua_so, ten, logo)
        hang, loc = loi.dang_ky_nghe(), LocTin(loi)
        while True:
            tin = loc.xem(hang.get())
            if tin and not cs.dang_truoc_mat():
                cs.bao(*tin, loi.cd["giao_dien"]["thong_bao"])
    threading.Thread(target=chay, name="thong_bao", daemon=True).start()
