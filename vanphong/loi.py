"""Lõi của app: giữ trạng thái, nhận lệnh JSON từ giao diện, phát sự kiện cho giao diện.

Chia thành các phần (mixin):
- p_doi.py      đội, trạng thái từng người, phân vai
- p_lap_doi.py  mục đích dự án, gợi ý đội theo ngành nghề
- p_ket_noi.py  kết nối AI, hàng đợi đánh thức, xin quyền, canh treo, hết lượt
- p_viec.py     phiếu việc, worktree, cổng kiểm tra, gộp, báo việc bị ảnh hưởng, giai đoạn
- p_mcp.py      công cụ MCP `vanphong` mà AI gọi
- p_them.py     bộ nhớ, kỹ năng, bài học, tài khoản, rà soát độc lập, tự nâng cấp tầng 2
- p_duyet_thay.py  Tự duyệt mức 3: Trợ lý quyết thay khi người dùng vắng
- p_tro_ly.py   trợ lý ngoài mọi dự án: xem tiến độ các phòng

Một VanPhong giữ một dự án; nhieu_du_an.py giữ nhiều VanPhong cùng chạy.
"""

import itertools
import os
import queue
import threading
import time
from collections import deque
from pathlib import Path

from . import PHIEN_BAN, du_an, kien_thuc
from .cai_dat import CHU_DE, THU_MUC_DU_LIEU, CaiDat
from .csdl import CSDL
from .du_an import LoiDuAn
from .gioi_han import GioiHanLuotGoi
from .luot_dung import SoLuot
from .p_dien_thoai import PhanDienThoai
from .p_duyet_thay import PhanDuyetThay
from .p_doi import PhanDoi
from .p_lap_doi import PhanLapDoi, kiem_tai_lieu
from .p_ket_noi import PhanKetNoi
from .p_mcp import PhanMCP
from .p_moc import PhanMoc
from .p_kiem_dinh import PhanKiemDinh
from .p_them import PhanThem
from .p_tro_ly import PhanTroLy
from .p_viec import PhanViec
from .tim_lenh import phien_ban
from .tien_ich import doc_json, ghi_json

TEN_AI = {"claude": "Claude", "antigravity": "Antigravity", "codex": "Codex", "deepseek": "DeepSeek"}
TRANG_THAI = {
    "chua_ket_noi": ("Chưa kết nối", "xam"), "ranh": ("Rảnh", "xanh"), "dang_lam": ("Đang làm", "xanh-duong"),
    "dang_sua_lai": ("Đang sửa lại", "vang"), "bi_chan": ("Bị chặn", "vang"), "cho_duyet": ("Chờ bạn duyệt", "xanh-duong"), "cho_ra_soat": ("Chờ rà soát", "xanh-duong"),
    "xin_quyen": ("Xin quyền", "vang"), "loi": ("Lỗi", "do"), "mat_ket_noi": ("Mất kết nối", "do"),
    "dang_ra_soat": ("Đang rà soát", "xanh"), "tam_dung": ("Tạm dừng", "xam"),
}


class DuAnDaDong(Exception):
    """Luồng nền của dự án cũ chạm vào dữ liệu sau khi dự án đã đóng."""


