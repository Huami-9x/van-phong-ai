---
name: soat-ke-hoach-truoc-khi-lam
description: Trước khi giao việc lớn hoặc sang giai đoạn mới: viết bản kế hoạch rồi nhờ người soát chưa biết gì về cuộc bàn bạc đọc lại, để tìm chỗ thiếu, chỗ mơ hồ, chỗ lệch với code. Không dùng cho việc vặt.
---

# Soát kế hoạch trước khi làm

Ý tưởng lấy từ Elephant-Goldfish Model của Google (giấy phép Apache 2.0): một bên nhớ hết bối cảnh để viết kế hoạch, một bên chưa biết gì để soát lại kế hoạch đó.

Bên viết đã quen với dự án nên hay bỏ qua những điều "ai cũng biết". Bên soát chỉ được đọc bản kế hoạch và code. Chỗ nào bên soát phải đoán là chỗ đó viết chưa rõ.

## Khi nào dùng
- Trước một giai đoạn mới hoặc một tính năng cần quyết định thiết kế.
- Khi cùng một việc đã bị trả lại từ 2 lần trở lên.
- Không dùng cho sửa lỗi nhỏ hay đổi chữ.

## Bước 1: Viết bản kế hoạch (người nhớ bối cảnh)
Viết ra một tệp, ví dụ `ke_hoach_<ten>.md`, gồm:
1. **Mục tiêu**: làm để làm gì, thế nào thì gọi là xong (có con số nếu đo được).
2. **Không làm**: những gì nằm ngoài phạm vi.
3. **Cách làm**: các phần chính, các lựa chọn đã cân nhắc, lý do chọn.
4. **Trường hợp khó**: lỗi, dữ liệu trùng hoặc hỏng, mất kết nối, máy yếu…
5. **Kế hoạch thực hiện**: chia việc nhỏ, việc nào sửa tệp nào, cách kiểm tra từng việc.
6. **Câu hỏi còn mở**: những gì người dùng cần quyết.

Viết xong một phần thì cho người dùng xem phần đó rồi mới viết tiếp. Không dán cả bản dài vào chat; chỉ báo đường dẫn tệp và tóm tắt vài dòng.

## Bước 2: Soát bằng "mắt mới"
Nếu mở được trợ lý phụ mới (không mang theo cuộc trò chuyện) thì giao cho nó **chỉ** bản kế hoạch và các tệp code liên quan. Nếu không mở được thì nói rõ với người dùng rằng lần soát này không hoàn toàn khách quan, rồi tự soát nghiêm theo danh sách dưới đây và chỉ dựa vào những gì viết trong tệp.

Soát lần lượt theo các vòng sau:
1. **Nhìn tổng thể**: kế hoạch có giải đúng vấn đề không? Có cách đơn giản hơn không? Có chỗ nào thỏa hiệp nửa vời không?
2. **Đọc hiểu**: người soát tự kể lại kế hoạch bằng lời của mình. Chỗ nào kể sai hoặc phải đoán thì ghi thành lỗi "viết chưa rõ".
3. **Phản biện thiết kế**: thiếu trường hợp khó, mâu thuẫn, giả định ngầm, cách đặt tên khó hiểu.
4. **Sẵn sàng để làm**: mỗi việc nhỏ đã đủ rõ để nhân viên làm mà không phải hỏi lại chưa? Tên tệp và hàm có khớp với code thật không? Cách kiểm tra có thật sự chạy được không?

## Bước 3: Báo cáo
Ghi vào `bao_cao_soat_<ten>.md` và xếp theo mức độ:
- 🔴 **Chặn**: làm theo thì sẽ hỏng hoặc sai.
- 🟡 **Quan trọng**: nên sửa trước khi giao việc.
- 🟢 **Nhỏ**: sửa cũng được, để sau cũng được.

Mỗi mục 🔴 và 🟡 phải chỉ ra chỗ cụ thể (tên mục hoặc câu trích trong kế hoạch, tên tệp code). Không chỉ ra được thì ghi "chưa kiểm chứng". Viết thẳng, không khen.

## Bước 4: Xử lý và duyệt
- Với từng mục, đề xuất một trong bốn hướng: sửa kế hoạch, giữ nguyên kèm lý do, hỏi người dùng quyết, hoặc bỏ qua.
- Người dùng duyệt thì mới sửa bản kế hoạch. Mỗi vòng chỉ soát lại tối đa 1 lần; còn tồn đọng thì ghi là "chấp nhận".
- Kế hoạch đã được duyệt mới chia thành việc và giao cho nhân viên.

Lưu ý: soát kế hoạch không thay được kiểm thử và rà soát code.
