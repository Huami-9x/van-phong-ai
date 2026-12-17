"""Danh sách model của từng AI, hỏi thẳng CLI nên không gửi tin và không tốn lượt (đã thử ngày 16/12/2026)."""

import tempfile
from types import SimpleNamespace

from . import deepseek
from .ket_noi import KetNoiCodex
from .luot_dung import hoi_claude
from .tien_ich import chay_lenh

MUC_NGHI = {"low": "Thấp", "medium": "Vừa", "high": "Cao", "xhigh": "Rất cao", "max": "Tối đa"}

# Mạnh trước, yếu sau (tra ngày 16/12/2026). shortcut: theo chữ trong tên model, AI đổi cách đặt tên thì sửa ở đây.
# Không có Fable: nó đòi mua thêm lượt ngoài gói (đã thử 16/12/2026), app không được tự chuyển sang thứ tốn tiền.
HANG = {"claude": ("opus", "sonnet"), "antigravity": ("carbon", "neon"), "codex": ("astra", "sol", "terra", "luna")}


def _muc(ds) -> list[dict]:
    return [{"ma": m, "ten": ten} for m, ten in MUC_NGHI.items() if m in ds]


def _claude(lenh, env):
    return [{"ma": m["value"], "ten": (m.get("description") or m["displayName"]).split(" · ")[0],
             "muc": _muc(m.get("supportedEffortLevels") or [])}
            for m in hoi_claude(lenh, env, "initialize").get("models") or [] if m["value"] != "default"]


def _agy(lenh, env):
    """`agy models` in "gemini-4-neon-high<tab>Gemini 4 Neon (High)": gom các mức của một model lại."""
    ds: dict[str, dict] = {}
    for dong in chay_lenh(lenh + ["models"], thoi_gian=30)[1].splitlines():
        ma, tab, ten = dong.strip().partition("\t")
        if not tab:
            continue
        goc, _, muc = ma.rpartition("-")
        if muc in MUC_NGHI:
            ds.setdefault(goc, {"ma": goc, "ten": ten.rpartition(" (")[0], "muc": []})["muc"].append(muc)
        else:
            ds[ma] = {"ma": ma, "ten": ten, "muc": []}
    return [{**m, "muc": _muc(m["muc"])} for m in ds.values()]


def _codex(lenh, env):
    nghe = SimpleNamespace(kn_thoat=lambda *a: None, kn_gioi_han=lambda *a: None)
    kn = KetNoiCodex("model", "codex", lenh, tempfile.gettempdir(), "", nghe, env_them=env)
    try:
        kn.mo_may()
        ds = kn._goi("model/list", {}, thoi_gian=30).get("data") or []
    finally:
        kn.dong()
    return [{"ma": m["id"], "ten": m.get("displayName") or m["id"],
             "muc": _muc([x["reasoningEffort"] for x in m.get("supportedReasoningEfforts") or []])} for m in ds if not m.get("hidden")]


def ds_mo_hinh(ai: str, lenh: list[str], env: dict) -> list[dict]:
    """[{ma, ten, muc: các mức suy nghĩ model này nhận}]"""
    return {"claude": _claude, "antigravity": _agy, "codex": _codex, "deepseek": lambda *a: deepseek.DS_MO_HINH}[ai](lenh, env)


def manh_nhat(ai: str, ds: list[dict], mo_hinh: str, muc_nghi: str) -> dict | None:
    """{mo_hinh, muc_nghi} mạnh hơn cho việc sửa mãi chưa hết lỗi, hoặc None. Đang ở model mạnh nhất thì tăng mức suy nghĩ."""
    if ai not in HANG:  # DeepSeek trả tiền theo token: không tự chuyển lên model đắt hơn
        return None
    if "orchestrator" in mo_hinh:  # đã là chế độ cho việc khó, không xếp hạng chung với model thường được
        return None
    # Antigravity: model Claude nằm ở hạn mức riêng, giữ nguyên nhóm đang dùng
    hang = ("opus",) if ai == "antigravity" and mo_hinh and not mo_hinh.startswith("gemini") else HANG[ai]
    if "fable" in mo_hinh:  # người dùng tự chọn Fable: đã là mạnh nhất
        hang = ("fable",)
    m = next((x for h in hang for x in ds if h in x["ma"] and "orchestrator" not in x["ma"]), None) \
        or next((x for x in ds if x["ma"] == mo_hinh), None)
    if not m:
        return None
    thu_tu = list(MUC_NGHI)
    can = thu_tu.index("high")
    if m["ma"] == mo_hinh and muc_nghi:
        can = max(can, thu_tu.index(muc_nghi) + 1)
    co = [x["ma"] for x in m["muc"]]
    moi = {"mo_hinh": m["ma"], "muc_nghi": next((x for x in co if thu_tu.index(x) >= can), co[-1] if co else "")}
    return moi if (moi["mo_hinh"], moi["muc_nghi"]) != (mo_hinh, muc_nghi) else None