class VanPhong(PhanDoi, PhanLapDoi, PhanKetNoi, PhanViec, PhanMoc, PhanMCP, PhanThem, PhanTroLy, PhanKiemDinh,
               PhanDienThoai, PhanDuyetThay):
    def __init__(self, cai_dat: CaiDat, toa=None):
        self.cd = cai_dat
        self.toa = toa                         # ToaNha khi app mở nhiều dự án; None: văn phòng đứng một mình
        sanh = toa.sanh if toa else None       # None khi văn phòng này chính là sảnh
        self.url_app = sanh.url_app if sanh else ""
        self.da_bo = False                     # đóng hẳn: luồng canh treo tự dừng
        self.luc_co_mat = time.monotonic()     # lần cuối người dùng thao tác trong app
        self.tinh_trang = (False, 0)           # (có AI đang chạy, số thẻ chờ) cho thanh bên; dự án khác chỉ đọc số này, không chờ khóa
        self._khoa = threading.RLock()
        self._ma_tam = itertools.count(int(time.time() * 1000))  # không trùng mã của lần mở app trước: "đã xem" nhớ theo mã
        self._nghe: list[queue.Queue] = []
        self._the_he = 0                       # tăng mỗi lần đóng dự án
        self._luong = threading.local()        # luồng nền nhớ nó thuộc lần mở dự án nào
        self._du_an: dict | None = None
        self._db: CSDL | None = None
        self.the_tam: list[dict] = []          # thẻ không lưu (xin quyền, treo...)
        self.hoat_dong: dict[str, deque] = {}
        # dùng chung cho mọi dự án. ds_mh: (AI, tài khoản Claude) -> danh sách model, hỏi một lần
        self.ds_mh: dict[tuple, list] = sanh.ds_mh if sanh else {}
        self.so_luot = sanh.so_luot if sanh else SoLuot(THU_MUC_DU_LIEU / "luot-dung.json")
        self.gioi_han = sanh.gioi_han if sanh else GioiHanLuotGoi(self.cd["gioi_han_moi_gio"], str(THU_MUC_DU_LIEU / "gioi-han.json"))
        self.phien_ban_cli: dict = {}
        self._khoi_tao_ket_noi()
        self._khoi_tao_moc()
        self._khoi_tao_tro_ly()
        if not sanh:
            threading.Thread(target=self._kiem_phien_ban, daemon=True).start()
        if not toa and self.cd["du_an_dang_mo"]:
            try:
                self.mo_du_an(self.cd["du_an_dang_mo"], phat=False)
            except LoiDuAn:
                self.cd.dat("du_an_dang_mo", "")

    @property
    def goc(self) -> "VanPhong":
        """Văn phòng giữ phần chung của app: trợ lý, điện thoại, phiên bản CLI."""
        return self.toa.sanh if self.toa else self

    def cac_phong(self) -> list["VanPhong"]:
        return self.toa.cac_phong() if self.toa else [self]

    def phong_mo(self) -> dict[str, "VanPhong"]:
        """Đường dẫn -> văn phòng của các dự án đang mở."""
        return {os.path.normcase(d["duong_dan"]): p for p in self.cac_phong() if (d := p._du_an)}

    # ---------- dự án đang mở; luồng nền của dự án cũ không đọc, ghi được vào dự án mới ----------
    def _con_mo(self):
        if getattr(self._luong, "the_he", self._the_he) != self._the_he:
            raise DuAnDaDong()

    @property
    def du_an(self) -> dict | None:
        self._con_mo()
        return self._du_an

    @property
    def db(self) -> CSDL | None:
        self._con_mo()
        return self._db

    def _nen(self, ham, *a, sau: float = 0) -> threading.Thread:
        """Chạy ngầm một việc của dự án đang mở (sau: số giây chờ). Dự án đóng thì việc tự bỏ."""
        the_he = getattr(self._luong, "the_he", self._the_he)

        def chay():
            self._luong.the_he = the_he
            if the_he != self._the_he:
                return
            try:
                ham(*a)
            except Exception:
                if the_he == self._the_he:  # dự án đã đóng thì lỗi nào cũng do dữ liệu vừa đóng
                    raise
        luong = threading.Timer(sau, chay) if sau else threading.Thread(target=chay)
        luong.name, luong.daemon = ham.__name__, True
        luong.start()
        return luong

    def trong_the_he(self, the_he: int, ham, *a, **k):
        """Gọi thay cho một kết nối AI của lần mở dự án `the_he`. Dự án đã đóng thì từ chối, không chạm dữ liệu."""
        cu = getattr(self._luong, "the_he", None)
        self._luong.the_he = the_he
        try:
            return ham(*a, **k)
        except Exception:
            if the_he == self._the_he:
                raise
            return "tu_choi", "Dự án đã đóng."
        finally:
            if cu is None:
                del self._luong.the_he
            else:
                self._luong.the_he = cu

    # ---------- sự kiện cho giao diện ----------
    def dang_ky_nghe(self) -> queue.Queue:
        q = queue.Queue()
        with self._khoa:
            self._nghe.append(q)
        return q

    def huy_nghe(self, q):
        with self._khoa:
            if q in self._nghe:
                self._nghe.remove(q)

    @property
    def so_nguoi_nghe(self) -> int:
        return len(self._nghe)

    def _phat(self, su_kien: dict):
        if self.toa:
            return self.toa.phat(self, su_kien)
        for q in list(self._nghe):
            q.put(su_kien)

    def phat_phan(self, *phan: str):
        if not self.du_an:
            return
        d = {}
        if "doi" in phan:
            d["doi"], d["luot_ngay"] = self.xem_doi(), self.xem_luot()
        if "viec" in phan:
            d["viec"], d["tien_do"] = self.xem_viec(), self.xem_tien_do()
        if "the" in phan:
            d["the"] = self.ds_the()
        if "du_an" in phan:
            d["du_an"] = self.thong_tin_du_an()
        self._phat({"loai": "phan", "du_lieu": d})
        cu, (chay, cho) = self.tinh_trang, self.tinh_trang
        self.tinh_trang = (any(t["dang_chay"] for t in d["doi"]) if "doi" in d else chay, self._dem_the(d["the"]) if "the" in d else cho)
        if self.tinh_trang != cu:
            self._phat_gan_day()

    @staticmethod
    def _dem_the(the: list[dict]) -> int:
        return sum(not t.get("dang") for t in the)  # lap_doi đang soạn thì chưa cần quyết

    # ---------- tin, thẻ, hoạt động ----------
    def them_tin(self, loai: str, nguoi: str, noi_dung: str, den: str = "", ma_viec: int | None = None,
                 du_lieu: dict | None = None) -> dict | None:
        if not self.db:
            return None
        t = {"loai": loai, "nguoi": nguoi, "den": den, "ma_viec": ma_viec, "noi_dung": noi_dung,
             "du_lieu": du_lieu, "luc": time.time()}
        t["id"] = self.db.them("tin", t)
        self.dem_chua_doc(t)
        self._phat({"loai": "tin", "tin": t})
        return t

    def he_thong(self, noi_dung: str, ma_viec: int | None = None, den: str = ""):
        return self.them_tin("he_thong", "he_thong", noi_dung, den=den, ma_viec=ma_viec)

    def them_the(self, loai: str, du_lieu: dict, luu: bool = True) -> dict:
        if luu and self.db:
            id_ = self.db.them("the", {"loai": loai, "du_lieu": du_lieu, "luc": time.time()})
        else:
            id_ = next(self._ma_tam)
            with self._khoa:
                self.the_tam.append({"id": id_, "loai": loai, **du_lieu, "luc": time.time()})
        self.phat_phan("the", "doi")
        return {"id": id_, "loai": loai, **du_lieu}

    def lay_the(self, id_: int) -> dict | None:
        with self._khoa:
            t = next((x for x in self.the_tam if x["id"] == id_), None)
        if t:
            return t
        if self.db:
            r = self.db.mot("SELECT * FROM the WHERE id=?", (id_,))
            if r:
                return {"id": r["id"], "loai": r["loai"], **(r["du_lieu"] or {})}
        return None

    def xoa_the(self, id_: int):
        with self._khoa:
            self.the_tam = [x for x in self.the_tam if x["id"] != id_]
        if self.db:
            self.db.chay("DELETE FROM the WHERE id=?", (id_,))
        self.phat_phan("the", "doi")

    def xoa_the_loai(self, loai: str, **dk):
        for t in self.ds_the():
            if t["loai"] == loai and all(t.get(k) == v for k, v in dk.items()):
                self.xoa_the(t["id"])

    def ds_the(self) -> list[dict]:
        kq = []
        if self.db:
            kq = [{"id": r["id"], "loai": r["loai"], **(r["du_lieu"] or {})}
                  for r in self.db.nhieu("SELECT * FROM the ORDER BY id")]
        with self._khoa:
            return kq + list(self.the_tam)

    def ghi_hoat_dong(self, ma_tv: str, chu: str, loai: str = "dang_chay"):
        with self._khoa:
            dq = self.hoat_dong.setdefault(ma_tv, deque(maxlen=80))
            dq.append({"luc": time.time(), "chu": chu, "loai": loai})
        self._phat({"loai": "hoat_dong", "ma_tv": ma_tv, "dong": {"luc": time.time(), "chu": chu, "loai": loai}})

    # ---------- trạng thái ----------
    def thong_tin_du_an(self) -> dict | None:
        if not self.du_an:
            return None
        d = dict(self.du_an)
        if self.db:
            d.update({"lenh_kiem": self.db.lay_cd("lenh_kiem", {}), "lenh_build": self.db.lay_cd("lenh_build", ""),
                      "truong_nhom_sua_code": bool(self.db.lay_cd("truong_nhom_sua_code", False)),
                      "tu_duyet": self.muc_tu_duyet(), "tu_phan_vai": bool(self.db.lay_cd("tu_phan_vai", False)),
                      "thu_giai_doan": bool(self.db.lay_cd("thu_giai_doan", True)),
                      "tai_khoan_claude": self.db.lay_cd("tai_khoan_claude", ""),
                      "muc_dich": self.db.lay_cd("muc_dich", ""), "tai_lieu": self.db.lay_cd("tai_lieu", []), "ai_dung": self.ai_dung(),
                      "ky_nang_chung": self.db.lay_cd("ky_nang_chung", []),
                      "tam_dung": self.ly_do_tam_dung()})
        return d

    def trang_thai(self) -> dict:
        with self._khoa:
            tin = self.db.nhieu("SELECT * FROM (SELECT * FROM tin ORDER BY id DESC LIMIT 400) ORDER BY id") if self.db else []
            return {
                "phien_ban": PHIEN_BAN,
                "du_an": self.thong_tin_du_an(),
                "gan_day": self._gan_day(),
                "giao_dien": self.cd["giao_dien"],
                "chu_de": [{"id": k, "ten": v[0], "loai": v[1]} for k, v in CHU_DE.items()],
                "cai_dat": {k: self.cd[k] for k in ("gioi_han_moi_gio", "toi_da_luot_noi_bo", "canh_treo",
                                                    "giu_nhat_ky_ngay", "nguong_token", "tu_danh_thuc_moi_ngay")},
                "doi": self.xem_doi() if self.du_an else [], "luot_ngay": self.xem_luot(),
                "tin": tin,
                "the": self.ds_the() if self.du_an else [],
                "viec": self.xem_viec() if self.du_an else [], "tien_do": self.xem_tien_do(),
                "hoat_dong": {k: list(v) for k, v in self.hoat_dong.items()},
                "ten_ai": TEN_AI,
                "trang_thai_ten": {k: {"ten": v[0], "mau": v[1]} for k, v in TRANG_THAI.items()},
                "phien_ban_cli": self.goc.phien_ban_cli,
                "tro_ly": self.goc.tl_trang_thai(),
            }

    def _gan_day(self) -> list[dict]:
        kq, ghim, luc = [], {os.path.normcase(x) for x in self.cd["du_an_ghim"]}, self.cd["du_an_luc"]
        mo, xem = self.phong_mo(), self.toa.xem if self.toa else self
        for d in self.cd["du_an_gan_day"]:
            p = mo.get(os.path.normcase(d))
            chay, cho = p.tinh_trang if p else (False, 0)
            kq.append({"duong_dan": d, "ten": Path(d).name or d, "con": Path(d).is_dir(), "ghim": os.path.normcase(d) in ghim,
                       # dang_mo: đang xem; mo: đang mở, có thể chạy nền
                       "dang_mo": p is not None and p is xem, "mo": p is not None, "chay": chay, "cho": cho})
        sap = self.cd["giao_dien"]["sap_xep_du_an"]
        if sap == "a_z":
            kq.sort(key=lambda x: kien_thuc.slug(x["ten"]))
        elif sap == "moi_nhat":
            kq.sort(key=lambda x: -luc.get(os.path.normcase(x["duong_dan"]), 0))
        return sorted(kq, key=lambda x: not x["ghim"])

    def _phat_gan_day(self):
        self._phat({"loai": "gan_day", "gan_day": self._gan_day()})

    def ghi_luc_lam_viec(self):
        self.cd.dat("du_an_luc", {**self.cd["du_an_luc"], os.path.normcase(self.du_an["duong_dan"]): time.time()})
        self._phat_gan_day()

    def _kiem_phien_ban(self):
        """Ghi phiên bản từng CLI khi mở app; đổi so với lần trước thì báo một dòng và vẫn chạy (mục 5.1)."""
        tep = THU_MUC_DU_LIEU / "phien-ban-cli.json"
        cu = doc_json(tep, {}) or {}
        moi = {ai: phien_ban(ai, self.cd["lenh_ai"]) for ai in TEN_AI if ai != "deepseek"}
        self.phien_ban_cli = moi
        doi = [f"{TEN_AI[ai]} {cu.get(ai) or '?'} → {v}" for ai, v in moi.items() if v and cu.get(ai) and cu[ai] != v]
        try:
            ghi_json(tep, moi)
        except OSError:
            pass
        for p in self.cac_phong() if doi else []:
            if p.db:
                p.he_thong("Phiên bản CLI đã đổi: " + "; ".join(doi) + ". App vẫn chạy bình thường.")

    # ---------- dự án ----------
    def mo_du_an(self, duong: str, phat: bool = True) -> "VanPhong":
        duong = str(Path((duong or "").strip().strip('"')))
        tt = du_an.thong_tin(duong)
        if not tt["con"]:
            raise LoiDuAn("Thư mục không tồn tại.")
        if not (Path(duong) / du_an.THU_MUC_DU_LIEU).exists():  # dự án đang làm dở thì vẫn mở, loi_dan báo cho AI cách tránh
            du_an.kiem_tra_duong(duong)
        if self.du_an:
            self.dong_du_an(phat=False)
        with self._khoa:
            self._du_an = tt
            self.the_tam, self.hoat_dong = [], {}
            if tt["co_git"]:
                thu_muc = du_an.chuan_bi_du_lieu(duong)
                self._db = CSDL(thu_muc / "van-phong.db")
                self._mo_csdl()
            else:
                self._db = None
                self.the_tam.append({"id": next(self._ma_tam), "loai": "git", "nguoi": "he_thong", "luc": time.time()})
            gan_day = self.cd["du_an_gan_day"]
            if os.path.normcase(duong) not in map(os.path.normcase, gan_day):  # đã có thì giữ nguyên chỗ
                ghim = {os.path.normcase(x) for x in self.cd["du_an_ghim"]} | set(self.phong_mo())
                bo = next((d for d in reversed(gan_day) if os.path.normcase(d) not in ghim), None) if len(gan_day) >= 15 else None
                self.cd.du_lieu["du_an_gan_day"] = [duong] + [d for d in gan_day if d != bo]
            if not self.toa:
                self.cd.du_lieu["du_an_dang_mo"] = duong
            self.cd.ghi()
            self.tinh_trang = (False, self._dem_the(self.ds_the()))
        if phat:
            self._phat({"loai": "tai_lai"})
        return self

    def _mo_csdl(self):
        """Mở dự án: đội mặc định nếu mới, dọn lượt cũ, thẻ tin chờ, đoán lệnh kiểm tra."""
        self.doi_mac_dinh()
        self.don_khi_mo()
        self.kiem_lenh_kiem()
        self.don_nhat_ky()
        self.hoi_so_het_han()

    def dong_du_an(self, phat: bool = True):
        self.cho_gop_xong()
        self._the_he += 1
        self.tat_moi_ket_noi()
        with self._khoa:
            if self._db:
                self._db.dong()
            self._du_an, self._db, self.the_tam = None, None, []
            self._xoa_trang_thai_du_an()
            if not self.toa:
                self.cd.dat("du_an_dang_mo", "")
        if phat:
            self._phat({"loai": "tai_lai"})

    def khoi_tao_git(self):
        if not self.du_an:
            raise LoiDuAn("Chưa mở dự án.")
        du_an.khoi_tao_git(self.du_an["duong_dan"])
        self.mo_du_an(self.du_an["duong_dan"])

    def can_du_an(self):
        if not self.du_an:
            raise LoiDuAn("Hãy mở một dự án trước.")
        if not self.db:
            raise LoiDuAn("Dự án chưa có git. Bấm “Tạo git cho dự án” trước.")

    def tat_app(self):
        self.cho_gop_xong()
        self._dt_dong_cong()
        self.tat_moi_ket_noi()
        self._tl_dong()

    # ---------- lệnh JSON từ giao diện ----------
    def xu_ly(self, lenh: str, d: dict) -> dict:
        try:
            if lenh == "trang_thai":
                return self.trang_thai()
            ham = getattr(self, "lenh_" + lenh, None) if lenh.isidentifier() else None
            if ham is None:
                return {"ok": False, "loi": "Lệnh không hợp lệ."}
            kq = ham(d)
            return {"ok": True, **(kq or {})}
        except LoiDuAn as e:
            return {"ok": False, "loi": str(e)}
        except (TypeError, ValueError, KeyError) as e:
            return {"ok": False, "loi": f"Dữ liệu gửi lên không hợp lệ ({e})."}

    # lệnh cơ bản
    def lenh_mo_du_an(self, d):
        (self.toa or self).mo_du_an(d.get("duong_dan", ""))

    def lenh_dong_du_an(self, d):
        self.toa.dong_du_an(d.get("duong_dan", "")) if self.toa else self.dong_du_an()

    def lenh_bo_gan_day(self, d):
        p = os.path.normcase(d.get("duong_dan", ""))
        if self.toa and p in self.phong_mo():
            raise LoiDuAn("Dự án này đang mở. Đóng dự án trước rồi mới bỏ khỏi danh sách.")
        for k in ("du_an_gan_day", "du_an_ghim"):
            self.cd.dat(k, [x for x in self.cd[k] if os.path.normcase(x) != p])
        self._phat_gan_day()

    def lenh_ghim_du_an(self, d):
        p = os.path.normcase(d.get("duong_dan", ""))
        con = [x for x in self.cd["du_an_ghim"] if os.path.normcase(x) != p]
        self.cd.dat("du_an_ghim", con + [x for x in self.cd["du_an_gan_day"] if os.path.normcase(x) == p] if d.get("ghim") else con)
        self._phat_gan_day()

    def lenh_khoi_tao_git(self, d):
        self.khoi_tao_git()

    def lenh_giao_dien(self, d):
        gd = self.cd.cap_nhat_giao_dien(d)
        self._phat({"loai": "giao_dien", "giao_dien": gd})
        if "sap_xep_du_an" in d:
            self._phat_gan_day()
        return {"giao_dien": gd}

    def lenh_cai_dat(self, d):
        self.cd.cap_nhat_chung(d)
        self.gioi_han.cap_nhat_han_muc(self.cd["gioi_han_moi_gio"])
        self._phat({"loai": "cai_dat", "cai_dat": self.trang_thai()["cai_dat"]})

    def lenh_da_doc(self, d):
        self.danh_dau_da_doc(d.get("nguoi", ""))

    def lenh_tin_cu(self, d):
        """Tin cũ hơn (cuộn lên)."""
        self.can_du_an()
        truoc = int(d.get("truoc") or 0)
        return {"tin": self.db.nhieu("SELECT * FROM (SELECT * FROM tin WHERE id<? ORDER BY id DESC LIMIT 200) ORDER BY id",
                                     (truoc,))}

    def lenh_du_an_cai_dat(self, d):
        """Cài đặt riêng của dự án: lệnh kiểm tra, lệnh build, quyền sửa code của trưởng nhóm, tự phân vai."""
        self.can_du_an()
        if "tai_lieu" in d:  # có thể báo lỗi: kiểm trước khi lưu phần khác
            self.db.dat_cd("tai_lieu", kiem_tai_lieu(d["tai_lieu"]))
        if "lenh_kiem" in d:
            lk = d["lenh_kiem"] or {}
            self.db.dat_cd("lenh_kiem", {"test": str(lk.get("test", "")).strip(), "kiem_loi": str(lk.get("kiem_loi", "")).strip(),
                                         "da_duyet": True})
            self.xoa_the_loai("lenh_kiem")
        if "lenh_build" in d:
            self.db.dat_cd("lenh_build", str(d["lenh_build"] or "").strip())
        if "truong_nhom_sua_code" in d:
            self.dat_quyen_sua_truong_nhom(bool(d["truong_nhom_sua_code"]))
        if "muc_dich" in d:
            self.db.dat_cd("muc_dich", str(d["muc_dich"] or "").strip()[:2000])
        if "ai_dung" in d:
            self.dat_ai_dung(d["ai_dung"])
        if "ky_nang_chung" in d:
            kho = [k["ten"] for k in kien_thuc.ds_ky_nang()]
            self.db.dat_cd("ky_nang_chung", [x for x in kho if x in (d["ky_nang_chung"] or [])])
        if "tu_phan_vai" in d:
            self.db.dat_cd("tu_phan_vai", bool(d["tu_phan_vai"]))
        if "thu_giai_doan" in d:
            self.db.dat_cd("thu_giai_doan", bool(d["thu_giai_doan"]))
        if "tu_duyet" in d:
            self.dat_tu_duyet(int(d["tu_duyet"]))
        if "tai_khoan_claude" in d:
            self.chon_tai_khoan_du_an(str(d["tai_khoan_claude"] or ""))
        self.phat_phan("du_an")
