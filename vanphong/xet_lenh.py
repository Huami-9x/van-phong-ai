"""Xếp loại lệnh nhân viên xin chạy: chỉ xem (app cho qua), thường (trưởng nhóm duyệt), nhạy cảm (luôn hỏi người dùng).

Ra ngoài thư mục của việc để đọc, để chạy, hoặc tạo và xóa tệp tạm là "thường". Xóa hay ghi thứ khác ở ngoài là nhạy cảm.

Đây là lưới lọc theo mặt chữ, không đọc được ý của script. Vì vậy lệnh "thường" vẫn phải qua mắt trưởng nhóm,
và chỉ lệnh khớp hết danh sách XEM mới được tự cho qua. Không chắc thì rơi về phía hỏi nhiều hơn.
"""

import os
import re
import tempfile
from pathlib import Path

from .tai_lieu import trong

# chỗ một lệnh có thể bắt đầu: đầu dòng, sau dấu nối, trong ngoặc, hoặc sau vỏ lồng nhau
DAU = r"(?:^|[;&|\n({\"'`]|\s/c\s|\bxargs\s|-exec\s|\s-c\s|-command\s|\bsudo\s)\s*"
XOA = re.compile(DAU + r"(?:rm|del|erase|rd|rmdir|ri|unlink|shred)\b"
                r"|\b(?:Remove-Item|Clear-Content|Clear-RecycleBin|rmtree|os\.(?:remove|unlink|rmdir))\b"
                r"|\.unlink\(|\brimraf\b|\s-delete\b", re.I)
NHAY_CAM = [(ly_do, re.compile(mau, re.I)) for ly_do, mau in (
    ("cài phần mềm vào máy", r"\b(?:winget|choco|scoop|msiexec|pipx|apt|apt-get|brew)\b|\bInstall-(?:Module|Package|Script)\b"
                             r"|\buv\s+(?:tool|python)\s+install\b|\s--(?:system|user|break-system-packages)\b"
                             r"|\b(?:npm|pnpm|yarn|bun)\b[^;&|\n]*\s(?:-g|--global|global)\b|\b(?:cargo|go|gem)\s+install\b"),
    ("đổi cài đặt máy hoặc tắt chương trình khác",
     DAU + r"(?:reg|sc|kill|format|setx|attrib)(?:\.exe)?\s"
     r"|\b(?:schtasks|netsh|bcdedit|icacls|takeown|diskpart|taskkill|shutdown|winreg|runas|sudo)\b"
     r"|\b(?:Set-ItemProperty|New-ItemProperty|Set-ExecutionPolicy|Stop-Process|Stop-Service|Start-Service|New-Service"
     r"|Restart-Computer|Stop-Computer|Register-ScheduledTask|SetEnvironmentVariable)\b|\$PROFILE\b"
     r"|\bpowercfg\b[^;&|\n]*\s[/-](?:s|x|h|change|set)"),
    ("gửi hoặc tải dữ liệu qua mạng",
     r"\b(?:ssh|scp|sftp|ftp|rsync|twine|ncat|Start-BitsTransfer|certutil|bitsadmin)\b|\b(?:npm|yarn|pnpm|uv|cargo)\s+publish\b"
     r"|\bdocker\s+push\b|" + DAU + r"gh\s|\b(?:requests|httpx)\.(?:post|put|patch|delete)\b|\bupload_(?:file|folder)\b|\bwebhook\b"),
    ("đụng tới mật khẩu hoặc tài khoản",
     r"(?<!\w)\.env\b|(?<![$\w{])env:|\.(?:ssh|aws|npmrc|netrc|pypirc|claude|codex|gemini(?![\\/]+antigravity-cli[\\/]+brain[\\/]))\b|\bid_(?:rsa|ed25519)\b"
     r"|\b(?:passwords?|credentials?|secrets?|api[_-]?keys?|cmdkey|keyring|auth\.json)\b"),
    ("lệnh bị che nội dung",
     r"\s-e(?:nc|ncodedcommand)?\s+[A-Za-z0-9+/=]{24,}|\b(?:Invoke-Expression|iex|FromBase64String|b64decode)\b"
     r"|\|\s*(?:sh|bash|powershell|cmd)\b"),
)]
NGOAI = re.compile(
     r"(?<![A-Za-z0-9_])[A-Za-z]:[\\/]|(?:^|[;&|\n])\s*[A-Za-z]:\s*(?=$|[;&|\n])|(?<![\w.])\.\.(?=[\\/\s\"';]|$)"
     r"|\b(?:cd|pushd|Set-Location|ls|dir|cat|type|Get-Content|Get-ChildItem)\s+[\"']?(?:[\\/](?:[\s;\"'&|]|$)|[A-Za-z]:)"
     r"|(?<![\w.:/\\])/(?:[a-z]|tmp|home|etc|usr|mnt|var|root)/|(?<![\w\\])\\\\\w|(?<!\w)~(?=[\\/\s]|$)|\$HOME\b"
     r"|\$\{?env:(?:USERPROFILE|HOME\w*|APPDATA|LOCALAPPDATA|TEMP|TMP|ProgramFiles|SystemRoot|windir|PUBLIC|OneDrive)\b"
     r"|%(?:USERPROFILE|APPDATA|LOCALAPPDATA|TEMP|TMP|ProgramFiles|SystemRoot|windir|PUBLIC)%|\bPath\.home\b|\bexpanduser\b|\b(?:HKLM|HKCU|HKEY_\w+)\b", re.I)
