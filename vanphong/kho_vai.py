"""Vai nào dùng kỹ năng nào trong kho của app (du-lieu/phan-vai.json, chung cho mọi dự án).

Mỗi vai: {"ten", "ky_nang": [...], "da_xem": [kỹ năng đã xét mà không hợp]}. Có sẵn thì chia cho đội không tốn lượt AI."""

import threading
from pathlib import Path

from .kien_thuc import slug
from .tien_ich import doc_json, ghi_json

TRUONG_NHOM, CA_DOI = "truong-nhom", "ca-doi"
CO_SAN = {slug(ten): {"ten": ten, "ky_nang": ky_nang.split(), "da_xem": []} for ten, ky_nang in (  # tên vai khớp nganh_nghe.py
    ("Cả đội", ""),
    ("Trưởng nhóm", "hoi-truoc-lam-sau ra-soat-git-diff soat-ke-hoach-truoc-khi-lam"),
    ("Lập trình", "test-driven-development systematic-debugging"),
    ("Kiểm thử", "exploratory-testing test-planning systematic-debugging so-tai-lieu-voi-code"),
    ("Thiết kế giao diện", "ba-huong-giao-dien man-hinh-app frontend-design better-accessibility"),
    ("Thiết kế", "ba-huong-giao-dien man-hinh-app frontend-design better-accessibility"),
    ("Biên tập ý tưởng", "content-pillars content-calendar"),
    ("Biên kịch", "short-form-video-script scripting-and-storyboarding"),
    ("Chỉ đạo hình ảnh", "thumbnail-design scripting-and-storyboarding"),
    ("Nghiên cứu từ khóa", "content-strategy"),
    ("Biên tập nội dung SEO", "copywriting content-strategy"),
    ("Chuyên viên SEO kỹ thuật", "seo-audit"),
    ("Phân tích số liệu", "explore-data data-visualization validate-data"),
    ("Chuyên viên chiến lược marketing", "content-strategy content-pillars"),
    ("Copywriter", "copywriting"),
    ("Chuyên viên quảng cáo", "copywriting"),
    ("Phân tích hiệu quả", "explore-data data-visualization validate-data"),
    ("Chuyên viên sản phẩm", "copywriting"),
    ("Chăm sóc khách hàng", "draft-response"),
    ("Thu thập dữ liệu", "explore-data"),
    ("Phân tích dữ liệu", "explore-data data-visualization validate-data"),
    ("Viết báo cáo", "data-visualization validate-data"),
)}
_KHOA = threading.Lock()


def ds(tep: Path) -> dict:
    return {**CO_SAN, **(doc_json(tep, {}) or {})}


def khoa(t: dict) -> str:
    return TRUONG_NHOM if t["la_truong_nhom"] else slug(t["vai"] or "", "")


def cua(tep: Path, k: str) -> list[str]:
    return ds(tep).get(k, {}).get("ky_nang", [])


def gan(tep: Path, k: str, ten_vai: str, ky_nang: str, co: bool = True):
    """Gắn hoặc gỡ một kỹ năng. Gỡ rồi thì coi như đã xét, AI không tự gắn lại."""
    with _KHOA:
        d = ds(tep)
        v = d.get(k) or {"ten": ten_vai[:40], "ky_nang": [], "da_xem": []}
        d[k] = {"ten": v["ten"], "ky_nang": [x for x in v["ky_nang"] if x != ky_nang] + [ky_nang] * co,
                "da_xem": [x for x in v["da_xem"] if x != ky_nang] + [ky_nang] * (not co)}
        ghi_json(tep, d)


def quen(tep: Path, k: str):
    with _KHOA:
        d = ds(tep)
        if k not in CO_SAN and d.pop(k, None):
            ghi_json(tep, d)


def can_xet(tep: Path, k: str, kho: list[str]) -> list[str]:
    """Kỹ năng còn phải nhờ AI xem có hợp vai này không. Vai mới: cả kho, trừ phần riêng của trưởng nhóm.
    Vai đã biết: chỉ kỹ năng mới chưa gắn cho ai."""
    d = ds(tep)
    v, kq = d.get(k), []
    for ten in kho:
        cac_vai = {x for x, y in d.items() if ten in y["ky_nang"]}
        if cac_vai & {k, CA_DOI} or cac_vai == {TRUONG_NHOM} or v and (cac_vai or ten in v["da_xem"]):
            continue
        kq.append(ten)
    return kq


def nho(tep: Path, k: str, ten_vai: str, xet: list[str], chon: list[str]):
    with _KHOA:
        d = ds(tep)
        v = d.get(k) or {"ten": ten_vai[:40], "ky_nang": [], "da_xem": []}
        d[k] = {"ten": v["ten"], "ky_nang": list(dict.fromkeys(v["ky_nang"] + chon)),
                "da_xem": list(dict.fromkeys(v["da_xem"] + [x for x in xet if x not in chon]))}
        ghi_json(tep, d)
