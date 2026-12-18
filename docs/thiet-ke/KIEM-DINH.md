# Thiết kế: Phòng Kiểm định

Trạng thái: **người dùng đã duyệt** (18/12/2026). Đã xong cả 5 bước.

## 1. Để làm gì
Rà soát độc lập hiện chỉ có cho từng việc, và chỉ chạy khi người dùng bấm "Nhờ rà độc lập". Nút đó vẫn giữ như cũ.

Phòng Kiểm định là bước mới, dùng ở cuối kế hoạch. Khi dự án xong, các AI chưa biết gì về chuyện của đội rà **toàn dự án**. Trưởng nhóm kiểm định gộp các lỗi tìm được, rồi tranh luận từng lỗi với trưởng nhóm dự án. Lỗi nào đã thống nhất thì trưởng nhóm dự án giao nhân viên sửa.

## 2. Người dùng đã chốt
- Mỗi dự án có thêm mục **Kiểm định**, nằm dưới "Bộ nhớ".
- Kế hoạch xong thì app **hỏi** người dùng có đưa vào kiểm định không. Không tự chạy.
- **Trưởng nhóm kiểm định:** là AI khác hãng với trưởng nhóm dự án, dùng phiên mới.
- **Người rà:** mỗi hãng một AI, gồm Claude, Codex và Antigravity, AI nào đã đăng nhập và còn lượt thì vào. Mỗi AI một phiên mới và chỉ được đọc.
- **Phạm vi rà:** toàn dự án. Người rà được biết thêm những gì đã đổi từ lúc duyệt kế hoạch, để xem kỹ phần đó.
- **Tranh luận:** hai trưởng nhóm trả lời từng lỗi. Sau 3 vòng mà vẫn chưa thống nhất thì hiện thẻ để người dùng chọn: sửa hay bỏ qua. Lỗi đã thống nhất thì giao sửa luôn.
- **Sửa xong:** app hỏi người dùng có kiểm lại không. Nếu có thì chỉ xem lại các lỗi cũ đã sửa đúng chưa.
- **Trang Kiểm định:** có bảng lỗi kèm cuộc tranh luận.

## 3. Luồng chạy

### Bước 1. Khi nào hỏi
- Điều kiện: kế hoạch đã duyệt, không còn việc nào đang mở, và lượt trưởng nhóm vừa xong không giao việc mới. Lúc đó trưởng nhóm đã tổng kết "hết bước".
- Đủ điều kiện thì app hiện thẻ **"Kế hoạch xong. Đưa vào phòng Kiểm định?"**. Thẻ ghi các AI sẽ vào rà và ước lượng số lượt sẽ tốn.
- Thẻ có hai nút: **Kiểm định** / **Không cần**.

### Bước 2. Các AI rà độc lập
Mỗi AI rà chạy song song, một lượt riêng:
- Chạy trên dự án chính, chỉ đọc, dùng chính sách quyền giống rà độc lập hiện nay: Codex chạy sandbox read-only, Antigravity chạy chế độ plan.
- Nhận được:
  - mục tiêu của kế hoạch đã duyệt ("bạn sẽ có");
  - danh sách tệp đã đổi từ mốc duyệt kế hoạch, kèm số dòng thêm/bớt.
- **Không** nhận: chat của đội, bộ nhớ dự án, bài học.
- Trả về danh sách lỗi dạng chữ, mỗi lỗi một dòng đúng mẫu `- [nghiêm trọng|nên sửa|nhỏ] tệp:dòng | mô tả | cách sửa`, app tự tách. (Đổi từ công cụ `bao_loi` sau bước 1: cả hai AI viết đúng mẫu 100%, khỏi phải nối MCP cho lượt riêng của Codex và Antigravity.)
- Một AI hỏng (hết lượt, lỗi) thì ghi lại, các AI khác vẫn làm tiếp.

### Bước 3. Trưởng nhóm kiểm định gộp lỗi
- Gom lỗi của mọi người rà: gộp lỗi trùng, bỏ lỗi sai rõ ràng (có ghi lý do).
- Chốt danh sách bằng chữ (mỗi lỗi một dòng, kèm các mã R đã gộp; lỗi bỏ ghi "- BỎ R2 | lý do"). Mỗi lỗi giữ tên các AI đã tìm ra nó.

