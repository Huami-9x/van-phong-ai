"""Bộ chuyển cho từng AI (mục 5): cùng một bộ lệnh, đổi sự kiện của CLI về một kiểu chung.

- Claude: `claude -p` stream-json. Xin quyền đi qua công cụ MCP `xin_quyen` của máy chủ `vanphong`.
- Antigravity: `agy acp --disable-telemetry` (JSON-RPC 2.0 qua stdio). Xin quyền là yêu cầu
  `session/request_permission` của ACP.
- Codex: `codex app-server` (JSON-RPC qua stdio), hộp cát của Codex cộng với yêu cầu `*/requestApproval`.

Hàng đợi tin nằm ở lõi (mỗi người tối đa một lượt). Lớp ở đây chỉ chạy một lượt mỗi lần.
Mỗi kết nối nằm trong một job object (tắt hẳn là tắt cả lệnh con). Mỗi lượt ghi một tệp JSONL.
"""

import base64
import itertools
import json
import re
import secrets
import subprocess
import threading
import time
from pathlib import Path

from .tien_ich import KHONG_HIEN_CUA_SO
from .tien_trinh import ViecNhom, moi_truong

CONG_CU_CLAUDE = "Read,Grep,Glob,Edit,Write,Bash,PowerShell"  # PowerShell chưa có trên Windows, ghi thêm không lỗi
CONG_CU_SUA = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
MCP_AGY = ("vanphong", "vanphong_truong_nhom")  # [là trưởng nhóm]
CHE_DO_PLAN_ACP = re.compile(r"plan|read.?only", re.I)
HET_HAN_MUC = re.compile(r"usage limit|limit reached|hit your .{0,20}limit|rate.?limit|quota|exhausted|resource_exhausted|\b429\b|"
                         r"too many requests|out of credits|insufficient balance|hết hạn mức", re.I)
DANG_NHAP = re.compile(r"not logged in|please log ?in|unauthenticated|authentication|\b401\b|invalid api key", re.I)


def phan_loai_loi(chu: str) -> str:
    if HET_HAN_MUC.search(chu or ""):
        return "het_han_muc"
    if DANG_NHAP.search(chu or ""):
        return "dang_nhap"
    return "loi"


def _rut(chu, n=90) -> str:
    chu = " ".join(str(chu or "").split())
    return chu if len(chu) <= n else chu[: n - 1] + "…"


def mo_ta_claude(ten: str, dv: dict | None) -> str:
    dv = dv or {}
    tep = dv.get("file_path") or dv.get("notebook_path") or dv.get("path") or ""
    if ten == "Read":
        return f"Đọc {Path(tep).name or tep}"
    if ten in ("Edit", "MultiEdit"):
        return f"Sửa {Path(tep).name or tep}"
    if ten == "Write":
        return f"Ghi {Path(tep).name or tep}"
    if ten in ("Grep", "Glob"):
        return f"Tìm {_rut(dv.get('pattern'), 60)}"
    if ten in ("Bash", "PowerShell"):
        return f"Chạy lệnh: {_rut(dv.get('description') or dv.get('command'), 120)}"
    if ten == "ExitPlanMode":
        return "Trình kế hoạch"
    if ten == "mcp__vanphong__doc_tai_lieu":
        return f"Mở tài liệu {_rut(dv.get('nguon'), 80)}"
    if ten.startswith("mcp__vanphong__"):
        return {"giao_viec": "Giao việc", "bao_cao_xong": "Báo cáo xong", "hoi_truong_nhom": "Hỏi trưởng nhóm",
                "tra_loi_nhan_vien": "Trả lời nhân viên", "de_xuat_gop": "Đề xuất gộp", "tra_lai_viec": "Trả lại việc",
                "hoi_nguoi_dung": "Hỏi bạn", "trinh_ke_hoach": "Trình kế hoạch", "tim_lich_su": "Tìm lịch sử", "ghi_bai_hoc": "Ghi bài học",
                "ghi_bo_nho": "Ghi bộ nhớ", "phan_vai": "Đề xuất phân vai", "de_xuat_ky_nang": "Đề xuất kỹ năng",
                "xem_bang_viec": "Xem bảng việc", "nhan_viec": "Xem việc được giao", "ghi_bai_thu": "Ghi bài thử",
                "doc_ky_nang": "Mở kỹ năng", "ghi_ky_nang": "Ghi kỹ năng riêng", "tra_loi_kiem_dinh": "Trả lời kiểm định"
                }.get(ten[len("mcp__vanphong__"):], ten)
    return ten


def mo_ta_acp(kind: str | None, tieu_de: str) -> str:
    dau = {"read": "Đọc", "edit": "Sửa", "delete": "Xóa", "move": "Chuyển", "search": "Tìm",
           "execute": "Chạy lệnh", "fetch": "Tải", "think": "Suy nghĩ"}.get(kind or "", "")
    return _rut(f"{dau}: {tieu_de}" if dau else tieu_de or "Đang làm", 100)


def mo_ta_buoc_acp(kind: str | None, tieu_de: str) -> str:
    """Tiêu đề của agy cho dòng "đang làm gì": bỏ đường dẫn dài, gọi công cụ của app bằng tên tiếng Việt."""
    cc = re.fullmatch(r"MCP Tool (\w+)", tieu_de)
    if cc:
        return mo_ta_claude(f"mcp__vanphong__{cc.group(1)}", {})
    return mo_ta_acp(kind, re.split(r"[\\/]", tieu_de.removeprefix("File "))[-1] if kind in ("read", "edit") else tieu_de)


