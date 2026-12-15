---
name: ra-soat-git-diff
description: Cách rà soát phần code nhân viên đã đổi trước khi đề xuất đưa vào dự án chính.
---

# Rà soát phần code đã đổi

1. Đọc lại mục tiêu và từng tiêu chí xong của việc. Tiêu chí nào chưa có bằng chứng trong code hoặc kết quả test thì coi là chưa đạt.
2. Đọc phần code đã đổi: logic đúng chưa, trường hợp biên (rỗng, 0, số âm, lỗi mạng…), thông báo lỗi có rõ không.
3. Tìm thứ thừa: tệp ngoài phạm vi, đoạn debug, đổi định dạng không cần thiết, phụ thuộc mới không nói trước.
4. Test: có test cho phần mới không, test có kiểm đúng điều cần kiểm không.
5. Còn lỗi thì trả lại kèm danh sách lỗi cụ thể (tệp, dòng, vì sao, sửa thế nào). Hết lỗi thì đề xuất gộp, tóm tắt cho người dùng bằng lời dễ hiểu.
