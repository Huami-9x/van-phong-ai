# Văn phòng AI: các ý đã chốt

Dec 15, 2026 · Tên mới của app Nhóm Chat AI

Tài liệu này gom mọi điều đã chốt để thêm vào app. Có thể đưa thẳng cho nhóm AI khi bắt tay vào làm.

## Cách làm chung

- Lấy ý tưởng thiết kế của Paperclip (github.com/paperclipai/paperclip, giấy phép MIT) rồi tự viết lại bằng Python, lưu bằng SQLite. Không dùng Paperclip và không chép code của nó.
- App là ứng dụng Windows dùng pywebview, giao diện tiếng Việt hoàn toàn.
- Người dùng chỉ nói chuyện với trưởng nhóm. Thành viên có vai trò riêng và chỉ làm phần việc của mình.
- Các AI được gắn qua chương trình chính thức của từng hãng.
- App không bao giờ đọc, chép hay giữ mã đăng nhập. Mỗi người tự đăng nhập tài khoản của mình qua công cụ chính thức.

## Các tính năng thêm vào app

### 1. Phiếu việc có khóa

- Mỗi việc có trạng thái: chờ làm, đang làm, chờ duyệt, bị chặn, xong, hủy.
- Mỗi việc chỉ có một AI nhận. Nhận việc bằng đúng một lệnh UPDATE có điều kiện trong SQLite. Điều kiện là: việc chưa giao cho ai hoặc đã giao cho chính AI này, chưa có lượt chạy nào giữ khóa, đang ở trạng thái chờ làm, và không còn việc nào chặn nó mà chưa xong. Ví dụ: `WHERE (assignee IS NULL OR assignee = :ai) AND run_id IS NULL AND status = 'todo' AND NOT EXISTS (việc chặn chưa xong)`. Lệnh không đổi được dòng nào thì nghĩa là chưa nhận được.
- Có bảng lượt chạy để biết khóa nào đã "chết" (lượt chạy đã dừng) và cho lượt mới tiếp quản.
- Việc còn bị việc khác chặn thì chưa cho nhận.
- Khi mở app, dọn các lượt cũ: lượt nào còn ghi "đang chạy" thì đổi thành "mất", mở khóa việc của nó, đưa việc về chờ làm và ghi một dòng vào nhật ký của việc. Lý do: nếu app tắt đột ngột, các lượt đó không còn tiến trình nào nhưng vẫn giữ khóa.

### 2. Hàng đợi đánh thức

- AI chỉ chạy khi có việc: được giao việc, có tin mới hoặc được duyệt.
- Mỗi AI tối đa một tiến trình cùng lúc. Tin đến trong lúc AI đang chạy thì gộp vào lượt kế tiếp.
- Một lượt "không tiến triển" khi cả ba điều sau cùng đúng: trạng thái việc không đổi, mục "Việc đã làm gần nhất" trong bản bàn giao không đổi, và không tệp nào thay đổi.
- AI chạy 2 lượt liền mà việc không tiến triển thì lần đánh thức tự động sau phải chờ lâu dần (ví dụ 2 phút, gấp đôi mỗi lần, tối đa 30 phút). Tin của người dùng luôn đánh thức ngay, trừ một trường hợp: khi Claude đang báo sắp hết lượt mà tài khoản bật lượt mua thêm, hoặc đã hết lượt (xem mục 5), app hiện cảnh báo "chạy tiếp có thể bị tính tiền" và chỉ chạy khi người dùng bấm xác nhận.
- Mặc định app chỉ tự đánh thức khi app đang mở và việc do người dùng yêu cầu. Có giới hạn số lần tự đánh thức mỗi ngày, và không hẹn giờ chạy khi người dùng vắng mặt. Lý do: hạn mức gói Pro, Max, Ultra của Claude tính cho cách dùng bình thường của một người.
- Khi Claude báo sắp hết hoặc đã hết lượt thì dừng mọi lần tự đánh thức (xem mục 5).

### 3. Lưu phiên theo từng việc