class KetNoi:
    """Lớp cơ sở. `nghe` là lõi app, nhận các sự kiện kn_*."""

    def __init__(self, khoa: str, ai: str, lenh: list[str], cwd: str, loi_dan: str, nghe, *,
                 thu_muc_nk: Path | None = None, tiep_phien: str | None = None, la_truong_nhom: bool = False,
                 mcp: dict | None = None, env_them: dict | None = None, mo_hinh: str = "", muc_nghi: str = "",
                 thu_muc_tam: Path | None = None):
        self.khoa, self.ai, self.lenh, self.cwd = khoa, ai, lenh, cwd
        self.loi_dan, self.nghe = loi_dan, nghe
        self.thu_muc_nk = thu_muc_nk
        self.tiep_phien = tiep_phien
        self.la_truong_nhom = la_truong_nhom
        self.mcp = mcp  # {"command":..., "args": [...], "env": {...}}
        self.env_them = env_them or {}
        self.mo_hinh, self.muc_nghi = mo_hinh, muc_nghi
        self.thu_muc_tam = Path(thu_muc_tam or ".")
        self.ma_phien: str | None = None
        self.che_do = ""
        self.ban = False
        self.luc_gui = 0.0  # giờ bắt đầu lượt, để giao diện đếm giây
        self._buoc: set = set()  # các công cụ đang chạy dở
        self.dang_ghi = False  # lượt đã hết nhưng lõi chưa ghi xong câu trả lời
        self.da_dung = False
        self.bi_dung = False
        self._proc: subprocess.Popen | None = None
        self._stderr: list[str] = []
        self.viec = ViecNhom()
        self._nk = None
        self._nk_khoa = threading.Lock()
        self.ma_luot = ""
        # canh treo: chỉ tính trong lượt; thời gian chờ người dùng bấm duyệt không tính
        self.luc_bat_dau = 0.0
        self.luc_tin_cuoi = 0.0
        self.so_dang_duyet = 0
        self._luc_duyet = 0.0
        self.luc_xin_dung: float | None = None
        self.lan_hoi_im = 0

    # ---------- nhật ký JSONL ----------
    def ghi_nk(self, huong: str, du_lieu):
        if huong in ("vao", "loi"):
            self.luc_tin_cuoi, self.lan_hoi_im = time.monotonic(), 0
        with self._nk_khoa:
            f = self._nk
            if f is None and self.da_dung:
                return
            if f is None:
                f = self._nk = self._mo_nk(f"{self.khoa.replace(':', '-')}-ket-noi-{time.strftime('%H%M%S')}.jsonl")
            if not f:
                return
            try:
                f.write(json.dumps({"luc": round(time.time(), 3), "huong": huong, "du_lieu": du_lieu},
                                   ensure_ascii=False, default=str) + "\n")
                f.flush()
            except (OSError, ValueError):
                pass

    def _mo_nk(self, ten: str):
        if not self.thu_muc_nk:
            return False
        try:
            d = self.thu_muc_nk / time.strftime("%Y-%m-%d")
            d.mkdir(parents=True, exist_ok=True)
            return open(d / ten, "a", encoding="utf-8")
        except OSError:
            return False

    def _doi_tep_nk(self, ten: str | None):
        with self._nk_khoa:
            if self._nk:
                try:
                    self._nk.close()
                except OSError:
                    pass
            self._nk = self._mo_nk(ten) if ten else None

    # ---------- đang làm gì ----------
    def _mo_buoc(self, id_, chu: str, **k):
        self._buoc.add(id_)
        self.nghe.kn_hoat_dong(self, chu, "dang_chay", **k)

    def _het_buoc(self, id_):
        """Công cụ cuối cùng chạy xong thì AI quay lại suy nghĩ: đừng để dòng "đang chạy lệnh" đứng mãi."""
        if id_ in self._buoc:
            self._buoc.discard(id_)
            if not self._buoc:
                self.nghe.kn_hoat_dong(self, "Đang suy nghĩ", "nghi")

    # ---------- canh treo ----------
    def bat_dau_duyet(self):
        if self.so_dang_duyet == 0:
            self._luc_duyet = time.monotonic()
        self.so_dang_duyet += 1

    def het_duyet(self):
        self.so_dang_duyet = max(0, self.so_dang_duyet - 1)
        if self.so_dang_duyet == 0:
            bay_gio = time.monotonic()
            self.luc_bat_dau += bay_gio - self._luc_duyet
            self.luc_tin_cuoi = bay_gio

    # ---------- một lượt ----------
    def gui(self, text: str, anh: list[str] | None = None):
        """Lõi chỉ gọi khi kết nối rảnh."""
        self.ban, self.bi_dung, self.luc_gui, self._buoc, self._anh = True, False, time.time(), set(), anh or []
        self.ma_luot = secrets.token_hex(4)
        self.luc_bat_dau = self.luc_tin_cuoi = time.monotonic()
        self.luc_xin_dung, self.lan_hoi_im = None, 0
        self._doi_tep_nk(f"{self.khoa.replace(':', '-')}-{time.strftime('%H%M%S')}-{self.ma_luot}.jsonl")
        self.ghi_nk("app", {"su_kien": "bat_dau_luot", "ma_luot": self.ma_luot, "ai": self.ai, "tin": text})
        self._gui_that(text)

    def _xong(self, van_ban: str = "", loi: str | None = None, usage: dict | None = None, tu_choi=None):
        if not self.ban:
            return
        self.dang_ghi = True
        self.ban = False
        try:
            self.ghi_nk("app", {"su_kien": "ket_thuc_luot", "loi": loi, "bi_dung": self.bi_dung})
            self._doi_tep_nk(None)
            if self.da_dung:
                return
            self.nghe.kn_xong(self, {"van_ban": van_ban or "", "loi": None if self.bi_dung else loi,
                                     "bi_dung": self.bi_dung, "usage": usage or {}, "tu_choi": tu_choi or []})
        finally:
            self.dang_ghi = False

    def dung_luot(self):
        if not self.ban:
            return False
        self.bi_dung = True
        self.luc_xin_dung = time.monotonic()
        self._huy_luot()
        return True

    def _doc_stderr(self):
        with self._proc.stderr as ong:
            for dong in ong:
                dong = dong.strip()
                if dong:
                    self.ghi_nk("loi", dong)
                    self._stderr = (self._stderr + [dong])[-30:]

    def _khi_thoat(self):
        if self.da_dung:
            return
        loi = "\n".join(self._stderr[-5:]) or f"{self.ai} đã dừng bất ngờ."
        if self.ban:
            self._xong("", loi=loi)
        self.da_dung = True
        self.nghe.kn_thoat(self, loi)

    def _popen(self, ts: list[str]):
        self._proc = subprocess.Popen(
            self.lenh + ts, cwd=self.cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", errors="replace", bufsize=1,
            env=moi_truong(self.ai, self.env_them), creationflags=KHONG_HIEN_CUA_SO)
        self.viec.gan(self._proc)
        self.ghi_nk("app", {"su_kien": "khoi_dong", "lenh": self.lenh + ts, "cwd": self.cwd})
        threading.Thread(target=self._doc_stderr, daemon=True).start()

    def tat_cung(self):
        """Tắt hẳn cả cây tiến trình (job object)."""
        self.da_dung = True
        p = self._proc
        if p and p.poll() is None and not self.viec.tat():
            try:
                p.kill()
            except OSError:
                pass
        if p:
            try:  # stdout, stderr do luồng đọc tự đóng khi tiến trình hết
                p.wait(timeout=3)
                p.stdin.close()
            except (OSError, ValueError, subprocess.TimeoutExpired):
                pass
        self._doi_tep_nk(None)
        self.viec.dong()

    def dong(self):
        """Tắt nhẹ: đóng stdin, chờ 5 giây, không được thì tắt hẳn."""
        self.da_dung = True
        p = self._proc
        if p and p.poll() is None:
            try:
                p.stdin.close()
            except OSError:
                pass
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass
        self.tat_cung()

    # lớp con cài
    def start(self): raise NotImplementedError
    def _gui_that(self, text): raise NotImplementedError
    def _huy_luot(self): raise NotImplementedError
    def dat_che_do(self, che_do: str) -> bool: return False


