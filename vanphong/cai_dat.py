"""Cài đặt của app: du-lieu/cai-dat.json cạnh chay.py."""

import copy
import threading
from pathlib import Path

from .tien_ich import doc_json, ghi_json

GOC_APP = Path(__file__).resolve().parent.parent
THU_MUC_DU_LIEU = GOC_APP / "du-lieu"

CHU_DE = {
    # id: (tên hiển thị, loại)
    "van_phong_sang": ("Văn phòng sáng", "sang"),
    "giay": ("Giấy", "sang"),
    "trang": ("Trắng", "sang"),
    "xanh_sang": ("Xanh sáng", "sang"),
    "sepia": ("Sepia", "sang"),
    "thuy_mac": ("Thủy mặc", "sang"),
    "cung_dinh": ("Cung đình", "sang"),
    "thanh_hoa": ("Thanh Hoa", "sang"),
    "van_phong_toi": ("Văn phòng tối", "toi"),
    "than_chi": ("Than chì", "toi"),
    "tim_dem": ("Tím đêm", "toi"),
    "xanh_dem": ("Xanh đêm", "toi"),
    "reu_rung": ("Rêu rừng", "toi"),
    "thuy_mac_toi": ("Thủy mặc đêm", "toi"),
    "cung_dinh_toi": ("Cung đình đêm", "toi"),
    "thanh_hoa_toi": ("Thanh Hoa đêm", "toi"),
}
BO_CUC = ("van_phong", "co_dien", "tro_chuyen", "dong_gio", "so_do")
SAP_XEP_DU_AN = ("co_dinh", "moi_nhat", "a_z")
CHE_DO = ("sang", "toi", "he_thong")

MAC_DINH = {
    "du_an_dang_mo": "",  # đang xem
    "du_an_mo": [],  # mọi dự án đang mở, kể cả chạy nền
    "du_an_gan_day": [],  # thứ tự cố định, dự án mới thêm đứng đầu
    "du_an_ghim": [],
    "du_an_luc": {},  # đường dẫn -> lần cuối người dùng nhắn tin trong dự án
    "giao_dien": {"che_do": "he_thong", "chu_de_sang": "van_phong_sang", "chu_de_toi": "van_phong_toi",
                  "bo_cuc": "van_phong", "thu_gon_thanh_ben": True, "sap_xep_du_an": "co_dinh",
                  "thong_bao": {"taskbar": True, "noi": True, "tin": True},  # khi cửa sổ app không ở trước mặt
                  "tro_ly": {"an": False, "phai": True, "y": 0.55}},  # bong bóng: mép phải hay trái, cao bao nhiêu phần cửa sổ
    # Số lượt gọi tối đa mỗi AI trong 60 phút; AI không có tên ở đây thì không giới hạn
    "gioi_han_moi_gio": {"antigravity": 20},
    # Số tin nội bộ liên tiếp giữa các AI trước khi tạm dừng chờ người dùng
    "toi_da_luot_noi_bo": 8,
    "canh_treo": {"im_phut": 5, "toi_da_phut": 60},
    "giu_nhat_ky_ngay": 30,
    # Ngưỡng token: vượt thì mở phiên mới kèm bản bàn giao (mỗi người đặt riêng được)
    "nguong_token": 80000,
    # Số lần app tự đánh thức AI (nhắc làm tiếp) tối đa mỗi ngày
    "tu_danh_thuc_moi_ngay": 40,
    # Tài khoản Claude: [{"ten": "..."}]; thư mục CLAUDE_CONFIG_DIR do app tạo trong du-lieu
    "tai_khoan_claude": [],
    # Chỉ định đường dẫn CLI riêng (để trống: tự tìm). Ví dụ {"claude": ["C:/.../claude.exe"]}
    "lenh_ai": {},
    # Trợ lý của công ty: AI đang dùng ("" = chưa chọn), số thứ tự cuộc chat hiện tại
    "tro_ly_ai": "",
    "tro_ly_chuyen": 1,
    "tro_ly_mo_hinh": "",
    "tro_ly_muc_nghi": "",
    "tro_ly_da_xem": [],  # khóa các thẻ đã thấy khi mở trợ lý: số đỏ không đếm nữa
    # Sao lưu mỗi ngày: thư mục người dùng chọn ("" = chưa bật), lần cuối lưu xong, lỗi lần gần nhất
    "sao_luu": {"thu_muc": "", "lan_cuoi": 0, "loi": ""},
    # Điều khiển từ điện thoại qua Cloudflare: chỉ lưu bản băm mã của từng điện thoại đã quét QR
    "dien_thoai": {"bat": False, "ma_bam": [], "lan_cuoi": None,
                   "dia_chi": "", "khoa_may": ""},  # khoa_may do Windows mã hóa
}


