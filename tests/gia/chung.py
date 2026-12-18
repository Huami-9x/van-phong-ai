"""Phần chung của CLI giả lập: gọi máy chủ MCP như CLI thật làm."""
import json
import os
import re
import subprocess
import sys


class MCP:
    def __init__(self, cau_hinh: dict):
        env = dict(os.environ, **(cau_hinh.get("env") or {}))
        self.p = subprocess.Popen([cau_hinh["command"], *cau_hinh.get("args", [])], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, text=True, encoding="utf-8", env=env)
        self.n = 0
        self.goi("initialize", {"protocolVersion": "2025-06-18"})
        self.cong_cu = [t["name"] for t in self.goi("tools/list", {})["tools"]]

    def goi(self, pt, ts):
        self.n += 1
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": self.n, "method": pt, "params": ts}) + "\n")
        self.p.stdin.flush()
        while True:
            d = json.loads(self.p.stdout.readline())
            if d.get("id") == self.n:
                return d.get("result") or {"loi": d.get("error")}

    def cong(self, ten, ts):
        kq = self.goi("tools/call", {"name": ten, "arguments": ts})
        return (kq.get("content") or [{}])[0].get("text", str(kq))


def lenh_trong(tin: str):
    """Các dòng #GỌI, #SỬA, #LỆNH, #KẾ_HOẠCH, #GIỚI_HẠN, #NGỦ trong tin."""
    for dong in tin.splitlines():
        m = re.match(r"#(GỌI|SỬA|LỆNH|KẾ_HOẠCH|GIỚI_HẠN|NGỦ|LỖI)\s+(.*)", dong.strip())
        if m:
            yield m.group(1), m.group(2)


def pham_vi_dau(tin: str) -> str:
    m = re.search(r"Phạm vi tệp được sửa:\n- (\S+)", tin)
    if not m:
        return "ghi-chu.txt"
    p = m.group(1)
    if "*" in p:
        goc = p.split("*")[0].rstrip("/")
        return (goc + "/" if goc else "") + "moi.py"
    return p


def ma_viec(tin: str) -> int:
    m = re.search(r"[Vv]iệc #(\d+)", tin)
    return int(m.group(1)) if m else 0


def kiem_dinh_gia(tin: str, ai: str) -> str:
    """Phòng Kiểm định: người rà báo một lỗi chung và một lỗi riêng; trưởng nhóm kiểm định gộp lỗi chung, bỏ lỗi riêng của Claude."""
    if "Mục tiêu của kế hoạch đã duyệt" in tin and os.environ.get("GIA_KD_HONG") == ai:
        return "Không thể rà soát vì đường dẫn bị chuyển hướng, không tìm thấy tệp nào.\nVì vậy không đọc được mã nguồn.\nKhông thấy lỗi."
    if "Mục tiêu của kế hoạch đã duyệt" in tin:
        return (f"Mình đã rà xong.\n- [nghiêm trọng] tinh_toan.py:2 | cộng sai khi a rỗng | kiểm đầu vào\n"
                f"- [nhỏ] giao_dien.py:1 | lỗi riêng của {ai} | sửa đi")
    if "Kiểm lại các lỗi đã sửa" in tin:  # người tìm ra lỗi xem lại: đạt, trừ khi GIA_KD_CHUA
        kq = "CHƯA" if os.environ.get("GIA_KD_CHUA") else "ĐẠT"
        return "".join(f"- {kq} {k} | {'còn thiếu kiểm đầu vào' if kq == 'CHƯA' else 'đã sửa đúng'}\n" for k in re.findall(r"^(K\d+) ", tin, re.M))
    if "Trưởng nhóm dự án bác bỏ" in tin:  # trưởng kiểm định: rút lỗi khi trưởng nhóm nói đã có kiểm tra, trừ khi GIA_KD_GIU
        if os.environ.get("GIA_KD_RAC"):
            return "Tôi đã xem các lỗi."
        giu = os.environ.get("GIA_KD_GIU")
        return "".join(f"- {'GIỮ' if giu or 'đã có kiểm tra' not in ly else 'RÚT'} {k} | {'vẫn thấy lỗi' if giu else 'đồng ý'}\n"
                       for k, ly in re.findall(r"^(K\d+) .*\n\s+Trưởng nhóm dự án: (.*)$", tin, re.M))
    if "Các lỗi người rà tìm ra" in tin:
        chung = re.findall(r"^(R\d+) .*cộng sai", tin, re.M)
        rieng_claude = re.findall(r"^(R\d+) .*lỗi riêng của claude", tin, re.M)
        return (f"- [nghiêm trọng] tinh_toan.py:2 | cộng sai khi a rỗng | kiểm đầu vào | {', '.join(chung)}\n"
                + "".join(f"- BỎ {r} | không đúng, tệp chỉ là chỗ giữ chỗ\n" for r in rieng_claude))
    return ""


def kd_truong_nhom_gia(tin: str) -> dict | None:
    """Trưởng nhóm dự án trả lời lỗi kiểm định: đồng ý lỗi "cộng sai", không trả lời lỗi riêng của codex, bác bỏ lỗi còn lại."""
    if "tra_loi_kiem_dinh" not in tin:
        return None
    tl = []
    for k, nd in re.findall(r"^(K\d+) \[[^\]]+\] (.*)$", tin, re.M):
        if "cộng sai" in nd:
            tl.append({"ma": k, "dong_y": True, "noi_dung": "Thêm kiểm tra đầu vào"})
        elif "codex" not in nd:
            tl.append({"ma": k, "dong_y": False, "noi_dung": "Không phải lỗi, đã có kiểm tra ở nơi gọi"})
    return {"tra_loi": tl}


def kd_giao_sua_gia(tin: str) -> dict | None:
    """Trưởng nhóm giao sửa lỗi kiểm định: một việc cho mọi lỗi, trừ lỗi riêng của codex (để thử nhắc giao)."""
    if "Dùng giao_viec" not in tin:
        return None
    ma = [k for k, nd in re.findall(r"^(K\d+) \[[^\]]+\] (.*)$", tin, re.M) if "codex" not in nd]
    return {"nguoi": "laptrinh1", "tieu_de": "Sửa lỗi kiểm định", "muc_tieu": "Sửa " + ", ".join(ma), "tieu_chi_xong": ["hết lỗi"],
            "pham_vi": ["tinh_toan.py"], "loi_kiem_dinh": ma} if ma else {}
