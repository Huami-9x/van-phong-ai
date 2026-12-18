---
name: so-tai-lieu-voi-code
description: Khi cần kiểm tra tài liệu, kế hoạch, README của dự án có còn khớp với code hiện tại không. Chỉ báo chỗ lệch, không tự sửa.
---

# So tài liệu với code

Ý tưởng lấy từ phần "drift report" của Elephant-Goldfish Model (Google, giấy phép Apache 2.0).

## Cách làm
1. Xác định thư mục hoặc danh sách tài liệu cần so. Chưa rõ thì hỏi.
2. Làm lần lượt từng tài liệu:
   - Đọc tài liệu và ghi lại những gì nó hứa: tính năng, tên tệp, hàm, lớp, trường dữ liệu, con số.
   - Tìm phần code tương ứng. Tài liệu không ghi đường dẫn thì tìm theo tên. Đọc code **hiện tại**, không dựa vào trí nhớ.
   - So sánh và chỉ ghi **chỗ lệch**:
     - Thiếu tính năng: tài liệu có nhưng code không có.
     - Thiếu trường: lớp hoặc dữ liệu thiếu trường đã ghi trong tài liệu.
     - Làm tắt: gán cứng giá trị ở chỗ đã định tính toán.
     - Khác cách làm: code dùng thư viện hoặc cấu trúc khác với tài liệu.
     - Code có phần quan trọng mà không tài liệu nào nhắc tới.
3. Mỗi chỗ lệch phải có **đủ hai bằng chứng**: chỗ trong tài liệu (tệp:dòng) và chỗ trong code (tệp:dòng, hoặc đã tìm những gì mà không thấy).
4. Phân loại từng chỗ lệch:
   - **Chưa làm**: code không có dấu vết.
   - **Cố ý khác**: có commit, ghi chú hoặc tài liệu sau ghi lại lý do.
   - **Khác không rõ lý do**.
5. Chấm mức **Cao / Vừa / Thấp**, kèm một câu lý do. Mức Cao là khi ai tin tài liệu sẽ làm ra thứ bị hỏng.
6. Đề xuất một hướng xử lý: sửa code, sửa tài liệu cho khớp code, hoặc chấp nhận khác biệt và ghi lý do. Chỗ "cố ý khác" thì không đề xuất sửa code.

## Báo cáo
Ghi vào `<YYYY-MM-DD>_SO_TAI_LIEU.md`, mỗi tài liệu một mục, mức Cao lên trước:

```
## <tên tài liệu>
* **[Cao] Chưa làm**: <mô tả chỗ lệch>
  * Tài liệu: <tệp:dòng — nội dung yêu cầu>
  * Code: <tệp:dòng, hoặc đã tìm gì mà không thấy>
  * Lý do mức độ: <một câu>
  * Đề xuất: <Sửa code | Sửa tài liệu | Chấp nhận khác biệt>
```

Tài liệu nào khớp hoàn toàn thì ghi "Không thấy chỗ lệch."

**Không tự sửa code hay tài liệu.** Báo cáo chỉ đề xuất; Trưởng nhóm hoặc người dùng duyệt rồi mới giao việc sửa.