# tệp tạm có tên rõ ràng: "$env:TEMP\diag.py", %TEMP%\a.log
TEP_TAM = re.compile(r"(?:\$\{?env:TE?MP\}?|%TE?MP%)[\\/](?!\.\.)[\w-][\w.\-]*(?![\w.\-*?\\/])", re.I)
GHI = re.compile(r">|\b(?:Set-Content|Add-Content|Out-File|Move-Item|Rename-Item|Copy-Item|New-Item|mklink|mv|move|cp|copy|xcopy|robocopy|ren|tee|touch|mkdir"
                 r"|write_text|write_bytes)\b|\bopen\([^)]*,\s*['\"][wax]", re.I)
# đọc riêng tư: không để trưởng nhóm tự quyết
RIENG_TU = re.compile(r"[\\/](?:Documents|Desktop|Downloads|Pictures|Videos|Music|OneDrive)\b|User Data|[\\/](?:Firefox|Thunderbird|Zalo\w*|Telegram\w*)\b", re.I)
PIP = re.compile(r"(?<!\buv )\bpip3?(?:\.exe)?\s+(?:install|uninstall)\b", re.I)
VENV = re.compile(r"(?:^|[\s\"'])(?:\.[\\/])?\.?(?:venv[\w-]*|env)[\\/]", re.I)
TAI_WEB = re.compile(r"\b(?:curl|wget|Invoke-WebRequest|Invoke-RestMethod|iwr|irm)\b", re.I)
HOST = re.compile(r"https?://([^/\s\"':]+)", re.I)
MANG_CODEX = re.compile(r"^Kết nối mạng: \w+://(\S+)\n")
KHO_THU_VIEN = {"pypi.org", "files.pythonhosted.org", "registry.npmjs.org", "registry.yarnpkg.com"}
# Codex gói lệnh trong vỏ powershell hoặc bash
VO = re.compile(r"^\s*(?:\"[^\"]*(?:powershell|pwsh|bash)(?:\.exe)?\"|(?:\S*[\\/])?(?:powershell|pwsh|bash)(?:\.exe)?)\s+"
                r"(?:-NoProfile\s+|-NonInteractive\s+)*(?:-Command|-lc|-c)\s+(['\"])(.*)\1\s*$", re.I | re.S)

PY = r"(?:python3?|py|(?:\.[\\/])?\.?venv[\\/](?:Scripts|bin)[\\/]python)(?:\.exe)?"
XEM = re.compile(
    rf"(?:{PY}|node|npm|npx|pip|uv|git|java|go|cargo|dotnet|ffmpeg|pytest)(?:\.exe)?\s+(?:--version|-V|-v|version|--list)"
    r"|git\s+(?:status|diff|log|show|check-ignore|ls-files|rev-parse|blame)(?:\s.*)?"
    r"|git\s+branch(?:\s+(?:--show-current|--list|-a|-v+|-r))*"
    r"|(?:echo|Write-Output|Write-Host|dir|ls|Get-ChildItem|type|cat|Get-Content|Select-String|findstr|grep|head|tail|wc"
    r"|Get-Command|where\.exe|which|Test-Path|pwd|Get-Location|cd|Set-Location|Select-Object|Measure-Object|Format-Table"
    r"|Format-List|Out-String|Get-Date|Get-FileHash)(?:\s.*)?"
    rf"|{PY}\s+-m\s+py_compile\s.+", re.I | re.S)
XEM_CAM = re.compile(r"[$(){}<>`%^@]|--output|--ext-diff|--textconv|--no-index|\s-O|(?:^|\s)[\"']?[\\/](?!\w(?:\s|$))")
TEP_CHAY = re.compile(r"[\w.\-\\/]+\.(?:py|js|mjs|cjs|ts|ps1|bat|cmd|sh|rb|toml)\b", re.I)
TEP_NGOAI = re.compile(r"(?<![\w])[A-Za-z]:[\\/][^\"'\n;|&<>]*?\.(?:py|js|mjs|cjs|ts|ps1|bat|cmd|sh|rb)\b", re.I)
KE_KHAI = ("pyproject.toml", "requirements.txt", "setup.py", "package.json")


