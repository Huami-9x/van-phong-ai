"""Sao lưu dữ liệu của app và các dự án thành một tệp nén (docs/thiet-ke/BO-SUNG-19-12.md).

Chỉ lấy đúng các thứ có tên dưới đây. Không có key, đăng nhập của AI, mã điện thoại, nhật ký lượt chạy hay code của dự án."""

import json
import os
import re
import sqlite3
import tempfile
import time
import zipfile
from contextlib import closing
from pathlib import Path

from .du_an import THU_MUC_DU_LIEU
from .tien_ich import doc_json

TEN_THU_MUC = "HM AI Office Backup"
GIU = 10
TEN_TEP = re.compile(r"HM AI Office \d{4}-\d\d-\d\d \d\d-\d\d-\d\d\.zip")
TEP_APP = ("phan-vai.json", "nganh-nghe.json")
THU_MUC_PHONG = ("anh", "ban-giao", "bo-nho", "kien-thuc", "ky-nang")


def ds_ban(noi: str) -> list[Path]:
    """Các bản app đã tạo, mới nhất trước."""
    return sorted((f for f in (Path(noi) / TEN_THU_MUC).glob("*.zip") if TEN_TEP.fullmatch(f.name)), reverse=True)


def _them_db(z: zipfile.ZipFile, db: Path, ten: str, tam: Path):
    """Chụp bằng lệnh sao lưu của SQLite: đúng cả khi app đang ghi, không chép tệp đang mở."""
    chup = tam / "chup.db"
    chup.unlink(missing_ok=True)
    with closing(sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True, timeout=10)) as nguon, \
            closing(sqlite3.connect(chup)) as dich:
        nguon.backup(dich)
    z.write(chup, ten)


def tao(noi: str, dl_app: Path, kho: Path, du_an: list[str]) -> tuple[Path, list[str]]:
    """Trả về (tệp đã tạo, những thứ không lưu được). Có thứ không lưu được thì không xóa bản cũ nào."""
    if not Path(noi).is_dir():  # ổ chưa cắm hay thư mục đã xóa: không tự tạo lại ở chỗ khác
        raise OSError("Không thấy thư mục sao lưu. Kiểm tra ổ đĩa hoặc chọn thư mục khác.")
    cha = Path(noi) / TEN_THU_MUC
    cha.mkdir(exist_ok=True)
    tep = cha / time.strftime("HM AI Office %Y-%m-%d %H-%M-%S.zip")
    nhap = tep.with_suffix(".tam")
    hong: list[str] = []
    try:
        with tempfile.TemporaryDirectory() as t, \
                zipfile.ZipFile(nhap, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as z:
            def them(f: Path, ten: str):
                try:
                    _them_db(z, f, ten, Path(t)) if f.suffix == ".db" else z.writestr(ten, f.read_bytes())
                except (OSError, sqlite3.Error) as e:
                    hong.append(f"{f} ({e})")

            def them_cay(d: Path, ten: str):
                for goc, _, tep_con in os.walk(d):  # không đi theo lối nối ra thư mục khác
                    for x in tep_con:
                        f = Path(goc) / x
                        if not f.is_symlink():
                            them(f, f"{ten}/{f.relative_to(d).as_posix()}")

            cd = doc_json(dl_app / "cai-dat.json", {}) or {}
            cd.pop("dien_thoai", None)
            z.writestr("app/cai-dat.json", json.dumps(cd, ensure_ascii=False, indent=1))
            for ten in TEP_APP:
                if (dl_app / ten).is_file():
                    them(dl_app / ten, f"app/{ten}")
            for f in [*(dl_app / "tro-ly").glob("*.md"), dl_app / "tro-ly" / "tro-ly.db"]:
                if f.is_file():
                    them(f, f"app/tro-ly/{f.name}")
            them_cay(kho, "kho-ky-nang")
            phong = []
            for i, d in enumerate(du_an, 1):
                dl = Path(d) / THU_MUC_DU_LIEU
                if not (dl / "van-phong.db").is_file():
                    continue
                phong.append({"thu_muc": f"du-an/{i}", "ten": Path(d).name, "duong_dan": d})
                them(dl / "van-phong.db", f"du-an/{i}/van-phong.db")
                for x in THU_MUC_PHONG:
                    them_cay(dl / x, f"du-an/{i}/{x}")
            z.writestr("thong-tin.json", json.dumps({"ban": 1, "luc": time.time(), "du_an": phong}, ensure_ascii=False, indent=1))
        os.replace(nhap, tep)
    finally:
        nhap.unlink(missing_ok=True)
    if not hong:
        for cu in ds_ban(noi)[GIU:]:
            cu.unlink(missing_ok=True)
    return tep, hong