- Lưu phiên theo cặp (AI, việc), không theo AI.
- Claude: `claude -p --output-format stream-json --input-format stream-json --verbose`, thêm `--resume <session_id>` để làm tiếp. Các ví dụ stream-json trong tài liệu chính thức đều kèm `--verbose`.
- Antigravity: `agy acp`, làm tiếp bằng `session/load`.
- Phiên hỏng hoặc không còn thì tự mở phiên mới.
- Phiên mới nhận bản giao việc đầy đủ, phiên làm tiếp chỉ nhận phần mới để đỡ tốn lượt.
- Phiên làm tiếp dài dần, và mỗi lượt Claude đọc lại cả phiên. Bộ nhớ đệm của gói thuê bao giữ 1 giờ (khi đang dùng lượt mua thêm thì chỉ 5 phút), còn phiên chỉ tự thu gọn khi đã rất dài (khoảng 400 nghìn token với model 1 triệu token). Vì vậy app đọc số token trong `usage` sau mỗi lượt. Vượt ngưỡng (ví dụ 60 đến 100 nghìn token) hoặc phiên nghỉ quá 1 giờ (5 phút nếu đang dùng lượt mua thêm) thì mở phiên mới kèm `ban-giao.md`.
- Cũng mở phiên mới khi đổi lời dặn vai trò. Lời dặn hệ thống được ghi lại từ lượt đầu, nên đổi lời dặn khi `--resume` chỉ có tác dụng sau khi phiên thu gọn.
- Giữ một model suốt phiên. Đổi model thì mở phiên mới, vì mỗi model có bộ nhớ đệm riêng.
- Đổi tài khoản Claude thì phiên cũ không làm tiếp được, vì mỗi thư mục `CLAUDE_CONFIG_DIR` giữ lịch sử phiên riêng. Khi đó mở phiên mới kèm `ban-giao.md`. Không dùng `--allow-account-switch`, để mỗi phiên gắn với một tài khoản.

### 4. Bản bàn giao

- Mỗi việc có một tệp `ban-giao.md` gồm 6 mục: Mục tiêu, Tiêu chí xong, Việc đã làm gần nhất, Tệp đã đụng tới, Vướng mắc và quyết định, Bước tiếp theo.
- Cuộc trò chuyện giữa người dùng và trưởng nhóm cũng có một tệp bàn giao riêng, cùng 6 mục, để trưởng nhóm mới biết người dùng đã dặn gì.
- Mỗi tệp giữ trong khoảng 2000 đến 3000 ký tự. App tự điền phần app đã biết (mục tiêu, tiêu chí xong, tệp đã đụng tới). AI chỉ điền ba mục ngắn (việc đã làm gần nhất, vướng mắc và quyết định, bước tiếp theo) qua công cụ `bao_cao_xong`.
- Cập nhật sau mỗi lượt. Khi đổi trưởng nhóm (ví dụ Claude hết lượt), trưởng nhóm mới đọc tệp này là làm tiếp được.

### 5. Báo hết lượt

- Nguồn chính là sự kiện `rate_limit_event` của Claude CLI. Sự kiện cho biết trạng thái (`allowed`, `allowed_warning`, `rejected`), giờ mở lại (`resetsAt`) và mức đã dùng (`utilization`). Sự kiện chỉ được gửi khi trạng thái hạn mức thay đổi, không phải sau mỗi lượt, nên app nhớ trạng thái mới nhất cho tới giờ mở lại. Chỉ khi không có sự kiện này mới dò chữ do CLI in ra, như "usage limit reached".
- Antigravity: đọc `agy usage` (có kiểu xuất JSON) thay vì dò chữ.
- Khi trạng thái là `allowed_warning` hoặc `rejected`: dừng mọi lần tự đánh thức và hỏi người dùng. Nếu tài khoản bật lượt mua thêm (usage credits) thì chạy tiếp có thể bị tính tiền. Trường `overageEnabled` cho biết điều này nhưng chỉ có trong sự kiện `allowed_warning`, nên app nhớ giá trị đó tới `resetsAt` và báo rõ cho người dùng. Mã lỗi `credits_required` nghĩa là đã hết lượt của gói, phải mua thêm mới chạy tiếp được, nên app không tự làm gì.
- Hiện thông báo tiếng Việt "Claude đã hết lượt, mở lại lúc ..." kèm đúng hai nút: "Đổi trưởng nhóm sang AI khác" và "Đợi".
- Thông báo này không có nút đổi tài khoản Claude. Đổi tài khoản chỉ nằm trong phần cài đặt, dùng để tách việc công ty và việc cá nhân. Mỗi dự án chọn một tài khoản Claude và giữ nguyên.

