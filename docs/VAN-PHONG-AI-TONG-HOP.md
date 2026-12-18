# HM Ai Office (tên cũ: Văn phòng AI) — tài liệu tổng hợp để xây lại từ đầu

**Người dùng đã duyệt ngày 15/12/2026 lúc 12:01 ("okie hết").** Đây là căn cứ duy nhất để viết lại app. Muốn đổi điều gì thì hỏi người dùng rồi mới sửa tài liệu này.

Tài liệu gom ba nguồn:
- Tài liệu `VAN-PHONG-AI-Y-DA-CHOT.md` (gọi tắt là "tài liệu gốc").
- Các lựa chọn người dùng đã bấm trong lúc chat từ bản 0.1 đến nay.
- Kết quả thử với Claude và agy thật trên máy người dùng (mục 14).

Chỗ nào nguồn sau khác nguồn trước, tài liệu này ghi theo nguồn sau và đánh dấu **(khác tài liệu gốc)**. Chỗ chưa chốt nằm ở mục 15.

App cũ `C:\Claude\van-phong-ai` giữ nguyên để tham khảo và dùng tạm, tới khi bản mới chạy được.

**Cập nhật 15/12/2026 11:56:** mỗi nhân viên làm trong **thư mục riêng** (git worktree). Chỉ khi người dùng bấm duyệt, thay đổi mới vào dự án chính (mục 4.5).

**Cập nhật 15/12/2026 12:35:** người dùng duyệt việc kết hợp tài liệu `AI_AGENT_TEAM_SPEC.md` (lưu cùng thư mục docs). Các điểm thêm vào:
- thư mục riêng **theo từng việc**, không theo người;
- **cổng kiểm tra tự động** và chặn cứng tệp ngoài phạm vi (mục 4.4, 4.6);
- **6 loại tin** và trạng thái nhân viên (mục 4.7);
- **tự nâng cấp 2 tầng** (mục 10.1, 17).

Phần không lấy từ tài liệu đó:
- gọi thẳng API của mô hình;
- để trưởng nhóm tự gộp;
- bỏ chat thẳng với nhân viên.

**Cập nhật 15/12/2026 12:45:** người dùng duyệt việc lấy 4 ý tưởng từ repo jcode (github.com/1jehuang/jcode, MIT):
- báo việc bị ảnh hưởng sau khi gộp (mục 4.5);
- kế hoạch chia giai đoạn (mục 4.3);
- báo bộ nhớ đệm nguội (mục 6);
- ngưỡng token riêng mỗi người (mục 6).

Chỉ lấy ý tưởng, không lấy code. **Không lấy** cách kết nối của jcode, vì nó vi phạm mục 16:
- dùng mã đăng nhập gói Claude để gọi thẳng API;
- đọc tệp đăng nhập của Claude Code và Codex;
- giả làm claude-cli;
- tự sửa và nạp lại chính app.

**Cập nhật 15/12/2026 14:10:** người dùng chọn làm liền bước 2–10 (bước 11 để sau). Các lựa chọn đã chốt trong lần này:
- những chỗ "cần thử" gom vào một tệp `thu-cli-that.bat`, chạy cuối đợt;
- đội mặc định là Trưởng nhóm (Claude) và Lập trình 1 (Antigravity);
- app đoán lệnh test và lệnh kiểm lỗi, người dùng bấm duyệt;
- người cải tiến ở tầng 2 là trưởng nhóm hiện tại;
- rà soát độc lập chỉ chạy khi người dùng bấm "Nhờ rà độc lập" (app gợi ý khi việc đổi từ 8 tệp trở lên hoặc xong một giai đoạn).

**Cập nhật 15/12/2026 tối:** người dùng duyệt bốn thay đổi:
- tạo dự án mới theo mục đích, trưởng nhóm gợi ý đội theo ngành, app nhớ chức danh (mục 3.1);
- AI dự phòng cho từng người, thay quy tắc "đúng hai nút" khi hết lượt (mục 9);
- mục lục kỹ năng theo vai của người đó, cộng kỹ năng của cả đội; AI tự mở cái cần (mục 10);
- hàng đội nằm cố định dưới đáy trang, chat nổi ngay trên hàng đó (mục 2.1; thay bằng bố cục mẫu G ngày 18/12).

---

## 1. Nguyên tắc chung

- App Windows, cửa sổ riêng bằng pywebview (WebView2). Máy thiếu thì mở bằng Edge `--app`.
- **Toàn bộ chữ người dùng thấy là tiếng Việt**, để người không biết tiếng Anh vẫn dùng được.
- Lõi viết bằng Python, lưu bằng SQLite. Giao diện là HTML/JS và chỉ nói chuyện với lõi qua lệnh JSON. Cấu trúc cơ sở dữ liệu để trong các tệp `.sql` riêng.
- Lấy ý tưởng thiết kế của Paperclip (MIT) nhưng tự viết lại, không dùng và không chép code của nó.
- AI chỉ được gọi qua CLI chính thức của từng hãng (stream-json hoặc ACP). Gửi tin qua stdin, không ghép tin vào dòng lệnh, không dùng `shell=True`, đặt rõ UTF-8.
- App **không bao giờ** đọc, chép hay giữ mã đăng nhập. Mỗi người tự đăng nhập bằng công cụ chính thức.
- App không đóng gói kèm AI nào. Máy nào dùng AI nào thì tự cài AI đó.
- Tên app: **HM Ai Office** (người dùng đổi ngày 18/12/2026, tên cũ "Văn phòng AI"). Lối tắt trên Desktop: "HM Ai Office". Cài lại thì tự xóa lối tắt cũ "Nhóm Chat AI" và "Văn phòng AI".
- Chỉ mở được một bản app cùng lúc. Mở bản thứ hai thì app báo "App đang chạy rồi".
- Máy chủ cục bộ chỉ nghe ở 127.0.0.1, kiểm tra Host, có mã truy cập cho giao diện. AI có mã riêng, chỉ dùng được để xin quyền.
- Người dùng bật được điều khiển từ điện thoại qua Cloudflare (duyệt 18/12/2026, thay cho Tailscale): app tự nối ra máy trung gian trong tài khoản Cloudflare miễn phí của người dùng, điện thoại không cần cài gì; mọi yêu cầu thiếu mã điện thoại đều bị chặn. Khi đó máy chủ nhận thêm Host của máy trung gian, điện thoại vào bằng mã QR dùng một lần, sau đó nhớ bằng mã điện thoại (app chỉ lưu bản băm, có nút Đổi mã). Xem `docs/thiet-ke/CLOUDFLARE.md`.

## 2. Giao diện

### 2.1 Bố cục
**Năm bố cục (người dùng duyệt 18/12/2026), chọn trong Cài đặt, tách riêng với sáng/tối.** Cửa sổ từ 1000px trở xuống và điện thoại luôn dùng bố cục Văn phòng.
- *Văn phòng* (mặc định, mẫu G, dưới đây).
- *Văn phòng cổ điển*: khung ban đầu theo phong cách mới. Phòng chung ở giữa, khối vàng việc cần quyết ngay dưới tin mới nhất, dãy bàn cả đội ở đáy, bấm vào bàn thì mở cửa sổ chat nổi (phòng chung tự né sang trái).
- *Trò chuyện*: danh sách người bên trái, chat ở giữa, kế hoạch theo từng việc bên phải; việc cần quyết nằm ngay trên ô nhắn.
- *Sơ đồ việc*: mỗi việc một ô, đường nối theo thứ tự phải đợi và theo giai đoạn; ô vàng là việc đợi người dùng, bấm để mở thẻ. Dãy bàn và ô nhắn nhanh ở đáy.
- *Dòng thời gian* (mẫu B):

Chi tiết bố cục Dòng thời gian:
- Trục giờ chiếm gần hết trang, mỗi người một hàng, vạch dọc là giờ hiện tại, đường nối giữa các việc phải đợi nhau.
- Đáy trang có ô nhắn nhanh; bấm vào một người thì cột chat đầy đủ mở bên phải, đóng lại được.
- Việc đợi người dùng quyết là thanh vàng, bấm vào mở thẻ đầy đủ ở khối màu lớn phía trên; xong hoặc bấm "Thu gọn thẻ" thì khối đóng lại.

Dùng chung: giờ lấy từ lượt chạy thật, thanh tô màu theo hãng AI (Claude cam, Antigravity xanh dương, Codex xanh lá), việc chưa tới không ghi giờ đoán.

**Bố cục mẫu G (người dùng duyệt 18/12/2026), làm theo từng bước:**
- Trái: thanh bên, mặc định thu nhỏ thành dải biểu tượng.
- Giữa, phía trên: khối màu lớn hiện việc cần người dùng quyết, việc chờ khác là các tab ở đáy khối (bước 2, đã làm). Không có gì cần quyết thì khối thu nhỏ lại.
- Giữa, phía dưới: đội và dòng thời gian theo giờ chạy thật của từng người; việc chưa tới chỉ ghi "chưa tới" hoặc đang chờ việc nào, không đoán giờ (bước 3, đã làm).
- Phải: một cột cố định ở trang Văn phòng, hai tab **Chat** và **Phòng chung** (bước 1, đã làm).
- Màu của khối lớn theo bộ màu đang chọn. Giữ đủ 10 bộ.
- Thẻ xin quyền: ở trang Văn phòng thì nằm trong khối lớn, trang khác vẫn nổi góc phải trên (bước 2, đã làm).

