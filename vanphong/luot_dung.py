"""Lượt còn lại của từng AI và chấm màu (mục 9). Đo theo lượt 5 giờ và lượt tuần, không đo bằng tiền.

Claude: sự kiện rate_limit_event của stream-json. agy: `agy usage` dạng JSON (cần thử).
Nhớ trạng thái mới nhất tới giờ mở lại (lưu ra tệp).
"""

import json
import re
import subprocess
import threading
import time
from datetime import datetime

from .tien_ich import KHONG_HIEN_CUA_SO, doc_json, ghi_json
from .tien_trinh import moi_truong

AGY_KHAC = "antigravity:claude-gpt"
NHOM_AGY = {"antigravity": "(Gemini)", AGY_KHAC: "(Claude, GPT)"}
CHUA_BIET = {"muc": "xam", "chu": "Chưa có số liệu", "trang_thai": "", "mo_lai": 0, "dung": None, "tinh_tien": False}


def _gio(ts: float) -> str:
    if not ts:
        return ""
    d = datetime.fromtimestamp(ts)
    return d.strftime("%H:%M") if d.date() == datetime.now().date() else d.strftime("%H:%M %d/%m")


def _gio_thu(ts: float) -> str:
    """Như _gio nhưng trong vòng 7 ngày thì ghi thứ, ví dụ "01:40 Thứ 4"."""
    d = datetime.fromtimestamp(ts)
    if not ts or d.date() == datetime.now().date() or not 0 < ts - time.time() < 7 * 86400:
        return _gio(ts)
    return d.strftime("%H:%M ") + ("Chủ nhật" if d.weekday() == 6 else f"Thứ {d.weekday() + 2}")


def _dai(ten: str) -> int:
    """Độ dài cửa sổ tính bằng giây, theo tên do app đặt. Tên lạ thì 0."""
    m = re.fullmatch(r"(\d+) (giờ|ngày)", ten)
    return 7 * 86400 if ten == "tuần" else int(m.group(1)) * (3600 if m.group(2) == "giờ" else 86400) if m else 0


def _so_giay(v) -> float:
    try:
        v = float(v)
    except (TypeError, ValueError):
        if isinstance(v, str):
            try:
                return datetime.fromisoformat(v.replace("Z", "+00:00")).timestamp()
            except ValueError:
                return 0
        return 0
    return v / 1000 if v > 1e12 else v


def _phan_tram(v) -> int | None:
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return round(v * 100) if v <= 1 else round(v)


def _cua_so(ten: str, dung: int, mo_lai: float) -> dict:
    return {"ten": ten, "dung": dung, "mo_lai": mo_lai}


def cua_so_hien(d: dict) -> list[dict]:
    """Các cửa sổ hạn mức cho giao diện, 5 giờ đứng trước. Đã qua giờ mở lại thì dung = None (số cũ không còn đúng)."""
    ds = d.get("cua_so")
    if not ds and d.get("dung") is not None:  # số lưu từ bản cũ chỉ có một cửa sổ, tên nằm trong câu chữ
        m = re.search(r"lượt ([^,]+)", d.get("chu", ""))
        ds = [_cua_so(m.group(1) if m else "hạn mức", d["dung"], d.get("mo_lai") or 0)]
    return [{"ten": c["ten"], "gio": _gio_thu(c["mo_lai"]), "mo_lai": c["mo_lai"], "dai": _dai(c["ten"]),
             "dung": None if c["mo_lai"] and c["mo_lai"] < time.time() else c["dung"]}
            for c in sorted(ds or [], key=lambda c: c["ten"] != "5 giờ")]


def tu_su_kien_claude(info: dict) -> dict:
    tt = str(info.get("status") or info.get("rateLimitStatus") or "").lower()
    mo_lai = _so_giay(info.get("resetsAt") or info.get("resets_at") or info.get("resetAt"))
    dung = _phan_tram(info.get("utilization"))
    # Claude 2.1.346: phần trăm nằm trong unifiedWindows (five_hour, seven_day); lấy cửa sổ dùng nhiều nhất (đã thử 15/12/2026)
    ten_cs = {"five_hour": "5 giờ", "seven_day": "tuần"}
    loai_chu, cua_so = "", []
    for k, cs in (info.get("unifiedWindows") or {}).items():
        u = _phan_tram((cs or {}).get("utilization"))
        if u is not None:
            cua_so.append(_cua_so(ten_cs.get(k, k), u, _so_giay(cs.get("resetsAt"))))
        if u is not None and (dung is None or u > dung):
            dung, loai_chu = u, ten_cs.get(k, k)
            mo_lai = _so_giay(cs.get("resetsAt")) or mo_lai
            tt_cs = str(cs.get("status") or "").lower()
            if tt_cs in ("allowed_warning", "rejected") and tt == "allowed":
                tt = tt_cs
    tinh_tien = bool(info.get("isUsingOverage")) or (tt == "rejected" and str(info.get("overageStatus", "")).lower() == "allowed")
    muc = {"allowed": "xanh", "allowed_warning": "vang", "rejected": "do"}.get(tt, "xam")
    if muc == "xam":
        return dict(CHUA_BIET)
    gio = _gio(mo_lai)
    if muc == "do":
        chu = "Đã hết lượt" + (f", mở lại lúc {gio}" if gio else "")
    elif dung is not None:
        chu = f"Đã dùng {dung}%" + (f" lượt {loai_chu}" if loai_chu else "") + (f", mở lại lúc {gio}" if gio else "")
    else:
        chu = ("Sắp hết lượt" if muc == "vang" else "Còn thoải mái") + (f", mở lại lúc {gio}" if gio and muc == "vang" else "")
    return {"muc": muc, "chu": chu, "trang_thai": tt, "mo_lai": mo_lai, "dung": dung, "tinh_tien": tinh_tien,
            "loai": info.get("rateLimitType", ""), "cua_so": cua_so}