Hiện lượt còn lại trên biểu tượng mỗi AI:

- Góc biểu tượng của trưởng nhóm và từng nhân viên có một chấm màu: xanh là còn thoải mái, vàng là sắp hết (`allowed_warning`), đỏ là đã hết (`rejected`), xám là chưa biết.
- Di chuột hoặc bấm vào biểu tượng thì hiện mức đã dùng và giờ mở lại, ví dụ "Đã dùng 80%, mở lại lúc 14:30". Chưa có số liệu thì ghi "Chưa có số liệu", không đoán.
- Claude: lấy từ `rate_limit_event`. Sự kiện chỉ đến khi trạng thái đổi, nên khi còn thoải mái có thể chưa có số %.
- Antigravity: lấy từ `agy usage` dạng JSON.
- Codex, Copilot, DeepSeek: chưa kiểm nguồn chính thức, nên để chấm xám cho tới khi xác nhận được.
- Chỉ đọc những gì CLI chính thức tự báo ra. Không dùng cổng số liệu không chính thức và không đọc mã đăng nhập.

### 6. Quyền giữa các AI

- Chỉ trưởng nhóm được giao việc.
- Thành viên không giao việc, không sửa việc của AI khác, chỉ bình luận trong việc của mình.
- AI không tự đổi được các quyền này, chỉ người dùng đổi được.

### 7. Cổng duyệt

- Từ bản 2.1.302, `claude -p` mặc định ở chế độ Manual: lệnh nào cần duyệt sẽ bị từ chối ngay, không hỏi ai. Vì vậy app chạy Claude với `--permission-prompt-tool mcp__vanphong__xin_quyen`. Khi Claude cần quyền, nó gọi công cụ `xin_quyen` của app. App hiện nút "Đồng ý" và "Từ chối" rồi trả lời theo nút người dùng bấm.
- Sau mỗi lượt, app đọc `permission_denials` trong kết quả để báo những lệnh đã bị từ chối.
- Trưởng nhóm có bộ công cụ cố định suốt phiên, ví dụ `--tools "Read,Grep,Glob,Edit,Write,Bash"` cùng các công cụ MCP của app. Trên Windows, Claude có thể dùng công cụ `PowerShell` thay cho `Bash`, nên app kiểm danh sách công cụ trong sự kiện `system/init` và thêm `PowerShell` khi cần.
- Trưởng nhóm mặc định chạy với `--permission-mode plan` (chỉ lập kế hoạch). Khi xong kế hoạch, Claude xin rời chế độ này; yêu cầu đó đi qua `xin_quyen`, và app hiện kế hoạch cho người dùng duyệt (cần thử với bản CLI đang dùng). Người dùng bấm "Đồng ý" thì lượt sau chạy tiếp cùng phiên với `--permission-mode default` (chế độ Manual), nên mọi lệnh sửa vẫn phải qua `xin_quyen`. Đổi chế độ quyền không làm mất bộ nhớ đệm.
- Không dùng các chế độ tự duyệt `acceptEdits`, `auto` hay `bypassPermissions`, vì khi đó lệnh sửa chạy luôn mà không qua nút duyệt của app.
- Không dùng `--disallowedTools` để chặn công cụ sửa, vì chặn hẳn một công cụ có thể làm mất bộ nhớ đệm.
- Với Antigravity qua ACP: khi AI gửi `session/request_permission`, app hiện nút cho người dùng bấm, không tự đồng ý.

### 8. Công cụ MCP tiếng Việt

