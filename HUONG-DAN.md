# HM Ai Office 2.0 — hướng dẫn

## Cài đặt
1. Bấm đúp `cai-dat.bat`. Lối tắt "HM Ai Office" trên Desktop sẽ mở bản này.
2. Bấm đúp `chay-thu-tu-dong.bat` để chạy bộ kiểm tra tự động. Bộ này dùng AI giả lập, không tốn lượt.
3. Bấm đúp `thu-cli-that.bat` để thử với Claude và agy **thật**:
   - chạy trong một dự án tạm, tốn khoảng 5–8 lượt AI;
   - kết quả ghi vào `thu-cli-that-ket-qua.txt`, gửi tệp này cho AI đang sửa app giúp bạn.

## Cách làm việc
1. **Mở dự án.** Ở thanh bên (thu nhỏ hay mở rộng bằng nút khung có vạch dọc ở góc trên bên trái), bấm "Mở thư mục" hoặc "Dự án mới".
   - **Dự án mới:** ghi mục đích dự án, chọn AI dùng trong dự án, AI làm trưởng nhóm và AI dự phòng. App gợi ý đội theo ngành (SEO, marketing, phần mềm…). Bạn sửa tên, chức danh, AI, bỏ bớt người rồi bấm "Lập đội". Trưởng nhóm tự bắt đầu ngay: đọc tài liệu, hỏi lại bạn, rồi trình kế hoạch. Ngành lạ thì trưởng nhóm tra một lần, lần sau app nhớ sẵn.
     - **Tài liệu tham khảo** (không bắt buộc): mỗi dòng một link hoặc một thư mục trên máy. Ô bên dưới ghi bạn muốn làm gì với nó, ví dụ "xem rồi lấy phần skill hợp với dự án". Trưởng nhóm xem xong sẽ hỏi lại bạn rồi mới lập kế hoạch. Trang cần đăng nhập thì app không mở được; tệp PDF, Word trên web thì tải về rồi đưa thư mục.
   - **Mở thư mục có sẵn:** lần đầu mở, đội gồm Trưởng nhóm (Claude) và Lập trình 1 (Antigravity). Muốn đội theo ngành thì vào Cài đặt dự án, ghi mục đích rồi bấm "Gợi ý đội theo mục đích".
   - App hiện thẻ "Lệnh kiểm tra cho cổng tự động". Duyệt lệnh test mà app đoán, hoặc tự sửa.
2. **Nói với Trưởng nhóm.** Cột bên phải trang Văn phòng có hai tab: **Chat** (mở sẵn với Trưởng nhóm) và **Phòng chung** (tin của cả đội). Bấm ô của ai thì Chat chuyển sang người đó, tin bạn đang gõ dở vẫn giữ. Trên điện thoại hay cửa sổ hẹp, cột này mở ra khi bấm vào một người hoặc nút "Phòng chung".
   - Trưởng nhóm hỏi lại bằng thẻ chọn: lựa chọn nên dùng đứng đầu, ghi "(khuyên dùng)".
   - Trưởng nhóm lập kế hoạch rồi trình cho bạn: thẻ "Duyệt kế hoạch" ở khối màu lớn đầu trang Văn phòng. Mọi việc cần bạn quyết đều hiện ở khối này, nhiều việc thì bấm tab ở đáy khối để chọn. Đang ở trang khác thì thẻ xin quyền và duyệt kế hoạch nổi ở góc phải trên.
3. **Trưởng nhóm giao việc.** Thanh "Xong 1/4 · 25%" ở đầu trang cho biết đội làm tới đâu, bấm vào thì mở Bảng việc.
   - Ô **Tệp đang khóa** ở đầu Bảng việc (chữ xám, có ổ khóa) cho biết tệp nào đang có nhân viên giữ, việc nào và đang ở bước nào. Trong lúc đó app không cho giao việc khác sửa các tệp này. Việc xong (đã gộp) hay bị hủy thì tệp tự mở.
   - Mỗi việc làm trong một thư mục riêng `.van-phong-ai\viec\<mã>`, trên nhánh riêng `vp/viec-<mã>`.
   - Nhân viên chỉ được sửa tệp trong phạm vi được giao. Chưa rõ thì nhân viên hỏi trưởng nhóm, không hỏi bạn.
