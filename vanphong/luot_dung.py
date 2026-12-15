"""Lượt còn lại của từng AI và chấm màu (mục 9). Đo theo lượt 5 giờ và lượt tuần, không đo bằng tiền.

Claude: sự kiện rate_limit_event của stream-json. agy: `agy usage` dạng JSON (cần thử).
Nhớ trạng thái mới nhất tới giờ mở lại (lưu ra tệp).
"""

import json
import threading
import time
from datetime import datetime

from .tien_ich import doc_json, ghi_json

CHUA_BIET = {"muc": "xam", "chu": "Chưa có số liệu", "trang_thai": "", "mo_lai": 0, "dung": None, "tinh_tien": False}


def _gio(ts: float) -> str:
    if not ts:
        return ""
    d = datetime.fromtimestamp(ts)
    return d.strftime("%H:%M") if d.date() == datetime.now().date() else d.strftime("%H:%M %d/%m")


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


def tu_su_kien_claude(info: dict) -> dict:
    tt = str(info.get("status") or info.get("rateLimitStatus") or "").lower()
    mo_lai = _so_giay(info.get("resetsAt") or info.get("resets_at") or info.get("resetAt"))
    dung = _phan_tram(info.get("utilization"))
    # Claude 2.1.346: phần trăm nằm trong unifiedWindows (five_hour, seven_day); lấy cửa sổ dùng nhiều nhất (đã thử 15/12/2026)
    ten_cs = {"five_hour": "5 giờ", "seven_day": "tuần"}
    loai_chu = ""
    for k, cs in (info.get("unifiedWindows") or {}).items():
        u = _phan_tram((cs or {}).get("utilization"))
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
            "loai": info.get("rateLimitType", "")}


def _bang_agy(chu: str) -> dict | None:
    """agy 1.5.31 in bảng: "<nhóm model>\t<Weekly|Five Hour> Limit Remaining\t<n>%\t<giờ mở lại>" (đã thử 15/12/2026).
    Lấy dòng còn ít nhất làm mức của agy."""
    import re
    tot = None
    for dong in chu.splitlines():
        m = re.match(r"\s*(.+?)\t(.+?)\t(\d+)%\t?(\S*)", dong)
        if not m:
            continue
        con = int(m.group(3))
        if tot is None or con < tot[0]:
            tot = (con, _so_giay(m.group(4)) if m.group(4) else 0, m.group(1).strip(), m.group(2).strip())
    if tot is None:
        return None
    dung = 100 - tot[0]
    muc = "do" if tot[0] <= 0 else "vang" if tot[0] <= 20 else "xanh"
    gio = _gio(tot[1])
    loai = "tuần" if "week" in tot[3].lower() else "5 giờ" if "five" in tot[3].lower() else tot[3]
    return {"muc": muc, "chu": f"Đã dùng {dung}% lượt {loai}" + (f", mở lại lúc {gio}" if gio else ""),
            "trang_thai": {"do": "rejected", "vang": "allowed_warning"}.get(muc, "allowed"),
            "mo_lai": tot[1], "dung": dung, "tinh_tien": False}


def tu_agy_usage(ra: str) -> dict:
    """Đọc `agy usage` (bảng chữ) hoặc `agy usage --json` (bảng nằm trong trường response)."""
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
        return dict(CHUA_BIET)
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
        return dict(CHUA_BIET)
    dung = tim["dung"]
    muc = "do" if dung >= 100 else "vang" if dung >= 80 else "xanh"
    gio = _gio(tim.get("mo_lai", 0))
    return {"muc": muc, "chu": f"Đã dùng {dung}%" + (f", mở lại lúc {gio}" if gio else ""),
            "trang_thai": {"do": "rejected", "vang": "allowed_warning"}.get(muc, "allowed"),
            "mo_lai": tim.get("mo_lai", 0), "dung": dung, "tinh_tien": False}


def tu_codex(info: dict) -> dict:
    """RateLimitSnapshot của codex app-server: primary, secondary; lấy cửa sổ dùng nhiều nhất."""
    cs = [x for x in (info.get("primary"), info.get("secondary")) if x and x.get("usedPercent") is not None]
    if info.get("limitId") not in (None, "codex") or not cs:
        return dict(CHUA_BIET)
    x = max(cs, key=lambda c: c["usedPercent"])
    dung, phut, mo_lai = int(x["usedPercent"]), x.get("windowDurationMins") or 0, _so_giay(x.get("resetsAt"))
    loai = "tuần" if phut == 10080 else f"{phut // 1440} ngày" if phut >= 1440 else f"{phut // 60} giờ" if phut else ""
    muc = "do" if dung >= 100 or info.get("rateLimitReachedType") else "vang" if dung >= 80 else "xanh"
    gio = _gio(mo_lai)
    return {"muc": muc, "chu": f"Đã dùng {dung}%" + (f" lượt {loai}" if loai else "") + (f", mở lại lúc {gio}" if gio else ""),
            "trang_thai": {"do": "rejected", "vang": "allowed_warning"}.get(muc, "allowed"),
            "mo_lai": mo_lai, "dung": dung, "tinh_tien": False}


class SoLuot:
    def __init__(self, tep):
        self.tep = tep
        self._k = threading.Lock()
        self.ds: dict[str, dict] = doc_json(tep, {}) or {}

    def lay(self, khoa: str) -> dict:
        d = self.ds.get(khoa)
        if not d:
            return dict(CHUA_BIET)
        if d.get("mo_lai") and d["mo_lai"] < time.time() and d.get("muc") in ("vang", "do"):
            return dict(CHUA_BIET, chu="Đã tới giờ mở lại, chưa có số liệu mới")
        return d

    def dat(self, khoa: str, d: dict):
        with self._k:
            self.ds[khoa] = d
            try:
                ghi_json(self.tep, self.ds)
            except OSError:
                pass

    def bi_chan(self, khoa: str) -> bool:
        """allowed_warning hoặc rejected: dừng mọi lần tự đánh thức."""
        return self.lay(khoa).get("muc") in ("vang", "do")