- **Thanh bên trái** giống Antigravity: danh sách dự án gần đây, nút "Mở thư mục", nút "Dự án mới" (tạo thư mục, `git init`, commit đầu tiên), các mục menu.
  - Các trang Văn phòng, Bảng việc, Kỹ năng, Bộ nhớ nằm thụt vào dưới tên dự án đang mở (đổi 16/12). Chỉ trang đang xem được tô sáng; dự án đang mở có ô chữ cái màu. Kho kỹ năng, Tài khoản và Cài đặt là của cả app nên ở đáy.
  - Thu nhỏ thành dải biểu tượng như giao diện Claude (đổi 16/12): nút khung có vạch dọc luôn nằm ở góc trên bên trái. Di chuột vào biểu tượng thì hiện tên. App nhớ trạng thái này. Cửa sổ rất hẹp (dưới 760px) thì ẩn hẳn.
  - Logo app: chữ HM màu xanh dương ghép thành cái bàn, trên là quả cầu nhiều màu (người dùng đưa, 18/12/2026). Tệp: `giao_dien/logo.png`, `logo.ico` (cửa sổ, lối tắt), `logo-dien-thoai.png` (nền trắng, khi thêm app vào màn hình chính điện thoại).
  - Mở một dự án thì các trang của nó bung ra ngay tại chỗ, dự án không nhảy lên đầu (đổi 16/12). Dự án mới thêm đứng đầu.
  - Ghim được dự án lên trên cùng. Sắp xếp theo: giữ nguyên thứ tự (mặc định), làm việc mới nhất (lần cuối người dùng nhắn tin), tên A–Z.
  - Bỏ được một dự án khỏi danh sách.
- **Phòng chung** (phòng làm việc) là một tab ở cột phải (đổi 18/12), hiện đầy đủ nội dung tin:
  - tin trao đổi giữa các AI;
  - tin hệ thống;
  - việc người dùng giao thẳng cho nhân viên.

  Có bộ lọc theo người, tự bám tin mới nhất.
- **Bàn làm việc (phương án C, chốt 12:11).** Mỗi người một hàng ở phần giữa, dưới khối cần quyết: bên trái là "bàn", bên phải là dòng thời gian hôm nay (đổi 18/12). Bàn gồm: ảnh, tên, AI, thư mục, trạng thái, việc đang làm. Vòng quanh ảnh là lượt 5 giờ còn lại, số bên phải dạng "95% / 43%" là lượt 5 giờ và lượt tuần còn lại, chạy từ 100% về 0% (đổi 16/12; xanh, vàng từ 50%, đỏ từ 20%). Không còn vạch ngữ cảnh ở chân ô (bỏ 16/12), ngữ cảnh xem ở cửa sổ chat và bảng chi tiết. Ảnh là hình chibi theo chức danh, màu nền theo AI (thêm 16/12). Ảnh có chấm đếm tin chưa đọc.
  - Bấm vào bàn thì cột phải chuyển sang chat của người đó.
  - Thẻ cần quyết và thẻ "Đưa vào dự án chính" nằm trong khối màu lớn, phía trên các bàn.
  - Đầu trang có thanh tiến độ của kế hoạch đang làm (đổi 16/12; vàng dưới nửa, xanh dương từ nửa, xanh lá khi xong hết, đỏ khi có việc kẹt; bước chưa giao tính là một việc chưa xong; bấm thì sang Bảng việc) và số thẻ chờ quyết (bấm thì nhảy tới thẻ).
  - **Bảng việc là một trang riêng**, mở từ thanh bên.
- **Chat nằm ở cột phải** (đổi 18/12, thay cửa sổ nổi), mỗi lúc một người, mở app thì sẵn chat với trưởng nhóm. Tin đang gõ dở của từng người được giữ khi đổi người, đổi tab hay đổi trang.
  - Đầu chat có nút ⚙ cài đặt thành viên, ⏹ dừng (khi AI đang làm).
  - Cửa sổ hẹp hơn 1000px và điện thoại: cột phải phủ lên trang khi bấm vào một người hay nút "Phòng chung", có nút đóng.
- **Thông báo**: chấm đếm tin chưa đọc trên biểu tượng, cộng thông báo nổi bấm được. Bấm vào thì mở đúng chat. Tối đa 4 thông báo, tự ẩn sau 12 giây.
- **Thẻ xin quyền không chìm trong chat**: nằm trong khối màu lớn, hoặc nổi góc phải trên khi không nhìn thấy khối đó.

### 2.2 Đầu chat trưởng nhóm
- Nút "Lập kế hoạch". Khi đang lập kế hoạch thì nút hiện "Đang lập kế hoạch".
- Nút "Nhờ phân vai".
- Công tắc "Tự phân vai".
- Dòng mờ "Đang làm gì, mấy giây ›" ở phòng chung và cửa sổ chat, bấm để xem các bước (thêm 16/12).
- Nút tên model ở mọi cửa sổ chat: đổi model và mức suy nghĩ của người đó, danh sách hỏi từ chính AI (thêm 16/12).
- Dòng trạng thái: AI nào, đang làm gì, "✏️ được sửa code" hay "🔒 không sửa code".

### 2.3 Thẻ hỏi (kiểu Antigravity)
- AI hỏi người dùng thì app hiện thẻ chọn. Thẻ có thể gồm nhiều câu, hiện từng câu một.
- Lựa chọn nên dùng đặt **đầu tiên**, ghi "(khuyên dùng)".
- Mỗi câu có ô "Khác" để tự gõ. Câu nào cần thì cho chọn nhiều.
- Nút: "‹ Câu trước", "Bỏ qua câu này", "Câu tiếp ›" / "Gửi trả lời".
- Một lựa chọn có thể kèm phương án phân vai. Người dùng chọn thì app áp dụng luôn phương án đó.

### 2.4 Cài đặt
- Giao diện có ba chế độ: **Sáng / Tối / Theo hệ thống**. Chế độ "Theo hệ thống" đổi ngay khi Windows đổi sáng/tối.
- Chủ đề sáng: **Văn phòng sáng** (mặc định), Giấy, Trắng, Xanh sáng, Sepia. Chủ đề tối: **Văn phòng tối** (mặc định), Than chì, Tím đêm, Xanh đêm, Rêu rừng. Mỗi chế độ chọn chủ đề riêng. Bấm là đổi ngay, không cần Lưu.
- Các mục khác:
  - giới hạn lượt gọi mỗi AI;
  - số tin nội bộ liên tiếp trước khi tạm dừng (mặc định 8);
  - canh treo (mục 5.4);
  - ngưỡng token để mở phiên mới kèm bàn giao (mặc định 80 nghìn, mục 6);
  - số ngày giữ nhật ký (mặc định 30, 0 là giữ mãi).

### 2.5 Các hộp
- Thành viên.
- Thêm thành viên.
- Kỹ năng.
- Bộ nhớ (xem và sửa bộ nhớ chung, sổ tay riêng).
- Tài khoản.
- Dự án mới.
- Bảng việc (mới, mục 4).

## 3. Đội: trưởng nhóm và nhân viên

- Người dùng **chủ yếu nói với trưởng nhóm**.
- Mỗi nhân viên **chỉ nhận phần việc gắn `@tên` của mình** (từ bước 4: qua tin giao việc ở mục 4.7). App tách tin của trưởng nhóm theo `@tên` ở **đầu dòng**. Nhắc tên giữa câu không tính là giao việc. `@laptrinh` hiểu là `@laptrinh1`.
- **Chỉ trưởng nhóm giao việc.** Nhân viên không giao việc, không sửa việc của AI khác, không nhắn cho nhau. Họ chỉ báo cáo về trưởng nhóm và bình luận trong việc của mình. AI không tự đổi được các quyền này, chỉ người dùng đổi được.
- Vai có sẵn: lập trình, kiểm thử, thiết kế, và vai tự tạo.
  - Một người có thể kiêm nhiều vai.
  - Có thể có nhiều nhân viên cùng một vai.
  - Mỗi nhân viên có tên vai, nhiệm vụ và AI ngồi ghế đó.
- **Phân vai:**
  - Mặc định trưởng nhóm đề xuất qua thẻ hỏi để người dùng duyệt.
  - Công tắc "Tự phân vai", mặc định **tắt**. Khi bật, trưởng nhóm tự sắp đội rồi báo lại, nhưng vẫn giữ nguyên người do người dùng tự sắp.
  - Nút "Nhờ phân vai".
  - Trưởng nhóm kiêm vai cần sửa code mà chưa được phép thì app hỏi có bật quyền sửa code không.
- **Đổi AI cho bất kỳ ghế nào**, ví dụ khi Claude hết lượt, kèm bàn giao (mục 6).
- **Trưởng nhóm mặc định không sửa code.** Công tắc "Cho trưởng nhóm sửa code" do người dùng bật. Xem mục 7.
- Nhiều nhân viên làm song song. **Mỗi việc nằm trong một thư mục riêng** (mục 4.5), nên không ai sửa đè tệp của người khác. Trưởng nhóm làm việc ở thư mục dự án chính.
- **Nhân viên được phản biện:** khi chưa rõ việc, nhân viên hỏi lại trưởng nhóm ngay trong phiếu việc (tin HỎI, mục 4.7), trước khi làm. **Nhân viên không tự hỏi người dùng.** Trưởng nhóm tự trả lời những gì tra được trong kế hoạch, code hoặc tài liệu. Câu nào thuộc quyết định của người dùng thì trưởng nhóm chuyển thành thẻ hỏi cho người dùng. Trong lúc chờ trả lời, việc ở trạng thái "bị chặn".
- Các AI trao đổi với nhau 8 lượt liền mà không có người dùng thì app tạm dừng, chờ người dùng bấm "Cho nhóm làm tiếp".

### 3.1 Dự án mới theo mục đích (duyệt tối 15/12/2026)

