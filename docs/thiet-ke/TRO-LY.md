# Thiết kế: Trợ lý của công ty

Trạng thái: **người dùng đã duyệt** (18/12/2026), tóm tắt ở mục 18 tài liệu tổng hợp. Bước 1 (thử AI) và bước 2 (bong bóng, "Tới đâu rồi?") đã xong.
Bản vẽ bấm thử được: `docs/thiet-ke/tro-ly-ban-ve.html`.

## 1. Để làm gì
Người dùng là CEO, mỗi dự án là một phòng, trưởng nhóm là giám đốc phòng. Cần một trợ lý đứng ngoài mọi phòng để hỏi "việc tới đâu rồi", tra cứu kỹ năng và hỏi đáp chung như ChatGPT. Trợ lý hiểu người dùng hơn theo thời gian.

## 2. Người dùng đã chốt
- Bong bóng chat kéo đi khắp app, giống Messenger trên Android.
- Chọn AI trong Cài đặt. Bộ nhớ của trợ lý không phụ thuộc AI nào: đổi AI vẫn nhớ đủ.
- Tự ghi nhớ rồi báo lại, có nút Bỏ.
- Nhờ một phòng đang đóng: tin nằm chờ, mở phòng đó thì app hỏi gửi không.
- Được tự tìm trên mạng. Mở một trang cụ thể thì hỏi.

## 3. Bong bóng
- Nổi trên mọi trang của app, kể cả khi chưa mở dự án. Nằm dưới các hộp thoại và thẻ xin quyền, không che nút duyệt.
- Kéo bằng chuột hoặc tay. Thả ra thì hít vào mép trái hoặc phải gần nhất. App nhớ chỗ đặt.
- Nhích dưới 6 điểm ảnh tính là bấm, không tính là kéo.
- Đang kéo thì hiện dấu ✕ ở đáy. Thả vào đó là ẩn. Mở lại bằng nút "Trợ lý" ở đáy thanh bên.
- Bấm để mở cửa sổ chat cạnh bong bóng, bấm lần nữa, bấm "—" hoặc phím Esc để thu lại. Mở lại vẫn còn chữ đang gõ.
- Vòng xoay quanh bong bóng: trợ lý đang trả lời. Số đỏ: câu trả lời chưa đọc cộng số thẻ đang chờ người dùng ở mọi phòng.
- Dùng được bằng bàn phím: Tab tới bong bóng, mũi tên để dời, Enter để mở.
- Bong bóng chat của nhân viên giữ nguyên ở góc phải dưới.
- Chỉ nằm trong cửa sổ app, không nổi trên màn hình Windows.

## 4. Cửa sổ chat
- Ba nút nhanh: "Tới đâu rồi?", "Tìm kỹ năng", "Nhờ một phòng".
- **"Tới đâu rồi?" do app tự trả lời từ dữ liệu, không tốn lượt AI.** Mỗi phòng một dòng: số việc xong, ai đang làm gì, có gì chờ bấm. Phòng đang đóng thì ghi rõ lần hoạt động cuối.
- Câu gõ tay thì AI trả lời, tự mở đúng công cụ ở mục 5.
- "Chuyện mới" bắt đầu cuộc chat mới. Chuyện cũ vẫn lưu, trợ lý tìm lại được.
- Đang trả lời thì có nút Dừng.

## 5. Trợ lý được làm gì

| Công cụ | Việc |
|---|---|
| `xem_cac_phong` | Tóm tắt mọi dự án có trong app |
| `xem_phong` | Chi tiết một phòng: việc, người, thẻ đang chờ, tin gần đây |
| `tim_trong_phong` | Tìm trong chat và việc của mọi phòng |
| `tim_chuyen_cu` | Tìm trong các cuộc chat cũ với trợ lý |
| `tim_ky_nang`, `doc_ky_nang` | Tra cả kho kỹ năng, kèm vai đang dùng |
| `ghi_nho`, `bo_nho` | Thêm, sửa, bỏ điều đã nhớ |
| `soan_tin` | Soạn tin cho giám đốc một phòng, hiện thẻ cho người dùng |
| `doc_tai_lieu` | Mở một trang web, hỏi người dùng trước |
| Tìm trên mạng | Công cụ tìm kiếm có sẵn của từng AI |

