"""Tài liệu tham khảo của dự án: app tự mở link và thư mục rồi đưa chữ cho AI, nên AI nào cũng theo đúng một luật quyền."""

import ipaddress
import json
import os
import re
import socket
import subprocess
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

from .du_an import LoiDuAn
from .tien_ich import KHONG_HIEN_CUA_SO

MOI_LAN = 30_000  # số chữ trả về mỗi lần
TOI_DA_TAI = 3_000_000
CURL = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "curl.exe")
BO_QUA = {".git", "node_modules", "__pycache__", ".venv"}


def la_link(x: str) -> bool:
    return x.startswith(("http://", "https://"))


def trong(con: str, cha: str) -> bool:
    try:
        a, b = os.path.normcase(os.path.realpath(con)), os.path.normcase(os.path.realpath(cha))
    except (OSError, ValueError):
        return False
    return a == b or a.startswith(b.rstrip("\\/") + os.sep)


def _kho_github(u) -> str:
    """"chủ/kho" nếu là link một kho GitHub."""
    p = [x for x in u.path.split("/") if x]
    return f"{p[0]}/{p[1].removesuffix('.git')}" if u.hostname in ("github.com", "www.github.com") and len(p) > 1 else ""


def trang_duoc_mo(url: str, link: str) -> bool:
    """url là chính link người dùng ghi hoặc trang con của nó. Link GitHub thì tính cả kho."""
    if url == link:
        return True
    try:
        a, b = urlsplit(url), urlsplit(link)
        may, cua_link = (a.hostname or "").removeprefix("www."), (b.hostname or "").removeprefix("www.")
        if a.scheme not in ("http", "https") or a.username or a.password or a.port != b.port:
            return False
    except ValueError:
        return False
    if ".." in unquote(a.path) or "\\" in unquote(a.path) or a.query not in ("", b.query):
        return False  # tham số lạ có thể mang dữ liệu của dự án ra ngoài
    kho = _kho_github(b)
    goc = [("github.com", "/" + kho), ("raw.githubusercontent.com", "/" + kho)] if kho else [(cua_link, b.path)]
    return any(may == m and (a.path.rstrip("/") == p.rstrip("/") or a.path.startswith(p.rstrip("/") + "/")) for m, p in goc)


# ---------------- mở link ----------------
def _kiem_may(url: str) -> tuple[str, int, str]:
    """Không cho link (hay trang chuyển hướng) trỏ vào máy này hoặc mạng nội bộ."""
    try:
        u = urlsplit(url)
        may, cong = u.hostname, u.port or (443 if u.scheme == "https" else 80)
    except ValueError:
        may = ""
    if not may or u.scheme not in ("http", "https"):
        raise LoiDuAn(f"Link không đúng: {url}")
    try:
        dia_chi = [x[4][0] for x in socket.getaddrinfo(may, cong, type=socket.SOCK_STREAM)]
    except OSError:
        raise LoiDuAn(f"Không tìm thấy trang {may}. Kiểm tra lại link hoặc mạng.") from None
    if not all(ipaddress.ip_address(x.split("%")[0]).is_global for x in dia_chi):
        raise LoiDuAn(f"{may} là địa chỉ trong máy hoặc mạng nội bộ, app không mở.")
    return may, cong, dia_chi[0]


def _tai(url: str) -> tuple[str, str, str]:
    """(địa chỉ cuối, kiểu nội dung, chữ). Dùng curl có sẵn của Windows: Python không tự lấy chứng chỉ gốc còn thiếu."""
    for _ in range(6):  # tự theo chuyển hướng để kiểm từng địa chỉ
        may, cong, ip = _kiem_may(url)
        try:
            kq = subprocess.run([CURL, "-q", "-sS", "-g", "--compressed", "--proto", "=http,https", "--noproxy", "*", "--max-time", "25",
                                 "--max-filesize", str(TOI_DA_TAI), "--resolve", f"{may}:{cong}:{ip}", "-A", "Mozilla/5.0",
                                 "-w", "%{stderr}\n%{http_code}\n%{content_type}\n%{redirect_url}", "--url", url],
                                capture_output=True, stdin=subprocess.DEVNULL, timeout=40, creationflags=KHONG_HIEN_CUA_SO)
        except (OSError, subprocess.TimeoutExpired) as e:
            raise LoiDuAn(f"Không mở được trang: {e}") from None
        loi, ma, kieu, tiep = kq.stderr.decode("utf-8", "replace").replace("\r", "").rsplit("\n", 3)
        if kq.returncode:
            raise LoiDuAn(f"Không mở được trang: {loi.strip()[:300]}")
        if tiep:
            url = tiep
            continue
        if ma != "200":
            raise LoiDuAn(f"Trang trả lỗi {ma}" + (" (cần đăng nhập, riêng tư hoặc không còn)." if ma in ("401", "403", "404") else "."))
        loai, _, tham_so = kieu.partition(";")
        if not (loai.startswith("text/") or re.search(r"json|xml|javascript|yaml", loai)):
            raise LoiDuAn(f"Trang này là tệp {loai}, không phải chữ. Nhờ người dùng tải về rồi đưa thư mục chứa tệp.")
        ma_chu = re.search(r"charset=\"?([\w-]+)", tham_so)
        try:
            return url, loai, kq.stdout.decode(ma_chu.group(1) if ma_chu else "utf-8", "replace")
        except LookupError:
            return url, loai, kq.stdout.decode("utf-8", "replace")
    raise LoiDuAn("Trang chuyển hướng quá nhiều lần.")


