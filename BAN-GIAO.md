# Bàn giao — Văn phòng AI 2.0 (`C:\Claude\van-phong-ai-2`)

Căn cứ duy nhất là `docs/VAN-PHONG-AI-TONG-HOP.md`, người dùng đã duyệt.

Cách làm với người dùng:
- hỏi bằng thẻ chọn, lựa chọn nên dùng đặt đầu và ghi "(khuyên dùng)";
- chỗ nào ghi "cần thử" thì thử trước;
- giữ đúng danh sách "Không làm";
- tài liệu sai hoặc mâu thuẫn với code thì báo người dùng trước.

## Trạng thái (15/12/2026, đầu phiên)
- **Bước 1–10 đã xong** trong đợt làm liền một mạch theo yêu cầu của người dùng. **Bước 11** (Codex, Copilot, DeepSeek) để sau.
- Bộ kiểm tra tự động: `tests/test_buoc_1.py` và `tests/test_luong.py`, 39 bài, đều đạt.
  - Chạy với CLI giả lập trong `tests/gia/` (`claude_gia.py` nói stream-json, `agy_gia.py` nói ACP).
  - Chạy trên máy: `chay-thu-tu-dong.bat`.
- **Chưa thử với CLI thật.** Người dùng cần chạy `thu-cli-that.bat` rồi gửi `thu-cli-that-ket-qua.txt`. Tệp này kiểm:
  - phiên bản CLI;
  - `CLAUDE_CONFIG_DIR` cho nhiều tài khoản;
  - `agy usage`;
  - Claude có dùng công cụ MCP `giao_viec` không;
  - agy có nhận MCP qua `session/new` không, hay phải dùng khối chữ dự phòng;
  - Claude có gửi `rate_limit_event` không;
  - agy có ghi ra ngoài thư mục riêng được không;
  - agy ở chế độ plan có sửa tệp không.
- Có kết quả thì sửa theo đúng kết quả: ví dụ đổi lệnh `agy usage`, cách đọc `rate_limit_event`, hoặc rào thêm agy.

## Phiên 15/12/2026 kết thúc lúc 16:45 — làm tiếp từ đây
- `thu-cli-that.bat` đã chạy với CLI thật (claude 2.1.346, agy 1.5.31); kết quả ghi ở TONG-HOP mục 14:
  - agy 1.5.31 **xin quyền khi sửa tệp** và khi gọi công cụ MCP (`call_mcp_tool`, ServerName vanphong). App đã xử lý theo loại yêu cầu (p_ket_noi `_quyet_quyen`, nhánh ACP).
  - `agy usage` in bảng chữ (đã đọc được, luot_dung `_bang_agy`).
  - `rate_limit_event` của Claude: phần trăm nằm trong `unifiedWindows` (đã sửa).
- Người dùng đã dùng app thật với dự án thử `C:\Claude\thu-van-phong`: việc #1 (thêm nhân, chia) chạy trọn luồng và **đã gộp vào dự án chính**.
- Sửa cuối phiên, **chưa thử lại trên app thật** (người dùng cần đóng rồi mở lại app):
  - độ dài ngữ cảnh lấy từ lần gọi model cuối; agy không tính ngữ cảnh, không mở phiên mới vì token;
  - chữ đậm và `mã` trong tin.
- Bước tiếp gợi ý: người dùng mở lại app, giao việc thứ hai (ví dụ hàm `luy_thua`), xem số ngữ cảnh, cảnh báo "bộ nhớ đệm nguội", việc dùng lại phiên. Sau đó: bước 11, hoặc chuyển dự án thật sang bản mới.
- Trên máy: `git status` của dự án thử nhìn từ máy ảo báo tệp đổi, chỉ do khác ký tự xuống dòng (CRLF), không phải thay đổi thật.

## Cấu trúc
- **`vanphong/loi.py`**: lớp `VanPhong`, ghép từ các phần dưới đây. Lệnh của giao diện là các hàm `lenh_<tên>`, xử lý thẻ là các hàm `the_<loại>`, công cụ MCP là các hàm `cc_<tên>`.
  - **`p_doi.py`**: đội, trạng thái từng người, phân vai.
  - **`p_ket_noi.py`**:
    - hàng đợi đánh thức (bảng `hang_doi`, cột `ma_luot` để gửi lại khi lượt hỏng);
    - phiên và các lý do mở phiên mới;
    - xin quyền (`_quyet_quyen`);
    - canh treo, hết lượt, tính tiền, dừng, kết nối lại, tạm dừng nội bộ.
  - **`p_viec.py`**:
    - phiếu việc và nhận việc (lệnh UPDATE có điều kiện);
    - giai đoạn, cổng kiểm tra, trả lại (quá 3 lần thì kẹt);
    - gộp vào dự án chính, kiểm tra trên nhánh chính và `git revert`;
    - xung đột, báo việc bị ảnh hưởng;
    - không tiến triển thì chờ lâu dần;
    - dọn khi mở app.
  - **`p_mcp.py`**: công cụ MCP mà AI gọi.
  - **`p_them.py`**: bộ nhớ, kỹ năng, tài khoản, rà soát độc lập (`_mot_luot`), tự nâng cấp tầng 2.
- **`ket_noi.py`**: bộ chuyển Claude (stream-json) và agy (ACP), job object, nhật ký JSONL. **`mcp_vanphong.py`**: máy chủ MCP chạy qua stdio.
- **`git_viec.py`**: worktree, phạm vi tệp (`khop`, `chong_nhau`), gộp. **`cong_kiem.py`**: cổng kiểm tra.
- **`kien_thuc.py`**: bộ nhớ, bài học, bài thử, lời dặn thêm, kho kỹ năng. **`loi_dan.py`**: lời dặn cho từng vai, bản bàn giao 6 mục.
- **`csdl.py`** và `sql/001-khoi-tao.sql`: SQLite của từng dự án.
- **`may_chu.py`**:
  - `/api/lenh` dùng mã giao diện;
  - `/api/noi-bo/mcp` và `/api/noi-bo/xin-quyen` chỉ nhận mã riêng của từng kết nối AI.
- **`giao_dien/js`**:
  - `app.js`, `van-phong.js`, `popup.js`;
  - `the.js` (mọi loại thẻ);
  - `bang-viec.js`;
  - `trang-them.js` (Kỹ năng, Bộ nhớ, Tài khoản);
  - `hop.js` (các hộp thoại).

## Chỗ cần biết
- **agy:** chưa chắc agy nhận máy chủ MCP. Lời dặn cho agy kèm cách gọi công cụ bằng khối chữ `<<<VANPHONG {...} VANPHONG>>>`, app đọc khối này sau mỗi lượt.
- **agy sửa tệp không xin quyền.** Sau mỗi lượt, app so `git status` của dự án chính. Có tệp đổi thì app báo ⚠.
- **Trưởng nhóm không thấy git của nhân viên:** phần code đã đổi được gửi kèm trong tin nhắn báo cáo, tối đa 30.000 ký tự.
- **Việc giao thẳng** có phạm vi trống, nghĩa là không giới hạn phạm vi và không kiểm chồng phạm vi. Bù lại có phần báo việc bị ảnh hưởng.
- **Bài học tầng 1** app tự ghi khi việc bị trả lại. Phần "sửa tay ở dự án chính" **chưa làm**, vì khó phân biệt sửa tay với các commit khác.
- **Tệp thừa:** `vanphong/mau.py` (dữ liệu mẫu của bước 1) không còn dùng nhưng vẫn nằm trên máy. Cần quyền xóa của người dùng mới bỏ được.