def hoi_claude(lenh: list[str], env: dict, hoi: str = "get_usage") -> dict:
    """Hỏi Claude Code số hạn mức (get_usage) hay danh sách model (initialize), không gửi tin nào nên không tốn lượt. Đã thử với 2.1.346 ngày 16/12/2026."""
    try:
        kq = subprocess.run(
            lenh + ["-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
                    "--setting-sources", "", "--strict-mcp-config", "--tools", ""],
            input=json.dumps({"type": "control_request", "request_id": "hoi", "request": {"subtype": hoi}}) + "\n",
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20,
            env=moi_truong("claude", env), creationflags=KHONG_HIEN_CUA_SO)
    except (OSError, subprocess.TimeoutExpired):
        return {}
    for dong in kq.stdout.splitlines():
        try:
            d = json.loads(dong)
        except ValueError:
            continue
        if d.get("type") == "control_response":
            return (d.get("response") or {}).get("response") or {}
    return {}


def tu_claude_usage(d: dict, cu: dict) -> dict:
    """Trả lời get_usage -> số hạn mức. Màu vàng giữ theo sự kiện gần nhất, để hỏi lại số không làm thẻ bật tắt."""
    # utilization được làm tròn lên (99,1 thành 100): lấy số chính xác, kẻo tưởng đã hết lượt mà đổi AI sớm
    cs = {k: {"utilization": (v.get("utilization_precise") or v["utilization"]) / 100, "resetsAt": round(_so_giay(v.get("resets_at")))}
          for k, v in (d.get("rate_limits") or {}).items()
          if k in ("five_hour", "seven_day") and v and v.get("utilization") is not None}
    if not cs:
        return dict(CHUA_BIET)
    cao = max(v["utilization"] for v in cs.values())
    truoc = cu.get("trang_thai")
    tt = "rejected" if cao >= 1 else truoc if truoc in ("allowed", "allowed_warning") and cao < .9 else \
        "allowed_warning" if cao >= .8 else "allowed"
    kq = tu_su_kien_claude({"status": tt, "unifiedWindows": cs})
    return {**kq, "goi": str(d.get("subscription_type") or "").capitalize(), "tinh_tien": bool(cu.get("tinh_tien"))}


def _bang_agy(chu: str) -> dict[str, dict]:
    """agy 1.5.31 in bảng: "<nhóm model>\t<Weekly|Five Hour> Limit Remaining\t<n>%\t<giờ mở lại>" (đã thử 15/12/2026).
    Mỗi nhóm model một hạn mức, mức của nhóm lấy theo dòng còn ít nhất."""
    nhom: dict[str, list] = {}
    for dong in chu.splitlines():
        m = re.match(r"\s*(.+?)\t(.+?)\t(\d+)%\t?(\S*)", dong)
        if not m:
            continue
        con, mo_lai, loai = int(m.group(3)), _so_giay(m.group(4)) if m.group(4) else 0, m.group(2).strip()
        loai = "tuần" if "week" in loai.lower() else "5 giờ" if "five" in loai.lower() else loai
        nhom.setdefault("antigravity" if "gemini" in m.group(1).lower() else AGY_KHAC, []).append((con, mo_lai, loai))
    kq = {}
    for khoa, ds in nhom.items():
        con, mo_lai, loai = min(ds)
        muc = "do" if con <= 0 else "vang" if con <= 20 else "xanh"
        gio = _gio(mo_lai)
        kq[khoa] = {"muc": muc, "chu": f"Đã dùng {100 - con}% lượt {loai}" + (f", mở lại lúc {gio}" if gio else ""),
                    "trang_thai": {"do": "rejected", "vang": "allowed_warning"}.get(muc, "allowed"),
                    "mo_lai": mo_lai, "dung": 100 - con, "tinh_tien": False, "goi": NHOM_AGY[khoa],
                    "cua_so": [_cua_so(ten, 100 - c, luc) for c, luc, ten in ds]}
    return kq