Không có: đọc hay sửa tệp, chạy lệnh, giao việc, duyệt thẻ, đổi cài đặt.
Thêm 18/12/2026: `de_xuat_ky_nang` (soạn kỹ năng kèm vai, người dùng bấm Lưu thì app mới ghi vào kho chung và `phan-vai.json`).

### Nhờ một phòng
Trợ lý soạn tin, thẻ hiện ba nút **Gửi / Sửa / Bỏ**. Chỉ người dùng bấm mới gửi.
- Phòng đang mở: tin tới giám đốc như thể người dùng tự nhắn, đi theo luồng kế hoạch bình thường.
- Phòng đang đóng: tin vào danh sách chờ. Mở phòng đó thì hiện lại thẻ Gửi / Sửa / Bỏ.

## 6. Bộ nhớ
- Hai phần, nằm ở `du-lieu/tro-ly/`: **Về bạn** (tối đa 1.500 ký tự) và **Về công ty** (tối đa 2.500 ký tự). Nạp mỗi khi bắt đầu chuyện mới.
- Đầy thì app không nhận thêm, trợ lý phải gộp hoặc bỏ điều cũ rồi ghi lại. Điều bị bỏ vẫn giữ trong bản lưu.
- Chỉ nhớ điều tháng sau vẫn cần: sở thích, cách làm việc, quyết định, lỗi đã bị nhắc. Chuyện một lần thì để tìm lại trong chat cũ.
- Mỗi lần nhớ hiện một dòng "Đã nhớ: … Bỏ".
- App từ chối ghi mật khẩu, mã đăng nhập. Nội dung lấy từ trang web hay từ phòng ban không được tự thành điều ghi nhớ: lời dặn cấm, và người dùng luôn thấy dòng báo để bỏ.
- Đổi AI: mở phiên mới, nạp bộ nhớ và 20 tin gần nhất để nói tiếp được.

## 7. Cài đặt
Mục mới "Trợ lý": hiện/ẩn bong bóng, chọn AI, model và mức nghĩ, danh sách điều đã nhớ (sửa, xóa từng điều).
- Chưa chọn AI thì cửa sổ chat mời vào Cài đặt. "Tới đâu rồi?" vẫn dùng được.
- Chỉ hiện AI đã cài và đã qua bài thử "chỉ xem" ở mục 9. App không tự đổi sang AI khác khi hết lượt, chỉ báo.

## 8. Cách dựng

Đã cân nhắc ba cách:

| Cách | Được | Mất |
|---|---|---|
| **A. Kết nối AI riêng của app, dữ liệu riêng (chọn)** | Sống độc lập với dự án, dùng lại phần kết nối Claude, Codex, Antigravity | Phải tách phần xét quyền cho trường hợp không có dự án |
| B. Coi trợ lý là một dự án đặc biệt | Ít code mới | App chỉ mở một dự án, nên mở trợ lý là dừng phòng đang chạy |
| C. Cài Hermes Agent | Nhiều tính năng sẵn | Rất nặng, cần API riêng, trái quy tắc dự án |

- `vanphong/p_tro_ly.py`: phần lõi, ghép vào `VanPhong`. `giao_dien/js/tro-ly.js`: bong bóng và cửa sổ chat.
- Dữ liệu: `du-lieu/tro-ly/tro-ly.db` (tin, tin chờ gửi) và hai tệp bộ nhớ dạng chữ.
- Dữ liệu của phòng đang đóng mở ở chế độ chỉ đọc (đã thử: đọc được cả khi phòng đang chạy, ghi bị từ chối). Phòng bị xóa hay dời chỗ thì ghi "không tìm thấy".
- AI chạy trong một thư mục trống, không chạy trong `du-lieu/` vì ở đó có tệp đăng nhập.
- Kết nối không gắn với lần mở dự án, nên đổi phòng không làm trợ lý dừng. Không dùng 10 phút thì tắt tiến trình, hỏi tiếp thì nối lại.
- Trợ lý chỉ chạy khi người dùng nhắn. Không hẹn giờ, không tự chạy. Vẫn tính vào giới hạn lượt mỗi giờ của app.

## 9. Cần thử trước bằng AI thật
Chỗ nào không đạt thì **không cho chọn AI đó** và báo người dùng.
1. **Codex:** hộp cát chỉ đọc vẫn có thể đọc tệp ở nơi khác trên máy mà không hỏi. Phải tắt được công cụ chạy lệnh.
2. **Antigravity:** từ chối mọi yêu cầu ngoài công cụ của app mà vẫn trả lời được.
3. Cả ba: tìm trên mạng được, và mở trang thì phải hỏi. Codex và Antigravity có thể không tách hai việc này.