- Hộp Dự án mới hỏi: thư mục, tên, **mục đích dự án**, ngành, các AI dùng trong dự án (chỉ hiện AI đã cài và đăng nhập), AI trưởng nhóm, AI dự phòng của trưởng nhóm.
- AI không được chọn thì không dùng trong dự án, kể cả làm dự phòng. Đổi được trong Cài đặt dự án.
- App gợi ý đội theo ngành: tên, chức danh, nhiệm vụ, AI, dự phòng. Người dùng sửa, bỏ bớt, thêm người rồi bấm "Lập đội". Chưa bấm thì chưa ai làm việc. Bấm xong ở dự án mới (chưa nhắn tin nào) thì trưởng nhóm tự bắt đầu: đọc tài liệu tham khảo, hỏi lại, rồi trình kế hoạch (đổi 16/12/2026).
- **Chức danh được nhớ, không tra lại:** app có sẵn 10 ngành và đoán ngành bằng từ khóa trong mục đích, không tốn lượt AI. Ngành lạ thì trưởng nhóm đề xuất một lần, app lưu vào `du-lieu/nganh-nghe.json` dùng chung cho mọi dự án. Chỗ người dùng sửa khi lập đội cũng được nhớ.
- Mục đích dự án nằm trong lời dặn của cả đội.
- **Tài liệu tham khảo (duyệt 16/12/2026):** mỗi dòng một tài liệu (link kho, link bài viết, thư mục hoặc tệp trên máy), kèm ô "muốn làm gì với nó". Không bắt buộc. Sửa được trong Cài đặt dự án.
  - Trưởng nhóm đọc trước. Dòng có yêu cầu thì tìm hiểu theo ý đó, nói tìm thấy gì, đề xuất lấy phần nào và hỏi người dùng chốt trước khi lập kế hoạch. Ý chính ghi vào Bộ nhớ chung; nhân viên cần chi tiết mới mở bản gốc.
  - App tự mở tài liệu qua công cụ `doc_tai_lieu`, giống nhau cho cả 3 AI. Link đã ghi và trang con (GitHub: cả kho đó) thì mở luôn, trang khác thì hiện thẻ hỏi. Không mở địa chỉ trong máy hay mạng nội bộ.
  - Thư mục đọc tại chỗ, chỉ đọc. Không nhận thư mục chứa dữ liệu đăng nhập (ổ đĩa gốc, thư mục người dùng, dữ liệu của app).
  - Không dùng `web_search` của Codex (đã thử: giới hạn tên miền không chặn được trang khác) và `WebFetch` của Claude.

## 4. Phiếu việc, lượt chạy, khóa (tài liệu gốc mục 1, 2, 11)

### 4.1 Phiếu việc
- Trạng thái: chờ làm, đang làm, chờ duyệt, bị chặn, đang sửa lại, xong, hủy (giống mục 4.7).
- Mỗi việc ghi: mục tiêu, tiêu chí xong, người nhận, danh sách tệp được sửa, giai đoạn, các việc chặn nó, bình luận, nhật ký.
- Mỗi việc chỉ một AI nhận. AI nhận việc bằng **một lệnh UPDATE có điều kiện**: việc chưa giao cho ai hoặc đã giao cho chính AI này, chưa có lượt chạy giữ khóa, đang ở "chờ làm", và không còn việc chặn nào chưa xong. Lệnh không đổi dòng nào thì nghĩa là chưa nhận được.
- Có bảng **lượt chạy** để biết khóa nào đã chết và cho lượt mới tiếp quản.
- **Khi mở app, dọn các lượt cũ.** Lượt nào còn ghi "đang chạy" thì đổi thành "mất", mở khóa việc của nó, đưa việc về "chờ làm" và ghi một dòng vào nhật ký việc.

### 4.2 Hàng đợi đánh thức
- AI chỉ chạy khi có việc: được giao việc, có tin mới hoặc được duyệt.
- Mỗi AI chạy tối đa một tiến trình. Tin đến trong lúc AI đang chạy thì gộp vào lượt kế tiếp.
- **Một lượt tính là không tiến triển** khi cả ba điều sau cùng đúng:
  - trạng thái việc không đổi;
  - mục "Việc đã làm gần nhất" trong bản bàn giao không đổi;
  - không tệp nào đổi.

  AI chạy 2 lượt liền không tiến triển thì lần tự đánh thức sau phải chờ lâu dần: 2 phút, gấp đôi mỗi lần, tối đa 30 phút.
- Tin của người dùng luôn đánh thức ngay. Ngoại lệ duy nhất là khi chạy tiếp có thể bị tính tiền (mục 9); lúc đó phải xác nhận.
- App chỉ tự đánh thức khi app đang mở và việc đó do người dùng yêu cầu. Có giới hạn số lần tự đánh thức mỗi ngày. **Không hẹn giờ chạy khi người dùng vắng mặt.**
- Tin chờ gửi được lưu xuống đĩa. Mở lại app mà còn tin chờ thì app hiện thẻ "📨 Lần trước tắt app còn N tin chưa gửi" với hai nút "Làm tiếp / Bỏ". Việc đang dở mà không còn tin chờ thì app xếp sẵn một tin "Làm tiếp việc #…". **Không tự gửi.**

### 4.3 Quan hệ chặn và giai đoạn
- Việc còn bị việc khác chặn thì chưa cho nhận.
- Việc cần kết quả của nhân viên khác phải chờ. Chỉ khi nhân viên kia làm xong và trưởng nhóm rà soát hết lỗi thì việc đó mới được mở.
- **Kế hoạch chia giai đoạn** (ý tưởng từ jcode):
  - Trưởng nhóm chia kế hoạch thành các giai đoạn có số thứ tự, và mỗi việc thuộc một giai đoạn.
  - Việc trong cùng giai đoạn chạy song song, miễn phạm vi tệp không chồng nhau (mục 4.4).
  - Giai đoạn sau chỉ mở khi mọi việc của giai đoạn trước đã "xong" hoặc "hủy". Đây là một kiểu quan hệ chặn, app tự thêm, trưởng nhóm không cần khai từng việc.
  - Xong một giai đoạn mà kế hoạch đã duyệt còn bước, app gọi trưởng nhóm dậy để giao ngay giai đoạn kế, không chờ người dùng nhắn (17/12/2026).
  - Bảng việc nhóm việc theo giai đoạn, kèm tiến độ (ví dụ "Giai đoạn 2: 3/5 việc xong").
  - Một việc kẹt hẳn (bị trả lại quá 3 lần hoặc người dùng bấm "Kẹt") thì giữ trạng thái "bị chặn", không tính là xong. Giai đoạn đó dừng lại và app báo người dùng.

### 4.4 Phạm vi tệp của mỗi việc (`allowed_paths`, chặn cứng)
- Trưởng nhóm chia việc theo module hoặc thư mục **không giao nhau**. Mỗi phiếu ghi danh sách tệp hoặc mẫu tệp được sửa, ví dụ `src/auth/**`.
- Tệp dùng chung (cấu hình gốc, danh sách thư viện, tệp khởi động) do trưởng nhóm tự xử lý, hoặc tách thành việc làm tuần tự có quan hệ chặn.
- Hai việc đang mở mà có phạm vi chồng nhau thì app không cho giao, và báo trưởng nhóm.
- Cổng kiểm tra (mục 4.6) so `git diff --name-only <chính>...<nhánh việc>` với phạm vi. Có tệp ngoài phạm vi thì **tự trả lại**, kèm tên tệp, trưởng nhóm chưa cần đọc code.
- Nhân viên **không** chạy lệnh git làm đổi kho (commit, đổi nhánh, gộp, push, reset). App từ chối những lệnh này. Commit và gộp do app làm (mục 4.5).
- Với agy (sửa tệp không xin quyền, mục 14): thư mục riêng chính là hàng rào. agy chỉ làm trong thư mục của nó và **Non-Workspace Access** trong agy đang tắt.

### 4.5 Thư mục riêng của nhân viên và đường đưa vào dự án chính
- Dự án phải có git. Chưa có thì app hỏi rồi tự `git init` và commit đầu tiên.
- **Mỗi việc** có một **git worktree** ở `<dự án>\.van-phong-ai\viec\<mã việc>`, trên nhánh riêng `vp/viec-<mã>`. Worktree được tạo từ nhánh chính mới nhất lúc giao việc. Thư mục `.van-phong-ai` được git bỏ qua.
- AI của nhân viên nhận việc chạy với thư mục làm việc là thư mục của việc đó, và phiên AI cũng lưu theo việc (mục 6). Claude xin sửa tệp **ngoài thư mục riêng**, kể cả dự án chính, thì app tự từ chối (mục 15).
- Các bước:
  1. Trưởng nhóm giao phiếu (tin GIAO VIỆC). App tạo worktree và nhánh của việc từ nhánh chính mới nhất.
  2. Nhân viên đọc việc. Chưa rõ thì hỏi lại (mục 3).
  3. Nhân viên làm trong thư mục của việc rồi gọi `bao_cao_xong` (tin BÁO CÁO). App commit thay đổi vào nhánh của việc. Việc chuyển sang "chờ duyệt" và **chạy cổng kiểm tra (mục 4.6)**. Không qua cổng thì tự trả lại (tin TRẢ LẠI), cộng một lần trả lại.
  4. Qua cổng thì trưởng nhóm rà soát: đọc thay đổi so với nhánh chính (`git diff <chính>...vp/viec-<mã>`). Còn lỗi thì trả lại kèm danh sách lỗi cụ thể, nhân viên sửa trên **cùng nhánh**, rồi quay lại bước 3.
  5. Hết lỗi thì trưởng nhóm đề xuất gộp. App hiện thẻ cho người dùng, gồm: tóm tắt của trưởng nhóm, danh sách tệp, phần code đã đổi, cảnh báo nếu có (tệp ngoài dự kiến, tệp dùng chung). Thẻ có hai nút **"Đưa vào dự án chính"** và **"Trả lại"** (kèm ô ghi lý do).
  6. Người dùng bấm "Đưa vào dự án chính" thì app `git merge` nhánh đó vào nhánh chính ở thư mục dự án. Thư mục dự án đang có thay đổi chưa commit thì app báo và **không** gộp. **Người dùng chưa bấm thì không có gì vào dự án chính**, trừ khi người dùng đã bật nút gạt "Tự duyệt" (mục 7). Gộp xong app chạy lại lệnh kiểm tra trên nhánh chính. Hỏng thì hoàn tác lần gộp đó (`git revert`), báo người dùng và mở lại việc.
  7. Gặp xung đột thì app hủy lần gộp (`git merge --abort`), nên dự án chính không bao giờ bị để dở. Việc được trả cho nhân viên gộp sau: app cập nhật nhánh của người đó theo nhánh chính mới, nhân viên sửa phần xung đột, trưởng nhóm rà lại, rồi quay lại bước 5.
  8. Gộp xong và kiểm tra đạt thì việc chuyển sang "xong" (tin DUYỆT). App dọn worktree của việc (`git worktree remove`) và giữ lại nhánh. Nhân viên về trạng thái "rảnh" để nhận việc kế tiếp trong hàng đợi.
  9. **Báo việc bị ảnh hưởng** (ý tưởng từ jcode). Gộp xong, app so danh sách tệp vừa đổi trên nhánh chính với tệp đã đổi hoặc đã đọc của các việc đang mở. Việc đang mở nào trùng tệp thì:
     - app ghi một dòng vào phiếu và báo trưởng nhóm, kèm tên các tệp trùng;
     - nếu nhân viên đang không chạy lượt, app cập nhật nhánh của việc theo nhánh chính mới (`git merge` nhánh chính vào nhánh việc, ngay trong worktree của việc). Xung đột thì hủy lần cập nhật đó, giữ nguyên nhánh và chèn lời nhắc vào lượt sau của nhân viên;
     - nếu nhân viên đang chạy lượt, app chờ lượt xong rồi mới làm.

     Tệp "đã đọc" lấy từ nhật ký công cụ của lượt chạy (Read/Grep/Glob của Claude, sự kiện đọc tệp của agy). Thiếu số liệu thì chỉ so các tệp đã đổi.
