# Báo cáo rà soát code — Văn phòng AI 2.0

- **Ngày rà soát:** 15/12/2026
- **Kiểm thử tự động:** đã chạy `.venv\Scripts\python.exe -m unittest discover -s tests -v` → **55/55 bài đạt** trong ~169 giây (dùng CLI giả lập). Tuy pass hết assertions, trong log chạy vẫn phát sinh `AttributeError` ở luồng nền, `ConnectionAbortedError` ở `http.server` và nhiều `ResourceWarning` rò rỉ subprocess / file descriptor.
- **Quy tắc "Không làm" (`AGENTS.md` / mục 16 tài liệu tổng hợp):** **Đạt** — không dùng `--dangerously-skip-permissions`, `bypassPermissions`, `acceptEdits`, `--disallowedTools`, `--bare`, `--allow-account-switch`, `shell=True`; không đọc tệp đăng nhập của AI; đã tắt telemetry cho Claude, Antigravity và Codex.
- **Lưu ý working tree đang sửa dở (chưa commit):**
  - `vanphong/luot_dung.py`
  - `vanphong/p_ket_noi.py`
  - `giao_dien/js/van-phong.js`
  - `giao_dien/js/tien-ich.js`
  - `tests/test_luong.py`
  *(Phần thay đổi này bổ sung hiển thị lượt 5 giờ / lượt tuần và nút "Làm mới" Antigravity; đọc kỹ trước khi sửa chồng lên.)*

---

## Phần 1 — Lỗi nghiêm trọng (P0 — Sửa trước)

### 1. Race condition khi đóng hoặc chuyển dự án: luồng nền crash `AttributeError` hoặc ghi nhầm sang dự án mới
- **Vị trí:**
  - `vanphong/loi.py`: `dong_du_an` (L248–255)
  - `vanphong/p_viec.py`: `_nhan` (L157), `_chay_cong` (L238–275), `_gop` (L386–413), `sau_luot_nhan_vien` (`threading.Timer` ở L518)
  - `vanphong/p_ket_noi.py`: `_day_that` (`threading.Timer` ở L183)
  - `vanphong/p_them.py`: `_ra_soat` (L85–108), `_nang_cap` / `_nang_cap_that` (L222–277)
  - `vanphong/p_viec.py`: `lenh_chay_build` (L617–627)
- **Triệu chứng thực tế (quan sát khi chạy test):** `test_het_luot`, `test_xin_quyen`, `test_bo_nho_va_bai_hoc_kem_vao_giao_viec` ném `AttributeError: 'NoneType' object has no attribute 'lay_cd'` và `'sua'` trong `_chay_cong` (L245, L250) và `_nhan` (L157).
- **Nguyên nhân:** `dong_du_an` chỉ gọi `cho_gop_xong()` và `tat_moi_ket_noi()`, không chờ/hủy các luồng nền đang chạy (`_chay_cong`, `_ra_soat`, `_nang_cap`, `lenh_chay_build`) và các `threading.Timer` trước khi đặt `self.db = None` và `self.du_an = None`. Nếu người dùng mở dự án khác ngay sau đó, luồng nền của dự án cũ còn có nguy cơ ghi nhầm vào `self.db` của dự án mới.
- **Hướng sửa:**
  - Tăng một bộ đếm thế hệ dự án (`self._the_he_du_an += 1`) mỗi khi `mo_du_an` / `dong_du_an`; truyền `the_he` và tham chiếu `db` cục bộ vào các luồng nền và `Timer`.
  - Theo dõi các `Timer` và luồng nền đang chạy; trong `dong_du_an` hủy mọi `Timer` đang chờ, đánh dấu dừng và chờ các luồng công việc ngắn (hoặc kiểm tra `the_he == self._the_he_du_an and self.db is db` dưới khóa trước khi đọc/ghi CSDL hoặc phát sự kiện).

---

