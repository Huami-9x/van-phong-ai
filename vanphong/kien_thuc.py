"""Bộ nhớ, bài học, bài thử, kỹ năng (mục 10, 10.1, 17).

Trong dự án: <dự án>/.van-phong-ai/
  bo-nho/chung/MUC-LUC.md + tệp      bộ nhớ chung của cả đội
  bo-nho/rieng/<mã>/MUC-LUC.md + tệp sổ tay riêng của từng người
  bo-nho/luu-tru/                    dữ kiện đã bị thay (không xóa)
  kien-thuc/bai-hoc.jsonl            bài học (tầng 1)
  kien-thuc/bai-thu/*.json           bộ bài thử (tầng 2)
  kien-thuc/loi-dan-them.json        phần lời dặn thêm đã duyệt (tầng 2 đề xuất sửa phần này)
  kien-thuc/nang-cap.jsonl           lịch sử các lần tự nâng cấp
  ky-nang/<mã>/<tên>/SKILL.md        kỹ năng mỗi người tự đúc kết (có thể kèm script), chỉ người đó dùng
Kinh nghiệm chung theo vai, mọi dự án dùng: du-lieu/kinh-nghiem.json
Kho kỹ năng của app: <app>/ky-nang/<tên>/SKILL.md (vai nào dùng kỹ năng nào: xem kho_vai.py)
"""

import json
import re
import shutil
import threading
import time
import unicodedata
from pathlib import Path

from .du_an import THU_MUC_DU_LIEU
from .tien_ich import doc_json, ghi_json

GOC_APP = Path(__file__).resolve().parent.parent
KHO_KY_NANG = GOC_APP / "ky-nang"
_KHOA = threading.Lock()


def slug(ten: str, mac_dinh="tep") -> str:
    s = unicodedata.normalize("NFD", ten or "").replace("đ", "d").replace("Đ", "D")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").lower()
    s = re.sub(r"[^a-z0-9._-]+", "-", s).strip("-.")
    return s[:60] or mac_dinh


def thu_muc_dl(du_an: str) -> Path:
    return Path(du_an) / THU_MUC_DU_LIEU


# ---------------- bộ nhớ ----------------
def thu_muc_bo_nho(du_an: str, pham_vi: str, ma_tv: str = "") -> Path:
    goc = thu_muc_dl(du_an) / "bo-nho"
    return goc / "chung" if pham_vi != "rieng" else goc / "rieng" / slug(ma_tv, "rieng")


def _doc_muc_luc(d: Path) -> list[tuple[str, str]]:
    f = d / "MUC-LUC.md"
    kq = []
    if f.exists():
        for dong in f.read_text("utf-8", errors="replace").splitlines():
            m = re.match(r"-\s*([^:]+):\s*(.*)", dong.strip())
            if m:
                kq.append((m.group(1).strip(), m.group(2).strip()))
    return kq


def _ghi_muc_luc(d: Path, ds: list[tuple[str, str]]):
    d.mkdir(parents=True, exist_ok=True)
    (d / "MUC-LUC.md").write_text("".join(f"- {t}: {m}\n" for t, m in ds), "utf-8")


def ghi_bo_nho(du_an: str, pham_vi: str, ma_tv: str, tep: str, mo_ta: str, noi_dung: str, thay_cho: str = "") -> str:
    d = thu_muc_bo_nho(du_an, pham_vi, ma_tv)
    ten = slug(Path(tep).stem) + ".md"
    with _KHOA:
        ds = _doc_muc_luc(d)
        if thay_cho:
            cu = slug(Path(thay_cho).stem) + ".md"
            if (d / cu).exists() and cu != ten:
                luu = thu_muc_dl(du_an) / "bo-nho" / "luu-tru"
                luu.mkdir(parents=True, exist_ok=True)
                shutil.move(str(d / cu), str(luu / f"{time.strftime('%Y%m%d-%H%M%S')}-{cu}"))
            ds = [x for x in ds if x[0] != cu]
        if (d / ten).exists():  # ghi đè: bản cũ cũng chuyển sang lưu trữ
            luu = thu_muc_dl(du_an) / "bo-nho" / "luu-tru"
            luu.mkdir(parents=True, exist_ok=True)
            shutil.copy2(d / ten, luu / f"{time.strftime('%Y%m%d-%H%M%S')}-{ten}")
        d.mkdir(parents=True, exist_ok=True)
        (d / ten).write_text(noi_dung.rstrip() + "\n", "utf-8")
        ds = [x for x in ds if x[0] != ten] + [(ten, " ".join(mo_ta.split())[:200])]
        _ghi_muc_luc(d, ds)
    return ten


