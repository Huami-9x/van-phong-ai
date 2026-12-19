"""Máy chủ MCP `vanphong` (chạy qua stdio, chỉ dùng thư viện chuẩn).

CLI của AI tự mở tệp này. Mọi công cụ chỉ chuyển yêu cầu về lõi app qua HTTP cục bộ, kèm mã riêng của
kết nối (biến VP_MA). AI không ghi thẳng vào cơ sở dữ liệu; lõi kiểm quyền và ghi.
"""

import json
import os
import sys
import urllib.request

URL = os.environ.get("VP_URL", "")
MA = os.environ.get("VP_MA", "")
VAI = os.environ.get("VP_VAI", "nhan_vien")  # truong_nhom | nhan_vien | ra_soat

S = {"type": "string"}
DS = {"type": "array", "items": {"type": "string"}}


def _o(mo_ta, thuoc_tinh, bat_buoc=()):
    return {"description": mo_ta, "inputSchema": {"type": "object", "properties": thuoc_tinh, "required": list(bat_buoc)}}


CAU_HOI = {"type": "array", "items": {"type": "object", "properties": {
    "hoi": S, "nhieu": {"type": "boolean", "description": "cho chọn nhiều"},
    "lua_chon": {"type": "array", "items": {"type": "object", "properties": {
        "nhan": S, "mo_ta": S, "khuyen_dung": {"type": "boolean"}}, "required": ["nhan"]}}},
    "required": ["hoi", "lua_chon"]}}