4. **Nhân viên làm xong.** App tự commit vào nhánh của việc, rồi chạy cổng kiểm tra:
   - phạm vi tệp;
   - lệnh test;
   - lệnh kiểm lỗi.

   Trượt thì app tự trả việc lại cho nhân viên. Qua thì trưởng nhóm rà soát.
5. **Thẻ "Đưa vào dự án chính".** Thẻ hiện ở khối màu lớn của trang Văn phòng khi trưởng nhóm đã hết lỗi. Nút "… thẻ chờ bạn quyết" ở đầu trang đưa bạn tới thẻ.
   - Thẻ có các nút: "Xem thay đổi", "Trả lại" (kèm lý do) và "Nhờ rà độc lập" (một AI khác hãng đọc lại code).
   - **Chỉ khi bạn bấm "Đưa vào dự án chính" thì mới gộp.** Gộp xong, app chạy lại lệnh kiểm tra trên dự án chính. Hỏng thì app tự hoàn tác lần gộp.
6. **Nhắn thẳng cho nhân viên.** Bấm bàn của nhân viên.
   - Nhân viên đang rảnh thì tin nhắn trở thành một "việc giao thẳng".
   - Việc giao thẳng không qua trưởng nhóm rà, nhưng vẫn vào dự án chính qua thẻ duyệt.

