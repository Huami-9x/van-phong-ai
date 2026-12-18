"""Phòng Kiểm định (docs/thiet-ke/KIEM-DINH.md): kế hoạch xong thì hỏi người dùng, mỗi hãng AI rà toàn dự án
(chỉ đọc, phiên mới, không biết chuyện của đội), rồi trưởng nhóm kiểm định (khác hãng với trưởng nhóm dự án) gộp lỗi."""

import re
import threading
import time
import unicodedata

from .du_an import LoiDuAn, git

AI_RA = ("claude", "antigravity", "codex")  # DeepSeek tính tiền theo token: không dùng
DONG_LOI = re.compile(r"^\s*- \[(nghiêm trọng|nên sửa|nhỏ)\]\s*(.+)$")
DONG_BO = re.compile(r"^\s*- BỎ\s+((?:R\d+[,\s]*)+)\|\s*(.*)$")
DONG_XET = re.compile(r"^\s*[-*]?\s*\**(RÚT|GIỮ|ĐẠT|CHƯA)\**\s+\**\[?K(\d+)\]?\**\s*[|:—–-]?\s*(.*)$", re.I)
SO_VONG = 3  # người dùng chọn: sau 3 vòng chưa thống nhất thì hỏi người dùng

LD_RA = ("Bạn là người kiểm định độc lập của một phòng kiểm định. Chỉ đọc, không sửa gì, không chạy lệnh. Trả lời bằng tiếng Việt.\n"
         "Rà TOÀN BỘ dự án trong thư mục hiện tại (tự mở và đọc các tệp), xem kỹ hơn các tệp đã đổi gần đây.\n"
         "Liệt kê từng lỗi đúng một dòng, đúng mẫu:\n- [nghiêm trọng|nên sửa|nhỏ] tệp:dòng | mô tả lỗi | cách sửa\n"
         "Không thấy lỗi thì ghi đúng: Không thấy lỗi.")
LD_GOP = ("Bạn là trưởng nhóm của phòng kiểm định độc lập. Chỉ đọc, không sửa gì, không chạy lệnh. Trả lời bằng tiếng Việt.\n"
          "Bạn nhận các lỗi do nhiều người rà tìm ra, mỗi lỗi có mã R1, R2... Mở code ra kiểm từng lỗi rồi chốt danh sách:\n"
          "- Gộp các lỗi trùng nhau thành một dòng.\n- Bỏ lỗi sai (code không như mô tả) hoặc không đáng sửa.\n"
          "Mỗi lỗi giữ lại viết đúng một dòng: - [nghiêm trọng|nên sửa|nhỏ] tệp:dòng | mô tả | cách sửa | R1, R3\n"
          "Mỗi lỗi bỏ viết đúng một dòng: - BỎ R2 | lý do\n"
          "Mọi mã R phải có mặt đúng một lần: trong một lỗi giữ lại hoặc trong một dòng BỎ.")
LD_XET = ("Bạn là trưởng nhóm của phòng kiểm định độc lập. Chỉ đọc, không sửa gì, không chạy lệnh. Trả lời bằng tiếng Việt.\n"
          "Trưởng nhóm dự án bác bỏ một số lỗi phòng bạn tìm ra. Mở code ra xem lý do của họ có đúng không, rồi với mỗi lỗi viết đúng một dòng:\n"
          "- RÚT K12 | lý do (họ đúng, đây không phải lỗi hoặc không đáng sửa)\n- GIỮ K12 | lý do (vẫn là lỗi, giải thích vì sao lý do của họ chưa đúng)")
LD_KIEM_LAI = ("Bạn là người kiểm định độc lập. Chỉ đọc, không sửa gì, không chạy lệnh. Trả lời bằng tiếng Việt.\n"
               "Các lỗi bạn tìm ra trước đây đã được sửa. Mở code ra xem từng lỗi đã sửa đúng và đủ chưa, rồi với mỗi lỗi viết đúng một dòng:\n"
               "- ĐẠT K12 | nhận xét ngắn\n- CHƯA K12 | còn thiếu gì, sai ở đâu")


def tach_loi(chu: str) -> list[dict]:
    """Dòng "- [mức] vị trí | mô tả | cách sửa | ..." thành dict; phần sau cách sửa để ở "them"."""
    kq = []
    for d in (chu or "").splitlines():
        m = DONG_LOI.match(d)
        if m:
            p = [x.strip() for x in m.group(2).split("|")]
            kq.append({"muc": m.group(1), "vi_tri": p[0], "mo_ta": p[1] if len(p) > 1 else "",
                       "cach_sua": p[2] if len(p) > 2 else "", "them": " ".join(p[3:])})
    return kq