def muc_luc_cho_ai(du_an: str, pham_vi: str, ma_tv: str = "") -> str:
    d = thu_muc_bo_nho(du_an, pham_vi, ma_tv)
    ds = _doc_muc_luc(d)
    if not ds:
        return ""
    return f"(thư mục {d})\n" + "\n".join(f"- {t}: {m}" for t, m in ds)


def ds_bo_nho(du_an: str, ds_tv: list[str]) -> list[dict]:
    kq = []
    for pv, ma in [("chung", "")] + [("rieng", m) for m in ds_tv]:
        d = thu_muc_bo_nho(du_an, pv, ma)
        for t, m in _doc_muc_luc(d):
            f = d / t
            kq.append({"pham_vi": pv, "ma_tv": ma, "tep": t, "mo_ta": m,
                       "noi_dung": f.read_text("utf-8", errors="replace") if f.exists() else ""})
    return kq


def xoa_bo_nho(du_an: str, pham_vi: str, ma_tv: str, tep: str):
    """Người dùng bỏ một dữ kiện: chuyển sang lưu trữ, gỡ khỏi mục lục."""
    d = thu_muc_bo_nho(du_an, pham_vi, ma_tv)
    ten = Path(tep).name
    with _KHOA:
        if (d / ten).exists():
            luu = thu_muc_dl(du_an) / "bo-nho" / "luu-tru"
            luu.mkdir(parents=True, exist_ok=True)
            shutil.move(str(d / ten), str(luu / f"{time.strftime('%Y%m%d-%H%M%S')}-{ten}"))
        _ghi_muc_luc(d, [x for x in _doc_muc_luc(d) if x[0] != ten])


# ---------------- bài học (tầng 1) ----------------
def _tep_bai_hoc(du_an: str) -> Path:
    return thu_muc_dl(du_an) / "kien-thuc" / "bai-hoc.jsonl"


def ds_bai_hoc(du_an: str) -> list[dict]:
    f = _tep_bai_hoc(du_an)
    kq = []
    if f.exists():
        for dong in f.read_text("utf-8", errors="replace").splitlines():
            try:
                kq.append(json.loads(dong))
            except ValueError:
                pass
    return kq


def _ghi_ds_bai_hoc(du_an: str, ds: list[dict]):
    f = _tep_bai_hoc(du_an)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("".join(json.dumps(b, ensure_ascii=False) + "\n" for b in ds), "utf-8")


def ghi_bai_hoc(du_an: str, linh_vuc: str, trieu_chung: str, nguyen_nhan: str, quy_tac: str,
                ma_viec: int | None = None, pham_vi: list | None = None, nguon: str = "") -> dict:
    with _KHOA:
        ds = ds_bai_hoc(du_an)
        so = max([int(str(b.get("ma", "L-0"))[2:] or 0) for b in ds if str(b.get("ma", "")).startswith("L-")] + [0]) + 1
        b = {"ma": f"L-{so:03d}", "linh_vuc": (linh_vuc or "").strip(), "trieu_chung": trieu_chung.strip()[:600],
             "nguyen_nhan": (nguyen_nhan or "").strip()[:600], "quy_tac": (quy_tac or "").strip()[:600],
             "ma_viec": ma_viec, "pham_vi": pham_vi or [], "nguon": nguon, "luc": time.strftime("%Y-%m-%dT%H:%M:%S")}
        ds.append(b)
        _ghi_ds_bai_hoc(du_an, ds)
    return b


