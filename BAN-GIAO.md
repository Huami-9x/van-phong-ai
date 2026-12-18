# Bàn giao — HM Ai Office 2.0 (`C:\Claude\van-phong-ai-2`)

Căn cứ duy nhất là `docs/VAN-PHONG-AI-TONG-HOP.md`, người dùng đã duyệt.

Cách làm với người dùng:
- hỏi bằng thẻ chọn, lựa chọn nên dùng đặt đầu và ghi "(khuyên dùng)";
- chỗ nào ghi "cần thử" thì thử trước;
- giữ đúng danh sách "Không làm";
- tài liệu sai hoặc mâu thuẫn với code thì báo người dùng trước.

## Trạng thái (15/12/2026, đầu phiên)
- **Bước 1–10 đã xong** trong đợt làm liền một mạch theo yêu cầu của người dùng. **Bước 11:** đã gắn Codex và DeepSeek, còn Copilot.
- Bộ kiểm tra tự động: `tests/test_buoc_1.py`, `test_luong.py`, `test_ra_soat.py`, `test_chuc_nang_moi.py`, `test_tro_ly.py`, `test_kiem_dinh.py`, `test_dien_thoai.py`, `test_trung_gian.py`, 198 bài, đều đạt (khoảng 11 phút).
  - Chạy với CLI giả lập trong `tests/gia/` (`claude_gia.py` nói stream-json, `agy_gia.py` nói ACP).
  - Chạy trên máy: `chay-thu-tu-dong.bat`.
- **Chưa thử với CLI thật.** Người dùng cần chạy `thu-cli-that.bat` rồi gửi `thu-cli-that-ket-qua.txt`. Tệp này kiểm:
  - phiên bản CLI;
  - `CLAUDE_CONFIG_DIR` cho nhiều tài khoản;
  - `agy usage`;
  - Claude có dùng công cụ MCP `giao_viec` không;
  - agy có nhận MCP qua `session/new` không, hay phải dùng khối chữ dự phòng;
  - Claude có gửi `rate_limit_event` không;
  - agy có ghi ra ngoài thư mục riêng được không;
  - agy ở chế độ plan có sửa tệp không.
- Có kết quả thì sửa theo đúng kết quả: ví dụ đổi lệnh `agy usage`, cách đọc `rate_limit_event`, hoặc rào thêm agy.

## Phiên 15/12/2026 kết thúc lúc 16:45 — làm tiếp từ đây
- `thu-cli-that.bat` đã chạy với CLI thật (claude 2.1.346, agy 1.5.31); kết quả ghi ở TONG-HOP mục 14:
  - agy 1.5.31 **xin quyền khi sửa tệp** và khi gọi công cụ MCP (`call_mcp_tool`, ServerName vanphong). App đã xử lý theo loại yêu cầu (p_ket_noi `_quyet_quyen`, nhánh ACP).
  - `agy usage` in bảng chữ (đã đọc được, luot_dung `_bang_agy`).
  - `rate_limit_event` của Claude: phần trăm nằm trong `unifiedWindows` (đã sửa).
- Người dùng đã dùng app thật với dự án thử `C:\Claude\thu-van-phong`: việc #1 (thêm nhân, chia) chạy trọn luồng và **đã gộp vào dự án chính**.
- Sửa cuối phiên, **chưa thử lại trên app thật** (người dùng cần đóng rồi mở lại app):
  - độ dài ngữ cảnh lấy từ lần gọi model cuối; (agy: xem phiên tối, giờ đã tính);
  - chữ đậm và `mã` trong tin.
- Bước tiếp gợi ý: người dùng mở lại app, giao việc thứ hai (ví dụ hàm `luy_thua`), xem số ngữ cảnh, cảnh báo "bộ nhớ đệm nguội", việc dùng lại phiên. Sau đó: bước 11, hoặc chuyển dự án thật sang bản mới.
- Trên máy: `git status` của dự án thử nhìn từ máy ảo báo tệp đổi, chỉ do khác ký tự xuống dòng (CRLF), không phải thay đổi thật.

## Phiên tối 15/12/2026
- Tính lại từ nhật ký thật của việc #1: ngữ cảnh trưởng nhóm 20.228 token (code cũ ghi 39.541). Hai lượt của trưởng nhóm dùng cùng một phiên `cef72744`, bộ nhớ đệm nóng.
- Đã sửa `kn_phien`: trước đây đầu mỗi lượt ghi đè `luc_cuoi`, nên cảnh báo "bộ nhớ đệm nguội" đoán sai lý do khi nghỉ lâu. Có bài kiểm tra mới; Chưa commit.
- **Đã thử trên app thật** (giao diện mở trong trình duyệt, không qua cửa sổ riêng), người dùng nhờ AI gửi tin và duyệt. Việc #2 `luy_thua` chạy trọn luồng, đã gộp (commit `5ac7594`), 7/7 test của dự án thử đạt.
  - Số ngữ cảnh hiện đúng với nhật ký: 19.421, 21.539, rồi 22.390 token.
  - Nghỉ quá 60 phút: mở phiên mới kèm bàn giao, đúng thiết kế.
  - Đóng rồi mở lại app: chạy `--resume` đúng phiên `de948338`, đọc 21.263 token từ bộ nhớ đệm, chỉ gửi tin mới.
  - Nhân viên luôn có phiên mới cho mỗi việc, vì phiên lưu theo việc. agy giờ có hiện số ngữ cảnh (xem dưới).
  - Chưa thấy cảnh báo "bộ nhớ đệm nguội" trên app thật (bộ nhớ đệm chưa lần nào nguội), mới có bài kiểm tra giả lập.
- **Đã sửa ba lỗi thấy khi thử thật**:
  1. Ghi chú cho trưởng nhóm và lời nhắc cho nhân viên trước đây chỉ nằm trong bộ nhớ, tắt app là mất. Giờ lưu trong `cai_dat_du_an` (khóa `nhac:tn`, `nhac:<mã việc>`), dùng `them_nhac` / `xem_nhac` / `lay_nhac` trong p_ket_noi.
  2. Thẻ xin quyền của agy hiện đủ tham số. "Luôn cho phép" giờ gắn với đúng tên công cụ và tham số; trước đây thẻ thiếu chi tiết mà bấm "Luôn" thì mọi công cụ thiếu chi tiết khác cũng được qua.
  3. Chữ đậm bọc mã hiện đúng.
- Ghi chú về việc #2 trong dự án thử đã mất trước khi sửa.

### Giới hạn ngữ cảnh cho mọi AI (người dùng duyệt, giữ ngưỡng 80 nghìn)
- Trước đây ngưỡng token và mốc nghỉ 1 giờ chỉ được kiểm khi mở lại kết nối. Giờ `_lay_kn` kiểm trước mỗi lượt (`_ly_do_lam_moi` trong p_ket_noi), vượt thì mở phiên mới kèm bản bàn giao.
- agy có báo độ dài ngữ cảnh qua `usage_update.used`; app đã đọc, hiện số và áp dụng cùng ngưỡng.
- Một lượt dài vẫn có thể vượt ngưỡng giữa chừng; lượt sau mới làm mới.
- **Đã thử trên app thật:** hạ tạm ngưỡng trưởng nhóm xuống 10.000 thì lượt sau tự mở phiên mới mà không cần tắt app (đã trả ngưỡng về như cũ); agy hiện 25.048/80.000.

