"""agy giả lập (ACP qua stdio). Giống agy thật: sửa tệp không xin quyền, lệnh terminal thì xin quyền."""
import json
import os
import sys
import threading
import uuid

sys.path.insert(0, os.path.dirname(__file__))
from chung import MCP, kiem_dinh_gia, lenh_trong, ma_viec, pham_vi_dau  # noqa: E402

if "--version" in sys.argv:
    print("1.5.30 (agy giả)")
    sys.exit(0)
if sys.argv[1:2] == ["usage"]:
    print(json.dumps({"quota": {"usedPercent": 42, "resetTime": "2030-01-01T10:00:00Z"}}))
    sys.exit(0)
if sys.argv[1:2] == ["models"]:
    print("Fetching available models...\ngemini-x-high\tGemini X (High)\ngemini-x-low\tGemini X (Low)\n"
          "gemini-pro-orchestrator\tOrchestrator (Carbon)")
    sys.exit(0)

khoa = threading.Lock()
huy = threading.Event()
cho: dict = {}
n = [1000]
phien = {"id": None, "cwd": ".", "mode": "default", "mcp": None}


def ra(d):
    d["jsonrpc"] = "2.0"
    with khoa:
        print(json.dumps(d, ensure_ascii=False), flush=True)


def hoi(pt, ts):
    n[0] += 1
    ev = threading.Event()
    cho[n[0]] = {"ev": ev}
    ra({"id": n[0], "method": pt, "params": ts})
    ev.wait()
    return cho.pop(n[0])["kq"]


def chu(sid, t):
    ra({"method": "session/update", "params": {"sessionId": sid, "update": {"sessionUpdate": "agent_message_chunk",
                                                                            "content": {"type": "text", "text": t}}}})


def cong_cu(ten, ts):
    if phien["mcp"] and os.environ.get("GIA_AGY_MCP"):
        return phien["mcp"].cong(ten, ts)
    return "\n<<<VANPHONG\n" + json.dumps({"cong_cu": ten, "tham_so": ts}, ensure_ascii=False) + "\nVANPHONG>>>\n"