- Một máy chủ MCP nhỏ bằng Python tên `vanphong`, chạy qua stdio. Đưa cho Claude bằng `--mcp-config` kèm `--strict-mcp-config`, để Claude chỉ nạp máy chủ của app.
- Các công cụ AI gọi được: `giao_viec`, `nhan_viec`, `bao_cao_xong`, `hoi_nguoi_dung`, tim\_lich\_su (xem mục 9). Riêng `xin_quyen` chỉ dùng làm công cụ hỏi quyền của Claude (`--permission-prompt-tool`); AI tự gọi thẳng thì app bỏ qua.
- AI không tự ghi vào cơ sở dữ liệu, chỉ gọi công cụ. Máy chủ MCP cũng không tự ghi: nó chuyển yêu cầu về lõi app, và chỉ lõi app ghi vào SQLite. Nếu buộc phải để nhiều tiến trình cùng ghi thì bật chế độ WAL và đặt `busy_timeout`.
- Máy chủ MCP biết mình đang phục vụ lượt chạy nào qua một biến môi trường chứa mã lượt chạy ngẫu nhiên, do app đặt khi mở tiến trình. AI không tự khai mình là ai.
- Khi khóa việc bị lấy lại, công cụ MCP chỉ báo cho AI biết, còn chính app dừng tiến trình đó.
- Antigravity có thể không nhận máy chủ MCP gửi kèm trong `session/new` (trang ACP của Antigravity không nói tới), nên phải thử sớm. Nếu không được thì đăng ký máy chủ bằng `agy mcp add`. Điều khoản Antigravity cho phép gắn thêm máy chủ MCP.
- Nếu phải dùng `agy mcp add`: máy chủ do agy mở chứ không phải app, nên chưa chắc nhận được mã lượt chạy, và có thể hiện cả trong các phiên agy riêng của người dùng (cần thử). Khi đó máy chủ từ chối mọi lệnh nếu không có mã lượt chạy hợp lệ, app tắt máy chủ bằng `agy mcp disable` khi app đóng, và không đưa `xin_quyen` cho agy vì ACP đã có cách hỏi quyền riêng.

### 9. Bộ nhớ chung và riêng

- Bộ nhớ chung là thư mục của dự án, mọi AI đọc được.
- Bộ nhớ riêng là thư mục của từng AI.
- Không xóa dữ kiện cũ, chỉ đánh dấu là đã bị thay.
- Khi nạp cho AI, chỉ nạp dữ kiện còn đúng. Dữ kiện đã bị thay chuyển sang một tệp lưu trữ riêng để đỡ tốn token.

Mục lục bộ nhớ và tra lại chuyện cũ:

- Mỗi bộ nhớ có một tệp mục lục ngắn, mỗi dòng ghi tên một tệp và tệp đó nói về gì. App chỉ nạp mục lục, còn AI tự mở tệp nào liên quan.
- App lưu toàn bộ lịch sử trò chuyện và nhật ký các lượt chạy trên máy, nhưng không nạp cho AI.
- AI có công cụ `tim_lich_su` để tìm theo từ khóa, theo việc hoặc theo ngày, và chỉ nhận về đoạn khớp, có giới hạn độ dài. AI chỉ dùng công cụ này khi bản bàn giao và bộ nhớ không đủ.
- Không tóm tắt tự do cả cuộc hội thoại, vì dễ làm rơi chi tiết. Phiên mới dựa vào bản bàn giao 6 mục, bộ nhớ và `tim_lich_su`.

### 10. Canh tiến trình treo

- App chỉ canh khi AI đang trong một lượt. Tiến trình ACP nằm chờ giữa các lượt là bình thường, không tính là treo.
- Trong lúc chờ người dùng bấm duyệt thì ngừng canh.
- Có hai ngưỡng: AI không in ra gì quá lâu thì hỏi người dùng có dừng không; lượt chạy quá thời hạn thì dừng.
- Dừng nhẹ trước: gửi lệnh ngắt hoặc lệnh hủy của ACP, hay đóng stdin, rồi chờ một lúc. Chỉ khi AI vẫn chưa dừng mới tắt hẳn bằng job object. Lý do: theo tài liệu Claude, tắt cứng thì lượt bị bỏ dở và không ghi kết quả.
- Cách gửi lệnh ngắt trên Windows cần thử. Với Claude, thử trước lệnh ngắt gửi qua stdin ở dạng stream-json (như hàm `interrupt()` của Agent SDK), vì gửi tín hiệu ngắt cho tiến trình con trên Windows khó.

