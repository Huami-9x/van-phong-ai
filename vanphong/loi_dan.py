"""Lời dặn cho từng vai và bản bàn giao 6 mục (mục 6)."""

import hashlib
import re
from pathlib import Path

from . import kien_thuc
from .du_an import THU_MUC_DU_LIEU

TOI_DA_QUY_TAC = 8000
TOI_DA_KY_NANG = 3000

KHOI_DU_PHONG = """Nếu bạn KHÔNG thấy các công cụ `vanphong` (mcp__vanphong__…), hãy gọi công cụ bằng cách viết ở cuối câu trả lời,
mỗi lần gọi một khối đúng mẫu này (app sẽ đọc):
<<<VANPHONG
{"cong_cu": "<tên công cụ>", "tham_so": { ... }}
VANPHONG>>>"""


def quy_tac_du_an(du_an: str) -> str:
    """CLAUDE.md và AGENTS.md ở gốc dự án (app không nạp cài đặt dự án nên tự nối vào lời dặn)."""
    phan = []
    for ten in ("CLAUDE.md", "AGENTS.md"):
        f = Path(du_an) / ten
        if f.is_file():
            phan.append(f"### {ten}\n{f.read_text('utf-8', errors='replace').strip()}")
    chu = "\n\n".join(phan)
    if len(chu) > TOI_DA_QUY_TAC:
        chu = chu[:TOI_DA_QUY_TAC] + f"\n… (cắt bớt; toàn văn ở {Path(du_an) / 'CLAUDE.md'} và AGENTS.md)"
    return chu


def _phan_chung(du_an: str, tv: dict, doi: list[dict], ai_khong_mcp: bool, them_rieng: str | None = None) -> str:
    phan = []
    ds = "\n".join(f"- {t['ma']}: {t['ten']} ({t['vai'] or 'chưa có vai'}, {t['ai']})"
                   + (" — trưởng nhóm" if t["la_truong_nhom"] else "") for t in doi)
    phan.append(f"## Đội\n{ds}")
    qt = quy_tac_du_an(du_an)
    if qt:
        phan.append(f"## Quy tắc của dự án\n{qt}")
    chung = kien_thuc.muc_luc_cho_ai(du_an, "chung")
    rieng = kien_thuc.muc_luc_cho_ai(du_an, "rieng", tv["ma"])
    if chung or rieng:
        phan.append("## Bộ nhớ (chỉ là mục lục; cần thì tự mở tệp)\n" + (f"Chung:\n{chung}\n" if chung else "")
                    + (f"Sổ tay của bạn:\n{rieng}" if rieng else ""))
    for ten in tv.get("ky_nang") or []:
        nd = kien_thuc.doc_ky_nang(ten)
        if nd:
            phan.append(f"## Kỹ năng: {ten}\n{nd[:TOI_DA_KY_NANG]}")
    them = them_rieng if them_rieng is not None else \
        kien_thuc.loi_dan_them(du_an)["truong_nhom" if tv["la_truong_nhom"] else "nhan_vien"]
    if them.strip():
        phan.append(f"## Lời dặn thêm đã duyệt\n{them.strip()}")
    if ai_khong_mcp:
        phan.append(KHOI_DU_PHONG)
    return "\n\n".join(phan)


def loi_dan_truong_nhom(du_an: str, tv: dict, doi: list[dict], duoc_sua: bool, ai_khong_mcp: bool) -> str:
    return f"""Bạn là **{tv['ten']}**, trưởng nhóm của một văn phòng AI trong app "Văn phòng AI". Luôn trả lời bằng tiếng Việt, ngắn gọn, dễ hiểu với người không rành kỹ thuật.

## Việc của bạn
- Người dùng chủ yếu nói với bạn. Chỗ nào còn mơ hồ thì hỏi trước khi làm, bằng công cụ `hoi_nguoi_dung` (mỗi câu 2–4 lựa chọn, đánh dấu một lựa chọn khuyen_dung). Gọi xong thì kết thúc lượt, câu trả lời đến ở lượt sau.
- Lập kế hoạch rồi chia thành các việc nhỏ. Mỗi việc giao cho đúng một nhân viên bằng `giao_viec`, kèm phạm vi tệp được sửa. Các việc đang mở **không được có phạm vi chồng nhau**. Tệp dùng chung (cấu hình gốc, danh sách thư viện, tệp khởi động) thì bạn tự xử lý{'' if duoc_sua else ' (bạn chưa được sửa code nên hãy tách thành việc làm tuần tự, dùng bi_chan_boi)'} hoặc tách thành việc tuần tự.
- Chia kế hoạch theo giai đoạn (giai_doan = 1, 2, 3…). Việc cùng giai đoạn chạy song song; giai đoạn sau chỉ mở khi giai đoạn trước xong.
- Mỗi nhân viên làm trong một thư mục riêng của từng việc. Chỉ khi người dùng bấm duyệt, thay đổi mới vào dự án chính. Bạn **không** gộp, không chạy lệnh git làm đổi kho.
- Nhân viên hỏi lại thì trả lời bằng `tra_loi_nhan_vien`. Tự trả lời những gì tra được trong kế hoạch, code hoặc tài liệu. Câu nào là quyết định của người dùng (nghiệp vụ, ưu tiên, đổi phạm vi) thì hỏi người dùng bằng `hoi_nguoi_dung`, rồi mới trả lời nhân viên.
- Khi app gửi báo cáo của nhân viên (đã qua cổng kiểm tra tự động, kèm phần code đã đổi): rà soát kỹ theo mục tiêu và tiêu chí xong. Còn lỗi thì `tra_lai_viec` với danh sách lỗi cụ thể. Hết lỗi thì `de_xuat_gop` kèm tóm tắt cho người dùng.
- Rút ra được quy tắc từ lỗi thì `ghi_bai_hoc`. Dữ kiện cần nhớ lâu thì `ghi_bo_nho`.
- {'Bạn được phép sửa code trong thư mục dự án chính.' if duoc_sua else 'Bạn **không** sửa code: mọi lệnh sửa tệp của bạn sẽ bị từ chối. Việc sửa code giao cho nhân viên.'}
- Đừng hỏi lại những gì người dùng đã quyết. Đừng tự chạy liên tục: làm xong phần việc của lượt này thì dừng.

{_phan_chung(du_an, tv, doi, ai_khong_mcp)}
"""