class _LayChu(HTMLParser):
    BO = {"script", "style", "noscript", "svg", "template"}
    XUONG = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article", "pre", "title"}

    def __init__(self, goc: str):
        super().__init__()
        self.goc, self.ra, self.bo, self.link = goc, [], 0, ""

    def handle_starttag(self, the, tt):
        if the in self.BO:
            self.bo += 1
        elif the in self.XUONG:
            self.ra.append("\n" + ("#" * int(the[1]) + " " if re.fullmatch(r"h[1-6]", the) else ""))
        elif the == "a":
            h = dict(tt).get("href") or ""
            self.link = urljoin(self.goc, h) if h and not h.startswith(("#", "javascript:")) else ""

    def handle_endtag(self, the):
        if the in self.BO:
            self.bo = max(0, self.bo - 1)
        elif the in self.XUONG:
            self.ra.append("\n")
        elif the == "a" and self.link:
            self.ra.append(f" ({self.link})")
            self.link = ""

    def handle_data(self, chu):
        if not self.bo:
            self.ra.append(re.sub(r"\s+", " ", chu))


def html_ra_chu(nguon: str, goc: str) -> str:
    p = _LayChu(goc)
    p.feed(nguon)
    p.close()
    return re.sub(r"\n\s*\n+", "\n\n", "".join(p.ra)).strip()


def mo_link(url: str) -> str:
    u = urlsplit(url)
    kho = _kho_github(u)
    phan = [x for x in u.path.split("/") if x]
    if kho and len(phan) == 2:  # gốc kho: danh sách tệp và README dễ đọc hơn trang web
        try:
            cay = json.loads(_tai(f"https://api.github.com/repos/{kho}/git/trees/HEAD?recursive=1")[2])
            tep = [x["path"] for x in cay["tree"] if x.get("type") == "blob"]
        except (LoiDuAn, ValueError, KeyError):
            tep = None
        if tep is not None:
            doc = next((x for x in tep if re.fullmatch(r"readme(\.\w+)?", x, re.I)), "")
            return (f"Kho GitHub {kho}, {len(tep)} tệp. Mở một tệp: https://raw.githubusercontent.com/{kho}/HEAD/<đường dẫn tệp>\n"
                    + "\n".join(tep[:1500]) + (f"\n\n# {doc}\n" + _tai(f"https://raw.githubusercontent.com/{kho}/HEAD/{doc}")[2] if doc else ""))
    if kho and len(phan) > 4 and phan[2] == "blob":
        url = f"https://raw.githubusercontent.com/{kho}/" + "/".join(phan[3:])
    cuoi, kieu, chu = _tai(url)
    return html_ra_chu(chu, cuoi) if "html" in kieu else chu


# ---------------- thư mục và tệp trên máy ----------------
def mo_tep(duong: str) -> str:
    p = Path(duong)
    if p.is_dir():
        ds = []
        for goc, thu_muc, tep in os.walk(p):
            thu_muc[:] = sorted(x for x in thu_muc if x not in BO_QUA)
            ds += [os.path.join(goc, x) for x in sorted(tep)]
            if len(ds) >= 1500:
                ds = ds[:1500] + ["… (còn nữa, hãy mở từng thư mục con)"]
                break
        return f"Thư mục {p}:\n" + ("\n".join(ds) or "(trống)")
    if not p.is_file():
        raise LoiDuAn(f"Không thấy {duong}.")
    with open(p, "rb") as f:
        du = f.read(TOI_DA_TAI)
    if b"\0" in du[:4000] and not du.startswith((b"\xff\xfe", b"\xfe\xff")):
        raise LoiDuAn("Tệp này không phải tệp chữ. Dùng công cụ đọc tệp của bạn; không đọc được thì báo người dùng.")
    return du.decode("utf-16" if du.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig", "replace")


def mo(nguon: str, tu: int = 0) -> str:
    chu = mo_link(nguon) if la_link(nguon) else mo_tep(nguon)
    tu = max(0, tu)
    con = len(chu) - tu - MOI_LAN
    return (chu[tu:tu + MOI_LAN] or "(không có chữ)") + (f"\n\n… còn {con} chữ, gọi lại với tu={tu + MOI_LAN}" if con > 0 else "")
