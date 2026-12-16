"""Chức danh theo ngành nghề. Có sẵn vài ngành; ngành khác thì trưởng nhóm gợi ý một lần rồi lưu lại dùng mãi
(du-lieu/nganh-nghe.json, chung cho mọi dự án), khỏi tốn lượt AI tra lại."""

import threading
from pathlib import Path

from .kien_thuc import slug
from .tien_ich import doc_json, ghi_json

_KHOA = threading.Lock()


def _n(ten, tu_khoa, *doi):
    return {"ten": ten, "tu_khoa": tu_khoa.split(", "), "doi": [{"ten": t, "vai": v, "nhiem_vu": n, "chon": True} for t, v, n in doi]}


# khớp ngang nhau thì ngành đứng trước thắng: phần mềm để cuối vì ngành nào cũng có thể nhắc tới "website", "app"
CO_SAN = {
    "seo": _n("SEO", "seo, từ khóa, backlink, google search, thứ hạng, onpage, offpage",
              ("Từ khóa", "Nghiên cứu từ khóa", "Tìm từ khóa, ý định tìm kiếm, phân tích đối thủ, lập bản đồ từ khóa"),
              ("Viết bài SEO", "Biên tập nội dung SEO", "Viết bài chuẩn SEO theo từ khóa và dàn ý"),
              ("SEO kỹ thuật", "Chuyên viên SEO kỹ thuật", "Kiểm tốc độ, cấu trúc trang, schema, liên kết nội bộ"),
              ("Phân tích", "Phân tích số liệu", "Đọc số liệu thứ hạng, lượt truy cập và đề xuất cải thiện")),
    "marketing": _n("Marketing", "marketing, quảng cáo, chiến dịch, thương hiệu, facebook ads, google ads, truyền thông, khách hàng tiềm năng",
                    ("Chiến lược", "Chuyên viên chiến lược marketing", "Phân tích thị trường, khách hàng mục tiêu, lập kế hoạch chiến dịch"),
                    ("Viết quảng cáo", "Copywriter", "Viết tiêu đề, bài quảng cáo, email, trang đích"),
                    ("Quảng cáo", "Chuyên viên quảng cáo", "Lập cấu trúc chiến dịch, nhóm đối tượng, phương án thử A/B"),
                    ("Phân tích", "Phân tích hiệu quả", "Theo dõi số liệu và đề xuất tối ưu")),
    "noi-dung-video": _n("Nội dung, video, mạng xã hội", "video, youtube, tiktok, kịch bản, kênh, podcast, mạng xã hội, reels, nội dung",
                         ("Ý tưởng", "Biên tập ý tưởng", "Tìm chủ đề, xu hướng, lập lịch nội dung"),
                         ("Kịch bản", "Biên kịch", "Viết kịch bản, lời dẫn, câu mở đầu"),
                         ("Hình ảnh", "Chỉ đạo hình ảnh", "Phân cảnh, gợi ý hình minh họa, ảnh bìa")),
    "ban-hang": _n("Bán hàng, thương mại điện tử", "bán hàng, shop, shopee, lazada, thương mại điện tử, cửa hàng, sản phẩm, đơn hàng",
                   ("Sản phẩm", "Chuyên viên sản phẩm", "Viết mô tả sản phẩm, phân loại, so sánh giá"),
                   ("Chăm khách", "Chăm sóc khách hàng", "Soạn câu trả lời mẫu, quy trình đổi trả"),
                   ("Vận hành", "Vận hành gian hàng", "Lập quy trình đơn hàng, tồn kho, báo cáo")),
    "du-lieu": _n("Phân tích dữ liệu, nghiên cứu", "dữ liệu, data, phân tích dữ liệu, nghiên cứu, báo cáo, thống kê, khảo sát",
                  ("Thu thập", "Thu thập dữ liệu", "Tìm nguồn, thu thập và làm sạch dữ liệu"),
                  ("Phân tích", "Phân tích dữ liệu", "Tính toán, vẽ biểu đồ, tìm điểm đáng chú ý"),
                  ("Báo cáo", "Viết báo cáo", "Viết kết luận dễ hiểu kèm nguồn và giới hạn")),
    "thiet-ke": _n("Thiết kế", "thiết kế, logo, banner, nhận diện, poster, ui, ux, đồ họa",
                   ("Ý tưởng", "Giám đốc sáng tạo", "Tìm hướng hình ảnh, phong cách, bảng màu"),
                   ("Thiết kế", "Thiết kế đồ họa", "Làm bản thiết kế theo hướng đã chọn"),
                   ("Soát lỗi", "Kiểm duyệt thiết kế", "Kiểm tính nhất quán, độ đọc được, đúng yêu cầu")),
    "giao-duc": _n("Giáo dục, đào tạo", "giáo dục, dạy học, khóa học, bài giảng, giáo án, đào tạo, học sinh, đề thi, ôn thi",
                   ("Chương trình", "Thiết kế chương trình", "Lập khung chương trình, mục tiêu từng bài"),
                   ("Soạn bài", "Soạn bài giảng", "Viết bài giảng, ví dụ, bài tập"),
                   ("Kiểm tra", "Kiểm tra học liệu", "Soát đúng sai, độ khó, soạn câu hỏi đánh giá")),
    "ke-toan": _n("Kế toán, tài chính", "kế toán, tài chính, thuế, hóa đơn, ngân sách, sổ sách, chi phí, dòng tiền",
                  ("Sổ sách", "Kế toán tổng hợp", "Sắp xếp chứng từ, lập bảng, đối chiếu số liệu"),
                  ("Phân tích", "Phân tích tài chính", "Phân tích chi phí, dòng tiền, lập dự toán"),
                  ("Kiểm soát", "Kiểm soát số liệu", "Soát lại phép tính và điểm bất thường")),
    "viet-sach": _n("Viết sách, truyện", "sách, truyện, tiểu thuyết, ebook, bản thảo, nhân vật",
                    ("Dàn ý", "Biên tập cấu trúc", "Lập dàn ý, mạch truyện, hồ sơ nhân vật"),
                    ("Viết", "Người viết", "Viết từng chương theo dàn ý"),
                    ("Biên tập", "Biên tập viên", "Soát lỗi, giọng văn, tính nhất quán")),
    "phan-mem": _n("Phần mềm, web, ứng dụng (IT)", "phần mềm, website, web, app, ứng dụng, code, lập trình, api, tool, công cụ, bot, game",
                   ("Lập trình 1", "Lập trình", "Viết code theo việc được giao"),
                   ("Kiểm thử 1", "Kiểm thử", "Viết và chạy test, tìm lỗi trước khi gộp"),
                   ("Giao diện 1", "Thiết kế giao diện", "Làm giao diện dễ dùng, dùng được trên điện thoại")),
}
CHUNG = _n("Việc chung", "", ("Thực hiện 1", "Người thực hiện", "Làm các việc trưởng nhóm giao"),
           ("Kiểm tra 1", "Người kiểm tra", "Soát kết quả trước khi đưa bạn duyệt"))


def ds(tep: Path) -> dict:
    """Ngành có sẵn, cộng ngành đã nhớ (bản đã nhớ thắng vì người dùng từng sửa)."""
    return {**CO_SAN, **(doc_json(tep, {}) or {})}


def tim(tep: Path, muc_dich: str) -> str:
    """Ngành khớp nhiều từ khóa nhất; không khớp thì trống."""
    chu = " ".join(slug(x) for x in (muc_dich or "").split())
    chu = f"-{'-'.join(chu.split())}-"
    diem = {ma: sum(1 for k in n["tu_khoa"] if k.strip() and f"-{slug(k)}-" in chu) for ma, n in ds(tep).items()}
    ma = max(diem, key=diem.get)
    return ma if diem[ma] else ""


def nho(tep: Path, ma: str, ten: str, tu_khoa: list, doi: list) -> None:
    with _KHOA:
        da = doc_json(tep, {}) or {}
        da[ma] = {"ten": ten, "tu_khoa": [str(x)[:40] for x in tu_khoa if str(x).strip()][:20],
                  "doi": [{"ten": p["ten"], "vai": p["vai"], "nhiem_vu": p["nhiem_vu"], "chon": bool(p.get("chon", True))} for p in doi]}
        ghi_json(tep, da)