def doc_xet(chu: str) -> dict:
    """Dòng "- RÚT K12 | lý do" / "- GIỮ K12 | lý do" của trưởng kiểm định → {12: ("RÚT", "lý do")}; chịu được chữ đậm, ngoặc, dấu dựng sẵn hay tổ hợp."""
    kq = {}
    for d in unicodedata.normalize("NFC", chu or "").splitlines():
        m = DONG_XET.match(d)
        if m:
            kq[int(m.group(2))] = (m.group(1).upper(), m.group(3).strip())
    return kq


class PhanKiemDinh:
    def _ai_kiem_dinh(self) -> list[str]:
        return [a for a in AI_RA if self._ai_dung_duoc(a)]

    def kd_xet_hoi(self):
        """Sau lượt trưởng nhóm: kế hoạch đã duyệt, đã có việc xong, không còn việc mở, không còn tin chờ thì hỏi một lần."""
        db, moc = self.db, self.db.lay_cd("ke_hoach_duyet") if self.db else None
        if moc is None or str(db.lay_cd("kd_da_hoi", "")) == str(moc) or any(x["loai"] == "kiem_dinh" for x in self.ds_the()):
            return
        if db.mot("SELECT 1 AS c FROM viec WHERE trang_thai NOT IN ('xong','huy')") or \
                not db.mot("SELECT 1 AS c FROM viec WHERE ma>? AND trang_thai='xong'", (moc,)) or \
                db.mot("SELECT 1 AS c FROM hang_doi WHERE ma_luot IS NULL") or \
                db.mot("SELECT 1 AS c FROM kiem_dinh WHERE trang_thai IN ('dang_ra','dang_gop')"):
            return
        ai = self._ai_kiem_dinh()
        if not ai:
            return
        db.dat_cd("kd_da_hoi", moc)
        ten = ", ".join(self.ten_ai(a) for a in ai)
        self.them_the("kiem_dinh", {"ai": ai, "ngan": "Kế hoạch xong. Đưa vào phòng Kiểm định?",
                                    "chi_tiet": f"{ten} sẽ rà toàn dự án, mỗi AI một phiên mới, chỉ đọc. "
                                                f"Một AI khác hãng với trưởng nhóm gộp lỗi rồi bàn với trưởng nhóm. "
                                                f"Tốn khoảng {len(ai) + 1} lượt, chưa tính các vòng bàn lỗi."})

    def the_kiem_dinh(self, the: dict, d: dict):
        if d.get("chon") != "kiem_dinh":
            self.he_thong("Bạn chọn không kiểm định kế hoạch này.")
            return
        ai = self._ai_kiem_dinh()
        if not ai:
            self.he_thong("Không còn AI nào có lượt để kiểm định.")
            return
        id_ = self.db.them("kiem_dinh", {"moc": self.db.lay_cd("ke_hoach_moc"), "trang_thai": "dang_ra", "luc": time.time()})
        for a in ai:
            self.db.them("kd_nguoi_ra", {"kd": id_, "ai": a, "trang_thai": "dang_ra"})
        self.he_thong(f"Phòng Kiểm định: {', '.join(self.ten_ai(a) for a in ai)} đang rà toàn dự án.")
        self._nen(self._kd_chay, id_, ai)

    def _kd_chay(self, id_: int, ai: list[str]):
        th = [threading.Thread(target=self._kd_ra, args=(id_, a), daemon=True) for a in ai]
        for x in th:
            x.start()
        for x in th:
            x.join()
        self._kd_gop(id_)

    def _kd_ra(self, id_: int, ai: str):
        du_an, moc, b = self.du_an["duong_dan"], self.db.mot("SELECT moc FROM kiem_dinh WHERE id=?", (id_,))["moc"], time.time()
        doi = git(du_an, "diff", "--stat", moc, "HEAD")[1].strip() if moc else ""
        tin = (f"Mục tiêu của kế hoạch đã duyệt:\n{self.db.lay_cd('ke_hoach_chu', '') or '(không ghi)'}\n\n"
               f"Các tệp đã đổi từ lúc duyệt kế hoạch:\n{doi or '(không rõ, rà đều cả dự án)'}")
        kq = self._mot_luot(ai, du_an, LD_RA, tin, "chi_doc", self._chinh_sach_chi_doc(du_an))
        loi, chu = kq.get("loi"), (kq.get("van_ban") or "").strip()
        dong = [d.strip() for d in chu.splitlines() if d.strip()]
        if not loi and not tach_loi(chu) and not (dong and len(dong) <= 2 and dong[-1].startswith("Không thấy lỗi")):  # kèm giải thích dài thường là không đọc được
            loi = "trả lời không đúng mẫu: " + chu[:300]
        self.db.chay("UPDATE kd_nguoi_ra SET trang_thai=?, nhan_xet=?, giay=? WHERE kd=? AND ai=?",
                     ("loi" if loi else "xong", str(loi)[:500] if loi else chu, time.time() - b, id_, ai))
        if loi:
            self.he_thong(f"Phòng Kiểm định: {self.ten_ai(ai)} không rà được ({str(loi)[:200]}).")

    def _kd_gop(self, id_: int):
        """Đánh mã R cho mọi lỗi, nhờ trưởng nhóm kiểm định gộp. Mã nào trưởng kiểm định không nhắc tới thì giữ nguyên lỗi đó."""
        db = self.db
        tho = [{**x, "ai": r["ai"]} for r in db.nhieu("SELECT * FROM kd_nguoi_ra WHERE kd=? AND trang_thai='xong' ORDER BY ai", (id_,))
               for x in tach_loi(r["nhan_xet"])]
        for i, x in enumerate(tho, 1):
            x["ma"] = f"R{i}"
        tn = (self.truong_nhom() or {}).get("ai")
        truong = next((a for a in self._ai_kiem_dinh() if a != tn), "")
        db.chay("UPDATE kiem_dinh SET trang_thai='dang_gop', truong_kd=? WHERE id=?", (truong or None, id_))
        chot, bo = [], {}
        if tho and truong:
            du_an = self.du_an["duong_dan"]
            tin = "Các lỗi người rà tìm ra:\n" + "\n".join(
                f"{x['ma']} [{x['muc']}] {x['vi_tri']} | {x['mo_ta']} | {x['cach_sua']} (người rà: {self.ten_ai(x['ai'])})" for x in tho)
            kq = self._mot_luot(truong, du_an, LD_GOP, tin, "chi_doc", self._chinh_sach_chi_doc(du_an))
            if kq.get("loi"):
                self.he_thong(f"Phòng Kiểm định: trưởng nhóm kiểm định ({self.ten_ai(truong)}) không gộp được ({str(kq['loi'])[:200]}). Giữ nguyên mọi lỗi.")
            else:
                chot = tach_loi(kq.get("van_ban"))
                for d in (kq.get("van_ban") or "").splitlines():
                    m = DONG_BO.match(d)
                    if m:
                        for r in re.findall(r"R\d+", m.group(1)):
                            bo[r] = m.group(2).strip() or "(không ghi lý do)"
        theo_ma = {x["ma"]: x for x in tho}
        da_nhac = set(bo)
        for x in chot:
            ma = [r for r in re.findall(r"R\d+", x["them"]) if r in theo_ma]
            da_nhac.update(ma)
            ai = sorted({theo_ma[r]["ai"] for r in ma}) or [truong]
            self._kd_them_loi(id_, x, ai, "dang_ban")
        for x in tho:
            if x["ma"] in bo:
                lo = self._kd_them_loi(id_, x, [x["ai"]], "loai")
                db.them("kd_trao_doi", {"loi": lo, "ben": "kiem_dinh", "noi_dung": "Bỏ: " + bo[x["ma"]], "luc": time.time()})
            elif x["ma"] not in da_nhac:
                self._kd_them_loi(id_, x, [x["ai"]], "dang_ban")
        db.chay("UPDATE kiem_dinh SET trang_thai=? WHERE id=?", ("dang_ban" if tho else "xong", id_))
        con = db.nhieu("SELECT muc, COUNT(*) AS n FROM kd_loi WHERE kd=? AND trang_thai='dang_ban' GROUP BY muc", (id_,))
        so = ", ".join(f"{r['n']} {r['muc']}" for r in con)
        self.he_thong(f"Phòng Kiểm định: {sum(r['n'] for r in con)} lỗi cần bàn ({so})" + (f", bỏ {len(bo)} lỗi sai" if bo else "") + "." if con
                      else "Phòng Kiểm định: không thấy lỗi nào.")
        self._kd_gui_tn(id_)

    def _kd_them_loi(self, id_: int, x: dict, ai: list[str], trang_thai: str) -> int:
        return self.db.them("kd_loi", {"kd": id_, "muc": x["muc"], "vi_tri": x["vi_tri"][:300], "mo_ta": x["mo_ta"][:2000],
                                       "cach_sua": x["cach_sua"][:2000], "nguoi_tim": ", ".join(a for a in ai if a),
                                       "trang_thai": trang_thai})

    # ---------- bàn lỗi: trưởng nhóm dự án ↔ trưởng nhóm kiểm định, tối đa SO_VONG vòng ----------
    def _kd_ghi(self, loi: int, ben: str, noi_dung: str):
        self.db.them("kd_trao_doi", {"loi": loi, "ben": ben, "noi_dung": noi_dung[:3000], "luc": time.time()})

    def _kd_dang_ban(self):
        return self.db.mot("SELECT * FROM kiem_dinh WHERE trang_thai='dang_ban' ORDER BY id DESC LIMIT 1") if self.db else None

    def _kd_dong_loi(self, x) -> str:
        return f"K{x['id']} [{x['muc']}] {x['vi_tri']} | {x['mo_ta']} | {x['cach_sua']}"

    def _kd_lich_su(self, loi: int) -> str:
        ten = {"du_an": "Trưởng nhóm dự án", "kiem_dinh": "Trưởng kiểm định", "app": "App", "nguoi_dung": "Người dùng", "kiem_lai": "Kiểm lại"}
        return "".join(f"\n  (trước) {ten.get(r['ben'], r['ben'])}: {r['noi_dung']}"
                       for r in self.db.nhieu("SELECT * FROM kd_trao_doi WHERE loi=? ORDER BY id", (loi,)))

    def _kd_gui_tn(self, id_: int):
        """Gửi trưởng nhóm dự án các lỗi chưa gửi trong vòng này (vong 0 → 1)."""
        ds = self.db.nhieu("SELECT * FROM kd_loi WHERE kd=? AND trang_thai='dang_ban' AND vong=0 ORDER BY id", (id_,))
        if not ds:
            self.db.chay("UPDATE kd_loi SET vong=1 WHERE kd=? AND trang_thai='dang_ban' AND vong=0", (id_,))
            return self._kd_xet_xong(id_)
        self.db.chay("UPDATE kd_loi SET vong=1 WHERE kd=? AND trang_thai='dang_ban' AND vong=0", (id_,))
        self._kd_nhan_tn(ds, "Phòng Kiểm định (độc lập, đã rà toàn dự án) gửi các lỗi dưới đây.")

    def _kd_nhan_tn(self, ds: list, dau: str):
        tn = self.truong_nhom()
        if not tn:
            return
        self.xep_hang(tn["ma"], 0, f"{dau}\nTrả lời TỪNG lỗi bằng công cụ tra_loi_kiem_dinh: dong_y=true kèm phương án sửa, hoặc dong_y=false kèm lý do "
                      f"bác bỏ. Chưa giao việc sửa: phòng Kiểm định bàn xong, app sẽ báo.\n\n"
                      + "\n".join(f"{self._kd_dong_loi(x)} (vòng {x['vong']}/{SO_VONG}){self._kd_lich_su(x['id'])}" for x in ds))

    def cc_tra_loi_kiem_dinh(self, kn, t, ts):
        kd = self._kd_dang_ban()
        if not kd:
            raise LoiDuAn("Không có đợt kiểm định nào đang bàn.")
        ghi, sai = [], []
        for x in ts.get("tra_loi") or []:
            ma = int(re.sub(r"\D", "", str(x.get("ma", ""))) or 0)
            nd = str(x.get("noi_dung") or "").strip()
            loi = self.db.mot("SELECT * FROM kd_loi WHERE id=? AND kd=? AND trang_thai='dang_ban'", (ma, kd["id"]))
            if not loi or not nd:
                sai.append(f"K{ma}")
                continue
            dong_y = bool(x.get("dong_y"))
            self.db.chay("UPDATE kd_loi SET trang_thai=? WHERE id=?", ("se_sua" if dong_y else "cho_kd", ma))
            self._kd_ghi(ma, "du_an", ("Đồng ý: " if dong_y else "Bác bỏ: ") + nd)
            ghi.append(f"K{ma}")
        con = [f"K{r['id']}" for r in self.db.nhieu("SELECT id FROM kd_loi WHERE kd=? AND trang_thai='dang_ban'", (kd["id"],))]
        return (f"Đã ghi {len(ghi)} câu trả lời." + (f" Không ghi được (sai mã, lỗi không còn chờ, hoặc thiếu noi_dung): {', '.join(sai)}." if sai else "")
                + (f" Còn chưa trả lời: {', '.join(con)}." if con else " Đã trả lời đủ, chờ phòng Kiểm định."))

    def kd_sau_luot(self):
        """Sau lượt trưởng nhóm dự án: lỗi chưa trả lời thì nhắc một lần, vẫn thiếu thì hỏi người dùng; lỗi bị bác bỏ thì gửi trưởng kiểm định.
        Đợt đang chờ sửa: lỗi chưa giao thì nhắc một lần."""
        tn = self.truong_nhom()
        if not self.db or not tn or self.db.mot("SELECT 1 AS c FROM hang_doi WHERE thanh_vien=? AND ma_luot IS NULL", (tn["ma"],)):
            return
        sua = self.db.mot("SELECT * FROM kiem_dinh WHERE trang_thai='cho_sua' ORDER BY id DESC LIMIT 1")
        if sua:
            sot = self.db.nhieu("SELECT * FROM kd_loi WHERE kd=? AND trang_thai='se_sua' AND nhac=0 ORDER BY id", (sua["id"],))
            if sot:
                self.db.chay(f"UPDATE kd_loi SET nhac=1 WHERE id IN ({','.join('?' * len(sot))})", [x["id"] for x in sot])
                self._kd_nhan_giao(sot, "Bạn chưa giao sửa các lỗi kiểm định sau.")
            else:
                self.kd_xet_kiem_lai(sua["id"])
        kd = self._kd_dang_ban()
        if not kd:
            return
        thieu = self.db.nhieu("SELECT * FROM kd_loi WHERE kd=? AND trang_thai='dang_ban' AND vong>0 ORDER BY id", (kd["id"],))
        chua_nhac = [x for x in thieu if not x["nhac"]]
        if chua_nhac:
            self.db.chay(f"UPDATE kd_loi SET nhac=1 WHERE id IN ({','.join('?' * len(chua_nhac))})", [x["id"] for x in chua_nhac])
            return self._kd_nhan_tn(chua_nhac, "Bạn chưa trả lời các lỗi kiểm định sau.")
        for x in thieu:
            self.db.chay("UPDATE kd_loi SET trang_thai='cho_ban' WHERE id=?", (x["id"],))
            self._kd_ghi(x["id"], "app", "Trưởng nhóm dự án không trả lời dù đã được nhắc.")
        if self.db.mot("SELECT 1 AS c FROM kd_loi WHERE kd=? AND trang_thai='cho_kd'", (kd["id"],)):
            self.db.chay("UPDATE kiem_dinh SET trang_thai='kd_xem' WHERE id=?", (kd["id"],))
            self._nen(self._kd_xet, kd["id"])
        else:
            self._kd_xet_xong(kd["id"])

    def _kd_xet(self, id_: int):
        """Trưởng kiểm định xem các lỗi bị bác bỏ: rút, hoặc giữ (sang vòng sau; hết vòng thì hỏi người dùng)."""
        ds = self.db.nhieu("SELECT * FROM kd_loi WHERE kd=? AND trang_thai='cho_kd' ORDER BY id", (id_,))
        truong, du_an = self.db.mot("SELECT truong_kd FROM kiem_dinh WHERE id=?", (id_,))["truong_kd"], self.du_an["duong_dan"]
        xet, loi, chu = {}, "không còn AI làm trưởng kiểm định", ""
        if truong and self._ai_dung_duoc(truong):
            tin = "Trưởng nhóm dự án bác bỏ các lỗi sau:\n\n" + "\n".join(
                f"{self._kd_dong_loi(x)}\n  Trưởng nhóm dự án: {self.db.mot('SELECT noi_dung FROM kd_trao_doi WHERE loi=? AND ben=? ORDER BY id DESC', (x['id'], 'du_an'))['noi_dung'].removeprefix('Bác bỏ: ')}"
                f"{self._kd_lich_su(x['id'])}" for x in ds)
            for lan in range(2):  # trả lời không có dòng nào đúng mẫu thì hỏi lại một lần
                kq = self._mot_luot(truong, du_an, LD_XET if not lan else LD_XET + "\nLần trước bạn chưa viết đúng mẫu: mỗi lỗi một dòng bắt đầu bằng '- RÚT K' hoặc '- GIỮ K'.",
                                    tin, "chi_doc", self._chinh_sach_chi_doc(du_an))
                chu, loi = (kq.get("van_ban") or "").strip(), kq.get("loi")
                xet = doc_xet(chu)
                if loi or xet:
                    break
            else:
                loi = "trả lời không đúng mẫu"
        if loi:
            self.he_thong(f"Phòng Kiểm định: trưởng kiểm định không xét được ({str(loi)[:200]}). Các lỗi bị bác bỏ chờ bạn quyết.")
        gui = []
        for x in ds:
            if loi:
                self.db.chay("UPDATE kd_loi SET trang_thai='cho_ban' WHERE id=?", (x["id"],))
                self._kd_ghi(x["id"], "app", f"Trưởng kiểm định không xét được ({str(loi)[:200]})." + (f" Trả lời của nó: {chu[:1500]}" if chu else ""))
                continue
            kieu, ly = xet.get(x["id"], ("GIỮ", "(trưởng kiểm định không trả lời lỗi này)"))
            self._kd_ghi(x["id"], "kiem_dinh", ("Rút: " if kieu == "RÚT" else "Giữ: ") + ly)
            if kieu == "RÚT":
                self.db.chay("UPDATE kd_loi SET trang_thai='bac_bo' WHERE id=?", (x["id"],))
            elif x["vong"] >= SO_VONG:
                self.db.chay("UPDATE kd_loi SET trang_thai='cho_ban' WHERE id=?", (x["id"],))
            else:
                self.db.chay("UPDATE kd_loi SET trang_thai='dang_ban', vong=vong+1, nhac=0 WHERE id=?", (x["id"],))
                gui.append(x["id"])
        self.db.chay("UPDATE kiem_dinh SET trang_thai='dang_ban' WHERE id=?", (id_,))
        if gui:
            ds = self.db.nhieu(f"SELECT * FROM kd_loi WHERE id IN ({','.join('?' * len(gui))}) ORDER BY id", gui)
            self._kd_nhan_tn(ds, "Phòng Kiểm định vẫn giữ các lỗi dưới đây sau khi xem lý do của bạn.")
        else:
            self._kd_xet_xong(id_)

    def _kd_xet_xong(self, id_: int):
        """Hết lỗi đang bàn: lỗi chờ người dùng thì hiện một thẻ gộp; không còn thì đợt chuyển sang chờ sửa hoặc xong."""
        if self.db.mot("SELECT 1 AS c FROM kd_loi WHERE kd=? AND trang_thai IN ('dang_ban','cho_kd')", (id_,)):
            return
        cho = self.db.nhieu("SELECT * FROM kd_loi WHERE kd=? AND trang_thai='cho_ban' ORDER BY id", (id_,))
        if cho:
            self.db.chay("UPDATE kiem_dinh SET trang_thai='cho_ban' WHERE id=?", (id_,))
            self.xoa_the_loai("kd_cho_ban", kd=id_)
            self.them_the("kd_cho_ban", self._kd_du_lieu_the(id_, cho))
            return self.he_thong(f"Phòng Kiểm định: {len(cho)} lỗi hai bên chưa thống nhất, chờ bạn quyết.")
        dem = {r["trang_thai"]: r["n"] for r in self.db.nhieu("SELECT trang_thai, COUNT(*) AS n FROM kd_loi WHERE kd=? GROUP BY trang_thai", (id_,))}
        self.db.chay("UPDATE kiem_dinh SET trang_thai=? WHERE id=?", ("cho_sua" if dem.get("se_sua") else "xong", id_))
        ten = {"dat": "đã sửa đạt", "se_sua": "sẽ sửa", "bac_bo": "rút sau khi bàn", "bo_qua": "bạn bỏ qua", "da_sua": "đã sửa, chưa kiểm lại được"}
        self.he_thong("Phòng Kiểm định: " + ", ".join(f"{dem[k]} lỗi {v}" for k, v in ten.items() if dem.get(k)) + ".")
        sot = self.db.nhieu("SELECT * FROM kd_loi WHERE kd=? AND trang_thai='se_sua' ORDER BY id", (id_,))
        if sot:
            self.db.chay("UPDATE kd_loi SET nhac=0 WHERE kd=? AND trang_thai='se_sua'", (id_,))
            self._kd_nhan_giao(sot, "Phòng Kiểm định đã bàn xong với bạn. Giao việc sửa các lỗi dưới đây.")

    # ---------- giao sửa và kiểm lại ----------
    def _kd_phuong_an(self, loi: int) -> str:
        r = self.db.mot("SELECT noi_dung FROM kd_trao_doi WHERE loi=? AND ben IN ('du_an','nguoi_dung') ORDER BY id DESC", (loi,))
        return (r["noi_dung"] if r else "").removeprefix("Đồng ý: ")

    def _kd_nhan_giao(self, ds: list, dau: str):
        tn = self.truong_nhom()
        if tn:
            self.xep_hang(tn["ma"], 0, f"{dau}\nDùng giao_viec như thường (gộp các lỗi cùng tệp vào một việc nếu hợp) và ghi mã lỗi vào trường "
                          f"loi_kiem_dinh. Không cần trình kế hoạch mới.\n\n"
                          + "\n".join(f"{self._kd_dong_loi(x)}\n  Phương án: {self._kd_phuong_an(x['id'])}" for x in ds))

    def kd_gan_viec(self, ma_viec: int, ds) -> str:
        """giao_viec có loi_kiem_dinh: gắn các lỗi "sẽ sửa" vào việc. Trả lời một câu cho trưởng nhóm."""
        ma = [int(re.sub(r"\D", "", str(x)) or 0) for x in (ds if isinstance(ds, list) else str(ds or "").split(","))]
        ma = [m for m in ma if m]
        if not ma:
            return ""
        gan = [m for m in ma if self.db.chay("UPDATE kd_loi SET trang_thai='dang_sua', viec=? WHERE id=? AND trang_thai='se_sua'", (ma_viec, m)).rowcount]
        sai = [f"K{m}" for m in ma if m not in gan]
        return (f" Gắn {len(gan)} lỗi kiểm định." if gan else "") + (f" Không gắn được {', '.join(sai)} (sai mã hoặc lỗi không ở trạng thái sẽ sửa)." if sai else "")

    def kd_viec_doi(self, ma_viec: int, trang_thai: str):
        """Việc sửa lỗi kiểm định xong thì lỗi thành "đã sửa"; việc hủy thì lỗi trở về "sẽ sửa"."""
        if not self.db:
            return
        r = self.db.mot("SELECT kd FROM kd_loi WHERE viec=? AND trang_thai='dang_sua'", (ma_viec,))
        if not r:
            return
        if trang_thai == "xong":
            self.db.chay("UPDATE kd_loi SET trang_thai='da_sua' WHERE viec=? AND trang_thai='dang_sua'", (ma_viec,))
        else:
            self.db.chay("UPDATE kd_loi SET trang_thai='se_sua', viec=NULL, nhac=0 WHERE viec=? AND trang_thai='dang_sua'", (ma_viec,))
        self.kd_xet_kiem_lai(r["kd"])

    def kd_xet_kiem_lai(self, id_: int):
        """Hết việc sửa đang chạy và lỗi chưa giao đều đã được nhắc: hiện thẻ "Đã sửa N lỗi. Kiểm lại?" (ghi kèm lỗi chưa giao)."""
        if not self.db.mot("SELECT 1 AS c FROM kiem_dinh WHERE id=? AND trang_thai='cho_sua'", (id_,)) or \
                self.db.mot("SELECT 1 AS c FROM kd_loi WHERE kd=? AND (trang_thai='dang_sua' OR (trang_thai='se_sua' AND nhac=0))", (id_,)) or \
                any(x["loai"] == "kd_kiem_lai" and x.get("kd") == id_ for x in self.ds_the()):
            return
        da = self.db.nhieu("SELECT * FROM kd_loi WHERE kd=? AND trang_thai='da_sua' ORDER BY id", (id_,))
        sot = self.db.nhieu("SELECT * FROM kd_loi WHERE kd=? AND trang_thai='se_sua' ORDER BY id", (id_,))
        if not da and not sot:
            return
        self.them_the("kd_kiem_lai", {"kd": id_, "ngan": f"Đã sửa {len(da)} lỗi kiểm định. Kiểm lại?" if da else
                                      f"Còn {len(sot)} lỗi kiểm định chưa được giao sửa",
                                      "da_sua": [{"ma": x["id"], "mo_ta": x["mo_ta"], "viec": x["viec"]} for x in da],
                                      "chua_giao": [{"ma": x["id"], "muc": x["muc"], "mo_ta": x["mo_ta"]} for x in sot]})

    def the_kd_kiem_lai(self, the: dict, d: dict):
        id_, chon = the["kd"], d.get("chon")
        if chon == "kiem_lai":
            if not self.db.mot("SELECT 1 AS c FROM kd_loi WHERE kd=? AND trang_thai='da_sua'", (id_,)):
                raise LoiDuAn("Chưa có lỗi nào sửa xong để kiểm lại.")
            self.db.chay("UPDATE kiem_dinh SET trang_thai='kiem_lai' WHERE id=?", (id_,))
            self.he_thong("Phòng Kiểm định: đang kiểm lại các lỗi đã sửa.")
            self._nen(self._kd_kiem_lai, id_)
        elif chon == "nhac":
            sot = self.db.nhieu("SELECT * FROM kd_loi WHERE kd=? AND trang_thai='se_sua' ORDER BY id", (id_,))
            self.db.chay("UPDATE kd_loi SET nhac=1 WHERE kd=? AND trang_thai='se_sua'", (id_,))
            self._kd_nhan_giao(sot, "Người dùng nhắc: giao sửa các lỗi kiểm định sau.")
        else:
            self.db.chay("UPDATE kiem_dinh SET trang_thai='xong' WHERE id=?", (id_,))
            self.he_thong("Phòng Kiểm định: bạn chọn kết thúc đợt kiểm định, không kiểm lại.")

    def _kd_kiem_lai(self, id_: int):
        """Mỗi lỗi đã sửa: AI đã tìm ra nó xem lại (AI đó hết lượt thì AI khác). Chưa đạt thì quay lại bàn, vòng mới."""
        con = self._ai_kiem_dinh()
        theo_ai = {}
        for x in self.db.nhieu("SELECT * FROM kd_loi WHERE kd=? AND trang_thai='da_sua' ORDER BY id", (id_,)):
            ai = next((a for a in x["nguoi_tim"].split(", ") if a in con), con[0] if con else "")
            if ai:
                theo_ai.setdefault(ai, []).append(x)
        th = [threading.Thread(target=self._kd_kiem_lai_mot, args=(ai, ds), daemon=True) for ai, ds in theo_ai.items()]
        for x in th:
            x.start()
        for x in th:
            x.join()
        if not theo_ai:
            self.he_thong("Phòng Kiểm định: không còn AI nào có lượt để kiểm lại.")
        self.db.chay("UPDATE kiem_dinh SET trang_thai='dang_ban' WHERE id=?", (id_,))
        self._kd_gui_tn(id_)

    def _kd_kiem_lai_mot(self, ai: str, ds: list):
        du_an = self.du_an["duong_dan"]
        tin = "Kiểm lại các lỗi đã sửa:\n\n" + "\n".join(
            f"{self._kd_dong_loi(x)}\n  Phương án đã thống nhất: {self._kd_phuong_an(x['id'])} (việc #{x['viec']})" for x in ds)
        xet, loi = {}, None
        for lan in range(2):
            kq = self._mot_luot(ai, du_an, LD_KIEM_LAI if not lan else LD_KIEM_LAI + "\nLần trước bạn chưa viết đúng mẫu: mỗi lỗi một dòng bắt đầu bằng '- ĐẠT K' hoặc '- CHƯA K'.",
                                tin, "chi_doc", self._chinh_sach_chi_doc(du_an))
            loi, xet = kq.get("loi"), doc_xet(kq.get("van_ban"))
            if loi or xet:
                break
        for x in ds:
            kieu, ly = xet.get(x["id"], ("", ""))
            if kieu == "ĐẠT":
                self.db.chay("UPDATE kd_loi SET trang_thai='dat' WHERE id=?", (x["id"],))
                self._kd_ghi(x["id"], "kiem_lai", "Đạt: " + ly)
            elif kieu == "CHƯA":
                self.db.chay("UPDATE kd_loi SET trang_thai='dang_ban', vong=0, nhac=0, viec=NULL WHERE id=?", (x["id"],))
                self._kd_ghi(x["id"], "kiem_lai", "Chưa đạt: " + ly)
            else:
                self._kd_ghi(x["id"], "app", f"{self.ten_ai(ai)} không kiểm lại được" + (f" ({str(loi)[:200]})." if loi else " (trả lời không đúng mẫu)."))
        if loi:
            self.he_thong(f"Phòng Kiểm định: {self.ten_ai(ai)} không kiểm lại được ({str(loi)[:200]}).")

    def _kd_du_lieu_the(self, id_: int, cho: list) -> dict:
        ten = {"du_an": "Trưởng nhóm dự án", "kiem_dinh": "Trưởng kiểm định", "app": "App"}
        return {"kd": id_, "ngan": f"Phòng Kiểm định: {len(cho)} lỗi chờ bạn quyết",
                "loi": [{"ma": x["id"], "muc": x["muc"], "vi_tri": x["vi_tri"], "mo_ta": x["mo_ta"], "cach_sua": x["cach_sua"],
                         "trao_doi": [{"ben": ten.get(r["ben"], r["ben"]), "noi_dung": r["noi_dung"]}
                                      for r in self.db.nhieu("SELECT * FROM kd_trao_doi WHERE loi=? ORDER BY id", (x["id"],))]}
                        for x in cho]}

    def the_kd_cho_ban(self, the: dict, d: dict):
        chon = d.get("chon")
        if chon not in ("sua", "bo_qua"):
            raise LoiDuAn("Chọn Sửa hoặc Bỏ qua.")
        ma = int(d.get("loi") or 0)
        if not self.db.mot("SELECT 1 AS c FROM kd_loi WHERE id=? AND kd=? AND trang_thai='cho_ban'", (ma, the["kd"])):
            raise LoiDuAn("Lỗi này đã được quyết.")
        self.db.chay("UPDATE kd_loi SET trang_thai=? WHERE id=?", ("se_sua" if chon == "sua" else "bo_qua", ma))
        self._kd_ghi(ma, "nguoi_dung", "Sửa" if chon == "sua" else "Bỏ qua")
        cho = self.db.nhieu("SELECT * FROM kd_loi WHERE kd=? AND trang_thai='cho_ban' ORDER BY id", (the["kd"],))
        if cho:
            self.sua_the(the["id"], self._kd_du_lieu_the(the["kd"], cho))
            return False
        self.xoa_the(the["id"])
        self._kd_xet_xong(the["kd"])

    # ---------- trang Kiểm định ----------
    def lenh_kiem_dinh(self, d):
        self.can_du_an()
        db, dot = self.db, []
        for k in db.nhieu("SELECT * FROM kiem_dinh ORDER BY id DESC"):
            loi = db.nhieu("SELECT * FROM kd_loi WHERE kd=? ORDER BY id", (k["id"],))
            td = {}
            for r in db.nhieu(f"SELECT * FROM kd_trao_doi WHERE loi IN (SELECT id FROM kd_loi WHERE kd=?) ORDER BY id", (k["id"],)):
                td.setdefault(r["loi"], []).append({"ben": r["ben"], "noi_dung": r["noi_dung"], "luc": r["luc"]})
            dot.append({**k, "nguoi_ra": [{"ai": r["ai"], "trang_thai": r["trang_thai"], "giay": r["giay"]}
                                          for r in db.nhieu("SELECT * FROM kd_nguoi_ra WHERE kd=? ORDER BY ai", (k["id"],))],
                        "loi": [{**x, "trao_doi": td.get(x["id"], [])} for x in loi]})
        return {"dot": dot}

    def lenh_kd_quyet(self, d):
        """Sửa / Bỏ qua một lỗi "chờ bạn" ngay trên trang Kiểm định: làm như bấm trên thẻ gộp."""
        self.can_du_an()
        r = self.db.mot("SELECT kd FROM kd_loi WHERE id=? AND trang_thai='cho_ban'", (int(d.get("loi") or 0),))
        the = r and next((x for x in self.ds_the() if x["loai"] == "kd_cho_ban" and x.get("kd") == r["kd"]), None)
        if not the:
            raise LoiDuAn("Lỗi này đã được quyết.")
        self.lenh_tra_loi_the({"id": the["id"], "loi": d.get("loi"), "chon": d.get("chon")})