CONG_CU = {
    "xin_quyen": _o("Chỉ dùng nội bộ để hỏi quyền. Đừng tự gọi.",
                    {"tool_name": S, "input": {"type": "object"}, "tool_use_id": S}, ("tool_name", "input")),
    # ----- trưởng nhóm -----
    "giao_viec": _o(
        "Giao một việc cho một nhân viên. App tạo thư mục riêng (git worktree) và nhánh riêng cho việc. "
        "pham_vi là danh sách tệp hoặc mẫu tệp nhân viên được sửa (ví dụ src/auth/**); các việc đang mở không được "
        "có phạm vi chồng nhau, trừ khi việc này đợi việc kia. giai_doan: số thứ tự giai đoạn, khớp với cac_buoc đã trình . bi_chan_boi: mã những việc mà "
        "việc này cần kết quả; ghi đủ, việc sẽ tự mở ngay khi đúng các việc đó xong, kể cả khi giai đoạn trước còn việc khác. Bỏ trống thì việc "
        "giai đoạn 1 làm ngay, việc giai đoạn sau đợi cả giai đoạn trước. loi_kiem_dinh: mã các lỗi phòng Kiểm định "
        "mà việc này sửa (ví dụ [\"K12\", \"K13\"]).",
        {"nguoi": {**S, "description": "mã nhân viên, ví dụ laptrinh1"}, "tieu_de": S, "muc_tieu": S,
         "tieu_chi_xong": DS, "pham_vi": DS, "giai_doan": {"type": "integer"},
         "bi_chan_boi": {"type": "array", "items": {"type": "integer"}}, "linh_vuc": S, "loi_kiem_dinh": DS},
        ("nguoi", "tieu_de", "muc_tieu", "tieu_chi_xong", "pham_vi")),
    "tra_loi_nhan_vien": _o("Trả lời câu hỏi của nhân viên về một việc. Việc được mở lại cho nhân viên làm tiếp.",
                            {"ma_viec": {"type": "integer"}, "quyet_dinh": S, "ly_do": S}, ("ma_viec", "quyet_dinh")),
    "tra_lai_viec": _o("Rà soát xong mà còn lỗi: trả việc cho nhân viên sửa trên cùng nhánh, kèm danh sách lỗi cụ thể.",
                       {"ma_viec": {"type": "integer"}, "loi": DS, "can_kiem_lai": DS, "goi_y": S}, ("ma_viec", "loi")),
    "de_xuat_gop": _o("Rà soát xong, hết lỗi: đề xuất đưa việc vào dự án chính. Người dùng bấm duyệt mới gộp.",
                      {"ma_viec": {"type": "integer"}, "canh_bao": DS,
                       "tom_tat": {**S, "description": "ba dòng, lời thường: Bạn được gì / Thử thế nào / Rủi ro"}}, ("ma_viec", "tom_tat")),
    "hoi_nguoi_dung": _o(
        "Hỏi người dùng bằng thẻ chọn. Mỗi câu có 2-4 lựa chọn, lựa chọn nên dùng đánh dấu khuyen_dung. "
        "Câu trả lời đến ở lượt sau; gọi xong thì kết thúc lượt.",
        {"tieu_de": S, "cau_hoi": CAU_HOI}, ("cau_hoi",)),
    "trinh_ke_hoach": _o(
        "Trình kế hoạch cho người dùng duyệt một lần trước khi giao_viec. Người dùng không biết lập trình: viết lời thường. "
        "Gọi xong thì kết thúc lượt.",
        {"tieu_de": S, "ban_se_co": {**S, "description": "người dùng sẽ có gì, dùng thế nào"},
         "khong_lam": DS, "tu_quyet": {**DS, "description": "những điều trưởng nhóm tự chọn, kèm lý do ngắn"},
         "rui_ro": DS, "cac_buoc": {**DS, "description": "các giai đoạn, càng ít càng tốt: phần làm song song được thì gộp vào cùng giai đoạn; mỗi giai đoạn một dòng dạng 'Tên ngắn: nội dung'"}},
        ("tieu_de", "ban_se_co", "cac_buoc")),
    "xem_bang_viec": _o("Xem danh sách việc và trạng thái.", {}),
    "ghi_bai_hoc": _o("Ghi một bài học rút ra từ lỗi (việc bị trả lại, cổng kiểm tra trượt...). Bỏ trống vai_chung thì bài học chỉ ở dự án này.",
                      {"linh_vuc": S, "trieu_chung": S, "nguyen_nhan": S, "quy_tac": S, "ma_viec": {"type": "integer"},
                       "vai_chung": {**S, "description": "chỉ khi bài đúng cho mọi dự án: tên vai sẽ dùng, ví dụ Lập trình, hoặc Cả đội. Bắt buộc có ma_viec "
                                                         "làm bằng chứng; không ghi tên dự án, đường dẫn, email, key"},
                       "thay_cho": {**S, "description": "mã kinh nghiệm chung cũ bị bài này thay, ví dụ C-004"}},
                      ("trieu_chung", "quy_tac")),
    "phan_vai": _o("Đề xuất cách sắp đội. Mỗi người: ma (bỏ trống nếu là người mới), ten, vai, nhiem_vu, ai "
                   "(claude, antigravity, codex hoặc deepseek).",
                   {"doi": {"type": "array", "items": {"type": "object", "properties": {
                       "ma": S, "ten": S, "vai": S, "nhiem_vu": S, "ai": S}, "required": ["ten", "vai"]}}, "ly_do": S},
                   ("doi",)),
    "de_xuat_ky_nang": _o("Đề xuất một kỹ năng mới (nội dung SKILL.md). Người dùng xem rồi mới lưu vào kho.",
                          {"ten": S, "mo_ta": S, "noi_dung": S, "vai": {**DS, "description": "vai trong đội nên dùng, ví dụ Lập trình"}}, ("ten", "mo_ta", "noi_dung")),
    "ghi_bai_thu": _o("Ghi một bài thử cho bộ kiểm định tự nâng cấp: một việc mẫu nhỏ dựng từ lỗi từng gặp.",
                      {"ten": S, "muc_tieu": S, "pham_vi": DS, "lenh_kiem": {**S, "description": "lệnh đạt thì thoát 0"},
                       "tep_mau": {"type": "object", "description": "tệp tạo sẵn trước khi làm: {đường dẫn: nội dung}"}},
                      ("ten", "muc_tieu", "lenh_kiem")),
    "doc_tai_lieu": _o("Mở một tài liệu tham khảo và lấy phần chữ. nguon là link (trang web, kho GitHub, tệp trong kho) hoặc đường dẫn đầy đủ "
                       "tới thư mục, tệp. Thư mục và kho GitHub thì trả danh sách tệp. Link người dùng chưa ghi thì app hỏi họ trước.",
                       {"nguon": S, "tu": {"type": "integer", "description": "đọc tiếp từ chữ thứ mấy, mặc định 0"}}, ("nguon",)),
    # ----- nhân viên -----
    "nhan_viec": _o("Xem việc đang được giao cho bạn (mục tiêu, phạm vi tệp, tiêu chí xong, bài học kèm theo).", {}),
    "bao_cao_xong": _o(
        "Làm xong việc thì gọi công cụ này. App sẽ commit thay đổi trong thư mục của việc và chạy cổng kiểm tra.",
        {"tom_tat": S, "lenh_da_chay": DS, "ket_qua_test": S, "viec_da_lam": S, "vuong_mac": S, "buoc_tiep": S,
         "dat": {"type": "boolean", "description": "chỉ việc chạy thử giai đoạn: true nếu các tiêu chí đều đạt và dùng bình thường không hỏng"},
         "loi": {**DS, "description": "chỉ việc chạy thử giai đoạn: mỗi lỗi một mục"}},
        ("tom_tat",)),
    "hoi_truong_nhom": _o("Chưa rõ việc thì hỏi trưởng nhóm trước khi làm. Gọi xong thì kết thúc lượt và chờ trả lời.",
                          {"tom_tat": S, "chi_tiet": S, "lua_chon": DS, "chan": {"type": "boolean"}}, ("tom_tat",)),
    # ----- chung -----
    "doc_ky_nang": _o("Mở một kỹ năng theo vai của bạn (tên trong mục lục ở lời dặn). tep: mở tệp kèm theo của kỹ năng đó.",
                      {"ten": S, "tep": S}, ("ten",)),
    "ghi_ky_nang": _o("Ghi một cách làm đáng dùng lại vào kho kỹ năng riêng của bạn trong dự án này (chỉ bạn thấy). Trùng tên thì ghi đè bản cũ.",
                      {"ten": {**S, "description": "ngắn, không dấu, ví dụ dong-goi-exe"}, "mo_ta": {**S, "description": "một câu: gặp việc gì thì dùng"},
                       "noi_dung": {**S, "description": "các bước, lệnh chạy được, chỗ dễ sai, cách kiểm"},
                       "tep": {"type": "object", "description": "script kèm theo để lần sau chạy lại: {tên.py: nội dung}. Chỗ thay đổi giữa các lần thì nhận qua tham số"}},
                      ("ten", "mo_ta", "noi_dung")),
    "tim_lich_su": _o("Tìm trong lịch sử trò chuyện và nhật ký việc theo từ khóa, mã việc hoặc ngày (YYYY-MM-DD).",
                      {"tu_khoa": S, "ma_viec": {"type": "integer"}, "ngay": S}),
    "ghi_bo_nho": _o("Ghi một dữ kiện cần nhớ lâu. pham_vi: chung (cả đội) hoặc rieng (sổ tay của bạn). "
                     "thay_cho: tên tệp cũ bị thay (tệp cũ chuyển sang lưu trữ, không xóa).",
                     {"pham_vi": S, "tep": S, "mo_ta": S, "noi_dung": S, "thay_cho": S}, ("tep", "mo_ta", "noi_dung")),
    # ----- trợ lý của công ty (chỉ xem) -----
    "xem_cac_phong": _o("Tóm tắt mọi phòng (dự án): số việc xong, việc đang dở, số thẻ chờ người dùng bấm.", {}),
    "tra_loi_kiem_dinh": _o(
        "Trả lời từng lỗi phòng Kiểm định gửi. ma: mã lỗi (K12). dong_y=true thì noi_dung là phương án sửa; "
        "dong_y=false thì noi_dung là lý do bác bỏ.",
        {"tra_loi": {"type": "array", "items": {"type": "object", "properties": {
            "ma": S, "dong_y": {"type": "boolean"}, "noi_dung": S}, "required": ["ma", "dong_y", "noi_dung"]}}}, ("tra_loi",)),
    "xem_phong": _o("Chi tiết một phòng: các việc, người làm, tin nhắn gần đây. ten: tên phòng như trong xem_cac_phong.",
                    {"ten": S}, ("ten",)),
    "tim_trong_phong": _o("Tìm theo từ khóa trong tin nhắn và việc của mọi phòng (hoặc chỉ phòng ten).", {"tu_khoa": S, "ten": S}, ("tu_khoa",)),
    "tim_chuyen_cu": _o("Tìm theo từ khóa trong các cuộc chat cũ giữa bạn và người dùng.", {"tu_khoa": S}, ("tu_khoa",)),
    "ghi_nho": _o("Nhớ lâu một điều (một câu ngắn). phan: ban (về người dùng) hoặc cong_ty (về công ty, các dự án). "
                  "thay_cho: câu cũ cần sửa, ghi đúng nguyên văn.", {"phan": S, "noi_dung": S, "thay_cho": S}, ("phan", "noi_dung")),
    "soan_tin": _o("Soạn tin nhờ một phòng làm việc, gửi tới trưởng nhóm (giám đốc phòng) như thể người dùng tự nhắn. "
                   "Người dùng xem, sửa rồi bấm Gửi thì mới gửi. phong: tên phòng như trong xem_cac_phong.",
                   {"phong": S, "noi_dung": S}, ("phong", "noi_dung")),
    "bo_nho": _o("Bỏ một điều đã nhớ. dieu: ghi đúng nguyên văn.", {"phan": S, "dieu": S}, ("phan", "dieu")),
    "tim_ky_nang": _o("Tìm trong kho kỹ năng của app: tên, mô tả, vai nào đang dùng. Bỏ trống tu_khoa thì liệt kê tất cả.", {"tu_khoa": S}),
}
MO_TA_TRO_LY = {  # cùng công cụ, lời mô tả riêng cho trợ lý
    "doc_ky_nang": "Đọc toàn văn một kỹ năng trong kho (tên lấy từ tim_ky_nang). tep: mở tệp kèm theo của kỹ năng đó.",
    "doc_tai_lieu": "Mở một trang web (link http hoặc https) và lấy phần chữ. App hỏi người dùng trước khi mở.",
    "de_xuat_ky_nang": "Gửi một kỹ năng (nội dung SKILL.md) để lưu vào kho chung khi người dùng nhờ. vai: các vai nên dùng, tên lấy từ "
                       "tim_ky_nang; nhân viên giữ vai đó ở mọi dự án sẽ tự có kỹ năng. Người dùng xem và bấm Lưu thì app mới lưu.",
}