def sua_bai_hoc(du_an: str, ma: str, thay: dict | None):
    """thay=None: xóa bài học (người dùng tự bấm)."""
    with _KHOA:
        ds = ds_bai_hoc(du_an)
        if thay is None:
            ds = [b for b in ds if b.get("ma") != ma]
        else:
            for b in ds:
                if b.get("ma") == ma:
                    for k in ("linh_vuc", "trieu_chung", "nguyen_nhan", "quy_tac"):
                        if k in thay:
                            b[k] = str(thay[k])[:600]
        _ghi_ds_bai_hoc(du_an, ds)


def _tu(s: str) -> set[str]:
    return {t for t in re.split(r"[^a-z0-9]+", slug(s, "").replace("-", " ").replace(".", " ")) if len(t) > 2}


def chon_bai_hoc(du_an: str, linh_vuc: str, pham_vi: list[str], toi_da: int = 5) -> list[dict]:
    """3–5 bài học khớp lĩnh vực hoặc phạm vi tệp; mới hơn xếp trước khi bằng điểm."""
    ds = [b for b in ds_bai_hoc(du_an) if b.get("quy_tac")]
    tu_lv = _tu(linh_vuc)
    tu_pv = set().union(*[_tu(p) for p in pham_vi]) if pham_vi else set()
    cham = []
    for i, b in enumerate(ds):
        diem = 0
        if linh_vuc and b.get("linh_vuc") and slug(b["linh_vuc"]) == slug(linh_vuc):
            diem += 3
        diem += len(tu_lv & _tu(b.get("linh_vuc", ""))) + len(tu_pv & set().union(*[_tu(p) for p in b.get("pham_vi") or []] or [set()]))
        if diem:
            cham.append((diem, i, b))
    cham.sort(key=lambda x: (-x[0], -x[1]))
    return [b for _, _, b in cham[:toi_da]]


# ---------------- kinh nghiệm chung theo vai (docs/thiet-ke/BO-SUNG-19-12.md, bước 5) ----------------
RIENG_TU = (
    (re.compile(r"""\b[A-Za-z]:[\\/]|\\\\\w|(?:^|[\s"'`(])(?:~|/(?:home|Users|mnt|var|opt))/"""), "đường dẫn trên máy"),
    (re.compile(r"[\w.+-]+@[\w-]+\.\w+"), "email"),
    (re.compile(r"\b(?:sk|pk|ghp|gho|xox[bp]|AKIA|AIza)[-_A-Za-z0-9]{12,}|\b(?=[\w-]*\d)(?=[\w-]*[A-Za-z])[A-Za-z0-9_-]{32,}"), "key hay mã bí mật"),
)


def ds_kinh_nghiem(tep: Path) -> list[dict]:
    return doc_json(tep, []) or []


def _kiem_rieng_tu(chu: str, ten_du_an: list[str]):
    """Bài này theo sang dự án khác nên không được mang chuyện riêng của dự án cũ."""
    for mau, ten in RIENG_TU:
        if mau.search(chu):
            raise ValueError(f"Kinh nghiệm chung không được có {ten}. Viết lại thành quy tắc chung, dự án nào cũng dùng được.")
    for ten in ten_du_an:
        if len(ten) > 3 and re.search(rf"(?<!\w){re.escape(ten)}(?!\w)", chu, re.I):
            raise ValueError(f"Kinh nghiệm chung không được nhắc tên dự án “{ten}”. Viết lại thành quy tắc chung.")