### 2. Bấm gộp ≥ 2 việc liên tiếp gây chạy song song `git merge` trên dự án chính
- **Vị trí:** `vanphong/p_viec.py` — `the_gop` (L358–379) và `_gop` (L386–413).
- **Nguyên nhân:** `the_gop` kiểm tra `git_viec.chua_commit(du_an)` rồi khởi chạy `threading.Thread(target=self._gop, ...)` mà không có khóa tuần tự hóa thao tác gộp. Nếu có từ 2 thẻ gộp trở lên và người dùng bấm nhanh liên tiếp, hai luồng `_gop` cùng chạy `git merge`, chạy kiểm tra trên nhánh chính và có thể `git revert` đè lên nhau hoặc đụng `.git/index.lock`.
- **Hướng sửa:**
  - Dùng một `Lock` riêng (ví dụ `self._khoa_gop = threading.Lock()`, hoặc hàng đợi gộp tuần tự) bao trọn từ kiểm tra `chua_commit(du_an)` → `git_viec.gop(...)` → chạy `cong_kiem.chay_cong(...)` trên nhánh chính → `git_viec.hoan_tac(...)` / `_xong_viec(...)`.
  - Chặn bấm gộp trùng nhiều lần cho cùng một việc (kiểm tra lại trạng thái việc `v["trang_thai"] == "cho_duyet"` trước khi gộp).

---

### 3. Rà soát độc lập và Tự nâng cấp tầng 2 bị hỏng với Antigravity (`agy` 1.5.31)
- **Vị trí:** `vanphong/p_them.py` — `_chinh_sach_chi_doc` (L53–59) và hàm `cs` trong `_chay_bai_thu` (L300–307).
- **Nguyên nhân:** Cả hai hàm chỉ kiểm tra `yc["loai"] == "claude"` rồi trả `"tu_choi"` cho mọi `yc["loai"]` khác.
  - Với `agy` 1.5.31 thật, các yêu cầu đọc/sửa tệp qua ACP đi vào với `yc["loai"] == "acp"` (`kind` là `"read"`, `"edit"`, `"delete"`, `"move"`, kèm `tc.locations` / `tc.rawInput`). Do đó `agy` bị từ chối toàn bộ khi chạy rà soát độc lập hoặc bài thử tầng 2. (Test giả lập không phát hiện vì `agy_gia.py` ghi tệp trực tiếp không gọi `request_permission`.)
  - Ngoài ra `_chinh_sach_chi_doc(cwd)` nhận tham số `cwd` nhưng không dùng để chặn đọc tệp nằm ngoài `cwd`.
- **Hướng sửa:**
  - Tách logic trích xuất danh sách đường dẫn từ yêu cầu ACP dùng chung với `p_ket_noi.py`.
  - Trong `_chinh_sach_chi_doc(cwd)`: cho phép `claude` (`Read`, `Grep`, `Glob`) và `acp` (`kind == "read"`) **chỉ khi** mọi đường dẫn đều `trong(..., cwd)` (và không đụng vùng nhạy cảm nếu có).
  - Trong `_chay_bai_thu`: cho phép cả `claude` và `acp` (`kind in ("read", "edit", "delete", "move")`) khi đường dẫn nằm trong `tm` (`trong(p, tm)`), và kiểm tra phạm vi tệp nếu có; từ chối chạy lệnh terminal (`execute` / `Bash` / `PowerShell`).
  - Bổ sung test với trường hợp `yc["loai"] == "acp"` cho cả `_chinh_sach_chi_doc` và `_chay_bai_thu`.

---

### 4. Công tắc "Cho trưởng nhóm sửa code" chưa hoạt động đầy đủ với Claude và Codex
- **Vị trí:**
  - `vanphong/ket_noi.py`: `KetNoiClaude._tham_so` / `start` (L265–266, L279) và `KetNoiCodex.start` (L640)
  - `vanphong/p_ket_noi.py`: `_lay_kn` (L309–310) và `dat_quyen_sua_truong_nhom` (L864–876)
- **Nguyên nhân:**
  - `KetNoiClaude` luôn khởi chạy với `--permission-mode plan` khi `la_truong_nhom=True`, kể cả khi `truong_nhom_sua_code` đang bật.
  - `KetNoiCodex` luôn đặt `sandbox="read-only"` khi `la_truong_nhom=True`, bỏ qua `truong_nhom_sua_code`.
  - `_lay_kn` và `dat_quyen_sua_truong_nhom` chỉ gọi `kn.dat_che_do("default" if co else "plan")` cho `antigravity`, bỏ sót `claude` (đã có `KetNoiClaude.dat_che_do`) và không khởi động lại phiên Codex với `sandbox` tương ứng.