def _doc_anh(duong: str) -> tuple[str, str]:
    return "image/png" if duong.endswith(".png") else "image/jpeg", base64.b64encode(Path(duong).read_bytes()).decode()


class KetNoiClaude(KetNoi):
    def _tham_so(self) -> list[str]:
        self.thu_muc_tam.mkdir(parents=True, exist_ok=True)
        ten = self.khoa.replace(":", "-")
        f_mcp = self.thu_muc_tam / f"mcp-{ten}.json"
        f_mcp.write_text(json.dumps({"mcpServers": {"vanphong": self.mcp}} if self.mcp else {"mcpServers": {}},
                                    ensure_ascii=False), "utf-8")
        f_dan = self.thu_muc_tam / f"loi-dan-{ten}.md"
        f_dan.write_text(self.loi_dan, "utf-8")
        ts = ["-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
              "--mcp-config", str(f_mcp), "--strict-mcp-config",
              # không nạp cài đặt cá nhân hay của dự án: hook của dự án sẽ chạy mà không hỏi (đã thử, mục 14)
              "--setting-sources", "",
              # từ 2.1.347, chế độ plan tự cho bộ phân loại "auto" duyệt lệnh mà không hỏi app (đã thử 16/12/2026)
              "--settings", '{"useAutoModeDuringPlan":false}',
              "--permission-prompt-tool", "mcp__vanphong__xin_quyen",
              "--append-system-prompt-file", str(f_dan)]
        if getattr(self, "cong_cu_rieng", None):  # một lượt riêng (rà soát độc lập, bài thử)
            ts += ["--tools", self.cong_cu_rieng, "--permission-mode", "default"]
        elif self.la_truong_nhom:
            ts += ["--tools", CONG_CU_CLAUDE + ",ExitPlanMode", "--permission-mode", "plan"]
        else:
            ts += ["--tools", CONG_CU_CLAUDE, "--permission-mode", "default"]
        if self.mo_hinh:
            ts += ["--model", self.mo_hinh]
        if self.muc_nghi:
            ts += ["--effort", self.muc_nghi]
        if self.tiep_phien:
            ts += ["--resume", self.tiep_phien]
        return ts

    def start(self):
        self._van_ban = ""
        self._ghi_khoa = threading.Lock()
        self._dem = itertools.count(1)
        self._hoi_dk: dict[str, dict] = {}
        self.che_do = "plan" if self.la_truong_nhom and not getattr(self, "cong_cu_rieng", None) else "default"
        self._popen(self._tham_so())
        threading.Thread(target=self._doc_stdout, daemon=True).start()

    def _ghi(self, tin: dict):
        self.ghi_nk("ra", tin)
        with self._ghi_khoa:
            self._proc.stdin.write(json.dumps(tin, ensure_ascii=False) + "\n")
            self._proc.stdin.flush()

    def dat_che_do(self, che_do: str) -> bool:
        """Đổi chế độ quyền ngay trong phiên, giữ bộ nhớ đệm (đã thử)."""
        try:
            self._ghi({"type": "control_request", "request_id": f"che-do-{next(self._dem)}",
                       "request": {"subtype": "set_permission_mode", "mode": che_do}})
        except (OSError, ValueError, AttributeError):
            return False
        self._doi_che_do(che_do)
        return True

    def xem_ngu_canh(self) -> dict | None:
        """Ngữ cảnh gồm những phần nào (get_context_usage), không tốn lượt. Không trả lời trong 8 giây thì None."""
        ma, o = f"ngu-canh-{next(self._dem)}", {"xong": threading.Event(), "kq": None}
        self._hoi_dk[ma] = o
        try:
            self._ghi({"type": "control_request", "request_id": ma, "request": {"subtype": "get_context_usage"}})
            o["xong"].wait(8)
        except (OSError, ValueError, AttributeError):
            pass
        self._hoi_dk.pop(ma, None)
        return o["kq"]

    def _doi_che_do(self, che_do):
        if che_do and che_do != self.che_do:
            self.che_do = che_do
            self.nghe.kn_che_do(self, che_do)

    def _huy_luot(self):
        try:
            self._ghi({"type": "control_request", "request_id": f"dung-{next(self._dem)}",
                       "request": {"subtype": "interrupt"}})
        except (OSError, ValueError, AttributeError):
            pass

    def _gui_that(self, text: str):
        self._van_ban = ""
        self._u_dau = self._u_cuoi = None
        try:
            self._ghi({"type": "user", "message": {"role": "user", "content": [
                {"type": "text", "text": text}, *({"type": "image", "source": {"type": "base64", "media_type": k, "data": b}}
                                                  for k, b in map(_doc_anh, self._anh))]}})
        except (OSError, ValueError, AttributeError) as e:
            self._xong("", loi=f"Không gửi được tin cho Claude: {e}")

    def _doc_stdout(self):
        for dong in self._proc.stdout:
            dong = dong.strip()
            if not dong:
                continue
            try:
                ev = json.loads(dong)
            except ValueError:
                self.ghi_nk("vao", {"tho": dong})
                continue
            self.ghi_nk("vao", ev)
            try:
                self._xu_ly(ev)
            except Exception as e:  # một sự kiện lạ không được làm chết luồng đọc
                self.ghi_nk("app", {"loi_xu_ly": repr(e)})
        self._proc.stdout.close()
        self._khi_thoat()

    def _xu_ly(self, ev: dict):
        loai = ev.get("type")
        if loai == "system":
            if ev.get("permissionMode"):
                self._doi_che_do(ev["permissionMode"])
            if ev.get("subtype") == "init" and ev.get("session_id"):
                self.ma_phien = ev["session_id"]
                self.nghe.kn_phien(self, self.ma_phien)
            elif ev.get("subtype") == "api_retry":
                self.nghe.kn_hoat_dong(self, "Đang chờ máy chủ AI, sẽ tự thử lại", "cho")
        elif loai == "control_response":
            r = ev.get("response") or {}
            o = self._hoi_dk.get(r.get("request_id"))
            if o:
                o["kq"] = r.get("response")
                o["xong"].set()
        elif loai == "rate_limit_event":
            self.nghe.kn_gioi_han(self, ev.get("rate_limit_info") or ev)
        elif loai == "assistant":
            if ev.get("parent_tool_use_id"):
                return
            mu = (ev.get("message") or {}).get("usage")
            if mu:  # usage của từng lần gọi model: lần đầu để biết bộ nhớ đệm, lần cuối để biết độ dài ngữ cảnh
                self._u_dau = self._u_dau or mu
                self._u_cuoi = mu
            for khoi in (ev.get("message") or {}).get("content") or []:
                if khoi.get("type") == "text" and khoi.get("text", "").strip():
                    self._van_ban = khoi["text"]
                elif khoi.get("type") == "tool_use":
                    ten, dv = khoi.get("name", ""), khoi.get("input") or {}
                    if ten == "mcp__vanphong__xin_quyen":
                        continue
                    tep = dv.get("file_path") or dv.get("notebook_path") or ""
                    self._mo_buoc(khoi.get("id"), mo_ta_claude(ten, dv), doc=tep if ten == "Read" else None,
                                  sua=tep if ten in CONG_CU_SUA else None)
        elif loai == "user":
            nd = (ev.get("message") or {}).get("content")
            for khoi in nd if isinstance(nd, list) else []:
                if khoi.get("type") == "tool_result":
                    self._het_buoc(khoi.get("tool_use_id"))
        elif loai == "result":
            if ev.get("startup_failure_reason") == "resume_target_not_found":
                self.nghe.kn_mat_phien(self, im_lang=False)
                return
            if ev.get("session_id") and ev["session_id"] != self.ma_phien:
                self.ma_phien = ev["session_id"]
                self.nghe.kn_phien(self, self.ma_phien)
            u = ev.get("usage") or {}
            usage = {"moi": u.get("input_tokens") or 0, "dem_doc": u.get("cache_read_input_tokens") or 0,
                     "dem_tao": u.get("cache_creation_input_tokens") or 0, "ra": u.get("output_tokens") or 0,
                     "co_dem": True}
            # usage của result là tổng mọi lần gọi trong lượt; độ dài ngữ cảnh lấy từ lần gọi cuối
            uc, ud = getattr(self, "_u_cuoi", None) or u, getattr(self, "_u_dau", None) or u
            usage["ngu_canh"] = sum(uc.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens",
                                                              "cache_creation_input_tokens", "output_tokens"))
            usage["dem_dau"] = ud.get("cache_read_input_tokens") or 0
            tu_choi = [mo_ta_claude(t.get("tool_name", ""), t.get("tool_input")) for t in ev.get("permission_denials") or []]
            van_ban = ev.get("result") if isinstance(ev.get("result"), str) else self._van_ban
            if ev.get("is_error") or (ev.get("subtype") and ev.get("subtype") != "success"):
                self._xong("", loi=van_ban or str(ev.get("subtype")), usage=usage, tu_choi=tu_choi)
            else:
                self._xong(van_ban or self._van_ban, usage=usage, tu_choi=tu_choi)