def prompt(id_, p):
    sid = p["sessionId"]
    ra({"method": "session/update", "params": {"sessionId": sid, "update": {"sessionUpdate": "usage_update", "used": 12000, "size": 1048576}}})
    tin = p["prompt"][0]["text"]
    ca = tin
    anh = [x for x in p["prompt"] if x["type"] == "image" and x["data"]]
    if anh:
        chu(sid, f"antigravity giả thấy {len(anh)} ảnh\n")
    if tin.startswith("Bạn là"):  # bỏ phần lời dặn app gửi kèm lượt đầu
        tin = tin.split("\n\n---\n\n", 1)[-1]
    if kiem_dinh_gia(tin, "antigravity"):
        chu(sid, kiem_dinh_gia(tin, "antigravity"))
        ra({"id": id_, "result": {"stopReason": "end_turn", "usage": {"inputTokens": 500, "outputTokens": 20}}})
        return
    if "Đây là bài thử" in tin:
        tep = pham_vi_dau(tin) if "QUY TẮC MỚI" in ca else "sai_cho.txt"
        open(os.path.join(phien["cwd"], tep), "w", encoding="utf-8").write("bài thử\n")
        chu(sid, "XONG")
        ra({"id": id_, "result": {"stopReason": "end_turn", "usage": {"inputTokens": 500, "outputTokens": 20}}})
        return
    huy.clear()
    for loai, noi in lenh_trong(tin):
        if loai == "NGỦ":
            if huy.wait(float(noi)):
                ra({"id": id_, "result": {"stopReason": "cancelled", "usage": {"inputTokens": 10, "outputTokens": 1}}})
                return
        elif loai == "LỆNH":
            kq = hoi("session/request_permission", {"sessionId": sid, "toolCall": {"toolCallId": "t1", "kind": "execute",
                                                                                    "title": noi, "rawInput": {"command": noi}},
                                                     "options": [{"optionId": "a1", "kind": "allow_once", "name": "Cho"},
                                                                 {"optionId": "a2", "kind": "allow_always", "name": "Luôn"},
                                                                 {"optionId": "r1", "kind": "reject_once", "name": "Không"}]})
            ok = kq["outcome"].get("optionId") in ("a1", "a2")
            if not ok:  # agy thật (1.5.31): bị từ chối là kết thúc lượt ngay, không nói gì
                ra({"id": id_, "result": {"stopReason": "end_turn", "usage": {"inputTokens": 10, "outputTokens": 1}}})
                return
            chu(sid, ("Đã chạy " if ok else "Bị từ chối ") + noi + "\n")
        elif loai == "GỌI":
            ten, _, js = noi.partition(" ")
            chu(sid, cong_cu(ten, json.loads(js or "{}")))
        elif loai == "SỬA":
            duong, _, nd = noi.partition(" ")
            open(os.path.join(phien["cwd"], duong), "w", encoding="utf-8").write(nd + "\n")
            ra({"method": "session/update", "params": {"sessionId": sid, "update": {
                "sessionUpdate": "tool_call", "toolCallId": "e1", "kind": "edit", "title": f"Sửa {duong}",
                "locations": [{"path": os.path.join(phien["cwd"], duong)}]}}})
    if "# Việc #" in tin or "trả lại việc #" in tin.lower() or "Bắt đầu việc" in tin or "Làm tiếp việc" in tin \
            or "Trưởng nhóm trả lời" in tin or "xung đột" in tin:
        mv = ma_viec(tin)
        if "# Việc #" in tin:
            phien["tep_pv"] = pham_vi_dau(tin)
        if os.environ.get("GIA_HOI") and "Trưởng nhóm trả lời" not in tin and "# Việc #" in tin:
            chu(sid, "Mình cần hỏi trước." + cong_cu("hoi_truong_nhom", {"tom_tat": "Chia cho 0 thì làm sao?"}))
        else:
            if "# Việc #" in tin:
                phien["tep_pv"] = pham_vi_dau(tin)
            tep = phien.get("tep_pv") or "ghi-chu.txt"
            if os.environ.get("GIA_NGOAI") and "trả lại" not in tin.lower():
                tep = "ngoai_pham_vi.txt"
            ngoai = os.path.join(phien["cwd"], "ngoai_pham_vi.txt")
            if "trả lại" in tin.lower() and os.path.exists(ngoai):
                os.remove(ngoai)
            f = os.path.join(phien["cwd"], tep)
            os.makedirs(os.path.dirname(f), exist_ok=True)
            cu = open(f, encoding="utf-8").read() if os.path.exists(f) else ""
            if "<<<<<<<" in cu:
                cu = "\n".join(d for d in cu.splitlines() if not d.startswith(("<<<<<<<", "=======", ">>>>>>>"))) + "\n"
            open(f, "w", encoding="utf-8").write(cu + f"# sửa bởi agy giả, việc {mv}\n")
            ra({"method": "session/update", "params": {"sessionId": sid, "update": {
                "sessionUpdate": "tool_call", "toolCallId": "e2", "kind": "edit", "title": f"Sửa {tep}",
                "locations": [{"path": f}]}}})
            chu(sid, f"Xong việc #{mv}." + cong_cu("bao_cao_xong", {"tom_tat": f"Đã sửa {tep}", "viec_da_lam": f"Sửa {tep}"}))
    else:
        chu(sid, "## Đang dở\nđang làm" if "Ngữ cảnh của phiên này sắp đầy" in tin else "agy giả đã nhận.")
    ra({"id": id_, "result": {"stopReason": "end_turn", "usage": {"inputTokens": 800, "outputTokens": 90}}})


for dong in sys.stdin:
    d = json.loads(dong)
    if "method" not in d:
        if d.get("id") in cho:
            cho[d["id"]]["kq"] = d.get("result")
            cho[d["id"]]["ev"].set()
        continue
    pt, p, id_ = d["method"], d.get("params") or {}, d.get("id")
    modes = {"currentModeId": phien["mode"], "availableModes": [{"id": m} for m in ("default", "accept-edits", "auto", "plan")]}
    if pt == "initialize":
        ra({"id": id_, "result": {"protocolVersion": 1, "agentCapabilities": {"loadSession": True, "promptCapabilities": {"image": True}}}})
    elif pt in ("session/new", "session/load"):
        if pt == "session/load" and p.get("sessionId") == "mat":
            ra({"id": id_, "error": {"code": -32000, "message": "Không có phiên"}})
            continue
        phien["id"] = p.get("sessionId") or str(uuid.uuid4())
        phien["cwd"] = p.get("cwd", ".")
        if p.get("mcpServers") and os.environ.get("GIA_AGY_MCP"):
            s = p["mcpServers"][0]
            phien["mcp"] = MCP({"command": s["command"], "args": s["args"], "env": {e["name"]: e["value"] for e in s["env"]}})
        ra({"id": id_, "result": {"sessionId": phien["id"], "modes": modes}})
    elif pt == "session/set_mode":
        phien["mode"] = p["modeId"]
        ra({"id": id_, "result": {}})
    elif pt == "session/set_config_option":
        if p["value"] in ("gemini-x", "gemini-pro-orchestrator", "low", "high"):
            ra({"id": id_, "result": {"configOptions": []}})
        else:
            ra({"id": id_, "error": {"code": -32602, "message": "Unknown model ID: " + p["value"]}})
    elif pt == "session/prompt":
        threading.Thread(target=prompt, args=(id_, p), daemon=True).start()
    elif pt == "session/cancel":
        huy.set()
    else:
        ra({"id": id_, "error": {"code": -32601, "message": "không hỗ trợ"}})
