"""Claude giả lập (stream-json) để thử app không cần Claude thật."""
import json
import os
import sys
import threading
import time
import uuid

sys.path.insert(0, os.path.dirname(__file__))
from chung import MCP, kd_giao_sua_gia, kd_truong_nhom_gia, kiem_dinh_gia, lenh_trong, ma_viec, pham_vi_dau  # noqa: E402

ts = sys.argv[1:]
if "--version" in ts:
    print("2.1.346 (Claude Code giả)")
    sys.exit(0)
if ts[:2] == ["auth", "status"]:
    print(json.dumps({"loggedIn": True, "account": {"email": "ban@vi-du.vn"},
                      "thu_muc": os.environ.get("CLAUDE_CONFIG_DIR", "")}))
    sys.exit(0)


def lay(c, mac_dinh=None):
    return ts[ts.index(c) + 1] if c in ts else mac_dinh


che_do = lay("--permission-mode", "default")
phien = lay("--resume") or str(uuid.uuid4())
if lay("--resume") == "mat":
    print(json.dumps({"type": "result", "subtype": "error_during_execution", "is_error": True,
                      "startup_failure_reason": "resume_target_not_found"}), flush=True)
    sys.exit(1)
cau_hinh = json.load(open(lay("--mcp-config"), encoding="utf-8"))["mcpServers"].get("vanphong") if lay("--mcp-config") else None
mcp = MCP(cau_hinh) if cau_hinh else None
bi_dung = threading.Event()
khoa = threading.Lock()


def ra(d):
    with khoa:
        print(json.dumps(d, ensure_ascii=False), flush=True)


ra({"type": "system", "subtype": "init", "session_id": phien, "permissionMode": che_do,
    "tools": (lay("--tools") or "").split(",")})


def xin(ten, dau_vao):
    kq = json.loads(mcp.cong("xin_quyen", {"tool_name": ten, "input": dau_vao}))
    return kq.get("behavior") == "allow", kq.get("message", "")


def luot(tin):
    global che_do
    tra_loi = []
    tu_choi = []
    if os.environ.get("GIA_CHAM"):
        for _ in range(int(os.environ["GIA_CHAM"])):
            if bi_dung.is_set():
                break
            time.sleep(1)
    for loai, noi in lenh_trong(tin):
        if loai == "GỌI":
            ten, _, js = noi.partition(" ")
            tra_loi.append(f"[{ten}] " + mcp.cong(ten, json.loads(js or "{}")))
        elif loai == "SỬA":
            duong, _, nd = noi.partition(" ")
            ok, ly = xin("Write", {"file_path": duong, "content": nd})
            if ok:
                os.makedirs(os.path.dirname(os.path.abspath(duong)), exist_ok=True)
                open(duong, "w", encoding="utf-8").write(nd + "\n")
                tra_loi.append(f"Đã ghi {duong}")
            else:
                tu_choi.append({"tool_name": "Write", "tool_input": {"file_path": duong}})
                tra_loi.append(f"Bị từ chối: {ly}")
        elif loai == "LỆNH":
            ok, ly = xin("Bash", {"command": noi})
            tra_loi.append(("Đã chạy: " if ok else "Bị từ chối: ") + (noi if ok else ly))
        elif loai == "KẾ_HOẠCH":
            ok, ly = xin("ExitPlanMode", {"plan": noi})
            if ok:
                che_do = "default"
                ra({"type": "system", "subtype": "status", "permissionMode": "default"})
            tra_loi.append("Kế hoạch được duyệt" if ok else f"Kế hoạch chưa duyệt: {ly}")
        elif loai == "GIỚI_HẠN":
            ra({"type": "rate_limit_event", "rate_limit_info": {"status": noi, "resetsAt": int(time.time()) + 3600,
                                                                 "utilization": 0.85}})
        elif loai == "NGỦ":
            time.sleep(float(noi))
        elif loai == "LỖI":
            return None, noi
    # hành vi mặc định
    if kd_giao_sua_gia(tin) is not None:
        tra_loi.append(mcp.cong("giao_viec", kd_giao_sua_gia(tin)) if kd_giao_sua_gia(tin) else "Không giao thêm.")
    elif kd_truong_nhom_gia(tin) is not None:
        tra_loi.append(mcp.cong("tra_loi_kiem_dinh", kd_truong_nhom_gia(tin)))
    elif kiem_dinh_gia(tin, "claude"):
        tra_loi.append(kiem_dinh_gia(tin, "claude"))
    elif "bằng công cụ giao_viec" in tin:  # dùng cho thử tệp thu_cli_that.py với CLI giả
        tra_loi.append(mcp.cong("giao_viec", {"nguoi": "laptrinh1", "tieu_de": "Tạo xin_chao.py", "muc_tieu": "in xin chào",
                                              "tieu_chi_xong": ["chạy được"], "pham_vi": ["xin_chao.py"]}))
    elif "Ngữ cảnh của phiên này sắp đầy" in tin:
        tra_loi.append(os.environ.get("GIA_NEN", "## Đang dở\nđang sửa hàm chia"))
    elif "người cải tiến" in tin:
        tra_loi.append('<<<DE_XUAT\n{"truong_nhom": "Rà kỹ phạm vi.", "nhan_vien": "QUY TẮC MỚI: chỉ sửa trong phạm vi.", '
                       '"ly_do": "Nhiều lần sửa ngoài phạm vi"}\nDE_XUAT>>>')
    elif "Đây là bài thử" in tin:
        tra_loi.append("XONG")
    elif ": Chạy thử giai đoạn" in tin and os.environ.get("GIA_THU"):
        kq = os.environ["GIA_THU"]
        if kq == "sua":
            ok, ly = xin("Write", {"file_path": "x.py", "content": "x"})
            kq = "dat" if not ok and "chỉ chạy thử" in ly else "chặn sai"
        tra_loi.append(mcp.cong("bao_cao_xong", {"tom_tat": "Đã thử", "dat": kq == "dat", "loi": [] if kq == "dat" else ["Bấm Chia thì lỗi"]}))
    elif "# Việc #" in tin or "trả lại việc #" in tin.lower() or "Làm tiếp việc" in tin or "Bắt đầu việc" in tin:
        mv = ma_viec(tin)
        if os.environ.get("GIA_HOI") and "Trưởng nhóm trả lời" not in tin and "trả lại" not in tin.lower():
            tra_loi.append(mcp.cong("hoi_truong_nhom", {"tom_tat": "Chia cho 0 thì làm sao?", "lua_chon": ["Báo lỗi", "Trả None"]}))
        else:
            tep = pham_vi_dau(tin) if "# Việc #" in tin else os.environ.get("GIA_TEP_CU", "")
            if not tep:
                tep = "ghi-chu.txt"
            ok, ly = xin("Write", {"file_path": tep, "content": "x"})
            if ok:
                cu = open(tep, encoding="utf-8").read() if os.path.exists(tep) else ""
                os.makedirs(os.path.dirname(os.path.abspath(tep)), exist_ok=True)
                open(tep, "w", encoding="utf-8").write(cu + f"# sửa bởi Claude giả, việc {mv}\n")
            tra_loi.append(mcp.cong("bao_cao_xong", {"tom_tat": f"Đã sửa {tep}", "viec_da_lam": f"Sửa {tep}",
                                                     "ket_qua_test": "không có test"}))
    elif "đã qua cổng kiểm tra" in tin and os.environ.get("GIA_TN", "duyet") == "duyet":
        mv = ma_viec(tin)
        tra_loi.append(mcp.cong("de_xuat_gop", {"ma_viec": mv, "tom_tat": f"Việc #{mv} ổn."}))
    elif "đã qua cổng kiểm tra" in tin and os.environ.get("GIA_TN") == "tra_lai":
        mv = ma_viec(tin)
        tra_loi.append(mcp.cong("tra_lai_viec", {"ma_viec": mv, "loi": ["Thiếu test"]}))
        os.environ["GIA_TN"] = "duyet"
    elif "hỏi về việc #" in tin:
        mv = ma_viec(tin.split("hỏi về")[1])
        tra_loi.append(mcp.cong("tra_loi_nhan_vien", {"ma_viec": mv, "quyet_dinh": "Báo lỗi ValueError"}))
    if not tra_loi:
        tra_loi.append("Đã nhận: " + tin.strip().splitlines()[-1][:80])
    return "\n".join(tra_loi), tu_choi


