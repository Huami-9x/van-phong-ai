"""Dữ liệu mẫu cho bước 1: chưa nối AI, chỉ để xem và bấm thử giao diện.

Từ bước 2 trở đi, đội, tin và thẻ thật thay cho phần này.
"""

import time

DOI_MAU = [
    {"id": "truong_nhom", "ten": "Trưởng nhóm", "ai": "claude", "vai": "Trưởng nhóm", "la_truong_nhom": True,
     "trang_thai": "dang_ra_soat", "viec_hien_tai": "Đang xem việc #12 của Lập trình 1. Không sửa code.",
     "thu_muc": "", "luot": {"muc": "xanh", "chu": "Đã dùng 35%, mở lại lúc 17:00"}, "chua_doc": 0},
    {"id": "laptrinh1", "ten": "Lập trình 1", "ai": "antigravity", "vai": "Lập trình", "la_truong_nhom": False,
     "trang_thai": "cho_duyet", "viec_hien_tai": "Xong #12 Thêm hàm chia(). 2 tệp đổi, test 8/8 đạt.",
     "thu_muc": "vp/laptrinh1", "luot": {"muc": "vang", "chu": "Sắp hết lượt, mở lại lúc 14:30"}, "chua_doc": 0},
    {"id": "kiemthu1", "ten": "Kiểm thử 1", "ai": "claude", "vai": "Kiểm thử", "la_truong_nhom": False,
     "trang_thai": "xin_quyen", "viec_hien_tai": "Đang làm #13 Viết test cho số âm (2 phút).",
     "thu_muc": "vp/kiemthu1", "luot": {"muc": "xam", "chu": "Chưa có số liệu"}, "chua_doc": 2},
]

TEN_AI = {"claude": "Claude", "antigravity": "Antigravity", "codex": "Codex"}

TRANG_THAI = {
    "chua_ket_noi": ("Chưa kết nối", "xam"), "san_sang": ("Sẵn sàng", "xanh"), "dang_lam": ("Đang làm", "xanh-duong"),
    "dang_ra_soat": ("Đang rà soát", "xanh"), "cho_duyet": ("Chờ duyệt", "xanh-duong"),
    "xin_quyen": ("Xin quyền", "vang"), "bi_chan": ("Bị chặn", "vang"), "loi": ("Lỗi", "do"),
}

VIEC_MAU = [
    {"ma": 12, "tieu_de": "Thêm hàm chia()", "nguoi": "laptrinh1", "trang_thai": "cho_duyet",
     "tep": ["tinh_toan.py", "test_tinh_toan.py"]},
    {"ma": 13, "tieu_de": "Viết test cho số âm", "nguoi": "kiemthu1", "trang_thai": "dang_lam",
     "tep": ["test_tinh_toan.py"]},
    {"ma": 14, "tieu_de": "Giao diện máy tính", "nguoi": "", "trang_thai": "cho_lam", "tep": ["giao_dien.py"],
     "bi_chan_boi": [12]},
    {"ma": 10, "tieu_de": "Hàm cộng, trừ", "nguoi": "laptrinh1", "trang_thai": "xong", "tep": ["tinh_toan.py"]},
    {"ma": 11, "tieu_de": "Hàm nhân", "nguoi": "laptrinh1", "trang_thai": "xong", "tep": ["tinh_toan.py"]},
]


def _luc(phut_truoc: int) -> float:
    return time.time() - phut_truoc * 60


def tin_mau() -> list[dict]:
    return [
        {"nguoi": "truong_nhom", "den": "laptrinh1", "loai": "giao_viec", "luc": _luc(9),
         "noi_dung": "Thêm hàm chia(a, b) vào máy tính, kèm test. Tệp dự kiến sửa: tinh_toan.py, test_tinh_toan.py."},
        {"nguoi": "laptrinh1", "den": "truong_nhom", "loai": "hoi_lai", "luc": _luc(8),
         "noi_dung": "Chia cho 0 thì báo lỗi hay trả về None? Test cũ chưa có trường hợp này."},
        {"nguoi": "he_thong", "loai": "he_thong", "luc": _luc(7),
         "noi_dung": "Trưởng nhóm đã chuyển câu hỏi của Lập trình 1 cho bạn."},
        {"nguoi": "laptrinh1", "den": "truong_nhom", "loai": "bao_cao", "luc": _luc(1),
         "noi_dung": "Đã xong #12, test 8/8 đạt."},
    ]


def the_mau() -> list[dict]:
    return [
        {"loai": "hoi", "nguoi": "truong_nhom", "tieu_de": "Lập trình 1 cần bạn quyết", "cau_hoi": [
            {"hoi": "Chia cho 0 thì xử lý thế nào?", "nhieu": False, "lua_chon": [
                {"nhan": "Báo lỗi ValueError", "mo_ta": "Người gọi biết ngay là sai", "khuyen_dung": True},
                {"nhan": "Trả về None", "mo_ta": "Người gọi phải tự kiểm tra"}]},
            {"hoi": "Có thêm test cho số thập phân không?", "nhieu": True, "lua_chon": [
                {"nhan": "Có, thêm luôn", "khuyen_dung": True}, {"nhan": "Để việc sau"}]}]},
        {"loai": "quyen", "nguoi": "kiemthu1", "ngan": "Kiểm thử 1 (Claude) xin chạy lệnh",
         "chi_tiet": "python -m unittest", "co_luon": True},
        {"loai": "gop", "nguoi": "truong_nhom", "viec": 12, "nhanh": "vp/laptrinh1",
         "tom_tat": "Đã thêm chia() có báo lỗi khi chia cho 0, thêm 2 test. Không đụng tệp nào ngoài dự kiến.",
         "tep": [{"ten": "tinh_toan.py", "them": 9, "bot": 0}, {"ten": "test_tinh_toan.py", "them": 12, "bot": 0}],
         "canh_bao": []},
    ]
