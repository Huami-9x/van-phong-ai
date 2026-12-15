"""Giới hạn số lượt gọi mỗi AI trong 60 phút trượt. Lưu ra file để khởi động lại không mất."""

import json
import threading
import time
from pathlib import Path

CUA_SO_GIAY = 3600


class GioiHanLuotGoi:
    def __init__(self, han_muc: dict | None, file_luu: str | None = None, dong_ho=time.time):
        self._han_muc = {}
        self.cap_nhat_han_muc(han_muc)
        self._file = Path(file_luu) if file_luu else None
        self._dong_ho = dong_ho
        self._lock = threading.Lock()
        self._moc: dict[str, list[float]] = {}
        self._doc()

    def cap_nhat_han_muc(self, han_muc: dict | None):
        self._han_muc = {str(k).lower(): int(v) for k, v in (han_muc or {}).items()
                         if isinstance(v, (int, float)) and int(v) > 0}

    def _doc(self):
        if not self._file or not self._file.exists():
            return
        try:
            raw = json.loads(self._file.read_text("utf-8"))
            self._moc = {k: [float(t) for t in v] for k, v in raw.items()}
        except (ValueError, AttributeError, TypeError):
            self._moc = {}

    def _ghi(self):
        if not self._file:
            return
        try:
            self._file.parent.mkdir(parents=True, exist_ok=True)
            self._file.write_text(json.dumps(self._moc), "utf-8")
        except OSError:
            pass

    def _don_dep(self, ai: str, bay_gio: float) -> list[float]:
        ds = [t for t in self._moc.get(ai, []) if bay_gio - t < CUA_SO_GIAY]
        self._moc[ai] = ds
        return ds

    def cho_phep(self, ai: str) -> tuple[bool, int]:
        """Ghi nhận một lượt nếu còn hạn mức. Trả về (được_phép, số_phút_chờ). Lượt bị chặn không tính."""
        ai = ai.lower()
        if ai not in self._han_muc:
            return True, 0
        with self._lock:
            bay_gio = self._dong_ho()
            ds = self._don_dep(ai, bay_gio)
            if len(ds) >= self._han_muc[ai]:
                con_lai = ds[0] + CUA_SO_GIAY - bay_gio
                return False, max(int(-(-con_lai // 60)), 1)
            ds.append(bay_gio)
            self._ghi()
            return True, 0

    def da_dung(self, ai: str) -> tuple[int, int]:
        ai = ai.lower()
        with self._lock:
            return len(self._don_dep(ai, self._dong_ho())), self._han_muc.get(ai, 0)
