"""Nhiều dự án cùng chạy trong một app. Mỗi dự án đang mở là một VanPhong riêng (đội, việc, thẻ, kết nối AI);
giao diện xem một dự án, các dự án khác chạy tiếp ở nền.

"Sảnh" là VanPhong không có dự án: giữ phần chung (trợ lý, điện thoại, sao lưu, cập nhật CLI), cũng là màn hình lúc chưa mở dự án nào.
"""

import os
import queue
import sqlite3
import threading

from .du_an import LoiDuAn
from .loi import VanPhong
from .thong_bao import LocTin

CUA_MAN_HINH = ("phan", "tin", "hoat_dong")  # sự kiện chỉ đúng với dự án đang xem
LENH_SANH = ("khoi_phuc", "sao_luu", "cap_nhat_ai")


class ToaNha:
    def __init__(self, cai_dat):
        self.cd = cai_dat
        self.sanh = None
        self.phong: dict[str, VanPhong] = {}
        self._khoa = threading.RLock()  # mở, đóng, đổi dự án lần lượt
        self._nghe_bao: list[queue.Queue] = []
        self.sanh = self.xem = VanPhong(cai_dat, self)
        xem = cai_dat["du_an_dang_mo"]
        for d in [x for x in cai_dat["du_an_mo"] if x != xem] + ([xem] if xem else []):  # dự án đang xem mở sau cùng
            try:
                self.mo_du_an(d)
            except (LoiDuAn, OSError, sqlite3.Error):
                pass  # một dự án hỏng không chặn cả app; bấm mở lại thì thấy lỗi
        self._luu()

    def __getattr__(self, ten):
        return getattr(self.sanh, ten)  # phần chung: dt_*, sao lưu, nghe sự kiện

    @staticmethod
    def khoa(duong) -> str:
        return os.path.normcase(os.path.realpath(str(duong or "").strip().strip('"')))  # hai cách viết cùng thư mục là một dự án

    def cac_phong(self) -> list[VanPhong]:
        return list(self.phong.values())

    # ---------- phần máy chủ dùng ----------
    @property
    def url_app(self) -> str:
        return self.sanh.url_app

    @url_app.setter
    def url_app(self, v: str):
        for p in [self.sanh, *self.cac_phong()]:
            p.url_app = v

    @property
    def du_an(self) -> dict | None:
        return self.xem.du_an

    def thu_muc_anh(self):
        return self.xem.thu_muc_anh()

    @property
    def ma_kn(self) -> dict[str, VanPhong]:
        """Mã kết nối của mọi AI -> văn phòng của nó."""
        return {m: p for p in [self.sanh, *self.cac_phong()] for m in list(p.ma_kn)}

    def xu_ly_mcp(self, ma: str, cong_cu: str, ts: dict) -> dict:
        return self.ma_kn.get(ma, self.sanh).xu_ly_mcp(ma, cong_cu, ts)

    def xu_ly_xin_quyen(self, ma: str, ten: str, dau_vao: dict) -> dict:
        return self.ma_kn.get(ma, self.sanh).xu_ly_xin_quyen(ma, ten, dau_vao)

    def xu_ly(self, lenh: str, d: dict) -> dict:
        """Giao diện gửi kèm dự án nó đang hiện: máy khác vừa đổi dự án thì lệnh vẫn về đúng chỗ."""
        cua = d.pop("_du_an", "")
        if lenh == "trang_thai":
            p = self.xem
        elif lenh in LENH_SANH or lenh.startswith(("tro_ly", "dien_thoai")):
            p = self.sanh
        else:  # dự án đó vừa đóng: sảnh trả lời "Hãy mở một dự án trước"
            p = self.phong.get(self.khoa(cua), self.sanh) if cua else self.xem
        return p.xu_ly(lenh, d)

    # ---------- mở, đóng ----------
    def _luu(self):
        dang_xem = self.xem._du_an
        self.cd.du_lieu["du_an_mo"] = [p._du_an["duong_dan"] for p in self.cac_phong() if p._du_an]
        self.cd.dat("du_an_dang_mo", dang_xem["duong_dan"] if dang_xem else "")

    def mo_du_an(self, duong: str) -> VanPhong:
        """Chuyển sang dự án này. Chưa mở thì mở thêm, dự án đang xem chạy tiếp ở nền."""
        with self._khoa:
            k = self.khoa(duong)
            p = self.phong.get(k)
            if not (p and p._du_an):
                p = self.phong[k] = VanPhong(self.cd, self)  # ghi vào trước khi mở: AI chạy ngay lúc mở phải tìm thấy phòng của nó
                try:
                    p.mo_du_an(duong, phat=False)
                except BaseException:
                    p.da_bo = True
                    del self.phong[k]
                    raise
                p.loc = LocTin(p)
            self.xem = p
            self._luu()
        self.sanh._phat({"loai": "tai_lai"})
        return p

    def dong_du_an(self, duong: str = ""):
        """Tắt các AI của dự án này. Đang xem nó thì chuyển sang một dự án còn mở."""
        with self._khoa:
            k = self.khoa(duong) if duong else next((k for k, p in self.phong.items() if p is self.xem), "")
            p = self.phong.get(k)
            if not p:
                return
            p.dong_du_an(phat=False)
            p.da_bo = True
            del self.phong[k]
            doi = self.xem is p
            if doi:
                self.xem = next(reversed(self.phong.values()), self.sanh)
            self._luu()
        if doi:
            self.sanh._phat({"loai": "tai_lai"})
        else:
            self.sanh._phat_gan_day()

    def tat_app(self):
        for p in [*self.cac_phong(), self.sanh]:
            p.tat_app()

    # ---------- sự kiện ----------
    def phat(self, p: VanPhong, ev: dict):
        if p is self.xem or ev["loai"] not in CUA_MAN_HINH:
            for q in list(self.sanh._nghe):
                q.put(ev)
        loc = getattr(p, "loc", None)
        bao = loc.xem(ev) if loc else None
        if bao:
            ten = f" · {p._du_an['ten']}" if len(self.phong) > 1 and p._du_an else ""
            for q in self._nghe_bao:
                q.put((bao[0] + ten, bao[1]))

    def nghe_thong_bao(self) -> queue.Queue:
        """(tiêu đề, câu) cần báo ra ngoài cửa sổ app, của mọi dự án."""
        q = queue.Queue()
        self._nghe_bao.append(q)
        return q