def ghi_kinh_nghiem(tep: Path, vai: str, ten_vai: str, b: dict, nguon: dict, ten_du_an: list[str], thay_cho: str = "") -> dict:
    """b: linh_vuc, trieu_chung, quy_tac. nguon: dự án và việc làm bằng chứng, chỉ cho người dùng xem, không gửi cho AI."""
    b = {k: " ".join(str(b.get(k) or "").split())[:600] for k in ("linh_vuc", "trieu_chung", "quy_tac")}
    if not b["quy_tac"]:
        raise ValueError("Kinh nghiệm chung cần quy_tac.")
    _kiem_rieng_tu("\n".join(b.values()), ten_du_an)
    with _KHOA:
        ds = ds_kinh_nghiem(tep)
        con = [x for x in ds if x["vai"] == vai and not x["thay_boi"]]
        trung = next((x for x in con if x["quy_tac"].lower() == b["quy_tac"].lower()), None)
        if trung:
            raise ValueError(f"Đã có bài này: {trung['ma']}.")
        cu = next((x for x in con if x["ma"] == thay_cho), None)
        if thay_cho and not cu:
            raise ValueError(f"Không có kinh nghiệm chung {thay_cho} của vai {ten_vai}.")
        moi = {"ma": f"C-{max([int(x['ma'][2:]) for x in ds] + [0]) + 1:03d}", "vai": vai, "ten_vai": ten_vai, **b,
               "nguon": nguon, "luc": time.strftime("%Y-%m-%dT%H:%M:%S"), "thay_boi": ""}
        if cu:
            cu["thay_boi"] = moi["ma"]
        ghi_json(tep, [*ds, moi])
    return moi


def sua_kinh_nghiem(tep: Path, ma: str, quy_tac: str | None, ten_du_an: list[str]):
    """quy_tac=None: người dùng tự xóa."""
    if quy_tac is not None:
        quy_tac = " ".join(quy_tac.split())[:600]
        if not quy_tac:
            raise ValueError("Quy tắc đang trống. Muốn bỏ thì bấm Xóa.")
        _kiem_rieng_tu(quy_tac, ten_du_an)
    with _KHOA:
        ds = ds_kinh_nghiem(tep)
        ghi_json(tep, [x for x in ds if x["ma"] != ma] if quy_tac is None else
                 [{**x, "quy_tac": quy_tac} if x["ma"] == ma else x for x in ds])


def chon_kinh_nghiem(tep: Path, vai: set[str], chu_viec: str, toi_da: int = 3) -> list[dict]:
    """Bài của vai này, gần với việc nhất xếp trước; bằng nhau thì lấy bài mới hơn."""
    tu = _tu_dai(chu_viec)
    ds = [(len(tu & _tu_dai(f"{x['linh_vuc']} {x['trieu_chung']} {x['quy_tac']}")), i, x)
          for i, x in enumerate(ds_kinh_nghiem(tep)) if x["vai"] in vai and not x["thay_boi"]]
    return [x for _, _, x in sorted(ds, key=lambda y: (-y[0], -y[1]))[:toi_da]]


def _tu_dai(chu: str) -> set[str]:  # slug cắt ở 60 ký tự nên xét từng từ
    return set().union(*[_tu(x) for x in chu.split()])


# ---------------- bài thử (tầng 2) ----------------
def thu_muc_bai_thu(du_an: str) -> Path:
    return thu_muc_dl(du_an) / "kien-thuc" / "bai-thu"


def ds_bai_thu(du_an: str) -> list[dict]:
    kq = []
    for f in sorted(thu_muc_bai_thu(du_an).glob("*.json")):
        d = doc_json(f, None)
        if isinstance(d, dict) and d.get("muc_tieu") and d.get("lenh_kiem"):
            kq.append(dict(d, tep=f.name))
    return kq


