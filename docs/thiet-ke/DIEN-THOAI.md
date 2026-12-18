# Điều khiển app từ điện thoại (qua Tailscale)

Trạng thái: người dùng đã duyệt 18/12/2026. **Bước 1–3 xong** (máy chủ `vanphong/p_dien_thoai.py`, `tests/test_dien_thoai.py`; Cài đặt `giao_dien/js/dien-thoai.js`).

## Mục đích
Bạn để máy tính bật, ra ngoài vẫn dùng điện thoại xem và điều khiển Văn phòng AI: đọc chat, trả lời thẻ, duyệt quyền, giao việc.
Giống tính năng điều khiển từ xa của Claude / Antigravity.

## Đã chốt với người dùng
- Đi qua **Tailscale**. Cài đặt có hai cách nối (người dùng chọn, 18/12/2026):
  - **Chỉ mạng riêng** (mặc định): `tailscale serve`, điện thoại cũng phải cài và bật Tailscale.
  - **Mở từ mọi nơi**: `tailscale funnel`, địa chỉ mở ra Internet, điện thoại không cần cài gì. Mọi yêu cầu thiếu mã điện thoại đều bị chặn (kể cả tệp giao diện).
- Không dùng ngrok, Cloudflare.
- Điện thoại vào app bằng **mã QR dùng một lần**. Vào được rồi thì **điện thoại nhớ luôn**, kể cả khi mở lại app.
- Có **nút Đổi mã** trên máy tính: bấm là mọi điện thoại đã vào đều bị đẩy ra ngay, phải quét QR mới.
- Có **nút Bật/Tắt trong Cài đặt**. App tự chạy lệnh `tailscale serve`, và tự đóng cổng khi tắt app.
- **Sửa giao diện cho dùng được trên điện thoại.** Không làm giao diện riêng.

## Cách làm
- App **vẫn chỉ nghe ở 127.0.0.1**. `tailscale serve --bg --https=443 http://127.0.0.1:<cổng>` nhận kết nối từ máy trong mạng Tailscale của bạn, tự cấp https, rồi chuyển vào app.
- Khi bật, app đọc tên máy trong Tailscale (`tailscale status --json`, mục `Self.DNSName`, ví dụ `may-nha.tail1234.ts.net`). Máy chủ nhận thêm Host này, ngoài `127.0.0.1` và `localhost`.
- Nút **"Mở trên điện thoại"** tạo mã một lần (có sẵn `tao_ma_mot_lan`, hết hạn sau 2 phút) rồi hiện QR cho link `https://<tên máy>/?ma=<mã>`.
- Quét xong, điện thoại nhận một **mã điện thoại** riêng, lưu lâu dài trong cookie (HttpOnly, Secure, giữ 1 năm). Mã này khác mã của cửa sổ trên máy tính. App chỉ lưu **bản băm** (SHA-256) của mã điện thoại trong cài đặt, nên mở lại app điện thoại vẫn vào được.
- Mọi yêu cầu đi qua tên máy Tailscale **đều phải có mã điện thoại đúng**, kể cả khi đã có mã giao diện. Nhờ vậy, bấm **Đổi mã** (tạo mã điện thoại mới, bỏ bản băm cũ) là điện thoại đang mở cũng bị chặn ngay.
- Để nhận ra thiết bị lạ, Cài đặt ghi **lần cuối điện thoại vào**: giờ và loại máy (lấy từ trình duyệt, ví dụ "iPhone, Safari").
- Tắt (bằng nút, hoặc khi đóng app): `tailscale serve --https=443 off`, rồi bỏ Host Tailscale khỏi danh sách nhận.
- Mã QR vẽ bằng thư viện JS `qrcode-generator` (MIT). Tải một lần qua `tai-thu-vien.ps1` từ jsDelivr, ghi mã băm vào `NGUON.txt` như các thư viện khác. Khi chạy app không gọi mạng.
- Giao diện ở màn hẹp (dưới 760px):
  - thanh bên thành nút mở/đóng;
  - khung chat, thẻ hỏi, bảng việc, bảng lỗi kiểm định vừa chiều ngang;
  - nút đủ to để bấm bằng tay.

## Giới hạn (nói rõ với người dùng)
- Máy tính phải bật, không ngủ, cửa sổ app phải mở. Tắt chế độ ngủ là việc của bạn.
- Ai lấy được điện thoại đang mở khóa của bạn thì vào được app, cho tới khi bạn bấm Đổi mã trên máy tính.
- Ai đã vào mạng Tailscale của bạn và có mã thì vào được app. Đừng chia sẻ mạng Tailscale cho người khác.
- Cài Tailscale và đăng nhập trên máy tính và điện thoại là việc bạn tự làm. App không đụng tới tài khoản Tailscale.

## Không làm
- Không mở cổng ra Internet công khai, trừ khi người dùng chọn "Mở từ mọi nơi" (Funnel).
- Không đổi nơi app nghe (vẫn 127.0.0.1).
- Không để app tự chạy việc khi bạn vắng mặt. Điện thoại chỉ là chỗ bạn ra lệnh.

## Đổi tài liệu tổng hợp
Mục 16, dòng "Máy chủ cục bộ chỉ nghe ở 127.0.0.1…", ghi thêm:
"Người dùng bật được điều khiển từ điện thoại qua Tailscale Serve (mạng riêng, không công khai). Khi đó máy chủ nhận thêm Host tên máy Tailscale, điện thoại vào bằng mã QR dùng một lần, sau đó nhớ bằng mã điện thoại (app chỉ lưu bản băm, có nút Đổi mã)."

## Các bước (mỗi bước có cách kiểm)
1. Máy chủ: danh sách Host nhận được thay đổi lúc chạy. Thêm lệnh `dien_thoai_bat`, `dien_thoai_tat`, `dien_thoai_ma` (gọi `tailscale` bằng danh sách tham số, UTF-8, có thời hạn chờ).
   → Kiểm: bài kiểm tra với lệnh `tailscale` giả. Host lạ bị chặn, Host Tailscale vào được sau khi bật và bị chặn lại sau khi tắt. Qua Host Tailscale mà thiếu mã điện thoại hoặc sai mã thì bị chặn. Mở lại app vẫn vào được. Đổi mã thì mã cũ bị chặn ngay. Chưa cài Tailscale thì báo lỗi dễ hiểu.
2. Cài đặt: mục "Điều khiển từ điện thoại" (Bật/Tắt, hiện tên máy, nút hiện QR, nút Đổi mã, lần cuối vào). Tải thư viện QR.
   → Kiểm: xem trên trình duyệt, quét thử bằng camera.
3. Giao diện màn hẹp.
   → Kiểm: xem ở khổ 375×812 các trang Văn phòng, Bảng việc, Kiểm định, thẻ hỏi, xin quyền.
4. Thử thật (sau khi bạn đã cài Tailscale trên hai máy): bật, quét QR, tắt Wi-Fi điện thoại rồi dùng 4G.
   → Kiểm: bạn báo lại. Sau đó cập nhật tài liệu.