def doc():
    for dong in sys.stdin:
        d = json.loads(dong)
        if d.get("type") == "control_request":
            r = d["request"]
            if r["subtype"] == "interrupt":
                bi_dung.set()
            tra = {"get_context_usage": {"categories": [
                {"id": "system_prompt", "name": "System prompt", "tokens": 2400, "kind": "used"},
                {"id": "messages", "name": "Messages", "tokens": 9000, "kind": "used"},
                {"id": "free_space", "name": "Free space", "tokens": 900000, "kind": "free"}]},
                "initialize": {"models": [{"value": "default", "displayName": "Default"}] + [
                    {"value": a, "displayName": a, "description": f"{b} · x", "supportedEffortLevels": ["low", "high"]}
                    for a, b in (("opus", "Opus 5.5"), ("haiku", "Haiku 5.5"))]},
                "get_usage": {"subscription_type": "pro", "rate_limits": {
                    "five_hour": {"utilization": 58, "resets_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() + 6000))},
                    "seven_day": {"utilization": 76, "resets_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() + 2e5))},
                    "seven_day_opus": None}}}.get(r["subtype"])
            ra({"type": "control_response", "response": {"subtype": "success", "request_id": d["request_id"], "response": tra}})
            continue
        if d.get("type") == "user":
            tin = d["message"]["content"][0]["text"]
            bi_dung.clear()
            van_ban, them = luot(tin)
            anh = [x for x in d["message"]["content"] if x["type"] == "image" and x["source"]["data"]]
            if anh:
                van_ban += f"\nclaude giả thấy {len(anh)} ảnh"
            u = {"input_tokens": 1200, "cache_read_input_tokens": 9000, "cache_creation_input_tokens": 300, "output_tokens": 150}
            if van_ban is None:
                ra({"type": "result", "subtype": "error_during_execution", "is_error": True, "result": them,
                    "session_id": phien, "usage": u})
                continue
            ra({"type": "assistant", "message": {"content": [{"type": "text", "text": van_ban}]}})
            ra({"type": "result", "subtype": "success", "result": van_ban, "session_id": phien, "usage": u,
                "permission_denials": them})


doc()