def tu_agy_usage(ra: str) -> dict[str, dict]:
    """Khóa hạn mức -> số. Đọc `agy usage` (bảng chữ) hoặc `agy usage --json` (bảng nằm trong trường response)."""
    try:
        d0 = json.loads(ra[ra.find("{"): ra.rfind("}") + 1]) if "{" in ra else None
    except ValueError:
        d0 = None
    bang = _bang_agy(d0["response"] if isinstance(d0, dict) and isinstance(d0.get("response"), str) else ra)
    if bang:
        return bang
    try:
        d = json.loads(ra[ra.find("{"): ra.rfind("}") + 1])
    except ValueError:
        return {}
    tim = {}

    def duyet(x):
        if isinstance(x, dict):
            for k, v in x.items():
                kl = k.lower()
                if isinstance(v, (int, float)) and any(t in kl for t in ("percent", "utilization", "usedfraction")):
                    tim.setdefault("dung", _phan_tram(v))
                elif any(t in kl for t in ("reset", "renew")) and not isinstance(v, (dict, list)):
                    tim.setdefault("mo_lai", _so_giay(v))
                else:
                    duyet(v)
        elif isinstance(x, list):
            for v in x:
                duyet(v)
    duyet(d)
    if tim.get("dung") is None:
        return {}
    dung = tim["dung"]
    muc = "do" if dung >= 100 else "vang" if dung >= 80 else "xanh"
    gio = _gio(tim.get("mo_lai", 0))
    return {"antigravity": {"muc": muc, "chu": f"Đã dùng {dung}%" + (f", mở lại lúc {gio}" if gio else ""),
                            "trang_thai": {"do": "rejected", "vang": "allowed_warning"}.get(muc, "allowed"),
                            "mo_lai": tim.get("mo_lai", 0), "dung": dung, "tinh_tien": False}}


def _ten_cua_so(phut: int) -> str:
    return "tuần" if phut == 10080 else f"{phut // 1440} ngày" if phut >= 1440 else f"{phut // 60} giờ" if phut else ""


def tu_codex(info: dict) -> dict:
    """RateLimitSnapshot của codex app-server: primary, secondary; lấy cửa sổ dùng nhiều nhất."""
    cs = [x for x in (info.get("primary"), info.get("secondary")) if x and x.get("usedPercent") is not None]
    if info.get("limitId") not in (None, "codex") or not cs:
        return dict(CHUA_BIET)
    x = max(cs, key=lambda c: c["usedPercent"])
    dung, phut, mo_lai = int(x["usedPercent"]), x.get("windowDurationMins") or 0, _so_giay(x.get("resetsAt"))
    loai = _ten_cua_so(phut)
    muc = "do" if dung >= 100 or info.get("rateLimitReachedType") else "vang" if dung >= 80 else "xanh"
    gio = _gio(mo_lai)
    return {"muc": muc, "chu": f"Đã dùng {dung}%" + (f" lượt {loai}" if loai else "") + (f", mở lại lúc {gio}" if gio else ""),
            "trang_thai": {"do": "rejected", "vang": "allowed_warning"}.get(muc, "allowed"),
            "mo_lai": mo_lai, "dung": dung, "tinh_tien": False, "goi": str(info.get("planType") or "").capitalize(),
            "cua_so": [_cua_so(_ten_cua_so(c.get("windowDurationMins") or 0) or "hạn mức", int(c["usedPercent"]),
                               _so_giay(c.get("resetsAt"))) for c in cs]}


class SoLuot:
    def __init__(self, tep):
        self.tep = tep
        self._k = threading.Lock()
        self.ds: dict[str, dict] = doc_json(tep, {}) or {}

    def lay(self, khoa: str) -> dict:
        d = self.ds.get(khoa)
        if not d:
            return dict(CHUA_BIET)
        if d.get("mo_lai") and d["mo_lai"] < time.time():
            return dict(CHUA_BIET, chu="Đã tới giờ mở lại, chưa có số liệu mới", cua_so=d.get("cua_so"), luc=d.get("luc", 0),
                        goi=d.get("goi", ""))
        if d.get("muc") == "do" and not d.get("mo_lai") and d.get("luc", 0) < time.time() - 5 * 3600:
            return dict(CHUA_BIET)  # AI chỉ báo hết lượt, không báo giờ mở lại: sau 5 giờ thì cho thử lại
        return d

    def dat(self, khoa: str, d: dict):
        with self._k:
            # tên gói chỉ có khi hỏi riêng: giữ lại khi sự kiện thường không kèm
            self.ds[khoa] = {**d, "goi": d.get("goi") or (self.ds.get(khoa) or {}).get("goi", ""), "luc": time.time()}
            try:
                ghi_json(self.tep, self.ds)
            except OSError:
                pass

    def bi_chan(self, khoa: str) -> bool:
        """Hết hẳn lượt. Gần hết (vàng) thì vẫn làm tiếp, chỉ hỏi người dùng có đổi AI không."""
        return self.lay(khoa).get("muc") == "do"