## Đọc một ô AI
- **Vòng quanh ảnh:** lượt 5 giờ **còn lại** (Codex miễn phí: lượt 30 ngày). Còn nguyên thì vòng đầy, dùng tới đâu rút tới đó. **Số bên phải, ví dụ 95% / 43%:** lượt 5 giờ còn lại / lượt tuần còn lại. Ngữ cảnh xem trong khung chat hoặc bấm vào số %. Đầy thì AI tự tóm tắt những gì đã bàn (nén) rồi làm tiếp ở phiên mới, tốn thêm một lượt. Trưởng nhóm còn nén sớm lúc chuyển giai đoạn (nếu đã quá nửa ngưỡng), và việc bị trả lại từ lần 2 thì nhân viên nén để làm lại với đầu óc sạch.
- Xanh là còn trên 50%, vàng từ 50% trở xuống, đỏ từ 20% trở xuống. Bấm ảnh hoặc số % để xem bảng hạn mức.
- Trong bảng đó, vạch đứng trên thanh tuần là mức nên còn nếu dùng đều mỗi ngày. **Vượt 13%** là đang dùng nhanh hơn mức đó.
- App tự hỏi lại số mỗi phút khi cửa sổ đang mở, không tốn lượt; nút ↻ để hỏi ngay. Riêng Codex chỉ có số mới khi đang kết nối. Giờ của số nằm ở đầu bảng.
- **Xem chi tiết và ngữ cảnh** cho biết ngữ cảnh gồm những phần nào (chỉ Claude cho biết từng phần).
- **Dòng thời gian** bên phải mỗi người: thanh màu là lúc người đó thật sự làm, màu theo hãng AI. Vạch dọc là bây giờ. Sau vạch, ô vàng là việc đợi bạn quyết (bấm để mở thẻ), ô nét đứt là việc chưa tới. Ngày dài thì kéo ngang để xem lại buổi sáng.
- **Thông báo:** khi bạn đang ở cửa sổ khác mà có việc cần bạn quyết hoặc AI nhắn tin, biểu tượng app ở thanh tác vụ sáng lên và Windows hiện thông báo nổi; bấm vào thông báo thì mở app. Bật tắt trong **Cài đặt**.
- **Sao lưu:** vào **Cài đặt**, mục “Sao lưu”, chọn một thư mục (nên là OneDrive hoặc Google Drive). App tự lưu mỗi ngày một lần khi mở app và giữ 10 bản gần nhất; nút “Sao lưu ngay” để lưu liền. Bản sao có chat, việc, bộ nhớ, bài học, kỹ năng và cài đặt; **không có code của dự án**, key hay đăng nhập của các AI. **Khôi phục:** cũng ở mục này, chọn một bản sao rồi bấm “Xem rồi khôi phục…”. App tự lưu hiện trạng trước, nên khôi phục nhầm thì chọn bản “lưu trước lần khôi phục” để quay lại. Sang máy mới: mở thư mục dự án trong app trước, chọn thư mục sao lưu, rồi khôi phục; sau đó đăng nhập lại các AI.
- **Năm bố cục:** vào **Cài đặt**, mục “Bố cục trang Văn phòng”, bấm là đổi ngay. Điện thoại và cửa sổ hẹp luôn dùng bố cục Văn phòng.
- **Chủ đề màu:** cũng trong **Cài đặt**, mục “Chủ đề sáng” và “Chủ đề tối”. Ba chủ đề có họa tiết kiểu Trung Quốc: **Thủy mặc** (giấy, mực, núi), **Cung đình** (đỏ son viền vàng), **Thanh Hoa** (men trắng hoa lam); mỗi cái có thêm bản đêm.
  - **Văn phòng:** việc cần bạn quyết ở trên, đội ở dưới, chat mở sẵn bên phải.
  - **Văn phòng cổ điển:** phòng chung ở giữa, dãy bàn của đội ở đáy. Bấm vào bàn thì mở cửa sổ chat, bấm lần nữa thì đóng.
  - **Trò chuyện:** chọn người bên trái, nhắn ở giữa, xem kế hoạch bên phải.
  - **Dòng thời gian:** mỗi giai đoạn của dự án một hàng, bấm vào để mở ra từng việc. Thanh màu là giờ làm thật trong hôm nay. Bên phải vạch hiện tại là bước đang tới của việc, ô vàng là việc đợi bạn quyết. Giai đoạn đã xong ghi luôn đã có những gì.
  - **Sơ đồ việc:** mỗi giai đoạn một khung, các việc trong khung nối với nhau theo thứ tự phải đợi. Khung xanh lá là đã xong, khung viền xanh dương là đang làm, khung nét đứt là chưa tới. Bốn vạch nhỏ dưới mỗi việc là bốn bước: làm, kiểm tra, rà soát, đưa vào dự án. Việc AI đang chạy có tia cầu vồng. Việc màu vàng thì bấm để quyết; việc khác bấm để xem nhật ký. Kéo nền để di chuyển, hoặc bấm **Vừa màn hình**, **Tới chỗ đang làm**.
  - Ở hai kiểu này, cả đội và ô nhắn nhanh trưởng nhóm nằm ở đáy trang. Bấm vào một người thì mở chat, bấm lần nữa thì đóng.
  - Ở mọi bố cục, khi AI xin quyền thì thẻ có nút **Cho phép** và **Từ chối** tự hiện ra.
- **Ảnh đại diện** theo chức danh (lập trình, kiểm thử, thiết kế, kế toán… 42 ảnh), màu viền theo AI. Đổi chức danh thì ảnh tự đổi; chức danh lạ thì dùng ảnh “Hành chính Văn phòng”. Muốn đổi ảnh riêng một người: mở Cài đặt người đó → **Đổi ảnh** (chọn trong 42 ảnh) hoặc **Tải ảnh lên**; **Về ảnh theo chức danh** để bỏ.
- **Đang làm gì:** ai đang chạy thì phòng chung và khung chat có một dòng mờ, ví dụ "Đang chạy lệnh… 6 giây ›". Bấm vào để xem các bước.
- **Viền sáng chạy quanh ô:** người đó đang làm. Rảnh thì không có.
- Bấm vào tên để mở chat. Lập kế hoạch và Nhờ phân vai nằm trong khung chat của Trưởng nhóm.