class LoiRPC(Exception):
    pass


class KetNoiRPC(KetNoi):
    """JSON-RPC 2.0 qua stdio, mỗi dòng một tin (agy ACP, codex app-server)."""
    TEN = ""

    def _mo_rpc(self, ts: list[str]):
        self._ids = itertools.count(1)
        self._cho: dict[int, dict] = {}
        self._ghi_khoa = threading.Lock()
        self._chu: list[str] = []
        self._popen(ts)
        threading.Thread(target=self._doc_stdout, daemon=True).start()

    def _ghi(self, tin: dict):
        tin["jsonrpc"] = "2.0"
        self.ghi_nk("ra", tin)
        with self._ghi_khoa:
            try:
                self._proc.stdin.write(json.dumps(tin, ensure_ascii=False) + "\n")
                self._proc.stdin.flush()
            except (OSError, ValueError, AttributeError) as e:
                raise LoiRPC(f"Mất kết nối với {self.TEN}: {e}") from e

    def _goi(self, pt: str, ts: dict, thoi_gian=None):
        id_ = next(self._ids)
        o = {"xong": threading.Event(), "kq": None, "loi": None}
        self._cho[id_] = o
        self._ghi({"id": id_, "method": pt, "params": ts})
        if not o["xong"].wait(thoi_gian):
            self._cho.pop(id_, None)
            raise LoiRPC(f"{pt}: hết thời gian chờ")
        self._cho.pop(id_, None)
        if o["loi"] is not None:
            loi = o["loi"]
            raise LoiRPC(str(loi.get("message", loi)) + (f" ({loi.get('data')})" if loi.get("data") else ""))
        return o["kq"]

    def _doc_stdout(self):
        for dong in self._proc.stdout:
            dong = dong.strip()
            if not dong:
                continue
            try:
                tin = json.loads(dong)
            except ValueError:
                self.ghi_nk("vao", {"tho": dong})
                continue
            self.ghi_nk("vao", tin)
            try:
                if "method" in tin and "id" in tin:
                    threading.Thread(target=self._yeu_cau, args=(tin,), daemon=True).start()
                elif "method" in tin:
                    self._thong_bao(tin)
                elif "id" in tin and tin["id"] in self._cho:
                    o = self._cho[tin["id"]]
                    o["kq"], o["loi"] = tin.get("result"), tin.get("error")
                    o["xong"].set()
            except Exception as e:
                self.ghi_nk("app", {"loi_xu_ly": repr(e)})
        self._proc.stdout.close()
        for o in list(self._cho.values()):
            o["loi"] = {"message": f"{self.TEN} đã dừng"}
            o["xong"].set()
        self._khi_thoat()