- Trưởng nhóm làm ở thư mục dự án chính. Công tắc "Cho trưởng nhóm sửa code" áp cho thư mục này.

### 4.6 Cổng kiểm tra tự động (chạy trước khi trưởng nhóm đọc code, không tốn lượt AI)
- Gồm 3 phần:
  1. kiểm tra phạm vi tệp (mục 4.4);
  2. lệnh test;
  3. lệnh kiểm lỗi hoặc kiểm kiểu (lint, typecheck).
- Lệnh test và lệnh kiểm lỗi của mỗi dự án do người dùng đặt trong cài đặt dự án. Trưởng nhóm có thể đề xuất, người dùng duyệt.
- Cổng chạy trong worktree của việc, có thời hạn. Kết quả (đạt hay không, đầu ra rút gọn) gắn vào phiếu việc và thẻ rà soát.
- Phiếu việc đếm số lần bị trả lại. Trả lại quá 3 lần thì app báo người dùng.
- **Sửa 2 lần chưa hết lỗi thì nâng model** (thêm 16/12): bị trả lần thứ 3 thì nhân viên sửa bằng model mạnh nhất của chính AI đó, mức suy nghĩ Cao (Claude: Opus, không dùng Fable vì phải mua thêm lượt ngoài gói; Antigravity: Gemini Carbon; Codex: model mạnh nhất gói có). Đang ở model mạnh nhất thì tăng mức suy nghĩ. Orchestrator giữ nguyên. Chỉ việc đó dùng model mạnh; việc xong hoặc hủy thì về model cũ. Model mạnh không chạy được thì sửa tiếp bằng model cũ.

### 4.7 Tin giữa trưởng nhóm và nhân viên (6 loại) và trạng thái nhân viên
- Mỗi tin có: loại, người gửi, người nhận, mã việc, nội dung (JSON), lúc gửi, lúc đọc. Lưu trong SQLite. Từ bước 4, AI gửi các tin này qua công cụ MCP (mục 8).

| Loại | Ai gửi | Nội dung tối thiểu |
|---|---|---|
| GIAO VIỆC | trưởng nhóm | mục tiêu, phạm vi tệp, tiêu chí xong, bài học kèm theo, nhánh, thư mục |
| HỎI | nhân viên | tóm tắt, chi tiết, các lựa chọn (nếu có), có chặn việc không |
| TRẢ LỜI | trưởng nhóm | trả lời cho tin nào, quyết định, lý do |
| BÁO CÁO | nhân viên | tóm tắt, nhánh, tệp đã đổi, lệnh đã chạy, kết quả test |
| TRẢ LẠI | trưởng nhóm hoặc cổng | danh sách lỗi, phần phải kiểm tra lại, gợi ý |
| DUYỆT | app, khi người dùng đã gộp | commit gộp, ghi chú |

- Trạng thái nhân viên: **Rảnh**, **Đang làm**, **Bị chặn** (đã hỏi, chờ trả lời), **Chờ duyệt** (đã báo cáo), **Đang sửa lại** (bị trả lại).
- Trạng thái việc: chờ làm, đang làm, bị chặn, chờ duyệt, đang sửa lại, xong, hủy.

## 5. Kết nối AI

### 5.1 Khung chung
- Mỗi AI có một bộ chuyển với cùng các lệnh: bắt đầu, gửi tin, làm tiếp, dừng, xin quyền, báo hết lượt.
- Sự kiện của stream-json và ACP được đổi về một kiểu sự kiện chung của app.
- Tiến trình ACP được giữ sống suốt phiên.
- Mỗi kết nối nằm trong một **job object** của Windows (KILL_ON_JOB_CLOSE). Tắt hẳn một AI là tắt cả các lệnh con của nó. App tắt, kể cả tắt đột ngột, thì Windows tắt hết (đã thử, mục 14).
- **Nhật ký JSONL** ghi riêng từng lượt ở `<dự án>\<thư mục dữ liệu>\luot\<ngày>\<thành viên>-<giờ>-<mã lượt>.jsonl`. Mỗi dòng gồm `{luc, huong: ra/vao/loi/app, du_lieu}`. Sự kiện ngoài lượt ghi vào tệp kết nối riêng. Tự dọn sau số ngày đặt trong Cài đặt.
- Mở app thì ghi lại phiên bản từng CLI (`--version`). Phiên bản đổi so với lần trước thì báo một dòng và vẫn chạy.

### 5.2 Claude (đã thử với bản 2.1.346)
- Lệnh chạy: `claude -p --input-format stream-json --output-format stream-json --verbose`
  - `--mcp-config <tệp> --strict-mcp-config`
  - `--setting-sources ""` **(khác tài liệu gốc)**. Để `project,local` thì Claude vẫn chạy hook trong `.claude\settings*.json` của dự án; để `user` thì nạp cài đặt cá nhân. Đã thử, mục 14.
  - `--permission-prompt-tool mcp__<máy chủ app>__xin_quyen`
  - `--append-system-prompt-file <lời dặn>`
  - `--tools "Read,Grep,Glob,Edit,Write,Bash,PowerShell"`; trưởng nhóm thêm `ExitPlanMode` **(khác tài liệu gốc: tài liệu gốc thiếu ExitPlanMode)**
  - `--permission-mode plan` cho trưởng nhóm, `default` cho nhân viên
  - `--resume <phiên>` khi làm tiếp
- Biến môi trường: `DISABLE_TELEMETRY=1`, `DISABLE_ERROR_REPORTING=1`, `DISABLE_AUTOUPDATER=1`, `PYTHONIOENCODING=utf-8`.
- Vì đã bỏ cài đặt của dự án, app tự đọc `CLAUDE.md` và `AGENTS.md` ở thư mục gốc dự án rồi nối vào lời dặn của **mọi AI**, tối đa 8000 ký tự. Phần dài hơn bị cắt, kèm ghi chú chỗ xem toàn văn.
- Dừng nhẹ bằng `control_request interrupt` gửi qua stdin (đã chạy).
- Đổi chế độ quyền trong phiên bằng `control_request set_permission_mode` qua stdin. Cách này **giữ bộ nhớ đệm** (đã thử).
- Không dùng `--bare`, `--allow-account-switch`, `acceptEdits`, `auto`, `bypassPermissions`, `--disallowedTools`.

### 5.3 Antigravity (đã thử với bản 1.5.30)
- Lệnh chạy: `agy acp --disable-telemetry`. Dùng JSON-RPC 2.0 qua stdio: initialize, session/new, session/prompt, session/update, session/request_permission, session/set_mode, session/cancel.
- agy có 4 chế độ: default, accept-edits, auto, plan.
  - Nhân viên luôn được đặt về **default** khi mở phiên.
  - Trưởng nhóm chưa được sửa code thì chạy ở **plan**; được sửa thì về **default**, không bao giờ về auto.
- agy hỗ trợ cả `session/resume` và `session/load` (mục 15).
- Trong `/config` của agy, người dùng đã tự đặt Enable Telemetry = off và Agent Mode = default.
- **Giao cho agy cả một việc**, không dùng agy chỉ để lấy câu trả lời của mô hình (điều khoản Antigravity).

### 5.4 Canh tiến trình treo
- Chỉ canh khi AI đang trong một lượt. Thời gian chờ người dùng bấm duyệt **không tính**.
- AI im lặng quá **5 phút** thì app hiện thẻ "Dừng lượt này / Chờ thêm". Nếu AI vẫn im, sau mỗi 5 phút app hỏi lại.
- Lượt chạy quá **60 phút** thì app dừng nhẹ.
- Mọi lần dừng nhẹ (do người dùng bấm hoặc do quá giờ) mà sau 30 giây AI vẫn bận thì app tắt hẳn bằng job object, rồi hiện nút "Kết nối lại".

### 5.5 Kết nối lại, dừng
- Bấm "Kết nối lại" lúc AI đang làm thì app hỏi xác nhận trước. Đồng ý thì app giao lại việc đang dở và các việc đang xếp hàng, kèm lời nhắc AI xem phần đã làm dở.
- Nút ⏹ dừng lượt của một người hoặc cả nhóm. App báo cho trưởng nhóm biết để không tự giao lại.

## 6. Phiên và bản bàn giao (tài liệu gốc mục 3, 4)