### 11. Khóa tệp theo việc

- Trưởng nhóm lên kế hoạch, chia việc sao cho các việc ít đụng nhau, và ghi rõ mỗi việc được sửa những tệp nào.
- Mỗi tệp chỉ trưởng nhóm và đúng một nhân viên được sửa. Tệp đó bị khóa với mọi AI khác.
- Trưởng nhóm không sửa một tệp trong lúc nhân viên đang giữ tệp đó.
- Việc cần kết quả của nhân viên khác phải chờ. Chỉ khi nhân viên kia làm xong và trưởng nhóm rà soát hết lỗi thì việc đó mới được mở.
- App chặn từ trước: khi AI xin sửa tệp qua nút duyệt (`xin_quyen` hoặc `session/request_permission`), app từ chối ngay nếu tệp nằm ngoài danh sách được phép.
- App kiểm lại sau mỗi lượt: so các tệp đã đổi với danh sách được phép, để bắt cả tệp bị đổi qua lệnh shell. Sửa ngoài danh sách thì trả lại việc và báo trưởng nhóm.
- Tệp dùng chung, như cấu hình, danh sách thư viện hay tệp khởi động, chỉ trưởng nhóm được sửa. Nhân viên cần đổi thì xin trưởng nhóm.
- Lệnh git làm thay đổi kho (commit, đổi nhánh, gộp nhánh) chỉ trưởng nhóm được chạy. Nhân viên xin chạy lệnh như vậy thì app từ chối.

### 12. Giao việc thẳng cho nhân viên

- Người dùng được chat và giao việc thẳng cho nhân viên, không cần qua trưởng nhóm, để đỡ token ở những bước đơn giản.
- Việc giao thẳng vẫn được app ghi vào bảng việc như mọi việc khác.
- App chèn một dòng ngắn vào đầu lượt sau của trưởng nhóm, ví dụ "Người dùng đã giao X cho Antigravity, đổi các tệp A, B". Không gọi riêng trưởng nhóm chỉ để báo.
- Việc giao thẳng vẫn theo khóa tệp ở mục 11. Nếu việc đụng tệp đang khóa cho việc khác, app chặn lại và bảo người dùng giao qua trưởng nhóm.
- Những bước cố định như build thành app là nút bấm chạy lệnh có sẵn, không cần AI, nên không tốn token.

### 13. Rà soát độc lập

- Gọi một phiên AI rà soát độc lập khi xong một giai đoạn lớn, trước khi build thành app, hoặc khi một việc sửa nhiều tệp. Không gọi sau mọi việc, vì tốn token.
- Việc nhỏ thì app tự chạy kiểm tra lỗi và test, không tốn token. Trưởng nhóm chỉ đọc kết quả.
- Người rà soát nên là AI khác hãng với người làm, ví dụ Claude làm thì Antigravity rà, để khó mắc chung một kiểu lỗi.
- Người rà soát chỉ nhận yêu cầu của việc và phần code đã đổi, không nhận lời giải thích của trưởng nhóm.
- Trưởng nhóm trả lời từng lỗi: sửa, hoặc nói rõ vì sao không sửa. Lỗi nào hai bên không thống nhất thì app hỏi người dùng.

## Thứ tự làm

1. Bộ chuyển chung cho Claude và Antigravity: gửi tin qua stdin, ghi nhật ký JSONL, job object, canh treo theo từng lượt.
2. Nút duyệt quyền cho cả hai (`xin_quyen` cho Claude, `session/request_permission` cho Antigravity).
3. Phiếu việc, khóa việc, khóa tệp và dọn dẹp khi mở app.
4. Máy chủ MCP và bản bàn giao.
5. Báo hết lượt và đổi trưởng nhóm.
6. Hàng đợi đánh thức có chờ lâu dần.
7. Quan hệ chặn giữa các việc, và bộ nhớ.

## Các AI gắn vào app và cách đổi tài khoản