### Bước 4. Tranh luận, tối đa 3 vòng
1. Trưởng nhóm dự án nhận danh sách trong phiên của mình, nên có đủ hiểu biết về dự án. Nó trả lời **từng lỗi** bằng `tra_loi_kiem_dinh`: đồng ý (kèm phương án sửa) hoặc bác bỏ (kèm lý do).
2. Các lỗi bị bác bỏ được gửi sang trưởng nhóm kiểm định. Trưởng nhóm kiểm định **rút** lỗi hoặc **giữ** lỗi, kèm lý do.
3. Lỗi bị giữ quay lại bước 1. Hết 3 vòng mà vẫn bất đồng thì lỗi đó chuyển sang trạng thái "chờ bạn". App hiện thẻ có ý kiến của hai bên, người dùng chọn **Sửa** hoặc **Bỏ qua**.
4. Trưởng nhóm dự án trả lời thiếu lỗi nào thì app nhắc một lần; vẫn thiếu thì lỗi đó cũng chuyển "chờ bạn" (người dùng chọn 18/12/2026).
5. Mọi lỗi "chờ bạn" gộp vào **một thẻ** ở Văn phòng, mỗi lỗi có lời hai bên và nút Sửa / Bỏ qua (người dùng chọn 18/12/2026).
6. Trưởng kiểm định trả lời bằng chữ, mỗi lỗi một dòng: `- RÚT K12 | lý do` hoặc `- GIỮ K12 | lý do`. Lỗi không được nhắc tới coi như giữ.

### Bước 5. Giao sửa
- Lỗi đã thống nhất, hoặc người dùng chọn Sửa, thì trưởng nhóm dự án giao việc sửa bằng `giao_viec`, kèm danh sách mã lỗi.
- Không cần trình kế hoạch mới: việc sửa thuộc đợt kiểm định này.
- Việc sửa đi qua cổng kiểm tra và rà soát như mọi việc khác.
- Trưởng nhóm quên giao lỗi nào thì app nhắc một lần; còn sót thì ghi trong thẻ kiểm lại, kèm nút "Nhắc trưởng nhóm giao" (người dùng chọn 18/12/2026).
- Việc sửa bị hủy thì các lỗi của nó trở về "sẽ sửa".

### Bước 6. Kiểm lại
- Mọi việc sửa đã xong thì app hiện thẻ **"Đã sửa N lỗi. Kiểm lại?"**.
- Nếu kiểm lại: AI đã tìm ra mỗi lỗi xem lại lỗi đó đã được sửa đúng chưa. AI đó hết lượt thì AI khác xem thay.
- Lỗi chưa sửa đúng thì quay lại bước 4, bàn lại từ vòng 1 (tối đa 3 vòng mới; người dùng chọn 18/12/2026).
- Người kiểm lại trả lời bằng chữ: `- ĐẠT K12 | nhận xét` hoặc `- CHƯA K12 | còn thiếu gì`. Sai mẫu thì hỏi lại một lần; vẫn sai thì lỗi giữ "đã sửa" kèm ghi chú.
- Thẻ có nút **Kết thúc kiểm định**: đợt xong, không kiểm lại.
- Cả đợt có nhiều lượt AI nói với nhau, nên có thể chạm ngưỡng "các AI đã trao đổi N lượt liền không có bạn". Khi đó app tạm dừng như mọi lúc; bấm làm tiếp.

