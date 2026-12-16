"""Mốc quay lại và tiến độ: app tự chụp thư mục của việc và tự ghi việc đang làm tới đâu, AI không phải nhớ làm."""

import threading
import time
from pathlib import Path

from . import git_viec, loi_dan
from .du_an import THU_MUC_DU_LIEU, LoiDuAn

CACH_MOC = 60  # giữa lượt: ít nhất chừng này giây mới chụp lại


class PhanMoc:
    def _khoi_tao_moc(self):
        self._luc_moc: dict[int, float] = {}
        self._khoa_moc = threading.RLock()

    def _tep_chi_muc(self, ma: int) -> Path:
        return Path(self.du_an["duong_dan"]) / THU_MUC_DU_LIEU / "tam" / f"moc-{ma}.idx"

    def _viec_co_thu_muc(self, ma: int) -> dict | None:
        v = self.viec(ma)
        return v if v and v["trang_thai"] not in ("xong", "huy") and v.get("thu_muc") and Path(v["thu_muc"], ".git").exists() else None

    def chup_moc(self, ma: int, ten: str) -> bool:
        v = self._viec_co_thu_muc(ma)
        with self._khoa_moc:
            return bool(v and git_viec.chup_moc(v["thu_muc"], ma, " ".join(ten.split())[:140], self._tep_chi_muc(ma)))

    def moc_giua_luot(self, kn):
        """Một lượt có thể dài cả chục phút: mất điện giữa chừng thì chỉ mất khoảng một phút cuối."""
        if kn.ma_viec and time.time() - self._luc_moc.get(kn.ma_viec, 0) > CACH_MOC:
            self._luc_moc[kn.ma_viec] = time.time()
            self._nen(self.luu_tien_do, kn.ma_tv, kn.ma_viec)

    def luu_tien_do(self, ma_tv: str, ma: int, tra_loi: str = ""):
        if not self._viec_co_thu_muc(ma):
            return
        self._luc_moc[ma] = time.time()
        with self._khoa:
            buoc = [x["chu"] for x in self.hoat_dong.get(ma_tv, []) if x["loai"] != "nghi" and not x["chu"].startswith("Token")][-8:]
        dau = next((d.strip("#*- ") for d in tra_loi.splitlines() if d.strip("#*- ")), "")
        self.chup_moc(ma, dau or (f"Đang làm: {buoc[-1]}" if buoc else "Đang làm"))
        v = self._viec_co_thu_muc(ma)
        if not v:
            return
        tep = sorted({*git_viec.tep_doi(self.du_an["duong_dan"], self.nhanh_chinh(), v["nhanh"]), *git_viec.tep_dang_sua(v["thu_muc"])})
        loi_dan.ghi_ban_giao(self.du_an["duong_dan"], f"viec-{ma}", {loi_dan.TIEN_DO: "\n".join(
            [f"(app tự ghi lúc {time.strftime('%H:%M %d/%m/%Y')})", f"Tệp đã đổi: {', '.join(tep[:25]) or 'chưa có'}"]
            + (["Các bước gần nhất:", *(f"- {' '.join(x.split())[:100]}" for x in buoc)] if buoc else [])
            + ([f"Lời cuối lượt: {' '.join(tra_loi.split())[:400]}"] if tra_loi.strip() else []))})

    # ---------- lệnh từ giao diện (ma = 0: dự án chính) ----------
    def _ds_moc(self, ma: int) -> list[dict]:
        self.can_du_an()
        if not ma:
            return git_viec.ds_moc_chinh(self.du_an["duong_dan"])
        return git_viec.ds_moc(self.du_an["duong_dan"], ma) if self._viec_co_thu_muc(ma) else []

    def lenh_ds_moc(self, d):
        return {"moc": self._ds_moc(int(d.get("ma") or 0))}

    def lenh_quay_lai(self, d):
        ma = int(d.get("ma") or 0)
        moc = next((m for m in self._ds_moc(ma) if m["id"] == d.get("id")), None)
        if not moc:
            raise LoiDuAn("Không còn mốc này. Hãy mở lại danh sách mốc.")
        luc = time.strftime("%H:%M %d/%m", time.localtime(moc["luc"]))
        return self._quay_viec(ma, moc, luc) if ma else self._quay_chinh(moc, luc)

    def _quay_viec(self, ma: int, moc: dict, luc: str) -> dict:
        v = self.viec(ma)
        self.lenh_dung({"ma": v["nguoi"]})
        self.dong_ket_noi_viec(ma, cho=15)
        with self._khoa_moc:
            self.chup_moc(ma, f"Trước khi quay lại mốc {luc}")
            ok, ra = git_viec.ve_moc(v["thu_muc"], moc["id"])
        if not ok:
            raise LoiDuAn(f"Chưa quay lại được, có thể tệp đang bị chương trình khác giữ. Đóng chương trình đó rồi bấm lại. ({ra[:200]})")
        self.xoa_the_loai("gop", viec=ma)
        self._doi_trang_thai(ma, "dang_lam", cong=None)
        self.them_nhac(ma, f"Người dùng không đồng ý với hướng vừa làm và đã đưa thư mục của việc về mốc {luc} («{moc['ten']}»). Các thay đổi sau "
                           "mốc đó không còn trong tệp. Đọc lại tệp trước khi sửa, đừng làm lại hướng cũ, theo hướng mới người dùng nhắn.")
        self._ghi_nhat_ky_viec(ma, f"Bạn đã đưa việc #{ma} về mốc {luc}: {moc['ten']}")
        self.phat_phan("viec", "doi")
        return {"chu": f"Đã đưa việc #{ma} về mốc {luc}. {(self.tv(v['nguoi']) or {}).get('ten', 'Nhân viên')} đang dừng, bạn nhắn hướng làm mới nhé."}

    def _quay_chinh(self, moc: dict, luc: str) -> dict:
        du_an = self.du_an["duong_dan"]
        self.cho_gop_xong()
        with self._khoa_gop:
            dang = git_viec.chua_commit(du_an)
            if dang:
                raise LoiDuAn("Dự án chính đang có thay đổi chưa lưu (" + ", ".join(dang[:5]) + "). App không ghi đè lên.")
            bo = []
            for m in git_viec.ds_moc_chinh(du_an):
                if m["id"] == moc["id"]:
                    break
                bo.append(m["ten"])
            self.lenh_dung({"ma": "tat_ca"})
            ok, ra = git_viec.ve_moc_chinh(du_an, moc["id"], f"Quay lại mốc {luc}: {moc['ten']}"[:150])
        if not ok:
            raise LoiDuAn(f"Chưa quay lại được, dự án chính giữ nguyên. ({ra[:300]})")
        self.them_nhac("tn", f"Người dùng đã đưa dự án chính về mốc {luc} («{moc['ten']}»). Các thay đổi sau mốc đó đã gỡ khỏi dự án chính: "
                             f"{'; '.join(bo[:10]) or '(không có)'}. Coi như người dùng bỏ hướng đó; hỏi hướng mới rồi mới giao việc.")
        self._bao_anh_huong(0, ra, f"Người dùng vừa đưa dự án chính về mốc {luc},")
        self.he_thong(f"Bạn đã đưa dự án chính về mốc {luc}: {moc['ten']}. Cả nhóm đang dừng, nhắn cho trưởng nhóm hướng làm mới.")
        return {"chu": f"Đã đưa dự án chính về mốc {luc}."}