| AI | Cách gắn | Đổi tài khoản | Máy chưa có |
| --- | --- | --- | --- |
| Claude | `claude -p` với stream-json | Mỗi tài khoản một thư mục, chạy với `CLAUDE_CONFIG_DIR`; thêm tài khoản bằng `claude auth login`. Mỗi dự án dùng một tài khoản | Nút tải Claude Code từ trang chính thức |
| Antigravity | `agy acp` | Đồng bộ từ app desktop (cả máy dùng chung một đăng nhập); đổi bằng `agy logout` rồi `agy login` | Nút tải từ antigravity.google |
| Codex | app-server hoặc `codex exec --json` (cần thử) | Đăng nhập nằm trong thư mục `CODEX_HOME`; CLI và tiện ích dùng chung đăng nhập. Mỗi tài khoản một `CODEX_HOME`, và việc dùng chung đăng nhập với app Codex trên Windows, đều cần thử trước | Nút tải từ trang OpenAI hoặc Microsoft Store |
| GitHub Copilot | `copilot --acp` (bản xem trước), chạy kèm `--no-auto-update` | Lệnh `/user switch` có sẵn | Nút tải từ trang GitHub |
| DeepSeek | Qua OpenCode, `opencode acp` | Không có tài khoản. Người dùng tự đặt khóa API bằng `opencode auth login` trước khi chạy | Nút tải OpenCode từ opencode.ai |

App không đóng gói kèm AI nào, nên dung lượng app không tăng. Chỉ máy của người chọn dùng AI nào mới cài AI đó.

Thứ tự gắn thêm sau Claude và Antigravity: Codex, rồi Copilot, rồi DeepSeek.

## Ngôn ngữ và cách viết code

Giữ Python cho cả app, không trộn nửa Python nửa Rust. RAM chủ yếu do các CLI của AI và WebView2 dùng, và Tauri cũng chạy trên WebView2, nên đổi sang Rust lúc này nhẹ đi không đáng kể. Chỉ chuyển cả phần lõi sang Rust khi Task Manager cho thấy Python thật sự nặng.

Ba thói quen để sau này dễ chuyển:

- Giao diện là HTML/JS và chỉ nói chuyện với lõi qua lệnh JSON.
- Cấu trúc cơ sở dữ liệu nằm trong các tệp .sql riêng.
- Chỉ gọi AI qua CLI hoặc ACP của chúng.

Tám thói quen để gọi AI tốt nhất:

1. Một khung chung cho mọi AI: mỗi AI có một bộ chuyển với cùng các lệnh bắt đầu, gửi tin, làm tiếp, dừng, xin quyền, báo hết lượt.
2. Đổi sự kiện stream-json, ACP và app-server về một kiểu sự kiện chung của app.
3. Giữ tiến trình sống suốt phiên khi AI dùng ACP, thay vì khởi động lại mỗi lượt.
4. Ghi mỗi lượt chạy ra một tệp nhật ký JSONL để xem lại khi lỗi.
5. Gom các AI vào job object của Windows để tắt app là tắt hết tiến trình con; mỗi lượt có thời hạn và nút hủy.
6. Đặt rõ UTF-8 khi đọc và ghi với AI để tiếng Việt không lỗi.
7. Gửi tin cho AI qua stdin (Claude dùng `--input-format stream-json`, ACP vốn đi qua stdin), không ghép tin vào dòng lệnh. Gọi thẳng tệp .exe của CLI, không dùng `shell=True`.
8. Không để Claude nạp cài đặt lạ: luôn chạy với `--strict-mcp-config`, giữ thư mục `CLAUDE_CONFIG_DIR` sạch, và dùng `--setting-sources` để bỏ cài đặt của thư mục dự án (cần thử: cờ này có thể bỏ luôn tệp CLAUDE.md của dự án; nếu vậy thì đưa quy tắc dự án qua --append-system-prompt-file). Lý do: ở chế độ `-p`, Claude chạy cả hook trong `.claude/settings.json` và máy chủ trong `.mcp.json` của thư mục đang làm mà không hỏi. Không dùng `--bare`, vì cờ này không dùng đăng nhập của gói thuê bao.