## Khi AI gần hết hoặc hết lượt
- **Gần hết:** app hỏi "Đổi sang…" hay "Giữ nguyên". Bấm "Giữ nguyên" thì vẫn còn nút hai mũi tên nhỏ trên ô của người đó để đổi sau. Nhóm vẫn làm tiếp.
- **Hết hẳn:** người đã chọn AI dự phòng thì app tự đổi và làm tiếp. Chưa chọn hoặc dự phòng cũng hết thì app dừng và hỏi.
- **Có lượt lại:** người đó làm xong việc đang dở rồi tự quay về AI ban đầu.
- Chọn AI dự phòng trong ⚙ ở khung chat của từng người.

## Danh sách dự án
- Tên thư mục dự án (và thư mục chứa nó) không dùng dấu phẩy hay dấu chấm phẩy, vì app làm ra dễ bị lỗi "no Qt platform plugin". Tạo dự án mới thì app tự đặt thư mục không dấu, ví dụ "Bán hàng, kho" thành `ban-hang-kho`. Mở thư mục có sẵn mà có hai dấu đó thì app nhắc bạn đổi tên trước.
- Bấm tên dự án để mở, các trang của nó bung ra ngay bên dưới. Thứ tự dự án giữ nguyên.
- Di chuột vào tên dự án để **ghim** lên đầu hoặc bỏ khỏi danh sách. Nút ba vạch cạnh chữ DỰ ÁN để sắp xếp.
- **Trợ lý** là bong bóng tròn nổi trên mọi trang. Kéo đi đâu cũng được, bấm để mở, thả vào dấu ✕ ở đáy để ẩn. Bấm “Trợ lý” ở cuối thanh bên để hiện lại. Trên điện thoại, bong bóng nằm ở góc dưới bên phải, kéo đi không làm đổi chỗ trên máy tính. Nút “Tới đâu rồi?” cho xem việc của mọi dự án, không tốn lượt AI. Số đỏ là số thẻ mới đang chờ bạn; mở trợ lý ra là coi như đã xem, số chỉ hiện lại khi có thẻ mới.
- Muốn **hỏi trợ lý** bất cứ điều gì (việc tới đâu, kỹ năng nào dùng cho việc gì, tra cứu trên mạng) thì chọn AI cho trợ lý trong **Cài đặt**, mục “AI của trợ lý”. Trợ lý chỉ xem và tra cứu: không sửa tệp, không chạy lệnh, không giao việc. Muốn mở một trang web thì nó hỏi bạn trước (riêng Codex tự mở trang, app có ghi cảnh báo). Antigravity có thể tự sửa tệp mà không hỏi; hễ thấy vậy app dừng nó ngay và báo đỏ tên tệp. Trợ lý **tự nhớ** điều lâu dài (sở thích của bạn, việc của công ty) và báo một dòng “Đã nhớ… Bỏ” trong chat; bấm Bỏ nếu nó nhớ sai. Xem, sửa, xóa hay tự thêm điều nhớ trong Cài đặt, mục Trợ lý; ở đó cũng chọn model cho trợ lý. Đổi AI thì trợ lý vẫn nhớ. Nó không ghi mật khẩu. **Phòng Kiểm định:** kế hoạch xong, app hỏi có đưa vào kiểm định không. Bấm **Kiểm định** thì mỗi AI còn lượt rà toàn dự án (chỉ đọc), một AI khác hãng với trưởng nhóm gộp lỗi. Sau đó trưởng nhóm trả lời từng lỗi (đồng ý sửa hoặc bác bỏ), hai bên bàn tối đa 3 vòng. Lỗi chưa thống nhất hiện trong một thẻ ở Văn phòng, bạn chọn **Sửa** hoặc **Bỏ qua**. Bàn xong thì trưởng nhóm giao người sửa. Sửa xong, app hỏi **Kiểm lại?**: AI đã tìm ra mỗi lỗi xem lại lỗi đó; sửa chưa đạt thì bàn lại với trưởng nhóm. Thẻ này cũng ghi lỗi nào trưởng nhóm chưa giao, kèm nút nhắc; bấm **Kết thúc kiểm định** nếu không cần kiểm lại. Mục **Kiểm định** (dưới Bộ nhớ) có các đợt, AI nào đã rà, bảng lỗi lọc theo trạng thái; bấm vào một lỗi để xem hai bên đã trao đổi gì, lỗi "chờ bạn" bấm Sửa / Bỏ qua ngay tại đó. Nhờ trợ lý **nhắn một phòng** làm việc (nút “Nhờ một phòng”): nó soạn tin, hiện thẻ **Gửi / Sửa / Bỏ**; bấm Gửi thì tin tới trưởng nhóm phòng đó như bạn tự nhắn. Phòng đang đóng thì tin chờ, mở phòng đó app nhắc bạn gửi. Nhờ trợ lý “cài kỹ năng” thì nó soạn rồi hiện thẻ: bạn xem nội dung, bỏ bớt vai nếu muốn, bấm “Lưu vào kho” thì kỹ năng mới vào kho chung và nhân viên các vai đó ở mọi dự án đều có. Mỗi câu hỏi tính một lượt. “Chuyện mới” để bắt đầu cuộc chat mới; chat cũ vẫn giữ để trợ lý tra lại.
- **Điều khiển từ điện thoại** (khi ra ngoài mà máy tính vẫn bật): điện thoại không cần cài gì, app đi qua tài khoản Cloudflare miễn phí của bạn. Vào **Cài đặt**, mục “Điều khiển từ điện thoại”, bấm **Chép câu hướng dẫn cho AI** rồi dán cho một AI bất kỳ; AI chỉ từng bước (chỉ làm một lần, cần Node.js trên máy tính lúc cài). Xong thì dán địa chỉ nhận được vào ô, bấm **Lưu địa chỉ**, bật công tắc. Bấm **Mở trên điện thoại**, quét mã QR bằng camera trong 2 phút. Từ đó điện thoại nhớ luôn, mở lại app trên máy tính cũng không phải quét lại. Mục này ghi số điện thoại đã vào và lần cuối vào (giờ, loại máy); thấy lạ thì bấm **Đổi mã**, mọi điện thoại bị chặn ngay. Máy tính phải bật, không ngủ, và để app mở. Cloudflare về kỹ thuật đọc được dữ liệu đi qua.
- Văn phòng, Bảng việc, Kỹ năng, Bộ nhớ là riêng từng dự án. **Kho kỹ năng**, Tài khoản, Cài đặt ở cuối thanh bên là của cả app.
- **Chạy nhiều dự án cùng lúc:** bấm dự án khác ở thanh bên thì dự án cũ vẫn chạy tiếp ở nền. Dưới tên mỗi dự án đang mở có chữ "đang làm" và số thẻ chờ bạn; thanh bên thu nhỏ thì hiện chấm xanh và số đỏ. Muốn dừng hẳn thì đưa chuột vào tên dự án, bấm nút ô vuông **Đóng dự án** (trên điện thoại nút luôn hiện). Các dự án dùng chung hạn mức gói AI, nên chạy càng nhiều thì càng mau hết lượt. Tắt app rồi mở lại thì các dự án đang mở được mở lại, việc dở chờ bạn bấm Làm tiếp.

