# Quy tắc làm việc cho AI (Claude Code, Antigravity) trong dự án HM Ai Office 2.0

Người dùng là người Việt, không rành kỹ thuật. Luôn trả lời bằng **tiếng Việt**, ngắn gọn, dễ hiểu.

## Căn cứ
- `docs/VAN-PHONG-AI-TONG-HOP.md` là **căn cứ duy nhất**, người dùng đã duyệt. Muốn đổi điều gì trong đó thì hỏi người dùng trước rồi mới sửa tài liệu.
- `BAN-GIAO.md` ghi đang làm tới đâu và cấu trúc code. **Đọc tệp này trước tiên** khi bắt đầu phiên mới, khỏi phải quét lại cả dự án.
- `HUONG-DAN.md` là hướng dẫn dùng app cho người dùng.
- `docs/VAN-PHONG-AI-Y-DA-CHOT.md` (tài liệu gốc) và `docs/AI_AGENT_TEAM_SPEC.md` chỉ để tham khảo.

## Cách làm với người dùng
- Trước khi lập kế hoạch, thiết kế hay viết code cho một bước, **hỏi những chỗ cần quyết bằng lựa chọn để bấm**. Lựa chọn nên dùng đặt đầu tiên và ghi "(khuyên dùng)". Cho người dùng thấy hướng đi trước khi làm.
- Sự thật thì tự tra trong code, tài liệu, nhật ký. Chỉ hỏi người dùng những quyết định.
- Xong mỗi bước thì **dừng, báo kết quả, chờ duyệt**, trừ khi người dùng bảo làm liền.
- Chỗ nào tài liệu ghi "cần thử" thì thử trước với CLI thật, rồi báo kết quả.
- Tài liệu sai hoặc mâu thuẫn với code thì **báo người dùng trước**, không tự đổi hướng.
- Sửa xong thì chạy bộ kiểm tra: `.venv\Scripts\python -m unittest discover -s tests` (hoặc `chay-thu-tu-dong.bat`). Thêm kiểm tra cho phần mới. Thử với Claude và agy thật bằng `thu-cli-that.bat`.
- Ghi lại trạng thái mới vào `BAN-GIAO.md` trước khi kết thúc phiên.

## Không làm (tài liệu tổng hợp mục 16)
- Không đọc, chép hay giữ mã đăng nhập hoặc tệp đăng nhập của bất kỳ AI nào. Ngoại lệ người dùng chọn: key DeepSeek họ tự dán trong app, Windows mã hóa (`deepseek.py`). AI không hỏi, không đọc, không in key này.
- Không dùng `--dangerously-skip-permissions`, `bypassPermissions`, `acceptEdits`, `auto`, `--disallowedTools`, `--bare`, `--allow-account-switch`. Không để ACP tự đồng ý mọi quyền.
- Không gọi thẳng API của mô hình thay cho CLI chính thức. Không dùng mã đăng nhập gói Claude hay ChatGPT để gọi API. Không giả làm CLI chính thức. Không dùng proxy Antigravity. Không sửa tệp của Antigravity (ví dụ `app.asar`).
- Không để telemetry chạy: Claude đặt `DISABLE_TELEMETRY=1`, `DISABLE_ERROR_REPORTING=1`, `DISABLE_AUTOUPDATER=1`; agy chạy `acp --disable-telemetry`.
- Không xoay vòng tài khoản để né hạn mức. Không chạy tự động liên tục, không hẹn giờ khi người dùng vắng mặt.
- Không đo ngân sách bằng tiền (riêng DeepSeek được hiện số dư). App không tự chuyển sang DeepSeek hay model đắt hơn.

## Việc lặp lại và skill
- Xong một quy trình từ 3 bước trở lên, một chuỗi lệnh build/test hay lặp, hoặc sửa lại một lỗi cũ thì dùng skill `auto-skillify` để đếm vào `~/.agents/pattern-log.md`. Lặp lần thứ 2 thì **hỏi người dùng**, đồng ý rồi mới tạo skill.
- Skill của dự án để riêng theo vai: `.agents/skills-theo-vai/<vai>/<tên-skill>/SKILL.md`, ví dụ `lap-trinh`, `giao-dien`, `kiem-thu`, `truong-nhom`.
- Mỗi AI chỉ tạo, đọc và dùng skill trong thư mục vai của mình. Không chép sang vai khác, không đưa vào `~/.agents/skills` hay nối sang AI khác, trừ khi người dùng bảo. Đầu việc thì xem thư mục vai của mình có skill hợp không.

## Quy ước code
- Python thuần (3.11 trở lên), giao diện Preact + htm tải sẵn trong `giao_dien/thu-vien` (không gọi mạng khi chạy).
- Tên biến, hàm, tệp viết tiếng Việt không dấu như code đang có. Mọi chữ người dùng thấy là tiếng Việt có dấu.
- Gọi lệnh ngoài thì truyền danh sách tham số, không dùng `shell=True` (trừ lệnh test/build người dùng đã duyệt, xem `cong_kiem.py`). Luôn đặt rõ UTF-8.
- Chạy trên Windows: chú ý tệp bị khóa khi tiến trình còn mở, đường dẫn có dấu, CRLF.
- Không đụng `du-lieu/` (dữ liệu của người dùng) và `.venv/`.
