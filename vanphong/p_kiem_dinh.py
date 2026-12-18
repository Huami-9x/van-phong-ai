"""Phòng Kiểm định (docs/thiet-ke/KIEM-DINH.md): kế hoạch xong thì hỏi người dùng, mỗi hãng AI rà toàn dự án
(chỉ đọc, phiên mới, không biết chuyện của đội), rồi trưởng nhóm kiểm định (khác hãng với trưởng nhóm dự án) gộp lỗi."""

import re
import threading
import time

from .du_an import git

AI_RA = ("claude", "antigravity", "codex")  # DeepSeek tính tiền theo token: không dùng
DONG_LOI = re.compile(r"^\s*- \[(nghiêm trọng|nên sửa|nhỏ)\]\s*(.+)$")
DONG_BO = re.compile(r"^\s*- BỎ\s+((?:R\d+[,\s]*)+)\|\s*(.*)$")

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

    def _kd_them_loi(self, id_: int, x: dict, ai: list[str], trang_thai: str) -> int:
        return self.db.them("kd_loi", {"kd": id_, "muc": x["muc"], "vi_tri": x["vi_tri"][:300], "mo_ta": x["mo_ta"][:2000],
                                       "cach_sua": x["cach_sua"][:2000], "nguoi_tim": ", ".join(a for a in ai if a),
                                       "trang_thai": trang_thai})