## Trưởng nhóm làm việc với bạn thế nào
1. Bạn nói ý muốn, nói sơ cũng được. Trưởng nhóm hỏi lại bằng thẻ chọn, bằng lời thường. Câu nào không biết thì bấm **Bỏ qua câu này**, trưởng nhóm tự chọn.
2. Trưởng nhóm trình **kế hoạch**: bạn sẽ có gì, không làm gì, điều nó tự quyết, rủi ro. Bạn bấm **Duyệt kế hoạch**, hoặc ghi góp ý rồi bấm **Chưa duyệt**. Chưa duyệt thì app không cho giao việc.
3. Duyệt xong, trưởng nhóm tự giao việc, tự trả lời nhân viên. Nó chỉ hỏi lại khi đổi thứ bạn sẽ thấy, có thể mất dữ liệu, tốn tiền, gửi gì ra ngoài, đụng mật khẩu hoặc khó quay lại.
4. Nhân viên sửa tệp đúng phạm vi thì không hỏi bạn. Lệnh kiểm tra bạn đã đặt trong Cài đặt dự án cũng không hỏi. Lệnh khác:
   - chỉ xem thông tin thì app cho qua;
   - lệnh thường (chạy thử, kiểm tra, tải thư viện, đọc hoặc chạy thứ ở ngoài dự án, tệp tạm, xóa tệp trong thư mục riêng của việc) thì Trưởng nhóm đọc rồi duyệt thay bạn. Trước khi xóa, app tự lưu một mốc. Xem lại ở Bảng việc, nút "Chi tiết";
   - lệnh nhạy cảm (xóa hoặc sửa tệp của bạn ở ngoài, cài vào máy, đổi cài đặt Windows, gửi ra mạng, đụng mật khẩu, thu âm…) thì vẫn hỏi bạn, thẻ ghi rõ "Vì sao cần bạn quyết".