class KetNoiAgy(KetNoiRPC):
    TEN = "agy"
    THAM_SO = ["acp", "--disable-telemetry"]  # đã thử với agy 1.5.30

    def start(self):
        self._ngu_canh: int | None = None  # độ dài ngữ cảnh agy báo gần nhất
        self._loai_cc: dict[str, str] = {}
        self._tieu_de_cc: dict[str, str] = {}
        self.ds_che_do: list = []
        self.co_mcp = False
        self._da_dan = False
        self._mo_rpc(self.THAM_SO)
        kn = self._goi("initialize", {"protocolVersion": 1,
                                 "clientCapabilities": {"fs": {"readTextFile": False, "writeTextFile": False},
                                                        "terminal": False},
                                 "clientInfo": {"name": "van-phong-ai", "version": "2.0"}}, thoi_gian=60) or {}
        self._nhan_anh = bool(((kn.get("agentCapabilities") or {}).get("promptCapabilities") or {}).get("image"))
        mcp = []
        if self.mcp:  # cần thử: agy có nhận máy chủ MCP gửi kèm session/new không (mục 8)
            # agy ghi danh sách công cụ vào một thư mục chung theo tên máy chủ: trùng tên thì nhân viên ghi đè công cụ của trưởng nhóm
            mcp = [{"name": MCP_AGY[self.la_truong_nhom], "command": self.mcp["command"], "args": self.mcp["args"],
                    "env": [{"name": k, "value": v} for k, v in self.mcp.get("env", {}).items()]}]
        kq = None
        if self.tiep_phien:
            try:
                kq = self._goi("session/load", {"sessionId": self.tiep_phien, "cwd": self.cwd, "mcpServers": mcp},
                               thoi_gian=120) or {}
                self.ma_phien = self.tiep_phien
                self._da_dan = True
            except LoiRPC as e:
                self.ghi_nk("app", {"khong_load_duoc": str(e)})
                self.nghe.kn_mat_phien(self, im_lang=True)
                kq = None
        if kq is None:
            try:
                kq = self._goi("session/new", {"cwd": self.cwd, "mcpServers": mcp}, thoi_gian=120) or {}
                self.co_mcp = bool(mcp)
            except LoiRPC as e:
                if not mcp:
                    raise
                self.ghi_nk("app", {"khong_nhan_mcp": str(e)})
                kq = self._goi("session/new", {"cwd": self.cwd, "mcpServers": []}, thoi_gian=120) or {}
            self.ma_phien = kq.get("sessionId")
        self.nghe.kn_phien(self, self.ma_phien)
        modes = kq.get("modes") or {}
        self.ds_che_do = [m.get("id") for m in modes.get("availableModes") or []]
        self.che_do = modes.get("currentModeId") or ""
        for loai, gia_tri in (("model", self.mo_hinh), ("thought_level", self.muc_nghi)):
            if gia_tri:
                try:
                    self._goi("session/set_config_option", {"sessionId": self.ma_phien, "configId": loai, "value": gia_tri}, thoi_gian=30)
                except LoiRPC as e:
                    self.ghi_nk("app", {"khong_dat_duoc": loai, "loi": str(e)})
                    self.nghe.kn_hoat_dong(self, f"Antigravity không nhận {gia_tri}, đang dùng mặc định", "loi")
        self.dat_che_do("plan" if self.la_truong_nhom else "default")

    def _yeu_cau(self, tin: dict):
        pt, p, id_ = tin["method"], tin.get("params") or {}, tin["id"]
        if pt != "session/request_permission":
            # app không cho agy đọc/ghi tệp hay mở terminal qua app
            self._ghi({"id": id_, "error": {"code": -32601, "message": f"Client không hỗ trợ {pt}"}})
            return
        tc = p.get("toolCall") or {}
        lua_chon = p.get("options") or []
        kind = tc.get("kind") or self._loai_cc.get(tc.get("toolCallId"), "")
        dap, _ = self.nghe.kn_xin_quyen(self, {
            "loai": "acp", "kind": kind, "tc": tc,
            "ngan": mo_ta_acp(kind, tc.get("title") or self._tieu_de_cc.get(tc.get("toolCallId"), "")),
            "chi_tiet": self._chi_tiet(tc), "co_luon": any(o.get("kind") == "allow_always" for o in lua_chon)})
        muon = {"cho_phep": "allow_once", "luon": "allow_always"}.get(dap, "reject_once")
        chon = next((o for o in lua_chon if o.get("kind") == muon), None)
        if chon is None and muon == "allow_always":
            chon = next((o for o in lua_chon if o.get("kind") == "allow_once"), None)
        if chon is None and muon == "reject_once":
            chon = next((o for o in lua_chon if str(o.get("kind", "")).startswith("reject")), None)
        kq = {"outcome": {"outcome": "selected", "optionId": chon["optionId"]}} if chon else {"outcome": {"outcome": "cancelled"}}
        try:
            self._ghi({"id": id_, "result": kq})
        except LoiRPC:
            pass

    @staticmethod
    def _chi_tiet(tc: dict) -> str:
        phan = [vt["path"] for vt in tc.get("locations") or [] if vt.get("path")]
        ri = tc.get("rawInput")
        if isinstance(ri, dict):
            lenh = [str(ri[k]) for k in ("command", "cmd", "commandLine") if ri.get(k)]
            phan += lenh or ([json.dumps(ri, ensure_ascii=False, indent=1)] if ri else [])  # công cụ khác: hiện đủ tham số
        elif isinstance(ri, str):
            phan.append(ri)
        return "\n".join(dict.fromkeys(phan))

    def _thong_bao(self, tin: dict):
        if tin["method"] != "session/update":
            return
        u = (tin.get("params") or {}).get("update") or {}
        loai = u.get("sessionUpdate")
        if loai == "agent_message_chunk":
            c = u.get("content") or {}
            if c.get("type") == "text":
                self._chu.append(c.get("text", ""))
        elif loai in ("tool_call", "tool_call_update"):
            id_ = u.get("toolCallId", "")
            if u.get("kind"):
                self._loai_cc[id_] = u["kind"]
            if u.get("title"):
                self._tieu_de_cc[id_] = u["title"]
            kind = self._loai_cc.get(id_)
            duong = [vt["path"] for vt in u.get("locations") or [] if vt.get("path")]
            if loai == "tool_call":
                self._mo_buoc(id_, mo_ta_buoc_acp(kind, u.get("title", "")))
            elif u.get("status") == "failed":
                self.nghe.kn_hoat_dong(self, "Không thành công: " + self._tieu_de_cc.get(id_, ""), "loi")
            for d in duong:
                if kind == "read":
                    self.nghe.kn_hoat_dong(self, None, None, doc=d)
                elif kind in ("edit", "delete", "move"):
                    self.nghe.kn_hoat_dong(self, None, None, sua=d)
            if u.get("status") in ("completed", "failed"):
                self._het_buoc(id_)
        elif loai == "usage_update":
            self._ngu_canh = u.get("used") or self._ngu_canh
            if self._ngu_canh and getattr(self, "loai", "") == "thuong":
                self.nghe.kn_ngu_canh(self, self._ngu_canh)
        elif loai == "current_mode_update":
            self.che_do = u.get("currentModeId") or self.che_do
            self.nghe.kn_che_do(self, self.che_do)

    def dat_che_do(self, che_do: str) -> bool:
        """Nhân viên luôn default; trưởng nhóm chưa được sửa code thì plan. Không bao giờ accept-edits hay auto."""
        if che_do == "plan":
            che_do = next((m for m in self.ds_che_do if CHE_DO_PLAN_ACP.search(m or "")), "")
        if not che_do or che_do not in self.ds_che_do or che_do == self.che_do:
            return che_do == self.che_do
        try:
            self._goi("session/set_mode", {"sessionId": self.ma_phien, "modeId": che_do}, thoi_gian=30)
        except LoiRPC as e:
            self.ghi_nk("app", {"khong_doi_che_do": str(e)})
            return False
        self.che_do = che_do
        self.nghe.kn_che_do(self, che_do)
        return True

    def _gui_that(self, text: str):
        threading.Thread(target=self._chay_luot, args=(text,), daemon=True).start()

    def _chay_luot(self, text: str):
        self._chu = []
        if not self._da_dan:  # agy không có cờ lời dặn: gửi kèm đầu lượt đầu tiên của phiên
            text = f"{self.loi_dan}\n\n---\n\n{text}"
        try:
            kq = self._goi("session/prompt", {"sessionId": self.ma_phien,
                                              "prompt": [
                {"type": "text", "text": text}, *({"type": "image", "mimeType": k, "data": b}
                                                  for k, b in map(_doc_anh, self._anh if self._nhan_anh else []))]}) or {}
        except LoiRPC as e:
            self._xong("", loi=str(e))
            return
        self._da_dan = True
        u = kq.get("usage") or {}
        usage = {"moi": u.get("inputTokens") or 0, "dem_doc": u.get("cachedReadTokens") or 0,
                 "dem_tao": 0, "ra": u.get("outputTokens") or 0, "co_dem": False,
                 "ngu_canh": self._ngu_canh}  # usage ở đây là tổng cả lượt; độ dài ngữ cảnh lấy từ usage_update
        van_ban = "".join(self._chu).strip()
        ly_do = kq.get("stopReason", "end_turn")
        if ly_do == "refusal" and not van_ban:
            van_ban = "(agy từ chối yêu cầu này)"
        self._xong(van_ban, usage=usage)

    def _huy_luot(self):
        if self.ma_phien and self._proc and self._proc.poll() is None:
            try:
                self._ghi({"method": "session/cancel", "params": {"sessionId": self.ma_phien}})
            except LoiRPC:
                pass


