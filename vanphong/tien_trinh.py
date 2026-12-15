"""Chạy tiến trình AI: biến môi trường sạch và job object của Windows.

Mỗi kết nối AI có một job object riêng, đặt cờ KILL_ON_JOB_CLOSE:
- tắt hẳn một AI (kể cả các lệnh con nó mở) = TerminateJobObject;
- app tắt, kể cả tắt đột ngột, thì Windows đóng handle và tự tắt mọi tiến trình trong job.
"""

import ctypes
import os
import sys

TREN_WINDOWS = sys.platform == "win32"

# Không để telemetry, báo lỗi và tự cập nhật chạy (danh sách "Không làm" trong docs)
ENV_CLAUDE = {"DISABLE_TELEMETRY": "1", "DISABLE_ERROR_REPORTING": "1", "DISABLE_AUTOUPDATER": "1"}


def moi_truong(ai: str, them: dict | None = None) -> dict:
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    if ai == "claude":
        env.update(ENV_CLAUDE)
        # tài khoản do người dùng chọn cho dự án (thư mục CLAUDE_CONFIG_DIR); app không đọc gì trong đó
        env.pop("CLAUDE_CONFIG_DIR", None)
    env.update(them or {})
    return env


if TREN_WINDOWS:
    from ctypes import wintypes

    _k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _k32.CreateJobObjectW.restype = wintypes.HANDLE
    _k32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    _k32.SetInformationJobObject.restype = wintypes.BOOL
    _k32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    _k32.AssignProcessToJobObject.restype = wintypes.BOOL
    _k32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    _k32.TerminateJobObject.restype = wintypes.BOOL
    _k32.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    _k32.CloseHandle.restype = wintypes.BOOL
    _k32.CloseHandle.argtypes = [wintypes.HANDLE]
    _k32.OpenProcess.restype = wintypes.HANDLE
    _k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    _k32.GetExitCodeProcess.restype = wintypes.BOOL
    _k32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]

    class _Co(ctypes.Structure):
        _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                    ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                    ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                    ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
                    ("SchedulingClass", wintypes.DWORD)]

    class _IO(ctypes.Structure):
        _fields_ = [(t, ctypes.c_uint64) for t in ("ReadOperationCount", "WriteOperationCount",
                                                    "OtherOperationCount", "ReadTransferCount",
                                                    "WriteTransferCount", "OtherTransferCount")]

    class _MoRong(ctypes.Structure):
        _fields_ = [("BasicLimitInformation", _Co), ("IoInfo", _IO), ("ProcessMemoryLimit", ctypes.c_size_t),
                    ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t),
                    ("PeakJobMemoryUsed", ctypes.c_size_t)]

    _THONG_TIN_MO_RONG = 9  # JobObjectExtendedLimitInformation
    _TAT_KHI_DONG = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE


class ViecNhom:
    """Một job object. Ngoài Windows thì không làm gì (người gọi tự kill tiến trình)."""

    def __init__(self):
        self._h = None
        if not TREN_WINDOWS:
            return
        h = _k32.CreateJobObjectW(None, None)
        if not h:
            return
        tt = _MoRong()
        tt.BasicLimitInformation.LimitFlags = _TAT_KHI_DONG
        if not _k32.SetInformationJobObject(h, _THONG_TIN_MO_RONG, ctypes.byref(tt), ctypes.sizeof(tt)):
            _k32.CloseHandle(h)
            return
        self._h = h

    @property
    def co(self) -> bool:
        return bool(self._h)

    def gan(self, proc) -> bool:
        if not self._h:
            return False
        return bool(_k32.AssignProcessToJobObject(self._h, int(proc._handle)))

    def tat(self) -> bool:
        if not self._h:
            return False
        return bool(_k32.TerminateJobObject(self._h, 1))

    def dong(self):
        h, self._h = self._h, None
        if h:
            _k32.CloseHandle(h)


def con_song(pid: int) -> bool:
    if not TREN_WINDOWS:
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False
    h = _k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    ma = wintypes.DWORD()
    ok = _k32.GetExitCodeProcess(h, ctypes.byref(ma))
    _k32.CloseHandle(h)
    return bool(ok) and ma.value == 259  # STILL_ACTIVE