5. Nhân viên báo xong thì ô của họ ghi **Chờ rà soát** (trưởng nhóm đang xem) hoặc **Chờ bạn duyệt** (có thẻ cho bạn bấm). Trưởng nhóm xem mãi không kết luận thì app tự đưa thẻ cho bạn, có ghi "CHƯA rà soát xong": nên bấm Trả lại hoặc nhờ rà soát độc lập trước.
6. Việc xong, thẻ **Đưa vào dự án chính** ghi bạn được gì, thử thế nào, rủi ro gì. Bạn bấm thì mới vào dự án.

7. Làm hết việc của một giai đoạn, app giao người vai **Kiểm thử** chạy thử như người dùng thật (việc “Chạy thử giai đoạn N”). Còn lỗi thì trưởng nhóm giao sửa rồi app cho thử lại một lần. Đội chưa có người vai Kiểm thử thì bỏ qua bước này; tắt ở **Cài đặt dự án**, mục “Chạy thử cuối mỗi giai đoạn”.
8. Trưởng nhóm chia việc để nhiều người làm cùng lúc nhất. Chỉ việc cần kết quả của người khác mới phải đợi, và nó tự bắt đầu ngay khi đúng việc đó xong.
9. Xong một giai đoạn, trưởng nhóm tự giao giai đoạn kế theo kế hoạch bạn đã duyệt. Các AI trao đổi quá số lượt liền đã đặt trong Cài đặt thì app vẫn dừng hỏi bạn.

## Hỏi trưởng nhóm mà chưa muốn làm
- Cứ hỏi bình thường: trưởng nhóm trả lời, nêu phương án, rồi hỏi bạn có làm không.
- Muốn chắc chắn thì bấm **Chỉ hỏi** cạnh ô nhập tin. Lượt đó app chặn giao việc và sửa tệp. Gửi xong nút tự tắt.

## Dùng DeepSeek
1. Máy cần có Claude Code. DeepSeek chạy nhờ nó, nhưng không dùng tới gói Claude của bạn.
2. Vào **Tài khoản**, phần DeepSeek, dán key rồi bấm **Lưu**. App hỏi số dư để thử key. Đừng gửi key vào chat.
3. Bấm ⚙ ở người muốn đổi, chọn AI là DeepSeek. Dự án khác thì bật DeepSeek trong Cài đặt dự án trước.
- DeepSeek **trả tiền theo token**. Số dư hiện khi bấm vào ảnh của người đó. Giới hạn số lượt mỗi giờ đặt trong Cài đặt.
- Nội dung AI đọc được gửi tới máy chủ DeepSeek. Dự án cần giữ kín thì đừng dùng.
- **Xóa key** cũng ở trang Tài khoản.

## Gửi ảnh
Trong khung chat của từng người: bấm nút ảnh, dán bằng Ctrl+V, hoặc kéo thả ảnh vào. Mỗi tin tối đa 6 ảnh, gửi mỗi ảnh không cũng được. Bấm ảnh trong tin để xem lớn.