## 4. Trang Kiểm định
- Danh sách các đợt kiểm định. Mỗi đợt ghi ngày, trạng thái, các AI rà và tiến độ của từng AI.
- Bảng lỗi gồm các cột: mã, mức, vị trí, mô tả, ai tìm ra, trạng thái.
  - Các trạng thái: đang bàn, sẽ sửa, bác bỏ, chờ bạn, đang sửa (#việc), đã sửa, sửa chưa đạt.
  - Lọc được theo trạng thái.
- Bấm vào một lỗi thì mở cuộc trao đổi của lỗi đó: từng vòng, ai nói gì. Lỗi "chờ bạn" có nút Sửa / Bỏ qua ngay tại đây.

## 5. Cách dựng (để tham khảo)
- Thêm 4 bảng vào CSDL dự án:
  - `kiem_dinh` (đợt, mốc commit, trạng thái);
  - `kd_nguoi_ra` (AI, trạng thái, lỗi);
  - `kd_loi`;
  - `kd_trao_doi`.
- Lúc duyệt kế hoạch thì lưu thêm commit của nhánh chính làm mốc.
- Người rà và trưởng nhóm kiểm định đều chạy bằng `_mot_luot`, như rà độc lập hiện nay. Mỗi lần gọi là một lượt riêng, app tự giữ trạng thái và gửi lại đủ ngữ cảnh mỗi vòng. Không giữ phiên dài, vì giữ phiên dài thì phải tự nén.
- Trưởng nhóm dự án nhận tin qua hàng đợi như thường, có thêm công cụ `tra_loi_kiem_dinh`. Công cụ `giao_viec` có thêm trường `loi_kiem_dinh`.
- Không dùng DeepSeek, vì DeepSeek tính tiền theo token.

## 6. Tốn lượt
Ước lượng cho một đợt có 3 AI rà:
- 3 lượt rà;
- 1 lượt trưởng nhóm kiểm định gộp lỗi;
- mỗi vòng tranh luận thêm 1 lượt mỗi bên;
- kiểm lại: mỗi AI có lỗi cần xem thêm 1 lượt.

Rà toàn dự án lớn sẽ dài, vì mỗi AI tự đọc tệp. Thẻ hỏi ở bước 1 hiện ước lượng này trước khi người dùng bấm.

## 7. Các bước làm
1. **Thử AI thật trước. Xong 18/12/2026.** Dự án mẫu cài sẵn 5 lỗi (chia cho 0, lệch trang, SQL injection, mật khẩu viết cứng, tệp không đóng ở phần cũ trước mốc):
   - Claude: 26 giây, 14 lỗi, đúng mẫu 14/14, bắt 5/5. Thêm lỗi thật: chưa tạo bảng, kết quả tuple dùng như dict.
   - Antigravity: 50 giây, 10 lỗi, đúng mẫu 10/10, bắt 5/5. Thêm lỗi thật: chưa tạo bảng, `giao_dien.py` mới là chỗ giữ chỗ.
   - Codex: chưa thử được, tài khoản Codex trong app đang ở trạng thái chưa đăng nhập (401).
   - Không AI nào sửa tệp.
2. Bảng CSDL, mốc kế hoạch, thẻ hỏi, các AI rà, trưởng nhóm kiểm định gộp lỗi. **Xong 18/12/2026.** Với AI thật: Claude (23 giây), Codex (22 giây), Antigravity (58 giây) cùng rà; Antigravity làm trưởng kiểm định gộp còn 11 lỗi (đủ 5 lỗi cài sẵn), bỏ 3 lỗi kèm lý do; cả đợt khoảng 3 phút, không sửa tệp nào.
   - Người rà trả lời không đúng mẫu (không có dòng lỗi, cũng không chỉ ghi "Không thấy lỗi") thì tính là rà hỏng và báo.
   - Lưu ý khi thử: hộp cát của Codex chạy lệnh bằng danh tính riêng, không vào được thư mục do `tempfile.mkdtemp` tạo (chỉ chủ máy vào, không kế thừa quyền), nên lệnh rơi về thư mục của PowerShell. Dự án thật không bị. Script thử phải bật kế thừa quyền (`icacls <thư mục> /inheritance:e`).
3. Tranh luận 3 vòng và thẻ "chờ bạn". **Xong 18/12/2026.** Với AI thật: trưởng nhóm Claude trả lời đủ 12 lỗi bằng `tra_loi_kiem_dinh` (đồng ý 10, bác bỏ 2 kèm lý do), Antigravity xem và rút cả 2; cả đợt khoảng 4 phút. Một lần chạy trước, app không đọc được câu trả lời của trưởng kiểm định ở vòng 1–2 (không giữ được nguyên văn): nay app chuẩn hóa dấu, chịu chữ đậm/ngoặc, hỏi lại một lần, vẫn sai thì chuyển "chờ bạn" kèm nguyên văn.
4. Giao sửa, kiểm lại. **Xong 18/12/2026.** Với AI thật (bắt đầu từ 5 lỗi đã thống nhất, để đỡ tốn lượt): trưởng nhóm Claude giao đủ 5 lỗi thành 3 việc theo tệp, ghi đúng `loi_kiem_dinh`; Antigravity sửa, cả 3 việc qua cổng và được đưa vào dự án chính; kiểm lại Antigravity xác nhận 5/5 đạt, có dẫn dòng code. Cả đoạn khoảng 6 phút. Lần thử đầu bị dừng giữa chừng vì Claude hết lượt.
5. Trang Kiểm định. **Xong 18/12/2026.** Thêm trạng thái "Bỏ lúc gộp" (lỗi trưởng kiểm định bỏ khi gộp) và "Trưởng kiểm định đang xét" vào bảng lọc.

## 8. Phải sửa trong tài liệu tổng hợp
Thêm vào mục 11 (Rà soát): "Phòng Kiểm định (người dùng chọn 18/12/2026)", tóm tắt mục 2 ở trên. Nút "Nhờ rà độc lập" cho từng việc giữ nguyên.