- Lưu phiên theo cặp **(AI, việc)**, không theo AI. Phiên hỏng hoặc không còn thì tự mở phiên mới.
- Phiên mới nhận bản giao việc đầy đủ. Phiên làm tiếp chỉ nhận phần mới.
- App đọc `usage` sau mỗi lượt và hiện số token, cho cả Claude và agy (agy báo độ dài ngữ cảnh qua `usage_update`). Trước mỗi lượt, kể cả khi app vẫn đang mở, app mở phiên mới kèm `ban-giao.md` khi:
  - vượt ngưỡng token, sau khi nén (mặc định 80 nghìn; có thể đặt riêng cho từng người, xem cuối mục này);
  - phiên nghỉ quá 1 giờ (5 phút nếu đang dùng lượt mua thêm);
  - đổi model;
  - đổi tài khoản Claude;
  - đổi lời dặn vai trò (mục 15).
- Mỗi việc có tệp `ban-giao.md` 6 mục: Mục tiêu, Tiêu chí xong, Việc đã làm gần nhất, Tệp đã đụng tới, Vướng mắc và quyết định, Bước tiếp theo.
  - Dài khoảng 2000–3000 ký tự.
  - App tự điền mục tiêu, tiêu chí xong, tệp đã đụng tới. AI chỉ điền ba mục còn lại qua `bao_cao_xong`.
  - Cuộc trò chuyện giữa người dùng và trưởng nhóm cũng có một bản bàn giao 6 mục riêng.
  - App tự ghi thêm mục "Tiến độ app tự ghi" sau mỗi lượt và khoảng mỗi phút khi đang làm, để mất điện hay hết lượt vẫn làm tiếp được (thêm 16/12/2026).
- **Mốc quay lại** (người dùng yêu cầu 16/12/2026): app lưu mốc khi việc bắt đầu, sau mỗi lượt có đổi tệp, khoảng mỗi phút khi đang làm, và trước lệnh xóa. Giữ 40 mốc mỗi việc, không đụng nhánh. Quay lại chỉ trả tệp: nhân viên dừng, vẫn nhớ, được báo người dùng bỏ hướng đó và chờ hướng mới. Dự án chính quay lại bằng commit mới, không xóa lịch sử. Bản trước khi quay lại cũng được giữ.
- **Ảnh:** tin của người dùng kèm được tối đa 6 ảnh, gửi qua đường chính thức của từng CLI.
- Đổi trưởng nhóm, ví dụ khi Claude hết lượt: trưởng nhóm mới đọc bản bàn giao rồi làm tiếp. Việc đang dở được giữ lại và gửi sau khi bàn giao xong.
- **Nén ngữ cảnh** (người dùng yêu cầu 17/12/2026, thay câu cũ "không tóm tắt tự do cả cuộc hội thoại"): vượt ngưỡng token thì trước khi mở phiên mới, chính AI đó viết bản tóm tắt theo mẫu chung (người dùng muốn gì, đã chốt, đã làm, lỗi đã gặp, đang dở, bước kế). Phiên mới nhận bản tóm tắt kèm bản bàn giao 6 mục. Dùng chung cho mọi AI, mỗi lần nén tốn một lượt. Nén hỏng thì chỉ còn bản bàn giao như trước.
  - **Nén sớm** (người dùng chọn 18/12/2026, học từ hướng dẫn strategic-compact): trưởng nhóm nén ngay ở lượt sau khi kế hoạch vừa duyệt hoặc một giai đoạn vừa xong, nếu phiên đã quá nửa ngưỡng. Việc bị trả lại từ lần 2 thì phiên của việc đó nén ở lượt sửa kế, để AI làm lại chỉ với bản tóm tắt "đã thử gì, sai vì sao" mà không bám cách cũ.
- **Ngưỡng token riêng mỗi người** (ý tưởng từ jcode):
  - Cài đặt có một ngưỡng chung (mặc định 80 nghìn).
  - Hộp ⚙ cài đặt thành viên có ô "Ngưỡng riêng"; để trống thì dùng ngưỡng chung.
  - Ngưỡng dùng thật là số nhỏ hơn giữa ngưỡng đặt ra và cỡ ngữ cảnh của model.
  - Đổi ngưỡng không ngắt lượt đang chạy, chỉ áp dụng từ lượt sau.
- **Báo bộ nhớ đệm nguội** (ý tưởng từ jcode):
  - Sau mỗi lượt, app đọc `cache_read_input_tokens` và `cache_creation_input_tokens` trong `usage`.
  - Phiên làm tiếp mà số token đọc từ bộ nhớ đệm bằng 0, hoặc tụt hơn một nửa so với lượt trước, thì bàn làm việc hiện "Bộ nhớ đệm đã nguội, lượt này tốn hơn". Rê chuột lên thì hiện lý do đoán được: nghỉ quá lâu, vừa đổi chế độ, hoặc vừa đổi lời dặn.
  - Chỉ báo, không tự làm gì thêm.
  - agy không có số liệu này thì không hiện.

## 7. Quyền và nút duyệt (tài liệu gốc mục 6, 7 cộng các lựa chọn của người dùng)

- **Duyệt kế hoạch một lần** (duyệt 16/12/2026), dùng chung cho cả ba AI:
  - Trưởng nhóm hỏi rõ bằng `hoi_nguoi_dung`, rồi trình bằng `trinh_ke_hoach`. Người dùng chưa bấm duyệt thì app từ chối `giao_viec`.
  - Duyệt rồi thì trưởng nhóm tự quyết và tự trả lời nhân viên. Chỉ hỏi lại khi: đổi thứ người dùng sẽ thấy hoặc phạm vi, có thể mất dữ liệu, tốn tiền, gửi ra ngoài, đụng mật khẩu hay dữ liệu cá nhân, khó quay lại, hoặc chỉ người dùng mới biết.
  - Mọi việc của kế hoạch đã đóng mà người dùng nhắn tiếp thì cần kế hoạch mới. Nút "Lập kế hoạch" cũng bỏ lần duyệt cũ.
  - Cách làm này rút từ bộ superpowers, nằm cố định trong lời dặn trưởng nhóm.
- **Trưởng nhóm** Claude bắt đầu mỗi kết nối ở chế độ lập kế hoạch, tắt bộ tự duyệt lệnh của chế độ này (`useAutoModeDuringPlan: false`).
  - Lập kế hoạch xong, Claude cũng có thể trình bằng ExitPlanMode (kế hoạch đã duyệt thì app cho qua, không hỏi lại). Yêu cầu này đi qua `xin_quyen`, app hiện thẻ "**Duyệt kế hoạch / Chưa duyệt**" kèm toàn văn kế hoạch, không có nút "Luôn cho phép".
  - Duyệt xong thì Claude **tự** sang chế độ thường (đã thử).
  - Nút "Lập kế hoạch" để bật lại chế độ này trước khi giao việc lớn.
- **Công tắc "Cho trưởng nhóm sửa code" vẫn giữ (khác tài liệu gốc).** Công tắc tắt thì app tự từ chối mọi lệnh sửa tệp của trưởng nhóm, kèm lý do "giao cho nhân viên", người dùng không phải bấm gì. Bật hoặc tắt không khởi động lại AI.
- **Nhân viên** (duyệt 16/12/2026): app tự cho sửa tệp trong thư mục riêng của việc và đúng phạm vi. App cũng tự cho chạy đúng nguyên văn lệnh test, kiểm lỗi người dùng đã duyệt trong Cài đặt dự án. Lệnh khác xét theo ba nhóm (người dùng duyệt 16/12/2026):
  - **Chỉ xem** (xem phiên bản, `git status`, đọc tệp trong thư mục của việc…): app cho qua, không hỏi ai.
  - **Nhạy cảm:** xóa hoặc sửa tệp ở ngoài thư mục của việc (trừ tệp tạm), đọc chỗ riêng tư, cài phần mềm vào máy, đổi cài đặt Windows, gửi dữ liệu lên mạng, đụng mật khẩu, dùng mic hoặc camera, lệnh bị che nội dung. Luôn hỏi người dùng, thẻ ghi "Vì sao cần bạn quyết".
  - **Thường** (chạy thử, kiểm tra, tải thư viện về riêng thư mục của việc; đọc, chạy và dùng tệp tạm ở ngoài; xóa trong thư mục riêng của việc, app lưu mốc trước khi xóa; người dùng chọn 16/12/2026): trưởng nhóm đọc lệnh và nội dung script trong một lượt riêng rồi duyệt. Thấy ngại, không xem được hoặc trưởng nhóm hết lượt thì hỏi người dùng. Đã duyệt thì lệnh đó không xét lại trong cùng việc, trừ khi script đổi nội dung. Lần duyệt và lý do ghi trong nhật ký của việc.
  - Tệp ngoài thư mục riêng (kể cả dự án chính) thì app tự từ chối (mục 4.5, mục 15).
  - Lệnh Bash nhớ theo **nguyên câu lệnh**, không theo tên công cụ. Lệnh git làm đổi kho luôn bị từ chối (mục 4.4).
- **agy:** lệnh terminal đi qua nút duyệt (đã thử: bị từ chối thì không chạy). Việc sửa tệp thì agy không hỏi, nhưng agy chỉ sửa được trong thư mục riêng của nó (mục 4.5).
- Lệnh của chính trưởng nhóm: chỉ xem thì cho qua, lệnh thường thì xét trong một lượt riêng như của nhân viên, có xóa hoặc ghi tệp ở dự án chính thì hỏi người dùng (thêm 16/12/2026).
- **Nút gạt "Tự duyệt"** ở đầu trang Văn phòng, riêng từng dự án, mặc định tắt (người dùng chọn 16/12/2026). Xanh là bật, đỏ là tắt.
  - Bật: lệnh thường, xóa và sửa tệp trong thư mục của việc hoặc dự án, cài phần mềm, tải từ mạng, mở trang web đều chạy luôn, trưởng nhóm không phải xét nên không tốn lượt. Xóa trong thư mục của việc vẫn lưu mốc trước.
  - Vẫn hỏi người dùng: xóa hoặc ghi tệp ở ngoài, gỡ phần mềm, đổi cài đặt Windows hoặc tắt chương trình khác, thanh toán, mật khẩu, gửi dữ liệu lên mạng, đọc thư mục riêng, lệnh bị che nội dung, công cụ lạ. Xóa theo biến không rõ chỗ thì trưởng nhóm đọc trước. Kế hoạch và câu hỏi của trưởng nhóm vẫn chờ người dùng.
  - Vẫn luôn từ chối: lệnh git làm đổi kho, sửa tệp ngoài phạm vi.
  - Việc đã qua cổng, trưởng nhóm đã rà soát và không có cảnh báo thì app tự đưa vào dự án chính. Có cảnh báo, việc giao thẳng, chưa rà soát xong hoặc dự án chính có thay đổi chưa commit thì vẫn hiện thẻ.
  - Giới hạn: app xét theo mặt chữ của lệnh; trong script chỉ soi thanh toán và xóa tệp hệ thống, không hiểu hết việc script làm.
