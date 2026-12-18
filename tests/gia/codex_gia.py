"""codex app-server giả lập. Giống bản thật 0.178: sửa trong thư mục việc không hỏi, công cụ MCP và ghi ra ngoài thì hỏi."""
import json
import os
import sys
import threading
import uuid

sys.path.insert(0, os.path.dirname(__file__))
from chung import MCP, kiem_dinh_gia, lenh_trong, ma_viec, pham_vi_dau  # noqa: E402

if "--version" in sys.argv:
    print("codex-cli 0.178.0 (giả)")
    sys.exit(0)
if "login" in sys.argv:
    print("Logged in using ChatGPT")
    sys.exit(0)

khoa = threading.Lock()
cho: dict = {}
so = [0]
phien: dict = {}
dung = threading.Event()


def ra(d):
    with khoa:
        print(json.dumps(d, ensure_ascii=False), flush=True)


def bao(pt, **ts):
    ra({"method": pt, "params": {"threadId": phien["id"], **ts}})


def hoi(pt, **ts):
    so[0] += 1
    i, ev = so[0], threading.Event()
    cho[i] = {"ev": ev}
    ra({"id": i, "method": pt, "params": {"threadId": phien["id"], **ts}})
    ev.wait()
    return cho.pop(i)["kq"]


def muc(**m):
    bao("item/started", item=m)
    bao("item/completed", item=m)


def cong_cu(ten, ts):
    kq = hoi("mcpServer/elicitation/request", serverName="vanphong", mode="form", message="Allow?",
             requestedSchema={"type": "object", "properties": {}},
             _meta={"codex_approval_kind": "mcp_tool_call", "tool_name": ten, "tool_params": ts})
    return phien["mcp"].cong(ten, ts) if kq["action"] == "accept" else "Bị từ chối"


def luot(id_luot, tin, so_anh=0):
    chu, loi = [f"codex giả thấy {so_anh} ảnh"] if so_anh else [], None
    for loai, noi in lenh_trong(tin):
        if loai == "LỆNH":
            kq = hoi("item/commandExecution/requestApproval", itemId="c1", command=noi, cwd=phien["cwd"], reason="Cần ra ngoài")
            chu.append(("Đã chạy " if kq["decision"] == "accept" else "Bị từ chối ") + noi)
        elif loai == "GỌI":
            ten, _, js = noi.partition(" ")
            chu.append(cong_cu(ten, json.loads(js or "{}")))
        elif loai == "SỬA":  # sửa tệp phải xin quyền (ngoài thư mục việc, hoặc đang chỉ đọc)
            duong, _, nd = noi.partition(" ")
            bao("item/started", item={"type": "fileChange", "id": "f1", "changes": [{"path": duong, "kind": {"type": "add"}, "diff": nd}]})
            kq = hoi("item/fileChange/requestApproval", itemId="f1")
            if kq["decision"] == "accept":
                open(duong, "w", encoding="utf-8").write(nd + "\n")
            chu.append("Sửa: " + kq["decision"])
        elif loai == "NGỦ":
            dung.wait(float(noi))
        elif loai == "LỖI":
            loi = {"message": noi, "codexErrorInfo": "usageLimitExceeded"}
    if kiem_dinh_gia(tin, "codex"):
        chu.append(kiem_dinh_gia(tin, "codex"))
    if "# Việc #" in tin:
        tep = pham_vi_dau(tin)
        f = os.path.join(phien["cwd"], tep)
        with open(f, "a", encoding="utf-8") as g:
            g.write(f"# sửa bởi codex giả, việc {ma_viec(tin)}\n")
        muc(type="fileChange", id="f2", changes=[{"path": f, "kind": {"type": "update"}, "diff": ""}], status="completed")
        muc(type="agentMessage", id="m1", text="Để mình làm.", phase="commentary")
        chu.append(cong_cu("bao_cao_xong", {"tom_tat": f"Đã sửa {tep}", "viec_da_lam": f"Sửa {tep}"}))
    muc(type="agentMessage", id="m2", text="\n".join(chu) or "codex giả đã nhận.", phase="final_answer")
    for tong in (9000, 18500):
        d = {"totalTokens": tong - 9000 or 9000, "inputTokens": 8900, "cachedInputTokens": 4000, "outputTokens": 100}
        bao("thread/tokenUsage/updated", turnId=id_luot, tokenUsage={"last": dict(d, totalTokens=9500), "total": {"totalTokens": tong}})
    ra({"method": "account/rateLimits/updated", "params": {"rateLimits": {
        "limitId": "codex", "primary": {"usedPercent": 1, "windowDurationMins": 43200, "resetsAt": 1900000000}, "secondary": None}}})
    tt = "interrupted" if dung.is_set() else "failed" if loi else "completed"
    # lượt của trợ lý con (luồng khác) không được làm kết thúc lượt này
    ra({"method": "turn/completed", "params": {"threadId": "luong-khac", "turn": {"id": "x", "status": "completed"}}})
    bao("turn/completed", turn={"id": id_luot, "status": tt, "error": loi})


for dong in sys.stdin:
    d = json.loads(dong)
    pt, p, i = d.get("method"), d.get("params") or {}, d.get("id")
    if not pt:
        if i in cho:
            cho[i]["kq"] = d.get("result")
            cho[i]["ev"].set()
    elif pt == "initialize":
        ra({"id": i, "result": {"userAgent": "gia", "codexHome": os.environ["CODEX_HOME"]}})
    elif pt in ("thread/start", "thread/resume"):
        if p.get("threadId") == "mat":
            ra({"id": i, "error": {"code": -32600, "message": "no rollout found"}})
            continue
        phien.update(id=p.get("threadId") or str(uuid.uuid4()), cwd=p["cwd"])
        mcp = p["config"].get("mcp_servers.vanphong")
        phien["mcp"] = MCP(mcp) if mcp else None
        ra({"id": i, "result": {"thread": {"id": phien["id"]}, "sandbox": {"type": p["sandbox"]}}})
    elif pt == "model/list":
        ra({"id": i, "result": {"data": [{"id": "gpt-x", "displayName": "GPT-X", "hidden": False,
                                          "supportedReasoningEfforts": [{"reasoningEffort": "medium"}]}]}})
    elif pt == "turn/start":
        dung.clear()
        il = str(uuid.uuid4())
        ra({"id": i, "result": {"turn": {"id": il, "status": "inProgress"}}})
        threading.Thread(target=luot, args=(il, p["input"][0]["text"], sum(os.path.isfile(x["path"]) for x in p["input"] if x["type"] == "localImage")), daemon=True).start()
    elif pt == "turn/interrupt":
        dung.set()
        ra({"id": i, "result": {}})
    elif i is not None:
        ra({"id": i, "error": {"code": -32601, "message": pt}})