def _tron(goc: dict, them: dict) -> dict:
    kq = copy.deepcopy(goc)
    for k, v in (them or {}).items():
        if isinstance(v, dict) and isinstance(kq.get(k), dict):
            kq[k] = _tron(kq[k], v)
        else:
            kq[k] = v
    return kq


class CaiDat:
    def __init__(self, duong: Path | None = None):
        self.duong = Path(duong or THU_MUC_DU_LIEU / "cai-dat.json")
        self._khoa = threading.RLock()
        self.du_lieu = _tron(MAC_DINH, doc_json(self.duong, {}) or {})

    def __getitem__(self, k):
        return self.du_lieu[k]

    def get(self, k, mac_dinh=None):
        return self.du_lieu.get(k, mac_dinh)

    def ghi(self):
        with self._khoa:
            ghi_json(self.duong, self.du_lieu)

    def dat(self, k, v):
        with self._khoa:
            self.du_lieu[k] = v
            self.ghi()

    def thay(self, du_lieu: dict):
        """Thay cả bộ cài đặt (khôi phục bản sao lưu)."""
        with self._khoa:
            self.du_lieu = _tron(MAC_DINH, du_lieu)
            self.ghi()

    def cap_nhat_giao_dien(self, thay: dict) -> dict:
        """Chỉ nhận giá trị hợp lệ; trả về giao diện sau khi đổi."""
        gd = dict(self.du_lieu["giao_dien"])
        if thay.get("che_do") in CHE_DO:
            gd["che_do"] = thay["che_do"]
        if thay.get("bo_cuc") in BO_CUC:
            gd["bo_cuc"] = thay["bo_cuc"]
        for k, loai in (("chu_de_sang", "sang"), ("chu_de_toi", "toi")):
            if CHU_DE.get(thay.get(k), ("", ""))[1] == loai:
                gd[k] = thay[k]
        if isinstance(thay.get("thu_gon_thanh_ben"), bool):
            gd["thu_gon_thanh_ben"] = thay["thu_gon_thanh_ben"]
        if thay.get("sap_xep_du_an") in SAP_XEP_DU_AN:
            gd["sap_xep_du_an"] = thay["sap_xep_du_an"]
        tl = thay.get("tro_ly")
        if isinstance(tl, dict):
            gd["tro_ly"] = {**gd["tro_ly"], **{k: tl[k] for k in ("an", "phai") if isinstance(tl.get(k), bool)}}
            if type(tl.get("y")) in (int, float) and 0 <= tl["y"] <= 1:
                gd["tro_ly"]["y"] = tl["y"]
        tb = thay.get("thong_bao")
        if isinstance(tb, dict):
            gd["thong_bao"] = {k: tb[k] if isinstance(tb.get(k), bool) else cu for k, cu in gd["thong_bao"].items()}
        self.dat("giao_dien", gd)
        return gd

    def cap_nhat_chung(self, thay: dict):
        with self._khoa:
            if isinstance(thay.get("gioi_han_moi_gio"), dict):
                self.du_lieu["gioi_han_moi_gio"] = {
                    k: max(0, int(v)) for k, v in thay["gioi_han_moi_gio"].items() if str(v).lstrip("-").isdigit()}
            if thay.get("toi_da_luot_noi_bo") is not None:
                self.du_lieu["toi_da_luot_noi_bo"] = min(50, max(2, int(thay["toi_da_luot_noi_bo"])))
            if isinstance(thay.get("canh_treo"), dict):
                ct = dict(self.du_lieu["canh_treo"])
                for k, tran in (("im_phut", 120), ("toi_da_phut", 600)):
                    if thay["canh_treo"].get(k) is not None:
                        ct[k] = min(tran, max(1, int(thay["canh_treo"][k])))
                self.du_lieu["canh_treo"] = ct
            if thay.get("nguong_token") is not None:
                self.du_lieu["nguong_token"] = min(1_000_000, max(10_000, int(thay["nguong_token"])))
            if thay.get("tu_danh_thuc_moi_ngay") is not None:
                self.du_lieu["tu_danh_thuc_moi_ngay"] = min(500, max(0, int(thay["tu_danh_thuc_moi_ngay"])))
            if thay.get("giu_nhat_ky_ngay") is not None:
                self.du_lieu["giu_nhat_ky_ngay"] = min(3650, max(0, int(thay["giu_nhat_ky_ngay"])))
            self.ghi()