THEO_VAI = {
    "truong_nhom": ["giao_viec", "tra_loi_nhan_vien", "tra_lai_viec", "de_xuat_gop", "hoi_nguoi_dung",
                    "trinh_ke_hoach", "xem_bang_viec", "tra_loi_kiem_dinh",
                    "ghi_bai_hoc", "phan_vai", "de_xuat_ky_nang", "ghi_bai_thu", "tim_lich_su", "ghi_bo_nho", "doc_ky_nang", "ghi_ky_nang", "doc_tai_lieu"],
    "nhan_vien": ["nhan_viec", "bao_cao_xong", "hoi_truong_nhom", "tim_lich_su", "ghi_bo_nho", "doc_ky_nang", "ghi_ky_nang", "doc_tai_lieu"],
    "ra_soat": [],
    "tro_ly": ["xem_cac_phong", "xem_phong", "tim_trong_phong", "tim_chuyen_cu", "tim_ky_nang", "doc_ky_nang", "doc_tai_lieu", "de_xuat_ky_nang", "ghi_nho", "bo_nho", "soan_tin"],
}


def _goi_app(duong: str, du_lieu: dict, thoi_gian=3600) -> dict:
    req = urllib.request.Request(URL + duong, data=json.dumps(du_lieu, ensure_ascii=False).encode("utf-8"),
                                 method="POST", headers={"Content-Type": "application/json", "X-Ma-Ket-Noi": MA})
    with urllib.request.urlopen(req, timeout=thoi_gian) as r:
        return json.loads(r.read().decode("utf-8"))