def ghi_bai_thu(du_an: str, d: dict) -> str:
    ten = slug(d.get("ten") or "bai-thu") + ".json"
    ghi_json(thu_muc_bai_thu(du_an) / ten, {"ten": d.get("ten", ""), "muc_tieu": d["muc_tieu"],
                                            "pham_vi": d.get("pham_vi") or [], "lenh_kiem": d["lenh_kiem"],
                                            "tep_mau": d.get("tep_mau") or {}})
    return ten


def xoa_bai_thu(du_an: str, tep: str):
    f = thu_muc_bai_thu(du_an) / Path(tep).name
    if f.exists():
        f.unlink()


# ---------------- lời dặn thêm (tầng 2 sửa phần này) ----------------
def loi_dan_them(du_an: str) -> dict:
    d = doc_json(thu_muc_dl(du_an) / "kien-thuc" / "loi-dan-them.json", {}) or {}
    return {"truong_nhom": str(d.get("truong_nhom", "")), "nhan_vien": str(d.get("nhan_vien", ""))}


def dat_loi_dan_them(du_an: str, d: dict):
    ghi_json(thu_muc_dl(du_an) / "kien-thuc" / "loi-dan-them.json",
             {"truong_nhom": str(d.get("truong_nhom", ""))[:6000], "nhan_vien": str(d.get("nhan_vien", ""))[:6000]})


def ghi_lich_su_nang_cap(du_an: str, d: dict):
    f = thu_muc_dl(du_an) / "kien-thuc" / "nang-cap.jsonl"
    f.parent.mkdir(parents=True, exist_ok=True)
    with open(f, "a", encoding="utf-8") as g:
        g.write(json.dumps(dict(d, luc=time.strftime("%Y-%m-%dT%H:%M:%S")), ensure_ascii=False) + "\n")


def lich_su_nang_cap(du_an: str) -> list[dict]:
    f = thu_muc_dl(du_an) / "kien-thuc" / "nang-cap.jsonl"
    kq = []
    if f.exists():
        for dong in f.read_text("utf-8").splitlines():
            try:
                kq.append(json.loads(dong))
            except ValueError:
                pass
    return kq[-20:]


# ---------------- kho kỹ năng ----------------
def _mo_ta_ky_nang(noi_dung: str) -> str:
    m = re.search(r"^description:[ \t]*(.*(?:\n[ \t]+\S.*)*)", noi_dung, re.M)
    if m:  # mô tả có thể viết nhiều dòng (>- hoặc |) hay nằm trong ngoặc kép
        return re.sub(r"^[>|][+-]?\s+", "", " ".join(m.group(1).split())).strip("\"'")
    for dong in noi_dung.splitlines():
        if dong.strip() and not dong.startswith(("---", "#", "name:")):
            return dong.strip()[:200]
    return ""


def kho_rieng(du_an: str, ma_tv: str) -> Path:
    return thu_muc_dl(du_an) / "ky-nang" / slug(ma_tv, "rieng")


def ds_ky_nang(kho: Path | None = None) -> list[dict]:
    kq = []
    for d in sorted((kho or KHO_KY_NANG).glob("*/SKILL.md")):
        nd = d.read_text("utf-8", errors="replace")
        kq.append({"ten": d.parent.name, "mo_ta": _mo_ta_ky_nang(nd), "noi_dung": nd})
    return kq


def muc_luc_ky_nang(ds_ten: list[str]) -> str:
    return "\n".join(f"- {k['ten']}: {k['mo_ta'][:200]}" for k in ds_ky_nang() if k["ten"] in ds_ten)


def doc_ky_nang(ten: str, tep: str = "") -> str:
    """SKILL.md (kèm danh sách tệp phụ), hoặc một tệp phụ trong thư mục của kỹ năng đó."""
    d = (KHO_KY_NANG / slug(ten)).resolve()
    f = (d / (tep or "SKILL.md")).resolve()
    if not f.is_relative_to(d) or not f.is_file():
        return ""
    nd = f.read_text("utf-8", errors="replace")
    phu = [] if tep else [x.relative_to(d).as_posix() for x in sorted(d.rglob("*")) if x.is_file() and x != f]
    return nd + ("\n\nTệp kèm theo (thêm tham số tep để mở): " + ", ".join(phu[:40]) if phu else "")


