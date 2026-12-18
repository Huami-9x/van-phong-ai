# Văn phòng AI

App Windows giúp bạn điều phối một đội AI như một công ty nhỏ. Bạn là giám đốc, mỗi dự án là một phòng có trưởng nhóm và nhân viên. Bạn nói việc cần làm với trưởng nhóm, trưởng nhóm lập kế hoạch và giao việc, còn bạn duyệt trước khi thay đổi được đưa vào dự án chính.

App chạy trên máy của bạn và dùng các công cụ AI bạn đã cài và đăng nhập sẵn: **Claude Code**, **Antigravity**, **Codex**. Có thể gắn thêm **DeepSeek** bằng key của bạn.

> Đây là dự án cá nhân, đang phát triển. Hãy sao lưu dự án quan trọng trước khi dùng.

## Cần có
- Windows 10 hoặc 11.
- [Python](https://www.python.org/downloads/) 3.11 trở lên. Khi cài, đánh dấu ô "Add python.exe to PATH".
- [Git](https://git-scm.com/download/win).
- Ít nhất một công cụ AI đã cài và đăng nhập. Đội mặc định dùng Claude Code làm trưởng nhóm và Antigravity làm nhân viên, đổi được trong app.

## Cài đặt
1. Bấm **Code → Download ZIP** ở đầu trang này rồi giải nén vào một thư mục cố định, hoặc dùng lệnh:
   ```powershell
   git clone https://github.com/Huami-9x/van-phong-ai.git
   ```
2. Bấm đúp `cai-dat.bat`, chờ tới khi báo "Xong". Windows có thể hỏi trước khi chạy tệp tải từ mạng.
3. Mở app bằng biểu tượng **Văn phòng AI** trên Desktop.

Cách dùng từng phần: [HUONG-DAN.md](HUONG-DAN.md).

## Điều khiển từ điện thoại
Khi ra ngoài mà máy tính vẫn bật, bạn có thể mở app trên điện thoại, không cần cài gì trên điện thoại. Cách này đang là **bản thử**, dùng tài khoản Cloudflare miễn phí của riêng bạn:

1. Trong app, mở **Cài đặt**, mục "Điều khiển từ điện thoại", chọn **Cloudflare**.
2. Bấm **Chép câu hướng dẫn cho AI**, dán cho một AI bất kỳ. AI chỉ bạn từng bước. Lúc cài cần có [Node.js](https://nodejs.org) trên máy tính; công cụ của Cloudflare chỉ hỗ trợ chính thức Windows 11.
3. Dán địa chỉ nhận được vào app, bấm **Lưu địa chỉ**, bật công tắc.
4. Bấm **Mở trên điện thoại** rồi quét mã QR.

Hãy lấy câu hướng dẫn **trong app của bạn**, đừng dùng câu của người khác: mỗi app có một khóa riêng.

Điện thoại chưa quét mã QR thì bị chặn. Thấy thiết bị lạ thì bấm **Đổi mã**. Cloudflare về kỹ thuật đọc được dữ liệu đi qua, vì bản thử chưa mã hóa hai đầu.

Ngoài ra có thể nối qua Tailscale, xem [HUONG-DAN.md](HUONG-DAN.md).

## Dữ liệu và riêng tư
- Dữ liệu của app nằm trong thư mục `du-lieu` trên máy bạn và không được đưa lên git.
- App không đọc mã đăng nhập của các công cụ AI. Key DeepSeek (nếu có) được Windows mã hóa.
- Nội dung bạn gửi cho AI vẫn đi tới hãng của AI đó, như khi bạn dùng trực tiếp.

## Dành cho người sửa code
- Quy tắc làm việc: [AGENTS.md](AGENTS.md). Cấu trúc code và trạng thái: [BAN-GIAO.md](BAN-GIAO.md).
- Chạy bộ kiểm tra (dùng AI giả lập, không tốn lượt):
  ```powershell
  .venv\Scripts\python -m unittest discover -s tests
  ```

## Giấy phép
Code của dự án theo giấy phép [MIT](LICENSE). Các phần dưới đây giữ giấy phép riêng của chúng:
- Một số kỹ năng trong `ky-nang` lấy từ các dự án khác, giấy phép nằm ở `ky-nang/giay-phep`.
- Thư viện giao diện và phông chữ trong `giao_dien/thu-vien`, nguồn ghi ở `NGUON.txt`.