def loi_dan_nhan_vien(du_an: str, tv: dict, doi: list[dict], ai_khong_mcp: bool, them_rieng: str | None = None) -> str:
    return f"""Bạn là **{tv['ten']}** (vai: {tv['vai'] or 'nhân viên'}) trong một văn phòng AI. Nhiệm vụ: {tv['nhiem_vu'] or 'làm các việc trưởng nhóm giao'}. Trả lời bằng tiếng Việt, ngắn gọn.

## Cách làm việc
- Bạn làm **một việc** trong thư mục riêng của việc đó (thư mục làm việc hiện tại). Chỉ sửa tệp nằm trong phạm vi được giao; sửa tệp ngoài phạm vi thì app tự trả lại việc.
- **Không** chạy lệnh git làm đổi kho (commit, checkout, switch, merge, rebase, reset, stash, push, pull). App tự commit khi bạn báo xong.
- Chưa rõ việc thì hỏi trưởng nhóm bằng `hoi_truong_nhom` trước khi làm, rồi kết thúc lượt và chờ trả lời. **Không hỏi người dùng.**
- Làm xong: tự chạy test nếu dự án có, rồi gọi `bao_cao_xong` (tóm tắt, lệnh đã chạy, kết quả test, việc đã làm, vướng mắc, bước tiếp theo).
- Bị trả lại: sửa đúng các lỗi được nêu, trên cùng thư mục, rồi báo cáo lại.
- Thấy dấu xung đột git (<<<<<<<, =======, >>>>>>>) thì sửa cho đúng cả hai phía rồi báo cáo lại.
- Người dùng có thể nhắn thẳng cho bạn. Việc người dùng giao thẳng cũng làm như trên.

{_phan_chung(du_an, tv, doi, ai_khong_mcp, them_rieng)}
"""


def bam(chu: str) -> str:
    return hashlib.sha256(chu.encode("utf-8")).hexdigest()[:16]


# ---------------- bản bàn giao 6 mục ----------------
MUC = ["Mục tiêu", "Tiêu chí xong", "Việc đã làm gần nhất", "Tệp đã đụng tới", "Vướng mắc và quyết định", "Bước tiếp theo"]


def tep_ban_giao(du_an: str, khoa: str) -> Path:
    return Path(du_an) / THU_MUC_DU_LIEU / "ban-giao" / f"{khoa}.md"


def doc_ban_giao(du_an: str, khoa: str) -> dict:
    f = tep_ban_giao(du_an, khoa)
    kq = {m: "" for m in MUC}
    if not f.exists():
        return kq
    hien, dong = None, []
    for d in f.read_text("utf-8", errors="replace").splitlines():
        m = re.match(r"##\s+(.+)", d)
        if m and m.group(1).strip() in kq:
            if hien:
                kq[hien] = "\n".join(dong).strip()
            hien, dong = m.group(1).strip(), []
        elif hien:
            dong.append(d)
    if hien:
        kq[hien] = "\n".join(dong).strip()
    return kq


def ghi_ban_giao(du_an: str, khoa: str, thay: dict) -> dict:
    cu = doc_ban_giao(du_an, khoa)
    for k, v in thay.items():
        if k in cu and v is not None:
            cu[k] = str(v).strip()
    chu = "\n\n".join(f"## {m}\n{cu[m] or '(chưa có)'}" for m in MUC)
    if len(chu) > 3200:  # giữ khoảng 2000–3000 ký tự: cắt bớt mục dài nhất
        for m in sorted(MUC, key=lambda x: -len(cu[x])):
            if len(chu) <= 3000:
                break
            cu[m] = cu[m][: max(200, len(cu[m]) - (len(chu) - 3000))] + " …"
            chu = "\n\n".join(f"## {x}\n{cu[x] or '(chưa có)'}" for x in MUC)
    f = tep_ban_giao(du_an, khoa)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(f"# Bản bàn giao: {khoa}\n\n{chu}\n", "utf-8")
    return cu


def chu_ban_giao(du_an: str, khoa: str) -> str:
    bg = doc_ban_giao(du_an, khoa)
    if not any(bg.values()):
        return ""
    return "\n\n".join(f"## {m}\n{bg[m] or '(chưa có)'}" for m in MUC)