def luu_ky_nang(ten: str, mo_ta: str, noi_dung: str, kho: Path | None = None) -> str:
    s = slug(ten, "ky-nang")
    d = (kho or KHO_KY_NANG) / s
    d.mkdir(parents=True, exist_ok=True)
    if not noi_dung.lstrip().startswith("---"):
        noi_dung = f"---\nname: {s}\ndescription: {' '.join(mo_ta.split())}\n---\n\n{noi_dung.strip()}\n"
    (d / "SKILL.md").write_text(noi_dung, "utf-8")
    return s


TEN_SCRIPT = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9_.-]{0,59}\.(?:py|js|mjs|cjs|ps1|bat|cmd|sh)")  # các đuôi mà xet_lenh đọc được trước khi duyệt


def kiem_script(tep) -> dict[str, str]:
    if not isinstance(tep, dict) or len(tep) > 5 or not all(isinstance(nd, str) and nd.strip() for nd in tep.values()):
        raise ValueError("tep là {tên script: nội dung}, tối đa 5 script, không để trống.")
    for ten in tep:
        if not TEN_SCRIPT.fullmatch(ten):
            raise ValueError(f"Tên script “{ten}” không hợp lệ: không dấu, không kèm thư mục, đuôi py, js, mjs, cjs, ps1, bat, cmd hoặc sh.")
    if sum(map(len, tep.values())) > 40000:
        raise ValueError("Script dài quá 40.000 chữ cái.")
    return tep


def luu_script(thu_muc: Path, tep: dict[str, str]):
    for ten, nd in tep.items():
        duoi = ten.rsplit(".", 1)[1].lower()
        # PowerShell 5.1 cần BOM mới đọc đúng tiếng Việt; cmd cần CRLF, bash cần LF
        (thu_muc / ten).write_text(nd.replace("\r\n", "\n"), "utf-8-sig" if duoi == "ps1" else "utf-8",
                                   newline="\r\n" if duoi in ("ps1", "bat", "cmd") else "\n")


def ds_script(thu_muc: Path) -> list[Path]:
    return sorted(f for f in thu_muc.glob("*") if TEN_SCRIPT.fullmatch(f.name))


def muc_luc_ky_nang_rieng(du_an: str, ma_tv: str) -> str:
    kho = kho_rieng(du_an, ma_tv)
    ds = ds_ky_nang(kho)
    return f"(mở tệp {kho}\\<tên>\\SKILL.md)\n" + "\n".join(
        f"- {k['ten']}: {k['mo_ta'][:200]}" + "".join(f"\n  script: {f}" for f in ds_script(kho / k["ten"])) for k in ds) if ds else ""


def xoa_ky_nang_rieng(du_an: str, ma_tv: str, ten: str):
    """Chuyển sang lưu trữ, không xóa hẳn."""
    d = kho_rieng(du_an, ma_tv) / slug(ten, "ky-nang")
    if d.is_dir():
        luu = thu_muc_dl(du_an) / "bo-nho" / "luu-tru"
        luu.mkdir(parents=True, exist_ok=True)
        shutil.move(str(d), str(luu / f"{time.strftime('%Y%m%d-%H%M%S')}-{d.name}"))


def them_ky_nang_tu_thu_muc(duong: str) -> str:
    p = Path((duong or "").strip().strip('"'))
    if not (p / "SKILL.md").is_file():
        raise ValueError("Thư mục này không có tệp SKILL.md.")
    s = slug(p.name, "ky-nang")
    dich = KHO_KY_NANG / s
    if dich.exists():
        raise ValueError(f"Kho đã có kỹ năng tên {s}.")
    shutil.copytree(p, dich, ignore=shutil.ignore_patterns(".git", "__pycache__", "node_modules"))
    return s
