"""Tiện ích dùng chung: chạy lệnh không hiện cửa sổ, ghi tệp an toàn."""

import json
import os
import subprocess
import sys
from pathlib import Path

TREN_WINDOWS = sys.platform == "win32"
KHONG_HIEN_CUA_SO = 0x08000000 if TREN_WINDOWS else 0  # CREATE_NO_WINDOW


def chay_lenh(lenh: list[str], cwd: str | Path | None = None, thoi_gian: float = 60,
             env_them: dict | None = None) -> tuple[int, str]:
    """Chạy một lệnh (không qua shell), trả về (mã thoát, đầu ra gộp)."""
    try:
        kq = subprocess.run(lenh, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                            timeout=thoi_gian, stdin=subprocess.DEVNULL, creationflags=KHONG_HIEN_CUA_SO,
                            env={**os.environ, **env_them} if env_them else None)
        return kq.returncode, ((kq.stdout or "") + (kq.stderr or "")).strip("\r\n").rstrip()  # giữ dấu cách đầu: " M tệp" của git status
    except FileNotFoundError:
        return -1, f"Không tìm thấy chương trình {lenh[0]}"
    except subprocess.TimeoutExpired as e:  # giữ phần đã in ra: lệnh đứng chờ thường đã nói nó chờ gì
        ra = [x.decode("utf-8", "replace") if isinstance(x, bytes) else x for x in (e.stdout, e.stderr) if x]
        return -1, "\n".join([str(e), *ra]).strip()
    except OSError as e:
        return -1, str(e)


def ghi_json(duong: Path, du_lieu) -> None:
    """Ghi JSON qua tệp tạm rồi đổi tên, để mất điện giữa chừng không làm hỏng tệp."""
    duong = Path(duong)
    duong.parent.mkdir(parents=True, exist_ok=True)
    tam = duong.with_name(duong.name + ".tam")
    tam.write_text(json.dumps(du_lieu, ensure_ascii=False, indent=1), "utf-8")
    os.replace(tam, duong)


def doc_json(duong: Path, mac_dinh=None):
    try:
        return json.loads(Path(duong).read_text("utf-8"))
    except (OSError, ValueError):
        return mac_dinh