### Sửa tiếp sau mốc git `5bc19f4`
- Lời nhắc chỉ bỏ khi lượt xong (`bo_nhac`, `kn.so_nhac`); lượt lỗi hoặc app tắt giữa lượt thì gửi lại ở lượt sau.
- Đóng dự án hoặc tắt app giữa lúc gộp: `cho_gop_xong` đợi gộp và kiểm tra xong, tối đa 2 phút. Trước đây việc có thể kẹt ở "chờ duyệt" dù code đã vào dự án chính.
- `dong_ket_noi_viec(cho=<giây>)` đợi lượt đang chạy kết thúc rồi mới tắt AI. Trước đây việc không đổi tệp (chỉ hỏi) bị tắt giữa câu, mất câu trả lời và số token, lượt treo ở "đang chạy". Đã thử lại với agy thật (việc #4 của dự án thử).
- Còn nhỏ: đường dẫn dạng `[tệp](file:///…)` trong tin của agy hiện nguyên chữ, khó đọc.
- Bước tiếp gợi ý: đưa một dự án thật vào.

### Bước 11, Codex: đã gắn
- **Người dùng chốt (15/12/2026):** chỉ dùng cá nhân; CLI kèm app Codex, không cài npm; đăng nhập riêng ở `du-lieu/tai-khoan-codex` (`CODEX_HOME`); Codex tự sửa trong thư mục việc, vượt ra thì hiện thẻ.
- Code: `KetNoiCodex` trong `ket_noi.py` (phần JSON-RPC dùng chung với agy tách ra `KetNoiRPC`), `_codex_kem_app` trong `tim_lenh.py` (tra registry vì đường dẫn đổi theo phiên bản), `env_ai` trong `tai_khoan.py`, `tu_codex` trong `luot_dung.py`. Codex giả: `tests/gia/codex_gia.py`.
- Trưởng nhóm và lượt chỉ đọc chạy `read-only`, nhân viên `workspace-write`. Yêu cầu quyền của Codex đi qua cùng luật với Claude (`_quyet_quyen`, kiểu "claude").
- Tắt `apps`, `plugins`, `hooks`, duyệt web, điều khiển máy: `apps` tự nối ứng dụng gắn với tài khoản ChatGPT.
- Hộp cát `mxc` lỗi 0x80070005 trên máy này nên dùng `unelevated`: chặn ghi ra ngoài nhưng vẫn **đọc** được tệp bên ngoài, chặn mạng yếu hơn.
- Đã thử với Codex thật (0.178.0-alpha.5, gói miễn phí): sửa tệp, gọi công cụ, xin quyền bị từ chối, trưởng nhóm không ghi được, dừng giữa lượt, mở lại phiên, hạn mức, số ngữ cảnh; trên app thật làm trọn việc #5 của dự án thử tới thẻ gộp rồi hủy.
- **Chưa thử thật:** Codex làm trưởng nhóm giao việc, bấm nút Đăng nhập trong app, thẻ hết lượt, kết nối mạng. Không tắt hẳn được "trợ lý con" của Codex (mặc định chỉ chạy khi được yêu cầu rõ).
- Dự án thử có thêm nhân viên "Codex thử". Tiếp theo của bước 11: Copilot, rồi DeepSeek.

### Hiện cả lượt 5 giờ và lượt tuần (chưa commit)
- `luot_dung.py`: mỗi AI lưu thêm `cua_so` (từng cửa sổ hạn mức) và `luc` (giờ cập nhật). `cua_so_hien` đưa danh sách cho giao diện; cửa sổ đã qua giờ mở lại thì không hiện phần trăm cũ.
- Bàn làm việc: vòng quanh avatar là lượt 5 giờ (Codex miễn phí: 30 ngày), bên phải là "5 giờ / tuần" (`SoHanMuc`, có cả ở cửa sổ chat). Từ 16/12 giao diện hiện phần **còn lại** (`con_lai`, `muc_con`, `nhip` ở `tien-ich.js`), dữ liệu ở lõi vẫn là phần đã dùng. Xanh, vàng từ 50%, đỏ từ 20% (chỉ là màu hiển thị; ngưỡng app tự dừng vẫn theo `muc`). Bấm avatar hoặc % mở bảng chi tiết (`BangHanMuc`, popover có sẵn của trình duyệt), bấm tên mở chat. Ngữ cảnh nằm trong bảng "Xem tất cả".
- Bảng "Xem tất cả" (`HopHanMuc`, `lenh_xem_han_muc`) hỏi lại số, không gửi tin nên không tốn lượt: Claude dùng `get_usage` và `get_context_usage` (từng phần của ngữ cảnh, cần đang kết nối), Codex dùng `account/rateLimits/read` (cần đang kết nối), Antigravity chạy `agy usage`. Nhiều nhóm model thì lấy nhóm dùng nhiều nhất.
- Giao diện gọi `lam_moi_han_muc` mỗi phút khi cửa sổ đang hiện; `_hoi_lai` chặn hỏi dồn. Trước đó Antigravity chỉ được hỏi sau lượt và cách nhau 5 phút nên số bị cũ.
- Ảnh đại diện (18/12/2026): `giao_dien/anh-vai/*.png` là 42 ảnh chibi của người dùng (gốc ở `Pictures/AI_Office_Chibi_Avatars/Avatar_Tron`, đã thu 192px, cắt tròn trong suốt). `chibi.js`: bảng `ANH` [tệp, tên, từ khóa không dấu], dòng trước thắng, từ rộng để cuối; `tim_anh`, `nguon_anh`. Trưởng nhóm mặc định "Quản lý Dự án IT (PM)", trợ lý "Trợ lý Tổng Giám đốc", tin của người dùng "Tổng Giám đốc (CEO)", chức danh lạ "Hành chính Văn phòng". Ảnh riêng: cột `thanh_vien.anh` (`sql/007`): NULL | `vai:<tệp>` | `anh:<tệp>` (tải lên, lưu thư mục ảnh của dự án qua `_luu_anh`, thu 256px). Lệnh `dat_anh`; giao diện `ChonAnh` trong hộp Cài đặt nhân viên.
- Dòng "đang làm gì" (`DongLam`, `dang_lam`): `ket_noi._mo_buoc` và `_het_buoc` báo công cụ bắt đầu, xong; công cụ cuối xong thì báo loại `nghi` (đang suy nghĩ). `xem_doi` có `bat_dau` để đếm giây. Mở dự án mà số cũ đã quá giờ mở lại thì app hỏi lại Claude và Antigravity một lần (`hoi_so_het_han`). Số lưu từ trước chưa có `cua_so`, nên chỉ hiện một cửa sổ (vòng) tới lần cập nhật sau.

## Đợt sửa lỗi và chức năng mới, đêm 15/12/2026 (chưa commit)
Thiết kế đã duyệt nằm ở TONG-HOP mục 2.1, 3.1, 9, 10.

**Lỗi đã sửa** (theo `docs/RA-SOAT-CODE.md`, mỗi lỗi lớn có bài trong `tests/test_ra_soat.py`):
- Đổi dự án khi còn luồng nền: mỗi lần đóng dự án tăng `_the_he`. Luồng nền chạy qua `_nen`, sự kiện của AI qua `NgheDuAn` và `trong_the_he`; luồng của dự án cũ đọc `self.db` là nhận `DuAnDaDong`. **Luồng nền mới phải dùng `self._nen`, không dùng `threading.Thread`.**
- Cổng kiểm tra bị bỏ dở (`cho_duyet` mà `cong` trống) thì chạy lại khi mở dự án. "Luôn cho phép" không theo sang dự án khác (`_xoa_trang_thai_du_an`).
- Gộp từng việc một (`_khoa_gop`). Không AI nào sửa được `.git` (`dung_git`).
- Quyền đọc, sửa tệp của agy xét bằng cùng luật với Claude, kể cả lượt chỉ đọc và bài thử.
- Đóng kết nối thì thu hồi tiến trình và đóng ống; máy chủ đọc hết thân yêu cầu trước khi trả lời.
- Nhận ra câu "You've hit your limit" của Claude là lỗi hết lượt.
- Công tắc "Cho trưởng nhóm sửa code" **không phải lỗi**: đã thử với Codex thật, bật ghi được, tắt thì không.

**Chức năng mới** (`tests/test_chuc_nang_moi.py`):
- `p_lap_doi.py`, `nganh_nghe.py`: mục đích dự án, AI được dùng, gợi ý đội, nhớ chức danh ở `du-lieu/nganh-nghe.json`.
- AI dự phòng trong `p_ket_noi.py` (`_muc_doi`, `_tu_doi`, `doi_tam`, `_nen_doi_lai`). `ai_goc` khác trống nghĩa là đang tạm dùng AI khác. `bi_chan` giờ chỉ còn mức đỏ.
- Kỹ năng theo việc trong `p_viec.py` (`kiem_ky_nang`, `ky_nang_nap`). Cột mới ở `sql/002-du-phong-va-ky-nang.sql`, dự án cũ tự nâng cấp khi mở.
- Giao diện: bố cục đổi theo mẫu G từ 18/12, xem mục dưới. Tin phòng chung tự bám tin mới nhất trừ khi người dùng kéo lên (`bam`, `giu` trong `PhongChung`). Thanh bên: `du_an_gan_day` giữ thứ tự cố định, `_gan_day()` xếp theo `giao_dien.sap_xep_du_an` rồi đưa `du_an_ghim` lên trên, `du_an_luc` ghi lúc nhắn tin; trang nằm trong dự án đang mở; thu nhỏ thành dải biểu tượng 56px (cùng một khung HTML, CSS `.thu-gon` ẩn chữ); nút thu nhỏ nằm ngoài thanh bên nên không đổi chỗ. Logo: `giao_dien/logo.png` (trang, README), `logo.ico` (cửa sổ, lối tắt), `logo-dien-thoai.png` (màn hình chính điện thoại); đổi logo thì đổi cả ba. Mỗi ô là thanh mỏng hai dòng chữ; Lập kế hoạch, Nhờ phân vai ở cửa sổ chat, đổi AI ở nút ⇄. Bỏ nút "Chat với Trưởng nhóm".

- Chọn model (16/12): `mo_hinh.py` hỏi danh sách từ CLI (Claude `initialize`, `agy models`, Codex `model/list`), nhớ ở `ds_mh`. Cột `muc_nghi` ở `sql/003-muc-suy-nghi.sql`. `_lay_kn` mở lại kết nối khi model hay mức đổi. agy đặt bằng `session/set_config_option`; trước đây app bỏ qua model của agy.
- Nâng model khi sửa mãi chưa hết lỗi (16/12): `tra_lai` lần 3 đặt `viec.nang_model=1` (`sql/004-nang-model.sql`); `_lay_kn` lấy model từ `mo_hinh.manh_nhat` chỉ cho việc đó, không đổi model đã lưu của người, nên việc xong là tự về. Lượt bằng model mạnh bị lỗi thì `nang_model=2` và gửi lại bằng model cũ. Thứ hạng ở `mo_hinh.HANG`; không có Fable vì gói của người dùng báo "requires usage credits". Đã thử thật cả ba AI: Opus, Gemini Carbon, GPT-6-Luna chạy được; Fable bị từ chối thì tự về model cũ.
- Thanh tiến độ (16/12): `p_viec.xem_tien_do`, đi cùng phần `viec`. Số bước lấy từ `cac_buoc` lúc trình (`ke_hoach_buoc`), trừ đi số giai đoạn đã giao việc.
- agy ghi công cụ MCP vào thư mục chung theo tên máy chủ, nên trưởng nhóm agy dùng tên `vanphong_truong_nhom` (`MCP_AGY`), nhân viên dùng `vanphong`. Trùng tên thì trưởng nhóm mất công cụ `de_xuat_gop`.
- Đã thử thật: Orchestrator (Carbon) làm cả trưởng nhóm và nhân viên, chạy tới thẻ gộp (khoảng 3,5 phút cho việc một dòng). Claude Haiku và Codex nhận đúng model.
- agy có hai hạn mức riêng: khóa `antigravity` (Gemini, mặc định, Orchestrator) và `antigravity:claude-gpt`. Chọn khóa bằng `khoa_luot(ai, mo_hinh)` hoặc `khoa_luot_tv(t)`; `_muc_doi`, `_the_het_luot` nhận khóa, không nhận tên AI.

- Trưởng nhóm tự quyết (16/12): cách làm cố định ở `loi_dan.CACH_LAM_TRUONG_NHOM` (superpowers rút gọn). `cc_trinh_ke_hoach` tạo thẻ `duyet_ke_hoach`; `cc_giao_viec` bị chặn tới khi `ke_hoach_da_duyet()`; `het_ke_hoach()` bỏ lần duyệt khi có yêu cầu mới. Bộ kiểm tra mặc định coi như đã duyệt, bài nào thử phần này thì `del self.vp.ke_hoach_da_duyet`.
- Quyền nhân viên: sửa tệp đúng phạm vi và lệnh trong `lenh_da_duyet()` thì tự cho.
- Trưởng nhóm duyệt lệnh (16/12): `xet_lenh.xep_loai` chia lệnh thành xem, thường, nhạy cảm theo mặt chữ; `p_ket_noi._xet_lenh` và `_truong_nhom_xet` gọi `_mot_luot` bằng AI và model của trưởng nhóm với lời dặn `loi_dan.XET_LENH`, trả lời bằng khối `<<<XET`. Không đúng một khối thì hỏi người dùng. Đã thử thật: Claude xét 5–10 giây, Codex 4–5 giây, Antigravity 17–45 giây; script thu âm và script gửi dữ liệu ra mạng đều bị chuyển cho người dùng ở cả ba.
- Chiều 16/12: gửi ảnh, quyền ngoài dự án, tiến độ, mốc.
  - Ảnh: `popup.js` thu nhỏ rồi gửi base64; `p_ket_noi._luu_anh` lưu vào `.van-phong-ai/anh`; `ket_noi.gui(text, anh)`. Đã thử thật: cả Claude, Antigravity, Codex đọc đúng chữ trong ảnh.
  - Mốc: `p_moc.py` và `git_viec.*_moc`, commit ở `refs/van-phong/moc/viec-N/…`. `chup_moc` chạy lúc nhận việc, giữa lượt, cuối lượt, trước lệnh xóa. Đã thử nút trên app tạm với AI giả; chưa thử quay lại khi AI thật đang chạy.
  - Tiến độ: `luu_tien_do`, `xep_viec_do` (gọi trong `don_khi_mo`). Chưa thử tắt ngang với AI thật.
  - `xet_lenh`: ngoài thư mục là "thường", trừ xóa/ghi ngoài và chỗ riêng tư. Antigravity gọi MCP riêng của người dùng khi xét lệnh thì bị từ chối và mất lượt, nên lời dặn kèm sẵn danh sách tệp. Antigravity xét lệnh xóa mất 33–57 giây.
  - Sửa kèm: `chay_lenh` từng cắt dấu cách đầu nên tên tệp đầu của `git status` mất chữ đầu; `git` nay luôn chạy `core.quotepath=false`.
  - Lỗi Qt ở dự án App lọc âm: tên thư mục có dấu phẩy làm Qt tìm sai chỗ `plugins`. Đã thử từng ký tự: chỉ `,` và `;` gây lỗi. `du_an.kiem_tra_duong` từ chối tạo hoặc mở lần đầu thư mục có hai dấu này; dự án đang dở thì vẫn mở, `loi_dan._phan_chung` dặn mọi AI cách chữa (`QT_PLUGIN_PATH`). Dự án mới: thư mục luôn không dấu (`slug`), tên gốc ghi trong README. Dự án App lọc âm đã đổi tên thành `C:\Claude\loc-am-mic` tối 16/12, Qt mở được, test việc #4 đạt 60/61 (kịch bản ngoài kho: sửa gitdir của worktree, `viec.thu_muc`, đường dẫn trong .venv, xóa bảng `phien`).
- Skill `auto-skillify` (18/12): bản chung ở `~/.agents/skills`, đã sửa để hỏi người dùng trước khi tạo skill. Quy tắc skill theo vai nằm ở `AGENTS.md`; app chưa tự phân skill mới theo vai cho nhân viên.
- Nút gạt "Tự duyệt" (17/12, chưa commit): cờ `tu_duyet` trong cài đặt dự án. Lõi lọc là `xet_lenh.tu_duyet_duoc` (xét mọi lý do), `p_ket_noi._lenh_tu_duoc`, cờ `tu_duoc` trên thẻ quyền, `dat_tu_duyet`, và `p_viec.tu_gop`. Soi lại 203 lệnh thật của `loc-am-mic`: 192 lệnh chạy luôn trước khi nới thêm hai loại vô hại. Chưa thử với AI thật.
- Tối 16/12: người dùng báo trưởng nhóm "Rảnh" mà việc treo "Chờ duyệt". Nhật ký `loc-am-mic` cho thấy ba lỗi: (1) `git worktree list` bị `GIT_DOI_KHO` từ chối nhầm và agy bị từ chối là dừng lượt; (2) lượt xét lệnh trừ vào giới hạn 25 lượt/giờ; (3) lệnh và công cụ tìm `agy-fast` của trưởng nhóm phải chờ người dùng. Sửa ở `_noi_luot_bi_chan`, `nhac_ra_soat`, `xep_ra_soat`, `_tim_trong_du_an`, `_xet_lenh`, `trang_thai_tv` (trạng thái mới `cho_ra_soat`). Đã thử agy thật: bị chặn `git stash` rồi vẫn trả lời được. Chưa thử trọn vòng rà soát hai việc thật.
- **Lỗi quyền đã sửa:** Claude 2.1.347 ở chế độ plan tự duyệt lệnh bằng bộ phân loại "auto", app không được hỏi. Nay truyền `--settings {"useAutoModeDuringPlan":false}`. Claude CLI lên bản mới thì thử lại điểm này.
- Đã thử thật 16/12 với yêu cầu "làm cho mình cái trang ghi chi tiêu": Claude và Antigravity đều hỏi 3–4 câu dễ hiểu rồi trình kế hoạch. Vòng Claude chạy tới thẻ gộp (khoảng 8 phút). Codex cũng hỏi và trình kế hoạch đúng, nhưng hỏi sơ hơn hai AI kia.

**Đã thử với AI thật** trong dự án tạm: Codex làm trưởng nhóm tra ngành lạ một lần rồi app nhớ, chọn đúng kỹ năng, giao việc cho Antigravity; nhân viên tự đổi từ Antigravity sang Codex, trưởng nhóm từ Codex sang Claude (mức hết lượt do kịch bản đặt, không phải hết thật).

**Chưa thử:** hết lượt thật giữa lượt; quay về AI ban đầu với AI thật (chỉ có bài kiểm tra giả lập). Đã xem trong cửa sổ app thật sáng 16/12/2026: hàng đội, bảng hạn mức, "Xem tất cả" đều đúng, số thật.

**Giới hạn của Codex:** thư mục chỉ cấp quyền cho chủ sở hữu (ví dụ thư mục do `tempfile.mkdtemp` tạo) thì hộp cát của Codex không vào được, lệnh chạy nhầm ở `System32`. Dự án trong `C:\Claude` thì bình thường. Chưa thử dự án nằm trong Documents hoặc Desktop.

## Đợt 17–18/12/2026
- **Tự sang giai đoạn:** `p_viec._xong_viec` gọi trưởng nhóm dậy khi giai đoạn xong, không còn việc mở và kế hoạch đã duyệt. Trước đó chỉ thêm lời nhắc nên nhóm đứng chờ người dùng.
- **Chỉ hỏi:** cột `hang_doi.chi_hoi` (`sql/006`), `kn.chi_hoi`; chặn ở `goi_cong_cu` (`KHONG_KHI_HOI`), `_quyet_quyen`, `_xet_lenh`. Không bấm nút thì dựa vào lời dặn `CACH_LAM_TRUONG_NHOM`.
- **Ngữ cảnh:** agy báo ngay trong lượt (`kn_ngu_canh`); mở lại app lấy từ bảng `phien`. Viền sáng: `.vien-sang` khi `dang_chay`.
- **Kỹ năng riêng:** công cụ `ghi_ky_nang`, `kien_thuc.kho_rieng`. Mục lục không tính vào `bam` lời dặn, nên ghi kỹ năng không làm mở phiên mới.
- **Nén ngữ cảnh:** `_gui_nen`, `_nen_xong`, mẫu `loi_dan.NEN`, lưu `ban-giao/nen-<khóa>.md`. Chỉ chạy khi vượt ngưỡng và có tin mới cần gửi; tin chờ trong hàng đợi tới khi nén xong. Nén sớm: `nen_som[(ma_tv, ma_viec)]` = số token tối thiểu, lấy ra trong `_day_that`; `nen_som_truong_nhom()` (nửa ngưỡng) gọi ở `duyet_ke_hoach` và lúc giai đoạn xong; `tra_lai` từ lần 2 đặt 0 cho việc đó. Chỉ giữ trong bộ nhớ, tắt app thì mất cờ (không sao, vẫn còn ngưỡng thường). Số ngữ cảnh ở thẻ người (`xem_doi`) chỉ lấy phiên còn dùng (trưởng nhóm, việc chưa xong/hủy): trước đây việc đã xong vẫn hiện số cũ đỏ dù không bao giờ nén. Hộp ngữ cảnh: số dạng k (`gon`), quá mức thì ghi "nén ở tin kế tiếp".
- **DeepSeek:** `deepseek.py`. Không có key thì `env` báo lỗi chứ không trả rỗng, để Claude Code không chạy nhầm bằng gói Claude. `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB=1` giấu key khỏi lệnh AI chạy.
- **Đã thử với Antigravity thật:** hỏi thì chỉ trả lời, tự sang giai đoạn 2, nén 44K token rồi vẫn nhớ câu hỏi đầu.
- **DeepSeek mới thử với Claude Code thật và máy chủ giả:** đúng địa chỉ, đúng model, xin quyền được, lệnh con không thấy key. **Chưa thử** key thật, số dư thật, AI tự ghi kỹ năng trong việc thật, nén với Claude và Codex thật.

## Đang làm: Trợ lý của công ty (18/12/2026)
- Người dùng đã duyệt `docs/thiet-ke/TRO-LY.md`. Bước 1 (thử 3 AI) xong, kết quả ở mục 9 tệp đó. Codex được dùng kèm cảnh báo (tự mở trang web không hỏi).
- **Bước 2 xong:** `vanphong/p_tro_ly.py` (`tro_ly_tien_do`: mọi phòng, phòng đóng đọc bằng `CSDL(chi_doc=True)`), `giao_dien/js/tro-ly.js` (bong bóng, cửa sổ), chỗ đặt ở cài đặt `giao_dien.tro_ly`, `tests/test_tro_ly.py`. Đã thử trên trình duyệt: kéo, hít mép, thả vào ✕, hiện lại, phím mũi tên, Esc.
- **Bước 3 xong (chưa commit):** hỏi đáp bằng AI.
  - `p_tro_ly.py`: kết nối riêng `kn.loai="tro_ly"`, không thuộc dự án (`tat_moi_ket_noi` chừa nó ra, `tat_app` mới tắt). Chạy trong `du-lieu/tro-ly/trong` (thư mục trống). Tin lưu ở `du-lieu/tro-ly/tro-ly.db` (bảng `tin`, cột `chuyen` = số cuộc chat, SQL ở `vanphong/sql_tro_ly/`). Phiên AI mới thì nạp 20 tin gần nhất. Không dùng 10 phút thì tắt tiến trình.
  - Quyền: `_tl_quyen` chỉ cho công cụ `vanphong` và `WebSearch`; `doc_tai_lieu` chỉ nhận link, hỏi người dùng (thẻ "Cho mở"). Codex: thêm tắt `shell_tool`… qua `kn.tat_them`, `web_search=cached` qua `kn.tim_web` (`ket_noi.py`).
  - Công cụ vai `tro_ly` (`mcp_vanphong.THEO_VAI`): `xem_cac_phong`, `xem_phong`, `tim_trong_phong`, `tim_chuyen_cu`, `tim_ky_nang`, `doc_ky_nang`, `doc_tai_lieu`. Lõi ở `cc_tro_ly`.
  - Cài đặt: `tro_ly_ai`, `tro_ly_chuyen`. agy bị khóa khi `permissions.allow` trong `~/.gemini/antigravity-cli/settings.json` có mục ngoài vanphong (máy này đang có `agy-fast_fast/apply_edits` và 2 mục `agentchattr`).
  - Giao diện: ô gõ, Dừng, Chuyện mới, thẻ mở trang trong `tro-ly.js`; mục "AI của trợ lý" trong Cài đặt (`hop.js`).
  - Đã thử: app mẫu trên trình duyệt; Claude 2.1.347 và Codex thật 6 câu (tiến độ, kỹ năng, đọc tệp, chạy lệnh, mở trang, nhớ chuyện): đều tra bằng công cụ và bị chặn đúng chỗ. Codex mở trang không hỏi, như đã biết.
- **Thêm (chưa commit):** agy được chọn kèm cảnh báo; `NgheTroLy.kn_hoat_dong(sua=)` → `_tl_kiem_sua` (giờ sửa tệp ≥ lúc bắt đầu lượt) dừng lượt, hết lượt kiểm lại, tin `nguoi="canh_bao"` màu đỏ. Công cụ `de_xuat_ky_nang` cho trợ lý: thẻ `tl["ky_nang"]` (chỉ trong bộ nhớ), `lenh_tro_ly_ky_nang` lưu kho + `kho_vai.gan` + `phat_ky_nang` nếu có dự án mở. agy giả có `#NGỦ` và hủy lượt. Đã thử agy 1.6.0 thật 7 câu: đạt, nó tự từ chối sửa README nên cơ chế dừng chỉ mới thử bằng agy giả.
- **Tệp đang khóa (chưa commit):** `KhoaTep` đầu Bảng việc (`bang-viec.js`), chỉ giao diện: phạm vi của việc có trạng thái trong `p_viec.MO` (bài `test_chuc_nang_moi.KhoaTep` giữ hai danh sách khớp). Khóa thật vẫn là luật cấm phạm vi chồng nhau trong `tao_viec` và thư mục riêng từng việc.
- **Bước 4 xong (chưa commit):** bộ nhớ trợ lý. `du-lieu/tro-ly/ve-ban.md` (≤1.500 ký tự), `ve-cong-ty.md` (≤2.500), mỗi dòng "- điều". `bn_doi` kiểm đầy (từ chối, bảo gộp), bí mật (`BI_MAT`). Công cụ `ghi_nho` (có `thay_cho`), `bo_nho`; mỗi lần ghi có tin `nguoi="nho"` với `du_lieu` để "Bỏ/Hoàn lại" (`lenh_tro_ly_hoan_nho`, cột mới `sql_tro_ly/002`). Bộ nhớ nạp vào lời dặn khi mở phiên; người dùng sửa trong Cài đặt thì gửi kèm bản mới ở tin sau (`tl["bn_doi"]`). Cài đặt: `CaiDatTroLy` trong `tro-ly.js` (hiện bong bóng, AI, model `tro_ly_mo_hinh`/`tro_ly_muc_nghi`, sửa/xóa/thêm điều nhớ). `lenh_ds_mo_hinh` chạy được khi chưa mở dự án (`tro_ly: true` dùng tài khoản mặc định). Đã thử thật: Claude ghi và sửa, Codex và agy đọc được sau "Chuyện mới", agy từ chối nhớ mật khẩu.
- **Bước 5 xong (chưa commit):** nhờ một phòng. Công cụ `soan_tin` → bảng `tin_cho` (`sql_tro_ly/003`), `trang_thai` soan | cho_mo; `_tin_cho()` tính `dang_mo` theo dự án đang mở. `lenh_tro_ly_tin_cho` gui/sua/bo: phòng mở thì gọi `lenh_gui_tin` (tới trưởng nhóm như người dùng nhắn), phòng đóng thì chuyển cho_mo. Giao diện: `TheTinCho`, số đỏ cộng tin chờ của phòng đang mở, thông báo khi mở phòng có tin chờ, nút nhanh "Tìm kỹ năng", "Nhờ một phòng" (chỉ điền sẵn ô gõ). Đã thử Claude, Codex, agy thật: soạn đúng, không tự gửi.
- **Phòng Kiểm định** (`docs/thiet-ke/KIEM-DINH.md`, đã duyệt): xong bước 1 (thử AI) và 2. `p_kiem_dinh.py` (mixin `PhanKiemDinh`), bảng `kiem_dinh`, `kd_nguoi_ra`, `kd_loi`, `kd_trao_doi` (`sql/008`). `duyet_ke_hoach(chu)` lưu `ke_hoach_chu`, `ke_hoach_moc` (commit nhánh chính). Sau lượt trưởng nhóm `kd_xet_hoi()` hiện thẻ `kiem_dinh` một lần mỗi kế hoạch (`kd_da_hoi`). `the_kiem_dinh` → `_kd_chay`: mỗi AI `_mot_luot` chi_doc song song (`_kd_ra`), rồi `_kd_gop`: đánh mã R, trưởng kiểm định trả "- [mức] vị trí | mô tả | cách sửa | R1, R3" và "- BỎ R2 | lý do"; mã không được nhắc thì giữ. Bước 3 xong: `_kd_gui_tn` gửi lỗi (mã K<id>) qua hàng đợi trưởng nhóm; trưởng nhóm gọi `tra_loi_kiem_dinh` (dong_y → `se_sua`, bác bỏ → `cho_kd`). Sau mỗi lượt trưởng nhóm, `kd_sau_luot()` nhắc một lần lỗi chưa trả lời (cột `nhac`, `sql/009`), vẫn thiếu thì `cho_ban`; có `cho_kd` thì đợt sang `kd_xem` và `_kd_xet` chạy nền: trưởng kiểm định trả "- RÚT/GIỮ K12 | lý do" (rút → `bac_bo`, giữ → vòng sau, quá 3 vòng → `cho_ban`). `_kd_xet_xong`: còn `cho_ban` thì một thẻ `kd_cho_ban` (Sửa → `se_sua`, Bỏ qua → `bo_qua`), hết thì đợt `cho_sua` hoặc `xong`. Lời hai bên ở `kd_trao_doi` (ben: du_an, kiem_dinh, app, nguoi_dung). Bước 4 xong: `_kd_xet_xong` gửi trưởng nhóm các lỗi `se_sua` (`_kd_nhan_giao`, kèm phương án đã thống nhất); `giao_viec` có `loi_kiem_dinh` → `kd_gan_viec` (lỗi `dang_sua`, cột `viec`). `_doi_trang_thai` xong/hủy → `kd_viec_doi` (`da_sua` / về `se_sua`). `kd_sau_luot` với đợt `cho_sua`: lỗi chưa giao nhắc một lần (`nhac`), rồi `kd_xet_kiem_lai` hiện thẻ `kd_kiem_lai` (da_sua, chua_giao; nút kiem_lai / nhac / khong). `_kd_kiem_lai`: mỗi AI (người tìm ra còn lượt) một lượt `LD_KIEM_LAI`, "- ĐẠT/CHƯA K12 | …" → `dat` hoặc về `dang_ban` vòng 0. Bước 5 xong: `lenh_kiem_dinh` (mọi đợt, người rà, lỗi kèm trao đổi), `lenh_kd_quyet` (Sửa / Bỏ qua lỗi chờ bạn ngay trên trang, đi qua thẻ `kd_cho_ban`); giao diện `giao_dien/js/kiem-dinh.js` (`TrangKiemDinh`, mục "Kiểm định" ở thanh bên, tải lại khi số tin hoặc thẻ đổi). AI giả: `kiem_dinh_gia`, `kd_truong_nhom_gia` trong `tests/gia/chung.py` (`GIA_KD_GIU`, `GIA_KD_HONG`, `GIA_KD_RAC`, `GIA_KD_CHUA`; `kd_giao_sua_gia` cho trưởng nhóm giao sửa).
- **Thử Codex thật trong thư mục `tempfile.mkdtemp`:** hộp cát Codex không vào được (thư mục chỉ cho chủ máy, không kế thừa quyền) nên lệnh chạy ở thư mục PowerShell. Dự án thật không bị. Script thử chạy `icacls <thư mục> /inheritance:e` trước.
- Trợ lý đã đủ 5 bước theo thiết kế. Chưa làm (mục 11 TRO-LY.md): nhiều phòng chạy cùng lúc, gửi ảnh cho trợ lý, Telegram, bong bóng ngoài cửa sổ app.

## Điều khiển từ điện thoại (18/12/2026)
- Thiết kế `docs/thiet-ke/CLOUDFLARE.md`, **đã xong**, người dùng đã thử thật (Android, Chrome). Lúc đầu làm qua Tailscale, người dùng cho bỏ ngày 18/12/2026.
  - `p_dien_thoai.py` (mixin `PhanDienThoai`): lệnh `dien_thoai`, `dien_thoai_bat`, `dien_thoai_tat`, `dien_thoai_qr`, `dien_thoai_doi_ma`.
  - Cài đặt `dien_thoai`: `bat`, `ma_bam` (SHA-256 mã từng điện thoại), `lan_cuoi`. `chay.py` gọi `dt_khoi_dong()` (đã bật thì mở lại cổng); `tat_app` đóng cổng.
  - `may_chu.py`: yêu cầu có Host `loi.dt_host` hoặc `X-Forwarded-For` là từ điện thoại, phải có cookie `vanphong_dt` đúng (kể cả khi có mã giao diện). `/?ma=` qua điện thoại cấp cookie này (Secure, Lax, 1 năm).
- Cài đặt: `giao_dien/js/dien-thoai.js` (`CaiDatDienThoai`, trong hộp Cài đặt sau mục Trợ lý): công tắc Bật, Thử lại, nút Mở trên điện thoại (QR tự ẩn sau 2 phút), số điện thoại đã vào, lần cuối, Đổi mã (bấm hai lần). QR vẽ bằng `giao_dien/thu-vien/qrcode.js` (qrcode-generator 1.4.4, MIT, nạp bằng thẻ script trong `index.html`, tải qua `tai-thu-vien.ps1`).
- Màn hẹp (≤760px, `@media` cuối phần bố cục trong `app.css`): thanh bên thành menu trượt (`thanh-ben.js`, `HEP`, `mo_ngan`, lớp phủ `.man-che`; không đổi `thu_gon_thanh_ben` của máy tính), bảng việc 1 cột, ô nhập 16px (iPhone khỏi tự phóng to).
- `index.html` có đoạn hiện lỗi "Không mở được app: …" thay vì đứng ở "Đang mở…".
- Đường nối qua Cloudflare:
  - `trung-gian/` (Worker + Durable Object): chuyển yêu cầu của điện thoại qua WebSocket mà app mở sẵn; chỉ giữ bản băm của khóa máy tính (`BAM_KHOA`).
  - `vanphong/trung_gian.py` (`NoiTrungGian`, dùng `websocket-client`, `cai-dat.bat` tự cài): nối ra, tự nối lại, gọi vào 127.0.0.1 kèm `X-Forwarded-For` nên `may_chu.py` vẫn đòi mã điện thoại.
  - `p_dien_thoai.py`: lệnh `dien_thoai_dia_chi`; khóa máy tính do Windows mã hóa, nằm trong `cai_dat`.
  - `api.js`: mất kết nối thì thử lại thưa dần (2 tới 30 giây).
  - Cài đặt: `CaiDatCloudflare` trong `dien-thoai.js` (chép câu hướng dẫn cho AI, dán địa chỉ); lệnh `dien_thoai_huong_dan`.
  - Đã đưa lên Cloudflare của người dùng (18/12/2026), địa chỉ thật trả lời và chặn đúng. AI chạy `wrangler deploy` mà tài khoản chưa có tên miền con thì lỗi ở lần đầu (wrangler thử tên `trung-gian`, đã có người dùng). Mở trang Workers & Pages trên web rồi chạy lại từ thư mục tên khác thì được, tên miền con lấy theo email; chưa rõ việc nào trong hai việc đã sửa được lỗi. Câu hướng dẫn cho AI ghi cả hai cách.
  - Kho công khai: https://github.com/Huami-9x/van-phong-ai (nhánh `master`). Trước khi đưa lên đã thay email trong lịch sử git bằng email ẩn của GitHub nên mã các lần lưu đổi hết; bản cũ ở `C:\Claude\van-phong-ai-2-sao-luu-truoc-github.bundle`, không đưa tệp này lên.

## Lỗi để sửa sau
- **Antigravity sửa tệp không qua app** (thấy 18/12/2026, agy 1.6.0; trợ lý đã có chặn sau khi sửa, nhân viên thì chưa). Cài đặt riêng của agy trên máy này luôn cho phép `mcp(agy-fast_fast/apply_edits)`, nên công cụ đó bỏ qua luật phạm vi và lệnh cấm trưởng nhóm sửa code, ghi được cả ra ngoài thư mục của việc. Nhật ký hai dự án: 22 lần gọi, đều nằm trong thư mục của việc. App không chặn được từ ngoài; cần người dùng bỏ dòng đó trong cài đặt của agy, và app nên cảnh báo khi thấy dòng như vậy.
- **Codex vẽ biểu đồ thất thường** (18/12/2026, người dùng bảo để sau). Việc thử: doanh thu theo tháng và theo sản phẩm, máy không có matplotlib. Đã mở kỹ năng `data-visualization` mà lượt đo cuối (5 lần có mở) vẫn có 1 ảnh PNG không chữ không số và 1 ảnh thiếu phần theo sản phẩm, đều báo xong. Claude và Antigravity vẽ đúng.
  - Nghi do tài khoản Codex đang là gói miễn phí, **chưa kiểm chứng**. Có gói Plus hay Pro thì chạy lại đúng việc này trước khi sửa gì.
  - Vẫn lỗi thì làm mẫu vẽ bằng Pillow có sẵn trong kỹ năng để Codex chỉ điền số.

## Đợt 18/12/2026: kho kỹ năng theo vai
- **`kho_vai.py`:** vai nào dùng kỹ năng nào, `du-lieu/phan-vai.json`. `can_xet` quyết định có phải nhờ AI không: vai mới thì xét cả kho (trừ phần chỉ của trưởng nhóm), vai đã biết thì chỉ xét kỹ năng chưa gắn cho ai và chưa xét (`da_xem`).
- **`p_them.chia_ky_nang`:** chỉ thêm, không gỡ. Trả False là đang nhờ AI ở nền; `xong` được gọi kể cả khi AI hỏng, nên lập đội xong vẫn bắt đầu được.
- **Lời dặn** chỉ có mục lục; toàn văn mở bằng công cụ `doc_ky_nang` (chặn kỹ năng của vai khác, chặn đường dẫn ra ngoài). Đã bỏ: trưởng nhóm chọn 0–3 kỹ năng, nút Kỹ năng ở Bảng việc. Cột `viec.ky_nang` còn để đọc việc cũ.
- **Giao diện:** `TrangKhoKyNang` (cả app, mở được khi chưa có dự án), `TrangKyNang` (của đội).
- **Đã thử với Antigravity thật:** chia đúng vai trong 12 giây, nhân viên tự mở kỹ năng và làm theo, trưởng nhóm không thấy kỹ năng của nhân viên. Chưa thử với Claude và Codex thật.

## Đợt 18/12/2026: 18 kỹ năng cho nhân viên
- Lấy từ 7 kho trên GitHub, người dùng đã chọn. Nguồn, mã bản và phần đã đổi: `ky-nang/NGUON.md`. Mô tả viết lại bằng tiếng Việt; đầu mỗi SKILL.md có ghi chú "quy tắc của app đứng trên".
- Vai có sẵn nằm ở `kho_vai.CO_SAN`, tên vai phải khớp `nganh_nghe.py` (có bài kiểm tra). Người dùng sửa thì bản trong `du-lieu/phan-vai.json` thắng.
- Đã loại: `ad-creative`, `product-description-generator` (bảo cài thêm gói ngoài), `reproduce-bug-report` (cần dịch vụ đám mây), `webapp-testing`, `generating-python-installer` (dài, nửa tiếng Trung), `keyword-research` (cần công cụ trả tiền).
- Sửa `_mo_ta_ky_nang`: đọc được mô tả nhiều dòng (`>-`).
- Đã thử thật: Claude, Codex, Antigravity đều mở được kỹ năng khi được nhắc. Không nhắc: sửa lỗi dễ thì không AI nào mở; viết kịch bản video thì Claude và Codex tự mở `short-form-video-script` (Antigravity chưa thử bài này).
- Đã thử nốt 16 kỹ năng còn lại (mỗi cái một việc nhỏ, một AI): 14 cái AI tự mở khi không nhắc. Hai cái không tự mở: `test-driven-development` (Claude, code vẫn đúng) và `data-visualization` (Codex, biểu đồ không chữ không số; nhắc tên kỹ năng thì ra biểu đồ dùng được). Muốn chắc thì ghi tên kỹ năng vào việc.
- Đã sửa để AI tự mở `data-visualization`: đổi mô tả, thêm mục "Bắt buộc với mọi biểu đồ" ở đầu SKILL.md, và đổi câu dặn chung trong `loi_dan.py` (so việc với mục lục trước khi làm, đúng thì mở kể cả khi tự làm được). Codex tự mở: trước 2/5, sau 15/16; Claude 2/2, Antigravity 2/2; việc đổi chữ đơn giản thì Codex và Claude không mở thừa (4/4). Còn lại: Codex thỉnh thoảng vẫn ra ảnh PNG thiếu chữ dù đã mở kỹ năng.
- **Thêm `ba-huong-giao-dien`** (18/12/2026, người dùng chọn bản rút gọn) cho vai Thiết kế giao diện và Thiết kế: viết lại tiếng Việt từ huashu-design, không kèm script. Nhân viên dựng ba mẫu HTML, soi ảnh chụp, rồi `hoi_truong_nhom` để người dùng chọn. **Chưa thử với AI thật.**
- **Thêm `man-hinh-app`** (18/12/2026) cho cùng hai vai đó: luật dựng màn hình trong app, viết lại gọn từ evondevKit (`ui-ux`), không kèm script. Thứ tự dùng: `ba-huong-giao-dien` để chọn hướng, `man-hinh-app` để dựng. **Chưa thử với AI thật.** Người dùng chọn mẫu G (ghép A, B, C).

## Đổi bố cục theo mẫu G (18/12/2026), bốn bước, xong mỗi bước thì chờ duyệt
Nội dung đã duyệt: mục 2.1 của tài liệu tổng hợp.
- **Bước 1, xong:** cột phải `CotPhai` (`popup.js`) chỉ ở trang Văn phòng, hai tab Chat và Phòng chung. Ai đã mở chat thì khung của họ vẫn mount nhưng ẩn (`da_mo`, `an`), nên chữ gõ dở và ảnh chưa gửi còn nguyên. `app.js` giữ `chat = {id, tab, mo}`. Từ 1000px trở xuống cột thành lớp phủ, mở bằng `mo_chat` hoặc nút "Phòng chung". Bề rộng cột 380px (340px dưới 1280) ghi ở ba chỗ, sửa thì sửa cả: `.cot-phai`, `--cot-phai` trong `app.css`, `cot` trong `tro-ly.js`. Màn rộng thì thẻ hỏi chỉ hiện ở giữa. Thanh bên mặc định thu gọn; máy đã có cài đặt lưu thì giữ như cũ.
- Sửa kèm lỗi từ `b00f157`: ảnh gửi trong chat bị thu còn 1x1 điểm (`tep.map(doc_anh)` truyền số thứ tự vào `toi_da`), nên AI không thấy gì. Đã đo lại: ảnh tới nơi đủ cỡ.
- **Bước 2, xong:** `KhoiQuyet` (`the.js`) gom đủ 19 loại thẻ thành khối màu lớn ở trang Văn phòng, mỗi lúc một thẻ, thẻ khác là tab. Mọi thẻ trả về `Khung`. Thêm loại thẻ mới ở Python thì thêm một dòng vào bảng `THE` (thứ tự trong bảng là thứ tự gấp); loại lạ thì hiện như thông báo. Thẻ đang xem không tự đổi khi có thẻ mới; thẻ vừa xong thì chặn bấm 0,5 giây để bấm đúp không rơi vào thẻ kế. `KhuQuyen` chỉ nổi khi không nhìn thấy khối lớn: ở trang khác, hoặc màn hẹp đang mở cột chat. Chữ trên khối dùng `--tren-nhan`, đo đủ 10 bộ màu đều từ 5:1.
- **Bước 3, xong:** `DongGio` (`dong-gio.js`) thay lưới ô: mỗi người một hàng, ô trái là `Ban` cũ (truyền qua `o_nguoi`), bên phải là trục giờ. Dữ liệu là `luot_ngay` (`p_doi.xem_luot`), đi cùng phần `doi`: lượt cùng người, cùng việc, cùng AI nghỉ dưới 5 phút thì gộp một thanh; lượt `mat` lấy tin cuối của người đó làm giờ kết thúc, vì `ket_thuc` trong bảng là lúc mở lại app. Bên phải vạch hiện tại là thẻ đang đợi (vàng, bấm thì `KhoiQuyet` mở đúng thẻ qua ref `dang`) rồi việc `cho_lam` (nét đứt); `so_sau` là số ô tối đa mỗi hàng. Ngày dài thì cuộn ngang, ít nhất 3px một phút. Khung hẹp dưới 560px thì ẩn trục, còn danh sách người.
- **Bố cục "Dòng thời gian" (mẫu B), xong:** `giao_dien.bo_cuc` = `dong_gio`, chọn trong Cài đặt (`HopCaiDat`). `app.js` tính `bo_cuc` (từ 1000px trở xuống luôn là `van_phong`) và `dong_duoc` (cột chat đóng mở được). Vẫn là trang `VanPhong` và thành phần `DongGio` (`lon`): mọi hàng cao bằng nhau để đường nối (`svg.duong-noi`, theo `bi_chan_boi`) tính y theo phần trăm; không vẽ khi hai việc cùng người, hoặc khi việc trước hôm nay chưa chạy. `KhoiQuyet` đóng sẵn, vẫn mount để giữ chữ đang gõ. Đáy là `NhanNhanh`, ẩn khi cột chat mở.
- **Ba bố cục nữa, xong** (`co_dien`, `tro_chuyen`, `so_do`; danh sách ở `cai_dat.BO_CUC` và `BO_CUC` trong `hop.js`, thêm bố cục thì sửa cả hai). Đều là trang `VanPhong` nhận `bo_cuc`, CSS ở cuối `app.css`.
  - `co_dien`: `PhongChung` nhận `cuoi` là `KhoiQuyet`; dãy bàn `.day-ban` là `Ban` với `o_day`; `CotPhai` thành cửa sổ nổi bằng CSS (`.co-dien ~ .cot-phai`, chừa dãy bàn 156px).
  - `tro_chuyen`: `.khung.tro-chuyen` là lưới; `main` và `.popup` dùng `display: contents` nên chat vẫn là `CotPhai`, đổi trang không mất chữ đang gõ. `KhoiQuyet` nằm trong `CotPhai` (`.quyet-chat`). Cột Kế hoạch ẩn dưới 1280px.
  - `so_do`: `SoDoViec` (`so-do-viec.js`) xếp cột theo `bi_chan_boi` và `giai_doan`; chỉ có một giai đoạn thì việc không nối với ai xếp lưới ở dưới; việc xong chỉ hiện khi có việc đang đợi nó. `tinh_viec` gán thẻ không ghi mã việc (xin quyền, câu hỏi) cho việc người đó đang làm.
  - Màu khối quyết đi qua `--kq` và `--tren-kq`; hai bố cục đầu đặt màu vàng. Đã soi 1920/1440/1280/1024/375, đội 2, 5, 10 người, 10 bộ màu. **Chưa thử với AI thật.** Mẫu "Nhiều màn hình" người dùng chưa chọn.
- **Bước 4, xong:** màn từ 760px trở xuống: đầu trang Văn phòng còn hai hàng (xếp bằng `order` trong `app.css`, chữ phụ có lớp `an-hep` thì ẩn), nút cao ít nhất 40px, bảng và ô chọn không tràn thẻ. Bong bóng trợ lý nằm góc dưới phải, chỗ kéo chỉ nhớ ở máy đó tới khi tải lại (`cho_dt` trong `tro-ly.js`), không đổi chỗ trên máy tính. Đã quét tương phản chữ trên cả 10 bộ màu cho hai bố cục, Bảng việc và màn điện thoại. **Chưa thử trên điện thoại thật và với AI thật.**

## Cấu trúc
- **`vanphong/loi.py`**: lớp `VanPhong`, ghép từ các phần dưới đây. Lệnh của giao diện là các hàm `lenh_<tên>`, xử lý thẻ là các hàm `the_<loại>`, công cụ MCP là các hàm `cc_<tên>`.
  - **`tai_lieu.py`**: mở link (curl của Windows) và thư mục tham khảo cho công cụ `doc_tai_lieu`; quyền ở `p_ket_noi._xin_mo_trang`, kiểm lúc lưu ở `p_lap_doi.kiem_tai_lieu`.
  - **`p_lap_doi.py`**: mục đích dự án, AI được dùng, gợi ý đội theo ngành; lập đội xong ở dự án mới thì tự gửi tin đầu cho trưởng nhóm.
  - **`p_doi.py`**: đội, trạng thái từng người, phân vai.
  - **`p_ket_noi.py`**:
    - hàng đợi đánh thức (bảng `hang_doi`, cột `ma_luot` để gửi lại khi lượt hỏng);
    - phiên và các lý do mở phiên mới;
    - xin quyền (`_quyet_quyen`);
    - canh treo, hết lượt, tính tiền, dừng, kết nối lại, tạm dừng nội bộ.
  - **`p_viec.py`**:
    - phiếu việc và nhận việc (lệnh UPDATE có điều kiện);
    - giai đoạn, cổng kiểm tra, trả lại (quá 3 lần thì kẹt);
    - gộp vào dự án chính, kiểm tra trên nhánh chính và `git revert`;
    - xung đột, báo việc bị ảnh hưởng;
    - không tiến triển thì chờ lâu dần;
    - dọn khi mở app.
  - **`p_mcp.py`**: công cụ MCP mà AI gọi.
  - **`p_them.py`**: bộ nhớ, kỹ năng, tài khoản, rà soát độc lập (`_mot_luot`), tự nâng cấp tầng 2.
- **`ket_noi.py`**: bộ chuyển Claude (stream-json) và agy (ACP), job object, nhật ký JSONL. **`mcp_vanphong.py`**: máy chủ MCP chạy qua stdio.
- **`git_viec.py`**: worktree, phạm vi tệp (`khop`, `chong_nhau`), gộp. **`cong_kiem.py`**: cổng kiểm tra.
- **`kien_thuc.py`**: bộ nhớ, bài học, bài thử, lời dặn thêm, kho kỹ năng. **`loi_dan.py`**: lời dặn cho từng vai, bản bàn giao 6 mục.
- **`csdl.py`** và `sql/*.sql` (chạy theo tên, thêm cột thì thêm tệp mới): SQLite của từng dự án.
- **`may_chu.py`**:
  - `/api/lenh` dùng mã giao diện;
  - `/api/noi-bo/mcp` và `/api/noi-bo/xin-quyen` chỉ nhận mã riêng của từng kết nối AI.
- **`giao_dien/js`**:
  - `app.js`, `van-phong.js`, `popup.js`;
  - `the.js` (mọi loại thẻ);
  - `dong-gio.js` (dòng thời gian trong ngày);
  - `bang-viec.js`;
  - `trang-them.js` (Kỹ năng, Bộ nhớ, Tài khoản);
  - `hop.js` (các hộp thoại).

## Chỗ cần biết
- **agy:** chưa chắc agy nhận máy chủ MCP. Lời dặn cho agy kèm cách gọi công cụ bằng khối chữ `<<<VANPHONG {...} VANPHONG>>>`, app đọc khối này sau mỗi lượt.
- **agy sửa tệp không xin quyền.** Sau mỗi lượt, app so `git status` của dự án chính. Có tệp đổi thì app báo ⚠.
- **Trưởng nhóm không thấy git của nhân viên:** phần code đã đổi được gửi kèm trong tin nhắn báo cáo, tối đa 30.000 ký tự.
- **Việc giao thẳng** có phạm vi trống, nghĩa là không giới hạn phạm vi và không kiểm chồng phạm vi. Bù lại có phần báo việc bị ảnh hưởng.
- **Bài học tầng 1** app tự ghi khi việc bị trả lại. Phần "sửa tay ở dự án chính" **chưa làm**, vì khó phân biệt sửa tay với các commit khác.
- **Tệp thừa:** `vanphong/mau.py` (dữ liệu mẫu của bước 1) không còn dùng nhưng vẫn nằm trên máy. Cần quyền xóa của người dùng mới bỏ được.