Khi mở app, kiểm tra phiên bản từng CLI và tắt tự cập nhật, để bản CLI không đổi giữa chừng. Claude: đặt `DISABLE_AUTOUPDATER=1` (đổi bản cũng làm lượt đầu không dùng được bộ nhớ đệm). Copilot: chạy với `--no-auto-update`. Antigravity chưa có cách tắt chính thức: biến `AGY_CLI_DISABLE_AUTO_UPDATE` chỉ thấy trong code của Paperclip, trang hướng dẫn của Antigravity không có. Vì vậy app chỉ ghi lại phiên bản `agy` mỗi lần mở và báo khi phiên bản đổi.

Các thói quen trên gần như không tốn thêm token, vì chúng chạy trong code của app. Giữ tiến trình sống và làm tiếp phiên cũ còn giúp tiết kiệm token, miễn là phiên còn ngắn (xem mục 3). Phần tốn token là tệp bàn giao, bộ nhớ và mô tả công cụ MCP, nên viết các phần đó thật ngắn.

## Không làm

- Không chạy AI ở chế độ bỏ qua hỏi quyền (`--dangerously-skip-permissions`, `--permission-mode bypassPermissions`, ACP tự đồng ý mọi quyền).
- Không xem phần trăm lượt đã dùng qua địa chỉ không công khai bằng mã đăng nhập.
- Không đọc, chép hay giữ mã đăng nhập của bất kỳ AI nào, kể cả tệp đăng nhập của Antigravity.
- Không xoay vòng nhiều tài khoản để né hạn mức, không dùng chung tài khoản.
- Không để telemetry chạy. Tắt chủ động: Claude đặt `DISABLE_TELEMETRY=1` và DISABLE\_ERROR\_REPORTING=1 để tắt cả báo lỗi (biến DISABLE\_TELEMETRY cũng tắt việc tải cờ tính năng, nên vài tính năng có thể không chạy); Antigravity chạy `agy acp --disable-telemetry`, và người dùng tự tắt mục Enable Telemetry trong `/config` của agy; Copilot chạy với `--disable-client-telemetry`.
- Không đo ngân sách bằng tiền; đo theo lượt 5 giờ và lượt tuần thì hợp hơn với gói thuê bao.
- Để sau: Gemini CLI (trùng vai Antigravity), Qwen Code (gói miễn phí đã dừng), Kimi gói tháng (cấm chạy tự động), Mistral Vibe và Grok Build (chưa ổn trên Windows).

## Lưu ý về điều khoản

- **Anthropic:** cấm chia sẻ tài khoản hay cho người khác dùng tài khoản của mình, và cấm lách các biện pháp bảo vệ, kể cả lách bước đăng ký hay đăng nhập. Dùng hai tài khoản cho hai việc khác nhau (công việc, cá nhân) thì được, trang đăng nhập của Claude Code cũng nêu cách này; xoay vòng để né hạn mức thì không. Hạn mức của gói Pro, Max, Ultra tính cho cách dùng bình thường của một người, nên app không chạy tự động liên tục (xem mục 2). Người dùng tự đăng nhập Claude Code nguyên bản bằng gói của mình thì không bị cấm. Anthropic không cho app khác có nút đăng nhập Claude.ai, hay gửi yêu cầu thay người dùng bằng gói Free, Pro, Max. Nếu phát app cho người khác mà app cài sẵn hay chạy Claude Code: phải đồng ý Điều khoản thương mại của Anthropic, giữ nguyên tệp chạy Claude Code, để mỗi người tự đăng nhập bằng tài khoản của mình, và không dùng chữ "Claude Code" hay logo Anthropic trong tên app.
- **Google Antigravity:** theo mục 6 điều khoản Antigravity, được dùng `agy` nguyên bản qua giao diện được hỗ trợ, bọc bằng giao diện khác như ACP, gọi như một công cụ, chạy không giao diện, và gắn thêm máy chủ MCP. Cấm đưa mã đăng nhập vào phần mềm khác, sửa hay lách `agy`, dùng `agy` làm đường gọi thẳng model cho vòng lặp của AI khác, và chia sẻ, gộp hay bán lại hạn mức. Vì vậy app giao cho `agy` cả một việc, không dùng nó chỉ để lấy câu trả lời của model. Vi phạm thì bị khóa quyền dùng Antigravity (có thể kháng nghị), không ảnh hưởng tài khoản Google.
- **OpenAI Codex:** chưa thấy trang chính thức nào cấm dùng app-server trong app của mình. Trang app-server nói nên dùng khi muốn gắn sâu Codex vào sản phẩm của mình; còn chạy tự động hay chạy trong CI thì nên dùng Codex SDK. Điều khoản chung của OpenAI chưa đọc, cần đọc trước khi phát app cho người khác.
- **GitHub Copilot:** điều khoản GitHub cho mỗi người hay mỗi tổ chức giữ tối đa một tài khoản miễn phí, tính trên toàn GitHub chứ không riêng Copilot.
- **DeepSeek:** điều khoản theo luật Trung Quốc đại lục, và người dùng phải tự giữ an toàn tài khoản. Theo điều khoản nền tảng API (mục 2.2), khóa API phải giữ kín và không được để lộ trong code phía máy khách. App không đọc hay lưu khóa, người dùng tự đặt bằng `opencode auth login`. App báo người dùng trước khi gửi code có thông tin nhạy cảm sang DeepSeek. Chính sách quyền riêng tư của DeepSeek chưa đọc.