- **Hướng sửa:**
  - Truyền cờ cho phép trưởng nhóm sửa code (ví dụ `cho_sua: bool`) xuống `KetNoiClaude` và `KetNoiCodex`:
    - Claude: nếu `cho_sua=True` thì khởi chạy `--permission-mode default` (hoặc gọi `kn.dat_che_do("default" if co else "plan")` cả trong `_lay_kn` và `dat_quyen_sua_truong_nhom`).
    - Codex: nếu `cho_sua=True` thì dùng `sandbox="workspace-write"`, ngược lại `"read-only"`. Khi `dat_quyen_sua_truong_nhom` đổi giá trị lúc trưởng nhóm dùng Codex, đóng kết nối trưởng nhóm hiện tại (nếu đang mở) để lượt sau mở lại đúng chế độ `sandbox` (giữ `ma_phien` để `thread/resume` với `sandbox` mới).

---

### 5. Rò rỉ tiến trình con và file descriptor / tệp `.jsonl` (`ResourceWarning`)
- **Vị trí:** `vanphong/ket_noi.py` — `ghi_nk` (L111–125) và `tat_cung` / `dong` (L214–239).
- **Triệu chứng thực tế:** Chạy test phát sinh hàng loạt `ResourceWarning: subprocess ... is still running` và `ResourceWarning: unclosed file <_io.TextIOWrapper ...>`.
- **Nguyên nhân:**
  1. `tat_cung()` gọi `self.viec.tat()` (TerminateJobObject) hoặc `p.kill()`, nhưng **không gọi `p.wait(...)`** để thu hồi handle tiến trình và **không đóng các pipe** `p.stdin`, `p.stdout`, `p.stderr`.
  2. `ghi_nk()`: nếu luồng đọc `stdout` hoặc `stderr` nhận thêm dòng ngay sau khi `tat_cung()` / `dong()` đã đóng `self._nk` (`self._nk = None`), điều kiện `if f is None:` trong `ghi_nk` tự mở lại một tệp `*-ket-noi-*.jsonl` mới và không bao giờ đóng lại (đã thấy rõ trong log `test_dung_luot_roi_mo_lai_phien` và `test_giao_viec_toi_gop`).
- **Hướng sửa:**
  - Trong `ghi_nk`: nếu `self.da_dung` là `True` (và `self._nk is None`), không mở tệp nhật ký mới.
  - Trong `tat_cung`: sau `TerminateJobObject` / `p.kill()`, gọi `p.wait(timeout=3)` (bắt `OSError`, `subprocess.TimeoutExpired`) và đóng an toàn `p.stdin`, `p.stdout`, `p.stderr`.

---

## Phần 2 — Lỗi mức trung bình (P1)

### 6. HTTP/1.1 keep-alive trả lỗi sớm không đóng socket và thiếu kiểm tra `Content-Length`
- **Vị trí:** `vanphong/may_chu.py` — `do_POST` (L142–157).
- **Nguyên nhân:** Handler dùng `protocol_version = "HTTP/1.1"`. Khi trả lỗi sớm `403`, `404`, `413` trước khi đọc hết `Content-Length` byte của request body mà không đặt `self.close_connection = True`, request tiếp theo trên cùng kết nối TCP đọc nhầm phần body còn sót → `Bad request syntax` và `ConnectionAbortedError: [WinError 10053]` (thấy trực tiếp ở `test_lenh_json` và `test_ma_mot_lan_cho_trinh_duyet`). Ngoài ra `int(self.headers.get("Content-Length") or 0)` chưa bắt `ValueError` hoặc giá trị âm.
- **Hướng sửa:** Đặt `self.close_connection = True` ở mọi nhánh trả sớm trước khi đọc xong body; parse `Content-Length` trong `try/except ValueError` và từ chối `< 0` với mã `400`.