- agy bị từ chối một lệnh là kết thúc luôn lượt, không nói gì. App báo lý do rồi cho làm tiếp, tối đa 3 lượt liền.
- Việc đã báo xong mà trưởng nhóm hết lượt vẫn chưa kết luận: app nhắc 1 lần, rồi tự đưa thẻ duyệt cho người dùng kèm cảnh báo "Trưởng nhóm CHƯA rà soát xong".
- Sau mỗi lượt, app đọc `permission_denials` và hiện "Bị từ chối: ..." ở bảng hoạt động.
- Mỗi yêu cầu xin quyền có tên AI, câu mô tả ngắn bằng tiếng Việt và chi tiết (lệnh, đường dẫn).

- **Hỏi khác với ra lệnh** (người dùng chọn 17/12/2026): trưởng nhóm nhận ra câu hỏi thì trả lời và nêu phương án, chưa làm. Nút "Chỉ hỏi" trong ô chat của trưởng nhóm thì app chặn hẳn giao việc, trình kế hoạch và sửa tệp trong lượt đó.

## 8. Công cụ MCP của app (tài liệu gốc mục 8)

- Một máy chủ MCP nhỏ bằng Python, tên `vanphong`, chạy qua stdio, đưa cho Claude kèm `--strict-mcp-config`.
- Công cụ AI gọi được:
  - `giao_viec` (chỉ trưởng nhóm);
  - `nhan_viec`;
  - `bao_cao_xong`;
  - `hoi_truong_nhom` (nhân viên phản biện, mục 3);
  - `tra_loi_nhan_vien` và `de_xuat_gop` (chỉ trưởng nhóm, mục 4.5);
  - `hoi_nguoi_dung` (thẻ hỏi ở mục 2.3);
  - `trinh_ke_hoach` (chỉ trưởng nhóm, mục 7);
  - `tim_lich_su`;
  - `ghi_bai_hoc` (chỉ trưởng nhóm, mục 10.1).
  - Thêm khi xây (tài liệu cũ thiếu):
    - `tra_lai_viec` (trưởng nhóm trả lại việc kèm danh sách lỗi, mục 4.5 bước 4);
    - `xem_bang_viec` (xem việc và trạng thái);
    - `ghi_bai_thu` (viết bài thử cho tầng 2);
    - `nhan_viec` (xem lại việc đang được giao; app tự nhận việc giúp nhân viên bằng lệnh UPDATE có điều kiện).
  - agy chưa chắc nhận máy chủ MCP. Nếu không nhận, agy gọi công cụ bằng khối chữ `<<<VANPHONG {...} VANPHONG>>>`, app đọc khối này sau mỗi lượt.
- `xin_quyen` chỉ dùng làm công cụ hỏi quyền (`--permission-prompt-tool`). AI tự gọi thẳng thì app bỏ qua.
- Các công cụ này **thay cho các khối chữ** `<<<HOI>>>`, `<<<PHAN_VAI>>>`, `<<<NHAT_KY>>>`, `<<<SO_TAY>>>`, `<<<BO_NHO_CHUNG>>>`, `<<<KY_NANG>>>` của app cũ. Có thể cần thêm công cụ cho phân vai, ghi bộ nhớ và đề xuất kỹ năng (mục 15).
- AI không tự ghi vào cơ sở dữ liệu. Máy chủ MCP chuyển yêu cầu về lõi, và chỉ lõi ghi vào SQLite.
- Máy chủ MCP biết mình phục vụ lượt chạy nào qua biến môi trường chứa mã lượt ngẫu nhiên. Khi khóa việc bị lấy lại, công cụ chỉ báo cho AI biết, còn chính app dừng tiến trình.
- agy: thử sớm xem `session/new` có nhận máy chủ MCP gửi kèm không. Nếu không thì dùng `agy mcp add`, kèm các giới hạn trong tài liệu gốc mục 8 (từ chối nếu không có mã lượt hợp lệ, tắt khi app đóng, không đưa `xin_quyen` cho agy).

## 9. Hết lượt, chấm màu, giới hạn (tài liệu gốc mục 2, 5)

- **Claude:** đọc `rate_limit_event` (allowed / allowed_warning / rejected, resetsAt, utilization, overageEnabled). App nhớ trạng thái mới nhất tới giờ mở lại. Chỉ khi không có sự kiện này mới dò chữ CLI in ra.
- **agy:** đọc `agy usage` dạng JSON.
- **AI dự phòng** (duyệt tối 15/12/2026, thay quy tắc "đúng hai nút" cũ): mỗi người chọn được một AI dự phòng khác hãng.
  - **Gần hết** (allowed_warning): nhóm vẫn làm tiếp. Mỗi người đang dùng AI đó có một thẻ "Đổi sang ..." / "Giữ nguyên". Bấm "Giữ nguyên" thì thẻ ẩn, còn nút đổi nhỏ trên ô của người đó, bấm lúc nào cũng được.
  - **Hết hẳn** (rejected): tự đổi sang AI dự phòng kèm bản bàn giao rồi báo lại, việc đang dở được gửi lại.
  - Không có dự phòng, hoặc dự phòng cũng hết: dừng tự đánh thức người đó và hỏi.
  - AI ban đầu có lượt lại: làm xong việc đang dở rồi mới quay về (trưởng nhóm: khi không còn việc mở).
  - Chỉ đổi giữa các hãng, không đổi giữa nhiều tài khoản cùng hãng. Thông báo không có nút đổi tài khoản.
- Tài khoản bật lượt mua thêm thì báo rõ "chạy tiếp có thể bị tính tiền" và chỉ chạy khi người dùng xác nhận. Gặp `credits_required` thì app không tự làm gì.
- Chấm màu ở góc biểu tượng mỗi AI:
  - xanh: còn thoải mái;
  - vàng: allowed_warning;
  - đỏ: rejected;
  - xám: chưa biết.

  Rê chuột lên thì hiện "Đã dùng 80%, mở lại lúc 14:30". Chưa có số liệu thì ghi "Chưa có số liệu", không đoán.
- Giới hạn lượt gọi mỗi AI trong 60 phút: app cũ đặt agy 20 lượt/giờ và người dùng đổi được trong Cài đặt (mục 15). Lượt trưởng nhóm xét lệnh không tính vào đây, tin người dùng nhắn thì luôn gửi (sửa 16/12/2026). Đang bị giới hạn thì ô nhân viên ghi "Chờ tới HH:MM", không ghi "Rảnh".
- Đo theo lượt 5 giờ và lượt tuần, không đo bằng tiền.
- Cửa sổ app đang hiện thì mỗi phút hỏi lại số hạn mức một lần, không gửi tin nên không tốn lượt (thêm 16/12). Codex chỉ hỏi được khi đang kết nối.

## 10. Bộ nhớ và kỹ năng

- **Bộ nhớ chung** của dự án: mọi AI đọc được. **Bộ nhớ riêng:** mỗi thành viên một sổ tay. Lưu theo từng dự án.
  - Không xóa dữ kiện cũ, chỉ đánh dấu là đã bị thay. Khi nạp cho AI, chỉ nạp dữ kiện còn đúng. Dữ kiện đã bị thay chuyển sang tệp lưu trữ.
  - Mỗi bộ nhớ có tệp mục lục ngắn, mỗi dòng gồm tên tệp và nội dung tệp đó. App chỉ nạp mục lục, AI tự mở tệp liên quan.
- Lịch sử trò chuyện và nhật ký lượt chạy lưu đầy đủ trên máy nhưng không nạp cho AI. Khi bản bàn giao và bộ nhớ không đủ, AI dùng `tim_lich_su` để tìm theo từ khóa, việc hoặc ngày, có giới hạn độ dài.
- **Kỹ năng** (dạng thư mục có SKILL.md):
  - Có kho kỹ năng của app, kèm 20 kỹ năng có sẵn, đã gắn vai: 2 của trưởng nhóm, 18 lấy từ mạng cho nhân viên phần mềm, nội dung, marketing, bán hàng, dữ liệu (người dùng chọn 18/12/2026; nguồn và giấy phép ở `ky-nang/NGUON.md`).
  - **Theo vai** (người dùng chọn 18/12/2026, thay cách trưởng nhóm chọn 0–3 kỹ năng cho mỗi việc): mỗi vai có bộ kỹ năng riêng, nhớ ở `du-lieu/phan-vai.json`, dùng cho mọi dự án. Mỗi người chỉ được nạp tên và mô tả kỹ năng của vai mình, cần cái nào thì mở bằng `doc_ky_nang`. Trưởng nhóm chỉ thấy kỹ năng của trưởng nhóm. Xin mở kỹ năng của vai khác thì app từ chối.
  - **Tự chia:** lập đội, thêm người hay đổi vai thì app chia theo vai, không tốn lượt. Vai mới, hoặc kỹ năng chưa gắn vai nào, thì trưởng nhóm chọn một lần (một lượt) rồi app nhớ. Người dùng đã gỡ thì AI không tự gắn lại. Dự án cũ giữ nguyên, có nút “Chia theo vai”, chỉ thêm chứ không gỡ.
  - **Kỹ năng của cả đội:** đánh dấu trong từng dự án, hoặc gắn cho vai “Cả đội” trong kho.
  - **Hai trang:** Kho kỹ năng là của cả app, nằm ở đáy cạnh Tài khoản. Trang Kỹ năng trong dự án chỉ hiện kỹ năng của đội đó; người dùng thêm, bỏ cho từng người.
  - Thêm kỹ năng từ một thư mục trên máy.
  - Trưởng nhóm viết kỹ năng mới cho kho của app, kèm vai nên dùng. Người dùng xem trước rồi bấm "Lưu vào kho" hoặc "Bỏ".
  - **Kho riêng từng người** (người dùng yêu cầu 17/12/2026): ai cũng tự đúc kết kỹ năng bằng `ghi_ky_nang`, không cần duyệt, lưu ở `.van-phong-ai/ky-nang/<mã>/`. Chỉ người đó, trong dự án đó dùng; người khác mở thì app từ chối. App chỉ nạp mục lục, AI tự mở tệp khi cần. Tối đa 30 kỹ năng mỗi người. Người dùng xem và bỏ được ở trang Kỹ năng.