class KetNoiCodex(KetNoiRPC):
    """codex app-server (đã thử với 0.178.0-alpha.5). Hộp cát của Codex chặn ghi ra ngoài thư mục việc;
    trưởng nhóm và lượt chỉ đọc thì chỉ được đọc. Muốn vượt ra thì Codex hỏi, app quyết."""
    TEN = "codex"
    TAT = ("apps", "plugins", "remote_plugin", "hooks", "browser_use", "browser_use_external", "in_app_browser",
           "computer_use", "image_generation")

    def mo_may(self):
        self._mo_rpc(["app-server", "-c", "analytics.enabled=false", "-c", "feedback.enabled=false"])
        self._goi("initialize", {"clientInfo": {"name": "van_phong_ai", "title": "HM Ai Office", "version": "2.0"}}, thoi_gian=60)
        self._ghi({"method": "initialized"})

    def start(self):
        self._luot = ""
        self._dung_token: dict = {}
        self._tong_cu = None
        self._tep_sua: dict[str, list[str]] = {}
        self.mo_may()
        cau_hinh = {"windows.sandbox": "unelevated",  # mxc lỗi 0x80070005 trên máy đã thử; elevated cần quyền quản trị
                    "project_doc_max_bytes": 0,  # quy tắc của dự án đã nằm trong lời dặn
                    "web_search": getattr(self, "tim_web", "disabled"),
                    **{f"features.{x}": False for x in self.TAT + getattr(self, "tat_them", ())}}
        if self.mcp:
            cau_hinh["mcp_servers.vanphong"] = self.mcp
        if self.muc_nghi:
            cau_hinh["model_reasoning_effort"] = self.muc_nghi
        ts = {"cwd": self.cwd, "sandbox": "read-only" if self.la_truong_nhom else "workspace-write",
              "approvalPolicy": "on-request", "approvalsReviewer": "user",
              "developerInstructions": self.loi_dan, "config": cau_hinh}
        if self.mo_hinh:
            ts["model"] = self.mo_hinh
        kq = None
        if self.tiep_phien:
            try:
                kq = self._goi("thread/resume", {"threadId": self.tiep_phien, "excludeTurns": True, **ts}, thoi_gian=120)
            except LoiRPC as e:
                self.ghi_nk("app", {"khong_load_duoc": str(e)})
                self.nghe.kn_mat_phien(self, im_lang=True)
        if kq is None:
            kq = self._goi("thread/start", ts, thoi_gian=120)
        self.ma_phien = kq["thread"]["id"]
        self.nghe.kn_phien(self, self.ma_phien)

    def hoi_han_muc(self) -> bool:
        try:
            self.nghe.kn_gioi_han(self, self._goi("account/rateLimits/read", {}, thoi_gian=15).get("rateLimits") or {})
            return True
        except LoiRPC:
            return False

    def _yeu_cau(self, tin: dict):
        pt, p = tin["method"], tin.get("params") or {}
        if pt == "mcpServer/elicitation/request":
            meta = p.get("_meta") or {}
            dong_y = p.get("serverName") == "vanphong" and meta.get("codex_approval_kind") == "mcp_tool_call" and \
                self._hoi(f"mcp__vanphong__{meta.get('tool_name')}", meta.get("tool_params") or {})
            kq = {"action": "accept", "content": {}} if dong_y else {"action": "decline", "content": None}
        elif pt == "item/commandExecution/requestApproval":
            mang = p.get("networkApprovalContext") or {}
            lenh = (f"Kết nối mạng: {mang.get('protocol')}://{mang.get('host')}\n" if mang else "") + (p.get("command") or "")
            kq = {"decision": "accept" if lenh and self._hoi("PowerShell", {"command": lenh}, p.get("reason")) else "decline"}
        elif pt == "item/fileChange/requestApproval":
            tep = self._tep_sua.get(p.get("itemId")) or []
            kq = {"decision": "accept" if tep and all(self._hoi("Write", {"file_path": x}) for x in tep) else "decline"}
        else:
            self._ghi({"id": tin["id"], "error": {"code": -32601, "message": f"Client không hỗ trợ {pt}"}})
            return
        try:
            self._ghi({"id": tin["id"], "result": kq})
        except LoiRPC:
            pass

    def _hoi(self, ten: str, dau_vao: dict, ly_do: str | None = None) -> bool:
        # dùng chung luật xét quyền với Claude: cùng kiểu "tên công cụ + đầu vào"
        dap, _ = self.nghe.kn_xin_quyen(self, {"loai": "claude", "ten": ten, "dau_vao": dau_vao, "ly_do": ly_do or ""})
        return dap in ("cho_phep", "luon")

    def _thong_bao(self, tin: dict):
        pt, p = tin["method"], tin.get("params") or {}
        if pt == "account/rateLimits/updated":
            self.nghe.kn_gioi_han(self, p.get("rateLimits") or {})
            return
        if p.get("threadId") != self.ma_phien:
            return
        if pt == "item/started":
            self._muc_bat_dau(p.get("item") or {})
        elif pt == "item/completed":
            m = p.get("item") or {}
            if m.get("type") == "agentMessage" and m.get("text"):
                self._chu.append((m.get("phase") == "final_answer", m["text"]))
            elif m.get("status") == "failed":
                self.nghe.kn_hoat_dong(self, "Không thành công: " + _rut(m.get("command") or m.get("tool") or "sửa tệp", 80), "loi")
            self._het_buoc(m.get("id"))
        elif pt == "thread/tokenUsage/updated":
            self._dem_token(p.get("tokenUsage") or {})
        elif pt == "turn/completed":
            self._het_luot(p.get("turn") or {})

    def _muc_bat_dau(self, m: dict):
        loai = m.get("type")
        if loai == "commandExecution":
            gon = "; ".join(str(x.get("command")) for x in m.get("commandActions") or [] if x.get("command"))
            self._mo_buoc(m.get("id"), f"Chạy lệnh: {_rut(gon or m.get('command'), 120)}")
        elif loai == "mcpToolCall":
            self._mo_buoc(m.get("id"), mo_ta_claude(f"mcp__{m.get('server')}__{m.get('tool')}", m.get("arguments") if isinstance(m.get("arguments"), dict) else {}))
        elif loai == "fileChange":
            tep = self._tep_sua[m.get("id")] = [x["path"] for x in m.get("changes") or [] if x.get("path")]
            for x in tep:
                self._mo_buoc(m.get("id"), f"Sửa {Path(x).name}", sua=x)

    def _dem_token(self, t: dict):
        cuoi, tong = t.get("last") or {}, (t.get("total") or {}).get("totalTokens")
        if tong == self._tong_cu:
            return
        self._tong_cu = tong
        d, dem = self._dung_token, cuoi.get("cachedInputTokens") or 0  # inputTokens của Codex đã gồm phần đệm
        for k, v in (("moi", (cuoi.get("inputTokens") or 0) - dem), ("dem_doc", dem), ("ra", cuoi.get("outputTokens") or 0)):
            d[k] = d.get(k, 0) + v
        d["ngu_canh"] = cuoi.get("totalTokens")

    def _het_luot(self, turn: dict):
        ket = [x for cuoi, x in self._chu if cuoi] or [x for _, x in self._chu]
        loi = None
        if turn.get("status") == "failed":
            e = turn.get("error") or {}
            them = {"usageLimitExceeded": " (usage limit)", "unauthorized": " (401)"}.get(str(e.get("codexErrorInfo")), "")
            loi = (e.get("message") or "Codex báo lỗi.") + them
        self._xong("\n\n".join(ket).strip(), loi=loi, usage={"co_dem": False, **self._dung_token})

    def _gui_that(self, text: str):
        threading.Thread(target=self._chay_luot, args=(text,), daemon=True).start()

    def _chay_luot(self, text: str):
        self._chu, self._dung_token, self._luot = [], {}, ""
        self._tep_sua.clear()
        try:
            kq = self._goi("turn/start", {"threadId": self.ma_phien, "input": [
                {"type": "text", "text": text}, *({"type": "localImage", "path": p} for p in self._anh)]}, thoi_gian=120)
        except LoiRPC as e:
            self._xong("", loi=str(e))
            return
        self._luot = kq["turn"]["id"]
        if self.bi_dung:  # người dùng bấm Dừng trước khi Codex kịp báo mã lượt
            self._huy_luot()

    def _huy_luot(self):
        if self._luot and self._proc.poll() is None:
            try:  # không chờ trả lời: turn/completed sẽ báo lượt đã dừng
                self._ghi({"id": next(self._ids), "method": "turn/interrupt",
                           "params": {"threadId": self.ma_phien, "turnId": self._luot}})
            except LoiRPC:
                pass


def tao_ket_noi(khoa: str, ai: str, *a, **kw) -> KetNoi:
    return {"claude": KetNoiClaude, "deepseek": KetNoiClaude, "codex": KetNoiCodex}.get(ai, KetNoiAgy)(khoa, ai, *a, **kw)
