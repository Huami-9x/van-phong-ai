"""Sao lưu dữ liệu của app và các dự án thành một tệp nén (docs/thiet-ke/BO-SUNG-19-12.md).

Chỉ lấy đúng các thứ có tên dưới đây. Không có key, đăng nhập của AI, mã điện thoại, nhật ký lượt chạy hay code của dự án."""

import json
import os
import re
import shutil
import sqlite3
import tempfile
import time
import zipfile
import zlib
from contextlib import closing
from pathlib import Path

from .du_an import THU_MUC_DU_LIEU, chuan_bi_du_lieu, git
from .tien_ich import doc_json

TEN_THU_MUC = "HM AI Office Backup"
GIU = 10
TEN_TEP = re.compile(r"HM AI Office \d{4}-\d\d-\d\d \d\d-\d\d-\d\d\.zip")
TEN_TRUOC = re.compile(TEN_TEP.pattern.replace("Office ", "Office truoc khoi phuc "))  # app tự lưu ngay trước khi khôi phục
TEP_APP = ("phan-vai.json", "nganh-nghe.json", "kinh-nghiem.json")
DB_PHONG = ("van-phong.db", "van-phong.db-wal", "van-phong.db-shm")
THU_MUC_PHONG = ("anh", "ban-giao", "bo-nho", "kien-thuc", "ky-nang")


def ds_ban(noi: str, mau: re.Pattern = TEN_TEP) -> list[Path]:
    """Các bản app đã tạo, mới nhất trước."""
    return sorted((f for f in (Path(noi) / TEN_THU_MUC).glob("*.zip") if mau.fullmatch(f.name)), reverse=True)


def _them_db(z: zipfile.ZipFile, db: Path, ten: str, tam: Path):
    """Chụp bằng lệnh sao lưu của SQLite: đúng cả khi app đang ghi, không chép tệp đang mở."""
    chup = tam / "chup.db"
    chup.unlink(missing_ok=True)
    with closing(sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True, timeout=10)) as nguon, \
            closing(sqlite3.connect(chup)) as dich:
        nguon.backup(dich)
    z.write(chup, ten)


def tao(noi: str, dl_app: Path, kho: Path, du_an: list[str], sap_khoi_phuc: Path | None = None) -> tuple[Path, list[str]]:
    """Trả về (tệp đã tạo, những thứ không lưu được). Có thứ không lưu được thì không xóa bản cũ nào.

    sap_khoi_phuc: bản sắp được khôi phục, không được ghi đè hay dọn mất."""
    if not Path(noi).is_dir():  # ổ chưa cắm hay thư mục đã xóa: không tự tạo lại ở chỗ khác
        raise OSError("Không thấy thư mục sao lưu. Kiểm tra ổ đĩa hoặc chọn thư mục khác.")
    cha = Path(noi) / TEN_THU_MUC
    cha.mkdir(exist_ok=True)
    mau = "HM AI Office " + ("truoc khoi phuc " if sap_khoi_phuc else "") + "%Y-%m-%d %H-%M-%S.zip"
    while (tep := cha / time.strftime(mau)).exists():  # trùng giây: chờ, không ghi đè bản có sẵn
        time.sleep(0.1)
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
            z.writestr("thong-tin.json", json.dumps({"ban": 1, "luc": time.time(), "du_an": phong, "thieu": hong}, ensure_ascii=False, indent=1))
        os.replace(nhap, tep)
    finally:
        nhap.unlink(missing_ok=True)
    if not hong:
        for cu in [f for f in ds_ban(noi, TEN_TRUOC)[3:] if f != sap_khoi_phuc] if sap_khoi_phuc else ds_ban(noi)[GIU:]:
            cu.unlink(missing_ok=True)
    return tep, hong


# ---------------- khôi phục ----------------
DUOC_CO = re.compile(r"thong-tin\.json|app/(?:cai-dat|phan-vai|nganh-nghe|kinh-nghiem)\.json|app/tro-ly/[^/]+\.(?:md|db)|kho-ky-nang/.+"
                     rf"|du-an/\d+/(?:van-phong\.db|(?:{'|'.join(THU_MUC_PHONG)})/.+)")
DE_RIENG = "truoc-khoi-phuc"  # dữ liệu vừa bị thay nằm ở đây tới lần khôi phục sau


def _mo(tep: Path) -> tuple[zipfile.ZipFile, dict]:
    """Tệp nén nằm ở thư mục ngoài app nên soi hết tên bên trong trước khi bung."""
    try:
        z = zipfile.ZipFile(tep)
    except (OSError, zipfile.BadZipFile) as e:
        raise OSError("Không mở được bản sao này, có thể tệp đã hỏng.") from e
    try:
        for x in z.namelist():
            if not DUOC_CO.fullmatch(x) or "\\" in x or ":" in x or {"", ".", ".."} & set(x.split("/")):
                raise ValueError(x)
        tt = json.loads(z.read("thong-tin.json"))
        if tt["ban"] != 1 or not isinstance(json.loads(z.read("app/cai-dat.json")), dict):
            raise ValueError("phiên bản")
        return z, tt
    except (KeyError, TypeError, ValueError, zipfile.BadZipFile, zlib.error) as e:
        z.close()
        raise OSError("Bản sao này không đúng kiểu của app hoặc đã hỏng.") from e