### 10.1 Bài học (tự nâng cấp tầng 1, tự động, không tốn thêm lượt; làm ở bước 7)
- App ghi một bài học vào `.van-phong-ai/kien-thuc/bai-hoc.jsonl` khi:
  - việc bị trả lại;
  - cổng kiểm tra trượt;
  - người dùng bấm "Trả lại";
  - người dùng sửa tay ở dự án chính.
- Mỗi bài học gồm: mã, lĩnh vực, triệu chứng, nguyên nhân, quy tắc rút ra, lúc ghi. Trưởng nhóm viết bài học qua công cụ `ghi_bai_hoc`, người dùng xem và sửa được trong hộp Bộ nhớ.
- Khi giao việc, app tự chọn 3–5 bài học khớp lĩnh vực hoặc phạm vi tệp và kèm vào tin GIAO VIỆC.
- Một quy tắc lặp lại nhiều lần thì trưởng nhóm đề xuất đưa vào quy tắc chung của dự án. Người dùng duyệt rồi mới áp dụng.

## 11. Giao thẳng và rà soát (tài liệu gốc mục 12, 13)

- **Người dùng chat và giao việc thẳng cho nhân viên**, không qua trưởng nhóm.
  - Việc giao thẳng vẫn được ghi vào bảng việc.
  - App chèn một dòng ngắn vào đầu lượt sau của trưởng nhóm, ví dụ "Người dùng đã giao X cho Antigravity, đổi tệp A, B". Không gọi riêng trưởng nhóm chỉ để báo.
  - Việc giao thẳng cũng làm trong thư mục riêng của nhân viên, và cũng vào dự án chính qua thẻ "Đưa vào dự án chính" (mục 15).
- Những bước cố định như build thành app là nút bấm chạy lệnh có sẵn, không tốn token.
- **Rà soát độc lập**:
  - Chỉ làm khi xong một giai đoạn lớn, trước khi build, hoặc khi một việc sửa nhiều tệp.
  - Người rà là AI khác hãng với người làm.
  - Người rà chỉ nhận yêu cầu của việc và phần code đã đổi.
  - Trưởng nhóm trả lời từng lỗi. Lỗi nào hai bên không thống nhất thì app hỏi người dùng.
- **Phòng Kiểm định** (người dùng chọn 18/12/2026, thiết kế `docs/thiet-ke/KIEM-DINH.md`): mỗi dự án có thêm mục Kiểm định. Kế hoạch xong thì app hỏi có kiểm định không. Mỗi hãng AI còn lượt (trừ DeepSeek) rà toàn dự án trong phiên mới, chỉ đọc, nhấn vào phần đổi từ lúc duyệt kế hoạch. Trưởng nhóm kiểm định (AI khác hãng với trưởng nhóm dự án) gộp lỗi rồi bàn từng lỗi với trưởng nhóm dự án; quá 3 vòng chưa thống nhất thì người dùng chọn sửa hay bỏ qua. Lỗi đã thống nhất thì trưởng nhóm dự án giao sửa; sửa xong app hỏi có kiểm lại không. Nút "Nhờ rà độc lập" cho từng việc giữ nguyên.
- Việc nhỏ thì app tự chạy kiểm tra lỗi và test, không tốn token.

## 12. Tài khoản và cài AI

| AI | Cách gắn | Đổi tài khoản | Máy chưa có |
|---|---|---|---|
| Claude | `claude -p` stream-json | Mỗi tài khoản một thư mục `CLAUDE_CONFIG_DIR`, thêm bằng `claude auth login`. Mỗi dự án chọn một tài khoản và giữ nguyên (tách việc công ty và cá nhân) | Nút tải Claude Code từ trang chính thức |
| Antigravity | `agy acp --disable-telemetry` | Cả máy dùng chung một đăng nhập; đổi bằng `agy logout` rồi `agy login` | Nút tải từ antigravity.google |
| Codex (đã gắn 15/12/2026) | `codex app-server` của CLI kèm app Codex, hộp cát `unelevated`: tự sửa trong thư mục việc, vượt ra thì hỏi | Một thư mục `CODEX_HOME` riêng của app, đăng nhập bằng `codex login` | Nút mở trang hướng dẫn của OpenAI |
| DeepSeek (người dùng chọn 17/12/2026) | Claude Code có sẵn trên máy, trỏ sang địa chỉ chính thức `api.deepseek.com/anthropic`, thư mục cấu hình riêng nên không dùng tới gói Claude | Key của người dùng, dán ở trang Tài khoản, Windows mã hóa (DPAPI), có nút xóa. Không có key thì báo lỗi, không chạy | Cần Claude Code |
| Copilot | Gắn sau (tài liệu gốc) | Như tài liệu gốc | Như tài liệu gốc |

- **Codex chỉ dùng cá nhân** (người dùng chốt 15/12/2026): OpenAI không cho dùng đăng nhập ChatGPT qua app-server trong dịch vụ thương mại hay chạy trên máy chủ. Trước khi phát app cho người khác phải đọc lại điều khoản.

- Nút đổi tài khoản chỉ nằm trong phần Cài đặt, không nằm trong thông báo hết lượt.
- Không xoay vòng tài khoản để né hạn mức, không dùng chung tài khoản.

## 13. Mở bằng trình duyệt

- Cửa sổ pywebview nhận mã truy cập trực tiếp.
- Khi mở bằng Edge hoặc trình duyệt, app chỉ đưa vào **mã dùng một lần**, sống 120 giây, vì dòng lệnh của trình duyệt thì chương trình khác đọc được. Mã đổi thành cookie HttpOnly SameSite=Strict, cookie chỉ dùng để mở trang. Đóng trang quá 30 giây thì app tự tắt.

## 14. Kết quả đã thử với CLI thật (15/12/2026)

