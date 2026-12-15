# Văn phòng AI 2.0 — hướng dẫn

Bản này được viết lại từ đầu theo `docs/VAN-PHONG-AI-TONG-HOP.md` và đã làm xong các bước 1–10 của lộ trình. Bước 11 đã gắn thêm Codex; Copilot và DeepSeek để làm sau.

App cũ ở `C:\Claude\van-phong-ai` vẫn giữ nguyên.

## Cài đặt
1. Bấm đúp `cai-dat.bat`. Lối tắt "Văn phòng AI" trên Desktop sẽ mở bản này.
2. Bấm đúp `chay-thu-tu-dong.bat` để chạy bộ kiểm tra tự động. Bộ này dùng AI giả lập, không tốn lượt.
3. Bấm đúp `thu-cli-that.bat` để thử với Claude và agy **thật**:
   - chạy trong một dự án tạm, tốn khoảng 5–8 lượt AI;
   - kết quả ghi vào `thu-cli-that-ket-qua.txt`, gửi tệp này cho Claude.

## Cách làm việc
1. **Mở dự án.** Ở thanh bên, bấm "Mở thư mục" hoặc "Dự án mới".
   - Lần đầu mở, đội có sẵn: Trưởng nhóm (Claude) và Lập trình 1 (Antigravity).
   - App hiện thẻ "Lệnh kiểm tra cho cổng tự động". Duyệt lệnh test mà app đoán, hoặc tự sửa.
2. **Nói với Trưởng nhóm.** Bấm bàn Trưởng nhóm hoặc nút "Chat với Trưởng nhóm".
   - Trưởng nhóm hỏi lại bằng thẻ chọn: lựa chọn nên dùng đứng đầu, ghi "(khuyên dùng)".
   - Trưởng nhóm lập kế hoạch rồi trình cho bạn: thẻ "Duyệt kế hoạch" ở góc phải trên.
3. **Trưởng nhóm giao việc.**
   - Mỗi việc làm trong một thư mục riêng `.van-phong-ai\viec\<mã>`, trên nhánh riêng `vp/viec-<mã>`.
   - Nhân viên chỉ được sửa tệp trong phạm vi được giao. Chưa rõ thì nhân viên hỏi trưởng nhóm, không hỏi bạn.
4. **Nhân viên làm xong.** App tự commit vào nhánh của việc, rồi chạy cổng kiểm tra:
   - phạm vi tệp;
   - lệnh test;
   - lệnh kiểm lỗi.

   Trượt thì app tự trả việc lại cho nhân viên. Qua thì trưởng nhóm rà soát.
5. **Thẻ "Đưa vào dự án chính".** Thẻ hiện khi trưởng nhóm đã hết lỗi.
   - Thẻ có các nút: "Xem thay đổi", "Trả lại" (kèm lý do) và "Nhờ rà độc lập" (một AI khác hãng đọc lại code).
   - **Chỉ khi bạn bấm "Đưa vào dự án chính" thì mới gộp.** Gộp xong, app chạy lại lệnh kiểm tra trên dự án chính. Hỏng thì app tự hoàn tác lần gộp.
6. **Nhắn thẳng cho nhân viên.** Bấm bàn của nhân viên.
   - Nhân viên đang rảnh thì tin nhắn trở thành một "việc giao thẳng".
   - Việc giao thẳng không qua trưởng nhóm rà, nhưng vẫn vào dự án chính qua thẻ duyệt.

## Các nút hay dùng
- **Lập kế hoạch:** bật lại chế độ lập kế hoạch của trưởng nhóm.
- **Nhờ phân vai:** trưởng nhóm đề xuất cách sắp đội, bạn bấm áp dụng.
- **⚙ trong cửa sổ chat:** đổi tên, vai, AI, model, ngưỡng token riêng, hoặc bỏ người đó khỏi đội.
- **⏹ trong cửa sổ chat:** dừng lượt đang chạy. **"Dừng cả nhóm"** ở đầu trang dừng mọi người.
- **"Kết nối lại":** dùng khi AI mất kết nối hoặc bị treo.
- **Bảng việc:** việc xếp theo giai đoạn. Mỗi việc có nút Chi tiết, Kẹt, Hủy.
- **Bộ nhớ:**
  - bộ nhớ chung và sổ tay riêng;
  - bài học tầng 1 (sửa được);
  - bộ bài thử, nút "Đề xuất cải tiến…" (tự nâng cấp tầng 2, chỉ chạy khi bạn bấm).
- **Kỹ năng:** gán kỹ năng cho từng người, thêm kỹ năng từ một thư mục.
- **Tài khoản:** đăng nhập, thêm tài khoản Claude, chọn tài khoản cho dự án, tải AI.
- **Cài đặt dự án:** lệnh test, lệnh kiểm lỗi, lệnh build (nút "Chạy build"), quyền sửa code của trưởng nhóm.

## Nơi lưu
- **Cài đặt của app:** `du-lieu\cai-dat.json`.
- **Dữ liệu của mỗi dự án:** `<dự án>\.van-phong-ai\`. Git được dặn bỏ qua thư mục này. Trong đó gồm:
  - `van-phong.db`: đội, việc, tin;
  - `viec\`: thư mục riêng của từng việc;
  - `luot\`: nhật ký từng lượt chạy;
  - `bo-nho\`;
  - `kien-thuc\`;
  - `ban-giao\`.