def _cho_ve(p: dict, hien_co: list[str]) -> str:
    """Thư mục của dự án trên máy này: đúng đường dẫn cũ, không có thì dự án cùng tên đang có trong danh sách."""
    if Path(p["duong_dan"]).is_dir():
        return p["duong_dan"]
    cung_ten = [d for d in hien_co if Path(d).name == p["ten"] and Path(d).is_dir()]
    return cung_ten[0] if len(cung_ten) == 1 else ""


def xem(tep: Path, hien_co: list[str]) -> dict:
    z, tt = _mo(tep)
    z.close()
    return {"du_an": [{"ten": p["ten"], "ve": _cho_ve(p, hien_co)} for p in tt["du_an"]], "thieu": len(tt.get("thieu", []))}


def _chuan_bi_db(moi: Path, du_an: str, cu: Path):
    """Kiểm cơ sở dữ liệu, rồi cho mã việc chạy tiếp từ số lớn nhất từng dùng: nhánh git của việc mới hơn vẫn còn."""
    so = [int(x.name) for x in (cu.parent / "viec").glob("*") if x.name.isdigit()]
    so += [int(x) for x in re.findall(r"vp/viec-(\d+)$", git(du_an, "branch", "--list", "vp/viec-*")[1], re.M)]
    with closing(sqlite3.connect(moi)) as db, db:
        if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise sqlite3.DatabaseError("cơ sở dữ liệu trong bản sao đã hỏng")
        lon = max([*so, db.execute("SELECT COALESCE(MAX(ma), 0) FROM viec").fetchone()[0]])
        db.execute("DELETE FROM sqlite_sequence WHERE name='viec'")
        db.execute("INSERT INTO sqlite_sequence (name, seq) VALUES ('viec', ?)", (lon,))
        db.execute("INSERT OR REPLACE INTO cai_dat_du_an VALUES ('vua_khoi_phuc', 'true')")  # p_viec.don_khi_mo tạm dừng nhóm


def khoi_phuc(tep: Path, dl_app: Path, kho: Path, hien_co: list[str]) -> tuple[dict, list[str], list[str]]:
    """Trả về (cài đặt trong bản sao, dự án đã khôi phục, dự án bỏ qua). Lỗi giữa chừng thì trả mọi thứ về chỗ cũ.

    Người gọi phải đóng mọi cơ sở dữ liệu trước."""
    z, tt = _mo(tep)
    xong, bo, da_dung = [], [], set()
    cho: list[tuple[Path, Path, list[str]]] = []  # (bản mới, chỗ đặt, các tên phải thay)
    da_doi: list[tuple[Path, Path]] = []          # (từ, tới) để lùi lại
    try:
        with tempfile.TemporaryDirectory() as t:
            ra = Path(t)
            z.extractall(ra)  # tự kiểm CRC từng tệp
            for p in tt["du_an"]:
                ve, moi = _cho_ve(p, hien_co), ra / p["thu_muc"]
                if not ve or os.path.normcase(ve) in da_dung or not (moi / "van-phong.db").is_file():
                    bo.append(p["ten"])
                    continue
                da_dung.add(os.path.normcase(ve))
                dl = chuan_bi_du_lieu(ve)
                _chuan_bi_db(moi / "van-phong.db", ve, dl / "van-phong.db")
                cho.append((moi, dl, [*DB_PHONG, *THU_MUC_PHONG]))
                xong.append(p["ten"])
            tl = dl_app / "tro-ly"
            (ra / "app" / "tro-ly").mkdir(parents=True, exist_ok=True)
            cho += [(ra / "app", dl_app, list(TEP_APP)),
                    (ra / "app" / "tro-ly", tl, ["tro-ly.db", "tro-ly.db-wal", "tro-ly.db-shm", *{f.name for d in (tl, ra / "app" / "tro-ly") for f in d.glob("*.md")}])]
            # chép hết sang cạnh chỗ đặt trước (có thể khác ổ đĩa), rồi mới đổi tên cho nhanh
            for moi, dich, ten in cho:
                tam = dich / "khoi-phuc.tam"
                shutil.rmtree(tam, ignore_errors=True)
                tam.mkdir(parents=True)
                for x in ten:
                    if (moi / x).is_dir():
                        shutil.copytree(moi / x, tam / x)
                    elif (moi / x).is_file():
                        shutil.copy2(moi / x, tam / x)
            for _, dich, ten in cho:
                shutil.rmtree(dich / DE_RIENG, ignore_errors=True)
                (dich / DE_RIENG).mkdir(exist_ok=True)
                for x in ten:
                    for tu, toi in ((dich / x, dich / DE_RIENG / x), (dich / "khoi-phuc.tam" / x, dich / x)):
                        if tu.exists():
                            os.replace(tu, toi)
                            da_doi.append((tu, toi))
            for d in (ra / "kho-ky-nang").glob("*"):  # kỹ năng đang có thì giữ: bản trong app có thể mới hơn
                if d.is_dir() and not (kho / d.name).exists():
                    shutil.copytree(d, kho / d.name)
            return json.loads((ra / "app" / "cai-dat.json").read_text("utf-8")), xong, bo
    except (OSError, sqlite3.Error, zipfile.BadZipFile, zlib.error) as e:
        for tu, toi in reversed(da_doi):
            os.replace(toi, tu)
        raise OSError(f"Chưa khôi phục được, dữ liệu đang dùng vẫn như cũ ({e}).") from e
    finally:
        z.close()
        for _, dich, _ in cho:
            shutil.rmtree(dich / "khoi-phuc.tam", ignore_errors=True)
