"""Trợ lý của công ty (mục 18): đứng ngoài mọi dự án, chỉ xem. Dự án đang đóng thì mở cơ sở dữ liệu ở chế độ chỉ đọc."""

import sqlite3
from pathlib import Path

from .csdl import CSDL
from .du_an import THU_MUC_DU_LIEU
from .p_viec import TEN_TRANG_THAI


class PhanTroLy:
    def xem_cac_phong(self) -> list[dict]:
        return [self._xem_phong(d) for d in self._gan_day()]

    def _xem_phong(self, d: dict) -> dict:
        kq = {"ten": d["ten"], "duong_dan": d["duong_dan"], "dang_mo": d["dang_mo"], "xong": 0, "tong": 0, "viec": [],
              "cho": 0, "luc": 0, "loi": ""}
        if not d["con"]:
            return {**kq, "loi": "Không tìm thấy thư mục."}
        if d["dang_mo"]:
            kq["cho"] = len(self.ds_the())  # kể cả thẻ xin quyền, vốn không lưu
        tep = Path(d["duong_dan"]) / THU_MUC_DU_LIEU / "van-phong.db"
        if not tep.exists():
            return kq
        db = None
        try:
            db = CSDL(tep, chi_doc=True)
            td = self.xem_tien_do(db)
            ten = {t["ma"]: t["ten"] for t in db.nhieu("SELECT ma, ten FROM thanh_vien")}
            kq.update(
                xong=td["xong"], tong=td["xong"] + td["mo"] + td["chua_giao"],
                viec=[{"ma": v["ma"], "tieu_de": v["tieu_de"], "nguoi": ten.get(v["nguoi"]) or v["nguoi"] or "",
                       "trang_thai": TEN_TRANG_THAI.get(v["trang_thai"], v["trang_thai"]), "ket": bool(v["ket"])}
                      for v in db.nhieu("SELECT ma, tieu_de, nguoi, trang_thai, ket FROM viec "
                                        "WHERE trang_thai NOT IN ('xong','huy','cho_lam') ORDER BY giai_doan, ma")],
                luc=db.mot("SELECT COALESCE(MAX(luc), 0) AS luc FROM tin")["luc"])
            if not d["dang_mo"]:
                kq["cho"] = db.mot("SELECT COUNT(*) AS n FROM the")["n"]
        except sqlite3.Error:
            kq["loi"] = "Không đọc được dữ liệu của phòng này."
        finally:
            if db:
                db.dong()
        return kq

    def lenh_tro_ly_tien_do(self, d):
        return {"phong": self.xem_cac_phong()}