### 7. Khe hở xét quyền / phạm vi tệp
- **Vị trí:** `vanphong/p_ket_noi.py`
  - **L633–639 (`_quyet_quyen` cho nhân viên):** Việc giao thẳng (`pham_vi=[]`) không bị giới hạn đường dẫn trong `kn.cwd`, nên nhân viên vẫn có thể xin sửa `.git/config`, `.git/hooks/...` bên trong worktree. Cần chặn mọi đường dẫn nằm trong `<cwd>/.git` (cả cho `Edit`/`Write` và `acp`).
  - **L665–675 (nhánh ACP):** Hiện chỉ trích đường dẫn từ `locations` và 3 khóa `Path`, `path`, `file_path`. Nếu `agy` gọi công cụ sửa/xóa với khóa khác (ví dụ `TargetFile`, `AbsolutePath`, `uri`) khi `locations` rỗng thì yêu cầu rơi xuống nhánh chung và hiện thẻ hỏi thay vì kiểm tra phạm vi tệp (thậm chí cho phép bấm "Luôn"). Cần bổ sung các khóa đường dẫn thường gặp và không gắn `co_luon=True` nếu `kind in ("edit", "delete", "move")` mà không trích xuất được đường dẫn.

### 8. Các lỗi nhỏ về trạng thái & hàng đợi
- **`vanphong/p_ket_noi.py` L162–166 (`_day_that`):** Khi xóa tin của một việc đã đóng/kẹt (`v["trang_thai"] in ("xong", "huy") or v["ket"]`), hàm `return` ngay mà không kiểm tra xem cùng nhân viên đó có còn tin chờ cho việc khác trong `hang_doi` hay không. Nên lặp (hoặc gọi `self.day(ma_tv)`) để đẩy việc tiếp theo.
- **`vanphong/p_viec.py` L545–557 (`lenh_danh_dau_ket`):** Khi người dùng đánh dấu việc là kẹt trên Bảng việc, quên gọi `self.xoa_the_loai("gop", viec=v["ma"])`, dẫn tới thẻ gộp cũ vẫn còn và bấm gộp được một việc đã kẹt.
- **`vanphong/p_ket_noi.py` L825–830 (`the_tam_dung`):** Nhánh `chon == "bo"` đặt `self.tam_dung = "nguoi_dung"` nhưng quên gọi `self.phat_phan("du_an")`, làm banner trạng thái tạm dừng trên giao diện không cập nhật ngay.
- **`vanphong/ket_noi.py` L722 & L746 (`KetNoiCodex`):**
  - L746: `self._luot = kq["turn"]["id"]` nằm ngoài khối `try/except LoiRPC`; nếu `kq` thiếu `"turn"`/`"id"` sẽ làm luồng `_chay_luot` văng exception mà không gọi `self._xong()`, khiến kết nối kẹt ở `ban=True`.
  - L722: `(cuoi.get("inputTokens") or 0) - dem` nên bọc `max(0, ...)` để phòng số âm nếu `cachedInputTokens > inputTokens`.

### 9. Các chỗ tích hợp Codex còn sót chưa đồng bộ
- **`giao_dien/js/hop.js` L28–45, L57 (`HopCaiDat`):** Chưa có ô giới hạn lượt gọi mỗi giờ cho `codex`; khi bấm Lưu sẽ gửi `gioi_han_moi_gio: { antigravity, claude }`, làm ghi đè mất mục `codex` (hoặc AI khác nếu có) trong `cai-dat.json`.
- **`vanphong/p_ket_noi.py` L843–850 (`the_het_luot`) & `vanphong/p_them.py` L66–71 (`ra_soat_doc_lap`):** Logic chọn AI khác hãng mới xét `claude` ↔ `antigravity`, chưa hỗ trợ fallback/chọn sang `codex` khi cần.
- **`vanphong/mcp_vanphong.py` L57–58:** Mô tả công cụ `phan_vai` vẫn chỉ ghi `(claude hoặc antigravity)`, thiếu `codex`.
- **`vanphong/tai_khoan.py` L89–93 (`mo_cua_so_dang_nhap` cho `codex`):** Bỏ qua tham số `doi` (đổi tài khoản / đăng nhập lại) và truy cập thẳng `env["CODEX_HOME"]` giả định `env` không bao giờ `None`.