## Mất điện, hết lượt, quay lại
- **Làm tiếp:** app tự ghi tiến độ của từng việc sau mỗi lượt, và khoảng mỗi phút khi đang làm (tệp đã đổi, bước gần nhất, câu cuối). Mở lại app thì bấm **Làm tiếp** ở thẻ hiện ra, nhân viên đọc phần đó rồi làm tiếp. App không tự chạy khi bạn chưa bấm.
- **Quay lại một việc:** bấm **Quay lại** trong khung chat của nhân viên hoặc ở Bảng việc, chọn mốc. Tệp về đúng lúc đó, nhân viên dừng và được báo là bạn bỏ hướng vừa làm. Bạn nhắn hướng mới.
- **Quay lại dự án chính:** Bảng việc, nút **Quay lại mốc cũ**. Mỗi lần đưa một việc vào dự án là một mốc.
- Bản trước khi quay lại cũng được giữ. Mỗi việc giữ 40 mốc gần nhất; việc đóng thì xóa mốc của việc đó. Tệp Git bỏ qua (như `.venv`) không nằm trong mốc.

## Chọn model cho từng người
- Trong khung chat của từng người, bấm nút tên model (ban đầu ghi "Model mặc định") rồi chọn model và mức suy nghĩ. Trong ⚙ cũng chọn được.
- Có hiệu lực từ lượt sau. Đổi model thì app mở phiên mới kèm bản bàn giao; chỉ đổi mức suy nghĩ thì giữ phiên.
- Antigravity có hai hạn mức riêng: một cho Gemini (gồm Orchestrator), một cho Claude và GPT. Mỗi người tính theo model đang chọn, nên Gemini hết lượt thì có thể đổi sang Claude trong Antigravity để làm tiếp.
- Việc sửa 2 lần chưa hết lỗi thì app tự cho sửa bằng model mạnh nhất (Claude Opus, Gemini Carbon, GPT-6-Luna), nút model trong khung chat hiện dấu ↑. Việc xong thì về model cũ.
- **Fable** của Claude đòi mua thêm lượt ngoài gói, nên app không tự chuyển sang.
- **Orchestrator** của Antigravity dùng một model lập kế hoạch, model khác làm. Chậm hơn, hợp với việc khó.

## Các nút hay dùng
- **Tự duyệt** (nút ở đầu trang Văn phòng, bấm vào để chọn mức, riêng từng dự án): có ba mức. **Tắt** (đỏ): hỏi bạn. **Bật** (xanh lá): lệnh trong dự án chạy luôn không hỏi, việc trưởng nhóm đã rà soát tự vào dự án chính. App vẫn hỏi khi AI muốn xóa hoặc sửa tệp ở ngoài, gỡ phần mềm, đổi cài đặt Windows, tắt chương trình khác, thanh toán, đụng mật khẩu, gửi dữ liệu lên mạng hay đọc thư mục riêng (Documents, Desktop…). App chỉ đọc được mặt chữ của lệnh, không hiểu hết việc một script làm, nên chỉ bật ở dự án bạn tin. Muốn bỏ một việc đã tự vào thì dùng **Quay lại mốc cũ** ở Bảng việc.
  - **Trợ lý** (xanh dương): như mức Bật, thêm: thẻ nào chờ 1 phút mà bạn không thao tác trong app thì Trợ lý đọc rồi quyết thay, gồm lệnh xin chạy (cả mic, camera), câu hỏi, kế hoạch và đưa việc vào dự án chính. Cần chọn AI cho Trợ lý trong Cài đặt trước. Mỗi lần đọc tốn một lượt AI ngắn, riêng câu hỏi thì không.
  - Mức Trợ lý vẫn luôn chờ bạn: xóa tệp hệ thống, tải hay cài phần mềm, gửi dữ liệu ra ngoài, thanh toán, mật khẩu, đổi cài đặt Windows. Trợ lý không chắc cũng để lại cho bạn. Xem lại Trợ lý đã quyết gì ở Phòng chung.
  - Bạn vắng lâu thì nhóm vẫn dừng khi chạm giới hạn số lượt AI tự trao đổi. Muốn đội làm lâu hơn thì tăng số này trong Cài đặt.