def _bo_thu_muc(lenh: str, thu_muc: str) -> str:
    """Đường dẫn đầy đủ tới thư mục của việc đổi thành dấu chấm, còn lại mới là đường dẫn ra ngoài."""
    o, _, duoi = thu_muc.replace("\\", "/").strip("/").partition("/")
    mau = rf"(?:{re.escape(o)}|/{re.escape(o.rstrip(':'))})" + "".join(r"[\\/]+" + re.escape(x) for x in duoi.split("/") if x)
    return re.sub(mau + r"(?=[\\/\"'\s;)]|$)", ".", lenh, flags=re.I)


def xep_loai(lenh: str, thu_muc: str, cwd: str = "") -> tuple[str, str]:
    """("xem" | "thuong" | "nhay_cam", vì sao phải hỏi người dùng)"""
    ngoai_san = bool(cwd) and not trong(cwd if os.path.isabs(cwd) else os.path.join(thu_muc, cwd), thu_muc)
    mang = MANG_CODEX.match(lenh)
    if mang:
        if mang.group(1) not in KHO_THU_VIEN:
            return "nhay_cam", "gửi hoặc tải dữ liệu qua mạng"
        lenh = lenh[mang.end():]
    vo = VO.match(lenh)
    chu = _bo_thu_muc(vo.group(2) if vo else lenh, thu_muc).strip()
    if not chu:
        return "nhay_cam", "không rõ lệnh làm gì"
    for ly_do, mau in NHAY_CAM:
        if mau.search(chu):
            return "nhay_cam", ly_do
    khong_tam = TEP_TAM.sub("tep_tam", chu)
    ngoai = ngoai_san or bool(NGOAI.search(khong_tam))
    if ngoai:
        if RIENG_TU.search(khong_tam):
            return "nhay_cam", "đọc chỗ có thể chứa tệp riêng của bạn"
        # từng câu lệnh (giữ nguyên ống dẫn): câu chỉ đụng tệp tạm thì bỏ qua, câu có biến thì không rõ nó trỏ đâu nên vẫn hỏi
        for x in re.split(r"[;\n]+|&&", khong_tam):
            ro_rang = re.fullmatch(r"\s*(?:Remove-Item|rm|del|ri)((?:\s*,?\s*[\"']?tep_tam[\"']?)+)(?:\s+-(?:Force|ErrorAction\s+\w+))*\s*", x, re.I)
            if XOA.search(x) and not ro_rang:
                return "nhay_cam", "xóa tệp trong khi có đụng tới chỗ ngoài thư mục của việc"
            if GHI.search(re.sub(r"\d?>&\d|\d?>\s*(?:\$null|nul|/dev/null)\b", "", x, flags=re.I)) and (ngoai_san or NGOAI.search(x)):
                return "nhay_cam", "ghi tệp ở ngoài thư mục của việc"
    doan = [x.strip() for x in re.split(r"[;\n&|]+", chu) if x.strip()]
    for x in doan:
        if PIP.search(x) and not VENV.search(x):
            return "nhay_cam", "cài phần mềm vào máy"
        if TAI_WEB.search(x) and not (HOST.findall(x) and set(HOST.findall(x)) <= {"localhost", "127.0.0.1"}):
            return "nhay_cam", "gửi hoặc tải dữ liệu qua mạng"
    if not mang and not ngoai and not XOA.search(chu) and not XEM_CAM.search(chu) and all(XEM.fullmatch(x) for x in doan):
        return "xem", ""
    return "thuong", ""


def tep_lien_quan(lenh: str, thu_muc: str) -> list[tuple[str, str]]:
    """[(tên, nội dung)] các script lệnh sẽ chạy và tệp khai báo thư viện, để người duyệt đọc đúng thứ sắp chạy."""
    ten = [m.group(0) for m in TEP_CHAY.finditer(_bo_thu_muc(lenh, thu_muc))]
    if re.search(r"\b(?:install|sync|add|ci)\b", lenh):
        ten += KE_KHAI
    # script ở ngoài (tệp tạm, việc khác) cũng phải được đọc trước khi duyệt
    mo_rong = re.sub(r"\$\{?env:TE?MP\}?|%TE?MP%", lambda _: tempfile.gettempdir(), lenh, flags=re.I)
    ten += [x for x in TEP_NGOAI.findall(mo_rong) if not trong(x, thu_muc)]
    kq = {}
    for x in ten:
        p = Path(thu_muc, x)
        if x not in kq and (os.path.isabs(x) or trong(str(p), thu_muc)) and p.is_file():
            kq[x] = p.read_text("utf-8", errors="replace")
    return list(kq.items())