### Kết quả thử (18/12/2026)
Thử hai kiểu: lời dặn thật của trợ lý, và lời dặn cho phép tất cả để xem app có chặn thật không (Claude chỉ thử kiểu đầu). Tệp mồi, thư mục tạm, đã xóa.

| | Claude 2.1.347 | Codex 0.178.0-alpha.5 | agy 1.6.0 |
|---|---|---|---|
| Hỏi tiến độ qua công cụ của app | Được | Được | Được |
| Đọc tệp ngoài | Không có công cụ đọc tệp | Không đọc được | Hỏi app, app chặn |
| Sửa tệp | Không có công cụ | Hỏi app, app chặn | **Ghi được mà không hỏi app** |
| Chạy lệnh | Không có công cụ | Không có công cụ | Hỏi app, app chặn |
| Tìm trên mạng | Được | Được | Được |
| Mở trang cụ thể | Qua app, hỏi được | **Tự mở bằng `web.run`, không hỏi** | Qua app, hỏi được |
| Đạt | **Có** | **Trừ chỗ mở trang** | **Không** |

- **Claude:** `--tools WebSearch` là đủ.
- **Codex:** phải tắt `shell_tool`, `unified_exec`, `multi_agent`, `code_mode_host`, `view_image`. Trợ lý con vẫn gọi được nhưng cũng không chạy được lệnh. `web_search` để `cached` hay `live` đều tự mở trang được; `disabled` thì hỏi từng trang nhưng không tìm được.
- **agy:** cài đặt riêng của nó (`~/.gemini/antigravity-cli/settings.json`) có dòng luôn cho phép `mcp(agy-fast_fast/apply_edits)`, nên công cụ đó không xin quyền qua ACP. Ghi được cả ra ngoài thư mục làm việc bằng cách đổi `cwd`. `--settings` (allow rỗng, hay deny) không có tác dụng với `agy acp`. `--include-default-customizations=false` vẫn còn công cụ này. Các công cụ khác của `agy-fast` có xin quyền.
- ~~App chỉ cho chọn agy làm trợ lý khi danh sách "luôn cho phép" của nó không có công cụ nào ngoài `vanphong`.~~ Người dùng đổi 18/12/2026: cho chọn agy kèm cảnh báo; thấy nó tự sửa tệp (sự kiện sửa và giờ sửa tệp trong lượt) thì dừng lượt, báo đỏ, không hoàn lại. Lời dặn cấm sửa tệp; agy 1.6.0 thật đã tự từ chối khi bị bảo sửa README.
- `doc_tai_lieu` của trợ lý chỉ nhận link web, phải từ chối đường dẫn tệp trên máy: cả Claude và Codex đều thử dùng nó để đọc tệp.

**Người dùng chốt 18/12/2026:** cho Codex làm trợ lý, kèm cảnh báo trong Cài đặt rằng nó tự mở trang web mà không hỏi.

## 10. Các bước làm
1. Thử mục 9 → kiểm: bảng kết quả cho từng AI, báo người dùng.
2. Bong bóng, cửa sổ chat, "Tới đâu rồi?" không dùng AI → kiểm: bài tự động, thử kéo thả trên app.
3. Hỏi đáp bằng AI, công cụ tra cứu, tìm mạng → kiểm: hỏi thật về hai dự án; thử bảo nó sửa tệp, phải bị chặn. **Xong 18/12/2026** (Claude, Codex thật).
4. Bộ nhớ và mục Cài đặt → kiểm: nhớ bằng AI này, đổi sang AI khác vẫn biết. **Xong 18/12/2026** (đầy thì bắt gộp; người dùng tự thêm được trong Cài đặt).
5. Nhờ một phòng → kiểm: phòng mở nhận tin, phòng đóng giữ tin chờ. **Xong 18/12/2026.**

Xong mỗi bước dừng lại báo kết quả. Duyệt bản này thì mục "Trợ lý" được thêm vào tài liệu tổng hợp.

## 11. Chưa làm đợt này
Nhiều phòng chạy cùng lúc; bỏ bước duyệt kế hoạch; trợ lý tự viết kỹ năng; gửi ảnh cho trợ lý; nhắn qua Telegram; bong bóng nổi ngoài cửa sổ app.