## Nguồn

- Paperclip: https://github.com/paperclipai/paperclip
- Claude Code, chạy không giao diện (`-p`, chế độ Manual, `--verbose`, dừng lượt, thu gọn phiên, `--bare`): https://code.claude.com/docs/en/headless
- Claude Code, các cờ dòng lệnh (`--permission-prompt-tool`, `--input-format`, `--strict-mcp-config`, `--setting-sources`, `--append-system-prompt-file`, `--tools`, `--allow-account-switch`, lời dặn hệ thống khi `--resume`): https://code.claude.com/docs/en/cli-reference
- Claude Code, các chế độ quyền (Manual, plan, `acceptEdits`): https://code.claude.com/docs/en/permission-modes
- Claude Code, công cụ PowerShell trên Windows: https://code.claude.com/docs/en/tools-reference
- Claude Code, bộ nhớ đệm (1 giờ và 5 phút, đổi chế độ quyền, đổi model, nâng bản): https://code.claude.com/docs/en/prompt-caching
- Claude Agent SDK, sự kiện `rate_limit_event`: https://code.claude.com/docs/en/agent-sdk/typescript
- Claude Code, cài đặt và tắt tự cập nhật (`DISABLE_AUTOUPDATER`): https://code.claude.com/docs/en/setup
- Claude Code, dữ liệu và telemetry (`DISABLE_TELEMETRY`, `DISABLE_ERROR_REPORTING`): https://code.claude.com/docs/en/data-usage
- Claude Code, biến môi trường: https://code.claude.com/docs/en/env-vars
- Claude Code, pháp lý (dùng bình thường của một người, cài sẵn trong sản phẩm, đăng nhập Claude.ai): https://code.claude.com/docs/en/legal-and-compliance
- Claude Code, đăng nhập: https://code.claude.com/docs/en/authentication
- Điều khoản Anthropic: https://www.anthropic.com/legal/consumer-terms
- Chính sách sử dụng của Anthropic: https://www.anthropic.com/legal/aup
- Antigravity, đăng nhập: https://antigravity.google/docs/install.md
- Antigravity, các lệnh `agy` (`agy usage`, `agy mcp`, `agy update`): https://antigravity.google/docs/cli/reference
- Antigravity, ACP (`--disable-telemetry`): https://antigravity.google/docs/ide/extensions/acp
- Điều khoản Antigravity (mục 6): https://antigravity.google/terms
- OpenAI Codex, app-server: https://learn.chatgpt.com/docs/app-server
- OpenAI Codex, đăng nhập: https://learn.chatgpt.com/docs/auth
- Điều khoản GitHub (mục B.3): https://docs.github.com/en/site-policy/github-terms/github-terms-of-service
- GitHub Copilot CLI, các cờ dòng lệnh: https://docs.github.com/en/copilot/reference/cli-command-reference
- OpenCode, ACP: https://opencode.ai/docs/acp/
- Điều khoản nền tảng API của DeepSeek (mục 2.2 và 10.1): https://cdn.deepseek.com/policies/en-US/deepseek-open-platform-terms-of-service.html
- So sánh các AI: https://claude.ai/artifact/HVHmax57GWuVkiEguV7itz