- **Lập kế hoạch:** bật lại chế độ lập kế hoạch của trưởng nhóm.
- **Nhờ phân vai:** trưởng nhóm đề xuất cách sắp đội, bạn bấm áp dụng.
- **⚙ trong khung chat:** đổi tên, vai, AI, model, ngưỡng token riêng, hoặc bỏ người đó khỏi đội.
- **⏹ trong khung chat:** dừng lượt đang chạy. **"Dừng cả nhóm"** ở đầu trang (nút ô vuông khi không ai đang chạy) dừng mọi người.
- **"Kết nối lại":** dùng khi AI mất kết nối hoặc bị treo.
- **Bảng việc:** việc xếp theo giai đoạn. Mỗi việc có nút Chi tiết, Kẹt, Hủy.
- **Bộ nhớ:**
  - bộ nhớ chung và sổ tay riêng;
  - bài học tầng 1 (sửa được);
  - kinh nghiệm chung, chia theo vai, dùng cho mọi dự án: trưởng nhóm tự ghi và app báo một dòng ở phòng chung; bạn sửa, xóa được;
  - bộ bài thử, nút "Đề xuất cải tiến…" (tự nâng cấp tầng 2, chỉ chạy khi bạn bấm).
- **Kho kỹ năng** (cuối thanh bên, chung cho mọi dự án, có sẵn 24 kỹ năng): thêm kỹ năng từ một thư mục, gắn cho vai nào dùng. Gõ tên vai mới vào ô “Thêm vai…” là có vai đó. Lập dự án hay thêm người thì app tự chia theo vai. Vai mới, hoặc kỹ năng chưa gắn vai nào, thì trưởng nhóm chọn một lần (tốn một lượt) rồi app nhớ.
- **Kỹ năng** (trong dự án): chỉ hiện kỹ năng của đội này. Mỗi người chỉ thấy tên kỹ năng của mình, cần mới mở. Thêm, bỏ cho từng người ở đây. Dự án cũ thì bấm **Chia theo vai**. Phía dưới là **kỹ năng riêng từng người**: mỗi người tự đúc kết khi làm, chỉ người đó dùng trong dự án này; bạn xem và bỏ được. Việc lặp lại y hệt thì họ lưu kèm script, lần sau chạy lại cho đỡ tốn lượt; chạy vẫn qua bước duyệt lệnh.
- **Tài khoản:** đăng nhập, thêm tài khoản Claude, chọn tài khoản cho dự án, tải AI. Nút **Cập nhật AI** tìm và cài bản mới cho Claude và Antigravity (app không tự cập nhật; Codex do Microsoft Store lo). Cần lúc không có AI nào đang làm; cập nhật lỗi thì vẫn dùng bản cũ.
- **Cài đặt dự án:** mục đích, tài liệu tham khảo, các AI được dùng, lệnh test, lệnh kiểm lỗi, lệnh build (nút "Chạy build"), quyền sửa code của trưởng nhóm.

## Nơi lưu
- **Cài đặt của app:** `du-lieu\cai-dat.json`. **Key DeepSeek (đã mã hóa):** `du-lieu\deepseek.khoa`. **Chức danh theo ngành đã nhớ:** `du-lieu\nganh-nghe.json`.
- **Dữ liệu của mỗi dự án:** `<dự án>\.van-phong-ai\`. Git được dặn bỏ qua thư mục này. Trong đó gồm:
  - `van-phong.db`: đội, việc, tin;
  - `viec\`: thư mục riêng của từng việc;
  - `luot\`: nhật ký từng lượt chạy;
  - `bo-nho\`;
  - `ky-nang\`: kỹ năng riêng của từng người;
  - `kien-thuc\`;
  - `ban-giao\`.
