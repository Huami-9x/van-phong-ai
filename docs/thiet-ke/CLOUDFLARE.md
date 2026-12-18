# Điều khiển từ điện thoại qua Cloudflare

Trạng thái: **đã xong cả 4 bước** (18/12/2026). Người dùng đã thử thật bằng điện thoại và cho bỏ cách nối Tailscale làm trước đó (xem lịch sử git nếu cần).

## Mục đích
- Máy tính và điện thoại không cài thêm phần mềm chạy nền nào. Điện thoại chỉ quét mã QR.
- Mỗi người dùng app tự có máy trung gian miễn phí trong tài khoản Cloudflare của mình, không dùng chung.
- App có câu hướng dẫn chép sẵn: đưa cho AI nào cũng được, AI chỉ từng bước, xong dán địa chỉ Cloudflare vào app.

## Cách chạy
Điện thoại → `https://<tên>.<tài khoản>.workers.dev` (Worker + một Durable Object) → kết nối WebSocket do app mở sẵn ra ngoài → máy chủ 127.0.0.1 của app.

- App vẫn chỉ nghe ở 127.0.0.1.
- Máy trung gian chỉ chuyển yêu cầu và trả lời, không lưu nội dung.
- Máy tính tắt hoặc chưa bật điều khiển: điện thoại thấy câu "Máy tính chưa kết nối".

## An toàn
- App tạo một khóa máy tính ngẫu nhiên, giữ trên máy. Trong chương trình trung gian chỉ ghi **bản băm** của khóa. Vì vậy câu hướng dẫn đưa cho AI không chứa bí mật, và người biết địa chỉ cũng không giả làm máy tính được.
- Nút "Mở trên điện thoại" tạo mã QR dùng một lần, hạn 2 phút. Quét xong, điện thoại nhận mã điện thoại riêng trong cookie (HttpOnly, Secure, 1 năm). App chỉ lưu bản băm SHA-256, nên mở lại app điện thoại vẫn vào được.
- Mọi yêu cầu từ điện thoại đều phải có mã điện thoại đúng, kể cả khi đã có mã giao diện. Bấm **Đổi mã** là mọi điện thoại bị chặn ngay. Cài đặt ghi lần cuối vào (giờ, loại máy) để nhận ra thiết bị lạ.
- Ai cầm điện thoại đang mở khóa của bạn thì vào được app, cho tới khi bạn bấm Đổi mã.
- Không chuyển đường `/api/noi-bo/` (cửa dành cho AI trên máy).
- Cloudflare về kỹ thuật đọc được dữ liệu đi qua. App chưa mã hóa hai đầu.

## Hạn mức gói Free (tài liệu Cloudflare, đọc 18/12/2026)
| Mục | Miễn phí mỗi ngày | Một người dùng (ước tính) |
|---|---|---|
| Yêu cầu Worker | 100.000 | dưới 10.000 khi dùng nhiều |
| Yêu cầu Durable Object | 100.000 (20 tin WebSocket gửi vào tính 1) | dưới 10.000 khi dùng nhiều |
| Thời gian Durable Object | 13.000 GB-giây | nối suốt 24 giờ: 10.800 |

- Cơ sở ước tính: mở trang một lần khoảng 40 yêu cầu (16 tệp js, 2 css, 7 thư viện và phông, ảnh), hỏi hạn mức mỗi phút một lần, mỗi lệnh một yêu cầu. Thời gian: 86.400 giây × 128 MB.
- Vượt mức thì báo lỗi tới 0 giờ UTC (7 giờ sáng Việt Nam).
- Cloudflare nói địa chỉ `workers.dev` dành cho dự án cá nhân, không dành cho việc kinh doanh quan trọng.

## Các cách đưa lên Cloudflare
Tài liệu Cloudflare chỉ nêu cách dùng Wrangler (công cụ dòng lệnh, chạy trên Node.js) hoặc nút "Deploy to Cloudflare". Không thấy nói dán thẳng trên trang web được.

| Cách | Cần | Đánh đổi |
|---|---|---|
| Lệnh `npx wrangler` | Node.js trên máy tính lúc cài | Phải có Node.js, nhưng chỉ dùng một lần |
| Nút "Deploy to Cloudflare" | Tài khoản GitHub hoặc GitLab; mã nguồn để công khai | Không cài gì, thêm một tài khoản |

Bản thử dùng lệnh, vì máy này đã có Node.js. Chọn cách cho người khác sau khi bản thử chạy.

## Các bước
1. Máy trung gian (`trung-gian/`) và phần nối trong app (`vanphong/trung_gian.py`, dùng thư viện Python `websocket-client`, `cai-dat.bat` tự cài).
   → Kiểm: chạy Worker ngay trên máy bằng `wrangler dev`; trang, lệnh, luồng tin, ảnh gửi kèm, mất mạng nối lại, sai khóa bị chặn.
2. Cài đặt: cách nối "Cloudflare", ô dán địa chỉ, nút chép câu hướng dẫn.
   → Kiểm: trên trình duyệt và bài kiểm tra.
3. Thử thật: người dùng đăng nhập Cloudflare, đưa lên, tắt Tailscale trên điện thoại, dùng 4G.
   → Kiểm: người dùng báo; xem số yêu cầu thật trên trang Cloudflare so với ước tính.
4. Ổn thì hỏi lại, rồi xóa phần Tailscale và sửa tài liệu tổng hợp.

## Đã thử (bước 1, 18/12/2026)
Chạy chương trình trung gian bằng `wrangler dev` ngay trên máy, app thật nối vào. Chưa đưa lên Cloudflare.
- Không khóa hoặc sai khóa máy tính: bị chặn. Người lạ không có mã điện thoại: bị chặn cả trang lẫn tệp. Cửa của AI (`/api/noi-bo/`): không qua được.
- Quét QR, trang chủ, 58 tệp tải cùng lúc đúng từng byte, gửi gói 10 MB, lệnh, sự kiện đẩy về: đều đạt.
- Máy trung gian tắt rồi mở lại: app tự nối lại, điện thoại cũ vẫn vào được.
- Điện thoại đóng trang: khoảng 44–60 giây sau app mới thôi gửi sự kiện (nhận ra nhờ nhịp giữ kết nối 15 giây), tốn vài tin.

Đưa lên Cloudflare (bước 3): `npx wrangler deploy --var BAM_KHOA:<bản băm>` trong thư mục `trung-gian/`.

## Cài đặt (bước 2, 18/12/2026)
- Mục "Điều khiển từ điện thoại": công tắc, nút "Chép câu hướng dẫn cho AI", ô địa chỉ, Lưu địa chỉ.
- Câu hướng dẫn (`HUONG_DAN_CLOUDFLARE` trong `p_dien_thoai.py`) trỏ tới thư mục `trung-gian/` có sẵn trong app nên không phải dán code; chỉ chứa bản băm của khóa. Dặn AI: không hỏi mật khẩu hay token, chỉ dùng gói Free, hỏi trước khi chạy lệnh.
- Đường dùng nút "Deploy to Cloudflare" (không cần Node.js) để sau khi thử thật.
