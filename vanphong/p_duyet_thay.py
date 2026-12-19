"""Nút gạt "Tự duyệt" mức 3: người dùng vắng 1 phút thì Trợ lý đọc thẻ rồi quyết thay.

Việc nhạy cảm (xet_lenh.khoa_cung) bị khóa cứng trước khi tới Trợ lý. Trợ lý chỉ duyệt hoặc để lại, không từ chối thay người dùng.
Lời Trợ lý trả thay không tính là người dùng nhắn, nên giới hạn số lượt nội bộ vẫn dừng được cả nhóm."""

import time

from . import git_viec, loi_dan
from .du_an import LoiDuAn
from .xet_lenh import tep_lien_quan

TAT, BAT, TRO_LY = 0, 1, 2
CHO_VANG = 60
LOAI_THE = ("quyen", "duyet_ke_hoach", "hoi", "gop")


class PhanDuyetThay:
    def muc_tu_duyet(self) -> int:
        return int(self.db.lay_cd("tu_duyet", TAT))  # bản cũ lưu đúng/sai

    def lenh_co_mat(self, d):
        """Giao diện báo người dùng vừa bấm, gõ hay cuộn."""
        self.goc.luc_co_mat = time.monotonic()

    def _vang(self) -> bool:
        return time.monotonic() - self.goc.luc_co_mat >= CHO_VANG

    def xet_duyet_thay(self):
        if not self.db or self.muc_tu_duyet() != TRO_LY:
            self.the_thay = {}
            return
        bay_gio, ds = time.monotonic(), [t for t in self.ds_the() if t["loai"] in LOAI_THE]
        self.the_thay = {t["id"]: self.the_thay.get(t["id"], bay_gio) for t in ds}
        if self.dang_duyet_thay or self.tam_dung or not self._vang():
            return
        the = next((t for t in ds if bay_gio - self.the_thay[t["id"]] >= CHO_VANG and t["id"] not in self.da_duyet_thay
                    and not t.get("khoa") and t.get("ra_soat") != "dang"), None)
        if the:
            self.dang_duyet_thay = True
            self._nen(self._duyet_thay, the)

    def _duyet_thay(self, the: dict):
        ten = the.get("ngan") or the.get("tieu_de") or "câu hỏi"
        if the["loai"] == "gop":
            ten = f"đưa việc #{the['viec']} “{the['tieu_de']}” vào dự án chính"
        try:
            tep = tep_lien_quan(the["lenh"], the["thu_muc"]) if the.get("lenh") else []
            duoc, vi_sao, tra_loi = self._chon_khuyen_dung(the) if the["loai"] == "hoi" else self._tro_ly_doc(the, tep)
            if duoc:
                if not self._vang() or self.tam_dung or self.muc_tu_duyet() != TRO_LY or not self.lay_the(the["id"]):
                    return  # người dùng vừa quay lại: để họ quyết, vắng tiếp thì xét lại
                if tep != (tep_lien_quan(the["lenh"], the["thu_muc"]) if the.get("lenh") else []):
                    duoc, vi_sao = False, "script vừa đổi trong lúc Trợ lý đang đọc"
            if duoc:
                try:
                    self.lenh_tra_loi_the({"id": the["id"], "tro_ly": True, **tra_loi})
                except LoiDuAn as e:
                    duoc, vi_sao = False, str(e)
            self.da_duyet_thay.add(the["id"])
            self.he_thong(f"Bạn vắng 1 phút, Trợ lý {'đã duyệt thay' if duoc else 'để lại cho bạn quyết'}: {ten}.\nVì: {vi_sao}", ma_viec=the.get("viec"))
        finally:
            self.dang_duyet_thay = False

    @staticmethod
    def _chon_khuyen_dung(the: dict) -> tuple[bool, str, dict]:
        chon = []
        for c in the["cau_hoi"]:
            ds = [i for i, x in enumerate(c["lua_chon"]) if x["khuyen_dung"]]
            if not ds:
                return False, "có câu hỏi không có phương án khuyên dùng", {}
            chon.append({"chon": ds if c["nhieu"] else ds[:1]})
        return True, "chọn các phương án ghi “khuyên dùng”", {"tra_loi": chon}

    def _tro_ly_doc(self, the: dict, tep: list) -> tuple[bool, str, dict]:
        from .p_ket_noi import XET
        ai, mo_hinh = self.cd["tro_ly_ai"], self.cd["tro_ly_mo_hinh"]
        if not ai:
            return False, "chưa chọn AI cho Trợ lý trong Cài đặt", {}
        kl = self.khoa_luot(ai, mo_hinh)
        if self.so_luot.bi_chan(kl) or self.so_luot.lay(kl).get("tinh_tien") or not self.gioi_han.cho_phep(ai)[0]:
            return False, f"{self.ten_ai(ai)} của Trợ lý đang hết lượt", {}
        if sum(len(x) for _, x in tep) > 60000:
            return False, "script quá dài để Trợ lý đọc hết", {}
        du_an = self.du_an["duong_dan"]
        nhan = self.db.nhieu("SELECT noi_dung FROM tin WHERE nguoi='nguoi_dung' ORDER BY id DESC LIMIT 3")
        tin = (f"Dự án: {self.db.lay_cd('muc_dich', '')}\nNgười dùng nhắn gần đây:\n"
               + "\n".join(f"- {r['noi_dung'][:1000]}" for r in reversed(nhan)) + "\n\n")
        if the["loai"] == "gop":
            tin += (f"Thẻ: đưa việc #{the['viec']} “{the['tieu_de']}” vào dự án chính.\nTóm tắt: {the['tom_tat']}\nKiểm tra: {the['cong']}\n"
                    f"Trưởng nhóm đã rà soát: {'có' if the.get('da_ra_soat') else 'CHƯA'}\nCảnh báo: {'; '.join(the['canh_bao']) or 'không'}\n"
                    f"Thay đổi:\n```\n{git_viec.diff(du_an, self.nhanh_chinh(), the['nhanh'], toi_da=40000)}\n```")
        else:
            tin += (f"Thẻ: {the['ngan']}\n```\n{the.get('chi_tiet') or ''}\n```\n"
                    + "".join(f"\nNội dung {ten}:\n```\n{nd}\n```\n" for ten, nd in tep))
        cwd = the.get("thu_muc") or du_an
        kq = self._mot_luot(ai, cwd, loi_dan.DUYET_THAY, tin, "chi_doc", self._chinh_sach_chi_doc(cwd), 120,
                            mo_hinh=mo_hinh, muc_nghi=self.cd["tro_ly_muc_nghi"])
        m = XET.findall(kq.get("van_ban") or "")
        if len(m) != 1:
            return False, "Trợ lý chưa đọc được thẻ này", {}
        return m[0][0] == "DUYET", m[0][1][:400], {"chon": "dua_vao" if the["loai"] == "gop" else "cho_phep"}