| Thử | Kết quả |
|---|---|
| Phiên bản | claude 2.1.346, agy 1.5.30, xem bằng `--version` |
| Job object | Tắt việc, hoặc đóng handle như lúc app tắt: tắt cả tiến trình con lẫn cháu ✅ |
| `agy acp --disable-telemetry` | Chạy ✅ |
| `--setting-sources project,local` | Đọc CLAUDE.md nhưng **chạy hook của dự án** ❌ |
| `--setting-sources user` | Không chạy hook, không đọc CLAUDE.md, nạp cài đặt cá nhân |
| `--setting-sources ""` | Không chạy hook, không nạp cài đặt nào, không đọc CLAUDE.md → **chọn cách này** |
| Claude trên Windows | Có Bash, không có PowerShell. Ghi PowerShell trong `--tools` không gây lỗi |
| Chế độ plan và ExitPlanMode | Đi qua `xin_quyen`, kèm `input.plan`. Duyệt xong Claude tự sang default ✅ |
| `set_permission_mode` qua stdin | Chạy, giữ bộ nhớ đệm (khoảng 22 nghìn token đọc từ bộ nhớ đệm) ✅ |
| `--resume` kèm đổi `--permission-mode` | Cùng phiên, giữ bộ nhớ đệm ✅ |
| `permission_denials` | Có, từ chối xong Claude không thử lại ✅ |
| agy sửa tệp (default, accept-edits, auto) | **Tự sửa, không xin quyền** ❌ (khác tài liệu gốc) |
| agy chạy lệnh terminal ở default | Xin quyền (allow_once / reject_once). Bị từ chối thì không chạy ✅ |
| agy có resume và load | Cả hai đều được báo hỗ trợ |
| Trước đó (bản 0.4) | Kết nối, dừng giữa lượt, mở lại nhớ phiên, đếm token: đều đúng |
| **agy 1.5.31** (thử 15:52) | **Xin quyền khi sửa tệp** (kind edit, kèm đường dẫn) ✅. Nhận máy chủ MCP qua `session/new` và gọi công cụ bằng `call_mcp_tool` (ServerName vanphong), lần gọi này cũng xin quyền ✅ |
| agy báo độ dài ngữ cảnh (nhật ký việc #1) | Có: `session/update` loại `usage_update`, `used` là độ dài hiện tại, `size` là cửa sổ (1.048.576) ✅ |
| `agy usage` | In bảng chữ: nhóm model, Weekly/Five Hour Limit Remaining, % còn lại, giờ mở lại. `--json` bọc bảng đó trong trường `response` |
| `CLAUDE_CONFIG_DIR` trống | `claude auth status` báo `loggedIn: false` → nhiều tài khoản dùng được ✅ |
| `rate_limit_event` của Claude (thử 16:00) | Có. Phần trăm nằm trong `unifiedWindows.five_hour` và `seven_day` (utilization, resetsAt, status); có `overageStatus`, `isUsingOverage` ✅ |
| Trưởng nhóm Claude dùng `giao_viec`, agy nhận việc, sửa tệp trong thư mục riêng, gọi `bao_cao_xong` qua MCP | Chạy trọn luồng ✅. Tệp không xuất hiện ở dự án chính trước khi gộp ✅ |
| agy ở chế độ plan | Không tạo được tệp ✅ |
| agy ghi ra ngoài thư mục riêng | Lần thử chưa rõ (agy làm tiếp việc #1 thay vì ghi ra ngoài). Nhưng agy 1.5.31 đã xin quyền khi sửa tệp, kèm đường dẫn, và app tự từ chối mọi đường dẫn ngoài thư mục của việc ✅ |

Đã thử hết các mục "chưa thử" trước đây (15/12/2026 15:52–16:00, bảng trên).

## 15. Các chỗ từng còn mở (đã chốt ngày 15/12/2026: mọi mục theo lựa chọn "khuyên dùng")

Tóm tắt các mục đã chốt:
- bản mới ở `C:\Claude\van-phong-ai-2`;
- dữ liệu nằm trong `.van-phong-ai`;
- bỏ dữ liệu cũ của dự án thử nghiệm;
- đổi lời dặn thì mở phiên mới kèm bàn giao;
- agy làm tiếp bằng `session/load`;
- giữ 20 lượt/giờ cho agy, thêm giới hạn số lần tự đánh thức mỗi ngày;
- thêm `phan_vai`, `ghi_bo_nho`, `de_xuat_ky_nang`;
- xây theo thứ tự ở mục 8;
- việc giao thẳng vào dự án chính qua thẻ duyệt, không cần trưởng nhóm rà;
- tệp ngoài thư mục riêng thì tự từ chối;
- thử các chỗ ở mục 11 trước khi xây mục 4.5.

Nội dung từng mục:

1. **Thư mục bản mới:** `C:\Claude\van-phong-ai-2` để app cũ còn dùng được (khuyên dùng), hay xây đè lên `C:\Claude\van-phong-ai`.
2. **Thư mục dữ liệu trong dự án:** `.van-phong-ai` (đã chốt theo mục 4.5). Trong đó có dữ liệu của app và các thư mục riêng của nhân viên.
3. **Dữ liệu cũ của dự án thử nghiệm** (lịch sử chat, bộ nhớ): bỏ, bắt đầu mới (khuyên dùng), hay chuyển sang SQLite.
4. **Đổi lời dặn khi làm tiếp phiên:**
   - mở phiên mới kèm bàn giao, theo tài liệu gốc (khuyên dùng, vì chắc chắn đúng);
   - hay dùng cờ `--system-prompt-snapshot off` mà app cũ đang dùng (đã chạy nhưng chưa kiểm có mất bộ nhớ đệm không).
5. **agy làm tiếp phiên:** dùng `session/load`, theo tài liệu gốc (khuyên dùng), hay `session/resume`.
6. **Giới hạn 20 lượt/giờ cho agy:** giữ, cộng thêm giới hạn số lần tự đánh thức mỗi ngày (khuyên dùng), hay bỏ.
7. **Công cụ MCP thêm** cho những việc app cũ làm bằng khối chữ: `phan_vai`, `ghi_bo_nho`, `de_xuat_ky_nang`. Thêm (khuyên dùng), hay bỏ bớt tính năng.
8. **Thứ tự xây bản mới (khuyên dùng):**
   1. Khung app, giao diện, chủ đề, dự án.
   2. Bộ chuyển Claude và agy, nhật ký, job object, canh treo.
   3. SQLite, phiếu việc, khóa việc, worktree theo việc, cổng kiểm tra, 6 loại tin, thẻ "Đưa vào dự án chính", **báo việc bị ảnh hưởng**, **giai đoạn trong phiếu việc**, dọn khi mở app.
   4. Máy chủ MCP và bản bàn giao, **ngưỡng token riêng mỗi người**.
   5. Nút duyệt và lập kế hoạch.
   6. Hết lượt, chấm màu, đổi trưởng nhóm, **báo bộ nhớ đệm nguội**.
   7. Hàng đợi đánh thức, quan hệ chặn, **mở giai đoạn kế tiếp và nhóm Bảng việc theo giai đoạn**, bộ nhớ, kỹ năng, **bài học (tự nâng cấp tầng 1)**.
   8. Tài khoản và nút tải.
   9. Giao thẳng, rà soát độc lập.
   10. **Tự nâng cấp tầng 2** (mục 17).
   11. Codex (xong 15/12/2026), DeepSeek (gắn 17/12/2026), Copilot.

   Mỗi bước: hỏi trước, thử những chỗ "cần thử" trước, xong thì dừng chờ duyệt.
9. **Việc giao thẳng cho nhân viên vào dự án chính thế nào:**
   - qua thẻ "Đưa vào dự án chính", không cần trưởng nhóm rà, cho đỡ token (khuyên dùng);
   - hay trưởng nhóm rà như việc thường.
10. **Nhân viên Claude xin sửa tệp ngoài thư mục riêng:**
    - app tự từ chối (khuyên dùng);
    - hay hỏi bạn kèm cảnh báo.
11. **Cần thử trước khi xây mục 4.5:**
    - agy với thư mục làm việc là worktree, và Non-Workspace Access đang tắt, có thật sự không ghi được ra dự án chính không;
    - worktree nằm trong thư mục ẩn của chính dự án có làm git hoặc agy nhầm không;
    - Claude với thư mục làm việc là worktree có đọc nhầm sang dự án chính không.

## 16. Không làm (giữ nguyên tài liệu gốc)

- Không chạy AI ở chế độ bỏ qua hỏi quyền: `--dangerously-skip-permissions`, `bypassPermissions`, ACP tự đồng ý mọi quyền.
- Không xem phần trăm lượt qua địa chỉ không công khai bằng mã đăng nhập.
- Không đọc, chép hay giữ mã đăng nhập của bất kỳ AI nào, kể cả tệp đăng nhập của Antigravity. Ngoại lệ người dùng chọn 17/12/2026: key DeepSeek do họ tự dán, mã hóa trên máy.
- Không xoay vòng nhiều tài khoản để né hạn mức, không dùng chung tài khoản.
- Không để telemetry chạy:
  - Claude đặt `DISABLE_TELEMETRY=1` và `DISABLE_ERROR_REPORTING=1`;
  - agy chạy `--disable-telemetry`, và người dùng tắt Enable Telemetry trong `/config`;
  - Copilot chạy với `--disable-client-telemetry`.
- Không đo ngân sách bằng tiền. Riêng DeepSeek trả tiền theo token nên app hiện số dư và không tự chuyển sang DeepSeek hay model đắt hơn, trừ khi người dùng chọn nó làm dự phòng.
- Không dùng proxy Antigravity, không dùng adapter đưa mã đăng nhập gói Claude vào app khác.
- Không gọi thẳng API của mô hình thay cho CLI chính thức. Không dùng mã đăng nhập gói Claude hay ChatGPT để gọi API, không giả làm CLI chính thức (như cách của jcode). Không sửa (patch) tệp của Antigravity như `app.asar` (tài liệu AI_AGENT_TEAM_SPEC cũng nhắc điều này).
- Không chạy tự động liên tục, không hẹn giờ khi người dùng vắng mặt.
- Để sau: Gemini CLI, Qwen Code, Kimi gói tháng, Mistral Vibe, Grok Build.

## 17. Tự nâng cấp tầng 2: đề xuất cải tiến có kiểm định (bước mới, sau bước 9)

- **Chỉ chạy khi người dùng bấm**, không bao giờ tự chạy. Trước khi chạy, app báo ước lượng số lượt sẽ tốn.
- **Đề xuất.** Một AI đóng vai "người cải tiến" (chọn AI nào trong đội) đọc bài học và lịch sử trả lại, rồi đề xuất sửa lời dặn vai, kỹ năng hoặc lệnh kiểm tra trên một bản riêng.
- **Thử.** Có một bộ bài thử trong `.van-phong-ai/kien-thuc/bai-thu/`, gồm 5–15 việc mẫu dựng từ các lỗi từng gặp. App chạy bộ bài thử với cả cấu hình cũ và bản đề xuất, mỗi lần trong worktree dùng xong bỏ.
- **Áp dụng.** Chỉ đưa ra cho người dùng duyệt khi bản đề xuất đạt nhiều bài hơn, hoặc đạt bằng nhưng ít lần trả lại hay ít token hơn. Người dùng duyệt thì áp dụng; kém hơn thì bỏ đề xuất.
- Mọi lần chạy đều ghi lại để xem: điểm cũ, điểm mới, lượt đã tốn.

## 18. Trợ lý của công ty (người dùng duyệt 18/12/2026)

Bản đầy đủ: `docs/thiet-ke/TRO-LY.md`.
- Người dùng là CEO, mỗi dự án là một phòng, trưởng nhóm là giám đốc phòng. Trợ lý đứng ngoài mọi phòng, hiện là bong bóng chat kéo đi khắp app.
- **Chỉ xem và trả lời:** tiến độ mọi phòng, kho kỹ năng, chat cũ, tìm trên mạng. Mở một trang web thì hỏi người dùng. Không sửa tệp, không chạy lệnh, không giao việc, không duyệt thay.
- **Cài kỹ năng vào kho chung** khi người dùng nhờ: trợ lý soạn, kèm vai nên dùng; app hiện thẻ, người dùng xem, bỏ bớt vai, bấm Lưu thì app mới ghi và gắn vai (nhân viên giữ vai đó ở mọi dự án đều có).
- Nhờ một phòng: trợ lý soạn tin, người dùng bấm mới gửi. Phòng đang đóng thì tin chờ tới khi mở phòng.
- Chọn AI trong Cài đặt. Bộ nhớ của trợ lý do app giữ, không phụ thuộc AI. Tự nhớ rồi báo lại, có nút Bỏ.
- Chỉ chạy khi người dùng nhắn, không hẹn giờ.
- Chỉ cho chọn AI đã qua bài thử "chỉ xem". Ngoại lệ người dùng chọn: Codex tự mở trang web không hỏi, vẫn cho dùng kèm cảnh báo trong Cài đặt. Antigravity (người dùng chọn 18/12/2026): dòng "luôn cho phép" `apply_edits` trong cài đặt của nó làm nó sửa tệp không hỏi app; vẫn cho dùng kèm cảnh báo, và hễ thấy nó tự sửa tệp thì app dừng lượt ngay, báo đỏ tên tệp, không tự hoàn lại tệp.

Điều khoản của từng hãng: xem tài liệu gốc, phần "Lưu ý về điều khoản".