def xin_quyen(ts: dict) -> dict:
    try:
        kq = _goi_app("/api/noi-bo/xin-quyen", {"tool_name": ts.get("tool_name", ""), "input": ts.get("input") or {}})
    except Exception as e:
        return {"behavior": "deny", "message": f"Không hỏi được người dùng ({e}). Hãy dừng và báo lại."}
    if kq.get("cho_phep"):
        return {"behavior": "allow", "updatedInput": ts.get("input") or {}}
    return {"behavior": "deny", "message": kq.get("ly_do") or "Người dùng đã từ chối. Đừng thử lại cách tương tự."}


def tra(id_, ket_qua=None, loi=None):
    tin = {"jsonrpc": "2.0", "id": id_}
    tin["error" if loi is not None else "result"] = loi if loi is not None else ket_qua
    sys.stdout.write(json.dumps(tin, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def main():
    ds = ["xin_quyen"] + THEO_VAI.get(VAI, [])
    for dong in sys.stdin:
        try:
            tin = json.loads(dong)
        except ValueError:
            continue
        pt, id_ = tin.get("method"), tin.get("id")
        if id_ is None:
            continue
        if pt == "initialize":
            tra(id_, {"protocolVersion": (tin.get("params") or {}).get("protocolVersion", "2025-06-18"),
                      "capabilities": {"tools": {}}, "serverInfo": {"name": "vanphong", "version": "2.0"}})
        elif pt == "tools/list":
            tra(id_, {"tools": [{"name": t, **CONG_CU[t], **({"description": MO_TA_TRO_LY[t]} if VAI == "tro_ly" and t in MO_TA_TRO_LY else {})}
                                for t in ds]})
        elif pt == "tools/call":
            p = tin.get("params") or {}
            ten, ts = p.get("name"), p.get("arguments") or {}
            if ten not in ds:
                tra(id_, loi={"code": -32602, "message": "Không có công cụ này"})
                continue
            if ten == "xin_quyen":
                kq = json.dumps(xin_quyen(ts), ensure_ascii=False)
                loi = False
            else:
                try:
                    r = _goi_app("/api/noi-bo/mcp", {"cong_cu": ten, "tham_so": ts}, thoi_gian=120)
                    kq, loi = r.get("text", ""), bool(r.get("loi"))
                except Exception as e:
                    kq, loi = f"Không gọi được app HM Ai Office: {e}", True
            tra(id_, {"content": [{"type": "text", "text": kq}], "isError": loi})
        elif pt == "ping":
            tra(id_, {})
        else:
            tra(id_, loi={"code": -32601, "message": "Không hỗ trợ"})


if __name__ == "__main__":
    main()
