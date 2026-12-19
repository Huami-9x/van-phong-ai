"""Mở app HM Ai Office.

Cách dùng: bấm đúp lối tắt "HM Ai Office" trên Desktop (do cai-dat.bat tạo),
hoặc chạy:  .venv\\Scripts\\pythonw.exe chay.py
Thêm --trinh-duyet để mở bằng trình duyệt thay vì cửa sổ riêng (dùng khi cửa sổ riêng lỗi).
"""

import ctypes
import os
import secrets
import shutil
import subprocess
import sys
import threading
import time
import traceback
import webbrowser
from pathlib import Path

GOC = Path(__file__).resolve().parent
sys.path.insert(0, str(GOC))

from vanphong.cai_dat import THU_MUC_DU_LIEU, CaiDat  # noqa: E402
from vanphong.may_chu import tao_may_chu  # noqa: E402
from vanphong.nhieu_du_an import ToaNha  # noqa: E402
from vanphong.thong_bao import theo_doi  # noqa: E402

TIEU_DE = "HM Ai Office"
CONG = range(8410, 8430)  # khác bản cũ (8310-8330) để chạy được song song khi cần


def giu_khoa(tep: Path):
    """Giữ khóa suốt lúc app chạy; trả về None nếu một bản khác đang giữ. Hệ điều hành tự nhả khi app tắt."""
    tep.parent.mkdir(parents=True, exist_ok=True)
    f = open(tep, "a+")
    try:
        if sys.platform == "win32":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        return None
    return f


def bao_dang_chay():
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, "App đang chạy rồi. Hãy chuyển sang cửa sổ đang mở.\n\n"
                                               "Nếu bạn vừa đóng app, hãy chờ khoảng nửa phút rồi mở lại.", TIEU_DE, 0x40)
    else:
        print("App đang chạy rồi.")


def tim_cong(tao):
    for c in CONG:
        try:
            return tao(c)
        except OSError:
            continue
    return tao(0)


def mo_bang_edge(url: str) -> bool:
    for ung_dung in ("msedge", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                     r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"):
        duong = shutil.which(ung_dung) or (ung_dung if Path(ung_dung).exists() else None)
        if duong:
            subprocess.Popen([duong, f"--app={url}", "--window-size=1440,900"])
            return True
    return False


def main():
    nhat_ky = THU_MUC_DU_LIEU / "nhat-ky-app.txt"
    try:
        khoa = giu_khoa(THU_MUC_DU_LIEU / "dang-chay.khoa")  # giữ biến này tới khi app tắt
        if not khoa:
            bao_dang_chay()
            return
        loi = ToaNha(CaiDat())
        token = secrets.token_hex(16)
        may = tim_cong(lambda c: tao_may_chu(loi, token, c))
        url = f"http://127.0.0.1:{may.server_address[1]}/"
        loi.url_app = url.rstrip("/")  # máy chủ MCP của từng AI gọi về địa chỉ này
        loi.dt_khoi_dong()
        loi.sao_luu_hang_ngay()
        threading.Thread(target=may.serve_forever, daemon=True).start()

        if "--trinh-duyet" not in sys.argv:
            try:
                import webview  # pywebview

                class Api:
                    def chon_thu_muc(self):
                        kq = cua_so.create_file_dialog(webview.FOLDER_DIALOG)
                        return kq[0] if kq else ""

                cua_so = webview.create_window(TIEU_DE, f"{url}?t={token}", width=1440, height=900,
                                               min_size=(960, 640), js_api=Api(), text_select=True)
                # tên riêng để thanh tác vụ hiện logo của app thay vì biểu tượng Python
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("VanPhongAI")
                logo = str(GOC / "giao_dien" / "logo.ico")
                theo_doi(loi, cua_so, TIEU_DE, logo)
                webview.start(icon=logo)
                loi.tat_app()
                may.shutdown()
                return
            except Exception:
                with open(nhat_ky, "a", encoding="utf-8") as f:
                    f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + "Không mở được cửa sổ riêng, chuyển sang trình duyệt:\n"
                            + traceback.format_exc())
        url_mot_lan = f"{url}?ma={may.tao_ma_mot_lan()}"  # trình duyệt chỉ nhận mã dùng một lần
        if not mo_bang_edge(url_mot_lan):
            webbrowser.open(url_mot_lan)
        da_mo, vang = False, 0
        while True:  # đóng trang quá 30 giây thì app tự tắt; trang không mở được trong 120 giây cũng tắt
            time.sleep(2)
            if loi.so_nguoi_nghe:
                da_mo, vang = True, 0
            else:
                vang += 2
                if vang >= (30 if da_mo else 120):
                    break
        loi.tat_app()
        may.shutdown()
    except Exception:
        nhat_ky.parent.mkdir(parents=True, exist_ok=True)
        with open(nhat_ky, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + "LỖI KHỞI ĐỘNG:\n" + traceback.format_exc())
        raise


if __name__ == "__main__":
    if sys.stdout is None:  # pythonw: không có cửa sổ dòng lệnh
        sys.stdout = open(os.devnull, "w")
        sys.stderr = open(os.devnull, "w")
    main()
