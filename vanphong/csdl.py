"""SQLite của từng dự án. Cấu trúc nằm trong vanphong/sql/*.sql, chạy theo thứ tự tên tệp."""

import json
import sqlite3
import threading
from pathlib import Path

THU_MUC_SQL = Path(__file__).resolve().parent / "sql"
COT_JSON = {"tieu_chi", "pham_vi", "bi_chan_boi", "tep_doc", "tep_doi", "cong", "ky_nang", "du_lieu", "anh"}


class CSDL:
    def __init__(self, duong: Path, chi_doc: bool = False, thu_muc_sql: Path = THU_MUC_SQL):
        self.duong = Path(duong)
        self._k = threading.RLock()
        if chi_doc:  # xem dự án đang đóng: không tạo tệp, không nâng cấp
            self.cn = sqlite3.connect(self.duong.resolve().as_uri() + "?mode=ro", uri=True, check_same_thread=False,
                                      isolation_level=None, timeout=3)
            self.cn.row_factory = sqlite3.Row
            return
        self.duong.parent.mkdir(parents=True, exist_ok=True)
        self.thu_muc_sql = thu_muc_sql
        self.cn = sqlite3.connect(str(self.duong), check_same_thread=False, isolation_level=None, timeout=10)
        self.cn.row_factory = sqlite3.Row
        self.cn.execute("PRAGMA journal_mode=WAL")
        self.cn.execute("PRAGMA foreign_keys=ON")
        self._nang_cap()

    def _nang_cap(self):
        with self._k:
            self.cn.execute("CREATE TABLE IF NOT EXISTS _phien_ban (ten TEXT PRIMARY KEY)")
            da = {r[0] for r in self.cn.execute("SELECT ten FROM _phien_ban")}
            for f in sorted(self.thu_muc_sql.glob("*.sql")):
                if f.name not in da:
                    self.cn.executescript(f.read_text("utf-8"))
                    self.cn.execute("INSERT INTO _phien_ban VALUES (?)", (f.name,))

    @staticmethod
    def _dong(r) -> dict | None:
        if r is None:
            return None
        d = dict(r)
        for k in COT_JSON & d.keys():
            if isinstance(d[k], str):
                try:
                    d[k] = json.loads(d[k])
                except ValueError:
                    pass
        return d

    def chay(self, sql: str, ts=()) -> sqlite3.Cursor:
        with self._k:
            return self.cn.execute(sql, [json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v for v in ts])

    def mot(self, sql: str, ts=()) -> dict | None:
        with self._k:
            return self._dong(self.chay(sql, ts).fetchone())

    def nhieu(self, sql: str, ts=()) -> list[dict]:
        with self._k:
            return [self._dong(r) for r in self.chay(sql, ts).fetchall()]

    def them(self, bang: str, d: dict) -> int:
        cot = list(d)
        cur = self.chay(f"INSERT INTO {bang} ({','.join(cot)}) VALUES ({','.join('?' * len(cot))})", [d[c] for c in cot])
        return cur.lastrowid

    def sua(self, bang: str, khoa: str, gia_tri, d: dict) -> int:
        cot = list(d)
        cur = self.chay(f"UPDATE {bang} SET {','.join(c + '=?' for c in cot)} WHERE {khoa}=?", [d[c] for c in cot] + [gia_tri])
        return cur.rowcount

    def lay_cd(self, khoa: str, mac_dinh=None):
        r = self.mot("SELECT gia_tri FROM cai_dat_du_an WHERE khoa=?", (khoa,))
        if not r:
            return mac_dinh
        try:
            return json.loads(r["gia_tri"])
        except ValueError:
            return mac_dinh

    def dat_cd(self, khoa: str, gia_tri):
        self.chay("INSERT INTO cai_dat_du_an VALUES (?, ?) ON CONFLICT(khoa) DO UPDATE SET gia_tri=excluded.gia_tri",
                  (khoa, json.dumps(gia_tri, ensure_ascii=False)))

    def dong(self):
        with self._k:
            self.cn.close()
