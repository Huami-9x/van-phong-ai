<img src="giao_dien/logo.png" alt="Logo HM Ai Office" width="96">

# HM Ai Office

**[Tiếng Việt](#tiếng-việt)** · **[English](#english)**

Windows · Python 3.11+ · [MIT](LICENSE)

---

## Tiếng Việt

App Windows giúp bạn điều phối một đội AI như một công ty nhỏ. Bạn là giám đốc, mỗi dự án là một phòng có trưởng nhóm và nhân viên. Bạn nói việc cần làm với trưởng nhóm, trưởng nhóm lập kế hoạch và giao việc, còn bạn duyệt trước khi thay đổi được đưa vào dự án chính.

App chạy trên máy của bạn và dùng các công cụ AI bạn đã cài và đăng nhập sẵn: **Claude Code**, **Antigravity**, **Codex**. Có thể gắn thêm **DeepSeek** bằng key của bạn.

> Đây là dự án cá nhân, đang phát triển. Hãy sao lưu dự án quan trọng trước khi dùng.

[![Xem video giới thiệu HM Ai Office](video/bia.jpg)](https://cdn.jsdelivr.net/gh/Huami-9x/HM-Ai-Office@master/video/gioi-thieu.mp4)

Bấm vào ảnh để xem video 64 giây, có nhạc. Video dùng dự án mẫu và AI mô phỏng, đã tua nhanh.

### App làm được gì
- **Lập đội theo ngành:** phần mềm, SEO, marketing… Đổi được tên, vai, AI và model của từng người.
- **Duyệt kế hoạch trước khi làm:** trưởng nhóm hỏi lại bằng thẻ chọn, trình kế hoạch, bạn đồng ý thì mới giao việc.
- **Làm song song mà không giẫm chân nhau:** mỗi việc có thư mục và nhánh Git riêng, mỗi nhân viên chỉ sửa tệp trong phạm vi được giao.
- **Chạy nhiều dự án cùng lúc:** mỗi dự án có đội AI riêng, đổi qua lại thì dự án kia vẫn làm tiếp ở nền.
- **Kiểm tra nhiều lớp:** app chạy lệnh test, trưởng nhóm rà soát, người vai Kiểm thử chạy thử cuối mỗi giai đoạn. Phòng Kiểm định cho nhiều AI cùng rà toàn dự án khi bạn bấm.
- **Xét duyệt lệnh:** lệnh thường do trưởng nhóm đọc và duyệt, lệnh nhạy cảm thì hỏi bạn.
- **Nhớ và rút kinh nghiệm:** có bộ nhớ dự án, bài học từ lỗi, kinh nghiệm chung theo vai cho mọi dự án, và kỹ năng kèm script để chạy lại việc lặp.
- **Theo dõi hạn mức:** thấy lượt còn lại của từng AI, đổi sang AI dự phòng khi hết lượt.
- **Làm tiếp và quay lại:** tắt máy giữa chừng vẫn làm tiếp được, quay về mốc cũ, sao lưu mỗi ngày vào thư mục bạn chọn.
- **Điều khiển từ điện thoại**, thông báo trên Windows, năm bố cục trang Văn phòng.

### Cần có
- Windows 10 hoặc 11.
- [Python](https://www.python.org/downloads/) 3.11 trở lên. Khi cài, đánh dấu ô "Add python.exe to PATH".
- [Git](https://git-scm.com/download/win).
- Ít nhất một công cụ AI đã cài và đăng nhập. Đội mặc định dùng Claude Code làm trưởng nhóm và Antigravity làm nhân viên, đổi được trong app.

### Cài đặt
1. Bấm **Code → Download ZIP** ở đầu trang này rồi giải nén vào một thư mục cố định, hoặc dùng lệnh:
   ```powershell
   git clone https://github.com/Huami-9x/HM-Ai-Office.git
   ```
2. Bấm đúp `cai-dat.bat`, chờ tới khi báo "Xong". Windows có thể hỏi trước khi chạy tệp tải từ mạng.
3. Mở app bằng biểu tượng **HM Ai Office** trên Desktop.

Cửa sổ app không mở được thì bấm đúp `chay-trinh-duyet.bat` để mở bằng trình duyệt Edge.

### Bắt đầu nhanh
1. Bấm **Dự án mới**, ghi mục đích, xem đội app gợi ý rồi bấm **Lập đội**. Đã có thư mục sẵn thì bấm **Mở thư mục**.
2. Nhắn cho **Trưởng nhóm** việc bạn muốn, rồi trả lời các thẻ hỏi.
3. Xem kế hoạch, bấm **Duyệt kế hoạch**.
4. Khi có thẻ **Đưa vào dự án chính**, xem thay đổi rồi bấm đồng ý hoặc **Trả lại**.

Cách dùng từng phần: [HUONG-DAN.md](HUONG-DAN.md).

### Điều khiển từ điện thoại
Khi ra ngoài mà máy tính vẫn bật, bạn có thể mở app trên điện thoại, không cần cài gì trên điện thoại. App đi qua tài khoản Cloudflare miễn phí của riêng bạn:

1. Trong app, mở **Cài đặt**, mục "Điều khiển từ điện thoại".
2. Bấm **Chép câu hướng dẫn cho AI**, dán cho một AI bất kỳ. AI chỉ bạn từng bước. Lúc cài cần có [Node.js](https://nodejs.org) trên máy tính; công cụ của Cloudflare chỉ hỗ trợ chính thức Windows 11.
3. Dán địa chỉ nhận được vào app, bấm **Lưu địa chỉ**, bật công tắc.
4. Bấm **Mở trên điện thoại** rồi quét mã QR.

Hãy lấy câu hướng dẫn **trong app của bạn**, đừng dùng câu của người khác: mỗi app có một khóa riêng.

Điện thoại chưa quét mã QR thì bị chặn. Thấy thiết bị lạ thì bấm **Đổi mã**. Cloudflare về kỹ thuật đọc được dữ liệu đi qua, vì app chưa mã hóa hai đầu.

### Dữ liệu và riêng tư
- Cài đặt của app nằm trong thư mục `du-lieu` của app, dữ liệu từng dự án nằm trong `.van-phong-ai` của dự án đó. Cả hai không được đưa lên git.
- App không đọc mã đăng nhập của các công cụ AI. Key DeepSeek (nếu có) được Windows mã hóa.
- Nội dung bạn gửi cho AI vẫn đi tới hãng của AI đó, như khi bạn dùng trực tiếp.
- Bản sao lưu không có key và đăng nhập, cũng không có code của dự án.

### Dành cho người sửa code
| Thư mục | Nội dung |
|---|---|
| `vanphong/` | Phần lõi bằng Python: dự án, việc, kết nối AI, xét duyệt lệnh |
| `giao_dien/` | Giao diện Preact + htm, không cần build |
| `ky-nang/` | 24 kỹ năng có sẵn cho các vai |
| `trung-gian/` | Cloudflare Worker cho phần điện thoại |
| `tests/` | Bộ kiểm tra |

Chạy bộ kiểm tra (dùng AI giả lập, không tốn lượt, mất khoảng 10 phút):
```powershell
.venv\Scripts\python -m unittest discover -s tests
```

### Giấy phép
Code của dự án theo giấy phép [MIT](LICENSE). Các phần dưới đây giữ giấy phép riêng của chúng:
- Một số kỹ năng trong `ky-nang` lấy từ các dự án khác, giấy phép nằm ở [`ky-nang/giay-phep`](ky-nang/giay-phep).
- Thư viện giao diện và phông chữ trong `giao_dien/thu-vien`, nguồn ghi ở [`NGUON.txt`](giao_dien/thu-vien/NGUON.txt).

<p align="right"><a href="#hm-ai-office">Về đầu trang</a></p>

---

## English

HM Ai Office is a Windows app for running a team of AI agents like a small company. You are the director, and each project is a department with a team lead and staff. You tell the lead what you need, the lead plans and assigns the work, and you approve changes before they reach the main project.

The app runs on your own computer and uses the AI tools you have already installed and signed in to: **Claude Code**, **Antigravity** and **Codex**. You can also add **DeepSeek** with your own API key.

> This is a personal project under active development. Back up important projects before using it.
>
> **The app and its full guide are in Vietnamese only.** The button names below are shown in Vietnamese with an English translation.

[![Watch the HM Ai Office intro video](video/bia.jpg)](https://cdn.jsdelivr.net/gh/Huami-9x/HM-Ai-Office@master/video/gioi-thieu.mp4)

Click the image to watch the 64-second video (with music). It shows a sample project with simulated AI, sped up.

### What it does
- **Builds a team for your field:** software, SEO, marketing and more. You can change each member's name, role, AI and model.
- **Plans before it works:** the lead asks questions on choice cards and presents a plan. Work is assigned only after you approve it.
- **Works in parallel without collisions:** each task gets its own folder and Git branch, and each member may only edit the files assigned to them.
- **Runs several projects at once:** each project has its own AI team and keeps working in the background while you switch to another.
- **Checks work in layers:** the app runs your test command, the lead reviews the result, and a tester tries the product at the end of each stage. On request, several AIs can audit the whole project.
- **Reviews commands:** the lead reads and approves routine commands. Sensitive ones are sent to you.
- **Remembers and learns:** project memory, lessons from mistakes, experience shared by role across projects, and skills with saved scripts for repeated work.
- **Tracks usage limits:** see how much each AI has left, and switch to a backup AI when one runs out.
- **Resumes and rolls back:** continue after a shutdown, return to an earlier checkpoint, and back up daily to a folder you choose.
- **Also includes** phone control, Windows notifications and five layouts for the Office page.

### Requirements
- Windows 10 or 11.
- [Python](https://www.python.org/downloads/) 3.11 or later. Tick "Add python.exe to PATH" during setup.
- [Git](https://git-scm.com/download/win).
- At least one AI tool, installed and signed in. The default team uses Claude Code as the lead and Antigravity as staff. You can change this in the app.

### Installation
1. Click **Code → Download ZIP** at the top of this page and extract it to a permanent folder, or run:
   ```powershell
   git clone https://github.com/Huami-9x/HM-Ai-Office.git
   ```
2. Double-click `cai-dat.bat` and wait until it says "Xong" (done). Windows may ask for confirmation before running a downloaded file.
3. Open the app with the **HM Ai Office** icon on your desktop.

If the app window does not open, double-click `chay-trinh-duyet.bat` to use the Edge browser instead.

### Quick start
1. Click **Dự án mới** (New project), describe its purpose, review the suggested team and click **Lập đội** (Create team). For an existing folder, click **Mở thư mục** (Open folder).
2. Send your request to **Trưởng nhóm** (Team lead) and answer the question cards.
3. Read the plan and click **Duyệt kế hoạch** (Approve plan).
4. When the **Đưa vào dự án chính** (Merge into main project) card appears, review the changes, then accept them or click **Trả lại** (Send back).

Full guide, in Vietnamese: [HUONG-DAN.md](HUONG-DAN.md).

### Phone control
While your computer is on, you can open the app from your phone without installing anything on the phone. Traffic goes through your own free Cloudflare account:

1. In the app, open **Cài đặt** (Settings) and find "Điều khiển từ điện thoại" (Phone control).
2. Click **Chép câu hướng dẫn cho AI** (Copy instructions for AI) and paste the text into any AI assistant, which will guide you step by step. Setup needs [Node.js](https://nodejs.org) on the computer. Cloudflare's tool officially supports Windows 11 only.
3. Paste the address you receive into the app, click **Lưu địa chỉ** (Save address) and turn on the switch.
4. Click **Mở trên điện thoại** (Open on phone) and scan the QR code.

Always copy the instructions **from your own app**, never from someone else: each app has its own secret key.

Phones that have not scanned the QR code are blocked. If you see an unknown device, click **Đổi mã** (Change code). Cloudflare can technically read the traffic, because the app does not use end-to-end encryption yet.

### Data and privacy
- App settings are stored in the app's `du-lieu` folder, and project data in each project's `.van-phong-ai` folder. Neither is committed to Git.
- The app does not read the sign-in credentials of your AI tools. A DeepSeek key, if you add one, is encrypted by Windows.
- Anything you send to an AI still goes to that AI's provider, just as when you use it directly.
- Backups contain no keys or sign-ins, and no project source code.

### For developers
| Folder | Contents |
|---|---|
| `vanphong/` | Python core: projects, tasks, AI connections, command review |
| `giao_dien/` | Preact + htm interface, no build step |
| `ky-nang/` | 24 built-in skills for team roles |
| `trung-gian/` | Cloudflare Worker for phone control |
| `tests/` | Test suite |

Run the tests. They use simulated AIs, cost no usage and take about 10 minutes:
```powershell
.venv\Scripts\python -m unittest discover -s tests
```

Identifiers and comments in the code are in Vietnamese.

### License
The project's code is released under the [MIT](LICENSE) license. These parts keep their own licenses:
- Some skills in `ky-nang` come from other projects. Their licenses are in [`ky-nang/giay-phep`](ky-nang/giay-phep).
- The interface libraries and fonts in `giao_dien/thu-vien`. Sources are listed in [`NGUON.txt`](giao_dien/thu-vien/NGUON.txt).

<p align="right"><a href="#hm-ai-office">Back to top</a></p>