### 10. Giao diện (Frontend)
- **`giao_dien/js/van-phong.js` L105 (`VanPhong`):** Nút "Xem tin cũ hơn" chỉ tăng `so_hien` trên `tt.tin` (tối đa 400 tin do `trang_thai` trả về), chưa gọi lệnh `tin_cu` đã cài sẵn ở `vanphong/loi.py` (L321–326) khi người dùng cuộn/bấm xem tin cũ hơn nữa.
- **`giao_dien/js/api.js` L22 & `giao_dien/js/app.js` L68 (`nghe_su_kien`):** Khi SSE rớt và tự kết nối lại sau 2 giây, `app.js` truyền `() => {}` cho `khi_mat`, không gọi lại `tai()` để đồng bộ trạng thái/tin/thẻ phát sinh trong lúc mất kết nối.
- **`giao_dien/js/app.js` L47 (`tai_lai`):** Reset `dat_popup([])` nhưng quên reset `dat_tn([])` (danh sách popup thu nhỏ).

---

## Phần 3 — Điểm nhỏ & Code thừa cần dọn (P2)

- **Sửa dở trong working tree (`vanphong/luot_dung.py` L185–191):** `SoLuot.lay` chỉ đổi `chu` thành `"Đã tới giờ mở lại, chưa có số liệu mới"` khi `muc` là `"vang"` hoặc `"do"`; nếu `muc == "xanh"` mà đã quá giờ `mo_lai` thì `dong_cua_so` đã đổi câu theo giờ mở lại, còn `chu` (tooltip) vẫn hiện phần trăm cũ.
- **`giao_dien/js/van-phong.js` L15 (`Luot`):** Nên dùng `key=${i}` thay vì `key=${d}` khi map danh sách dòng lượt (tránh trùng key nếu hai cửa sổ cho ra cùng chuỗi `"Lượt ...: đã tới giờ mở lại, chưa có số liệu mới"`).
- **`giao_dien/js/hop.js` L94 (`HopDuAnMoi`):** Giá trị mặc định đang hardcode `"C:\\Claude"` — nên lấy từ thư mục cha của dự án gần nhất (hoặc để trống nếu chưa có) để chạy sạch trên máy người dùng mới.
- **Mã thừa không còn dùng:**
  - `vanphong/mau.py`: tệp dữ liệu mẫu bước 1 (lưu ý `BAN-GIAO.md` có ghi cần xin phép người dùng trước khi xóa tệp này).
  - `nap_json` trong `vanphong/loi.py` (L347–351): không có nơi nào gọi.
  - `con_song` trong `vanphong/tien_trinh.py` (L106–119): không có nơi nào gọi.
- **Chú thích cũ:**
  - `chay-thu-tu-dong.bat` L7 vẫn ghi `"39 bai kiem tra"` (thực tế hiện có **55 bài**).
  - `vanphong/sql/001-khoi-tao.sql` L5 comment cột `ai` chỉ ghi `claude | antigravity`, thiếu `codex`.

---

## Phần 4 — Hướng dẫn kiểm chứng sau khi sửa

Tuân thủ các quy tắc trong `AGENTS.md` (không đụng `du-lieu/` và `.venv/`, giữ tên biến/hàm tiếng Việt không dấu, không vi phạm mục "Không làm"):
1. Viết thêm unit test trong `tests/` cho từng lỗi P0 và P1 đã sửa (đóng dự án khi `_chay_cong` đang chạy, bấm gộp tuần tự có khóa, chính sách `acp` trong rà soát độc lập & bài thử, công tắc `truong_nhom_sua_code` cho Claude/Codex, `danh_dau_ket` xóa thẻ gộp, HTTP keep-alive khi trả lỗi `403`/`400`/`413`).
2. Chạy toàn bộ test và xác nhận **không còn `AttributeError`, `ConnectionAbortedError`, `ResourceWarning`** trong output:
   ```bat
   .venv\Scripts\python -m unittest discover -s tests -v
   ```
3. Cập nhật `BAN-GIAO.md` sau khi hoàn tất.
