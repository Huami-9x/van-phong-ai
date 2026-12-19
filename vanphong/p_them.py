"""Bộ nhớ, kỹ năng, bài học, tài khoản, rà soát độc lập, tự nâng cấp tầng 2 (mục 10, 11, 12, 17)."""

import json
import os
import re
import secrets
import threading
import time
from pathlib import Path

from . import cong_kiem, deepseek, git_viec, kho_vai, kien_thuc, loi_dan, sao_luu, tai_khoan
from .cai_dat import GOC_APP, THU_MUC_DU_LIEU as DL_APP
from .du_an import TEN_GIT, THU_MUC_DU_LIEU, LoiDuAn, git
from .ket_noi import tao_ket_noi
from .p_ket_noi import FILE_MCP, NgheDuAn, _python_cho_mcp, trong
from .tim_lenh import cap_nhat, lenh_cho_ai

DE_XUAT = re.compile(r"<<<DE_XUAT\s*(\{.*?\})\s*DE_XUAT>>>", re.S)
KHOI_VAI = re.compile(r"<<<KY_NANG\s*(\{.*\})\s*KY_NANG>>>", re.S)
THOI_HAN_MOT_LUOT = 900


class PhanThem:
    # ---------- sao lưu (docs/thiet-ke/BO-SUNG-19-12.md) ----------
    _khoa_sl = threading.Lock()
    _khoa_cn = threading.Lock()
    cho_mo_ai = threading.Event()  # tắt trong lúc đang cập nhật CLI, chung cho mọi dự án
    cho_mo_ai.set()

    def co_ai_dang_chay(self) -> bool:
        return self.goc.tl["ban"] or any(k.ban for p in self.cac_phong() for k in [*p.kn.values(), *p.ma_kn.values()])

    def sao_luu_ngay(self):
        with self._khoa_sl:
            sl = self.cd["sao_luu"]
            try:
                _, hong = sao_luu.tao(sl["thu_muc"], DL_APP, kien_thuc.KHO_KY_NANG, self.cd["du_an_gan_day"])
                loi = f"Bản vừa rồi thiếu {len(hong)} tệp không đọc được: " + "; ".join(hong[:3]) if hong else ""
                self.cd.dat("sao_luu", {**sl, "lan_cuoi": time.time(), "loi": loi})
            except OSError as e:
                self.cd.dat("sao_luu", {**sl, "loi": f"Chưa sao lưu được: {e}"})

    def lenh_khoi_phuc(self, d):
        """Có "xem" thì chỉ cho biết bản sao có gì. Không thì thay dữ liệu, sau khi tự lưu hiện trạng."""
        sl = self.cd["sao_luu"]
        tep = next((f for m in (sao_luu.TEN_TEP, sao_luu.TEN_TRUOC) for f in (sao_luu.ds_ban(sl["thu_muc"], m) if sl["thu_muc"] else [])
                    if f.name == d.get("ten")), None)
        if not tep:
            raise LoiDuAn("Không thấy bản sao này.")
        try:
            if d.get("xem"):
                return sao_luu.xem(tep, self.cd["du_an_gan_day"])
            with self._khoa_sl:
                if self.co_ai_dang_chay():
                    raise LoiDuAn("Đang có AI làm việc. Chờ xong hoặc bấm dừng rồi khôi phục.")
                sao_luu.xem(tep, [])  # tệp hỏng thì dừng trước khi đóng dự án
                sao_luu.tao(sl["thu_muc"], DL_APP, kien_thuc.KHO_KY_NANG, self.cd["du_an_gan_day"], sap_khoi_phuc=tep)
                return self._khoi_phuc(tep)
        except OSError as e:
            raise LoiDuAn(str(e)) from e

    def _khoi_phuc(self, tep: Path) -> dict:
        dang_mo = [(p, p.du_an["duong_dan"]) for p in self.cac_phong() if p.du_an]
        self._tl_dong()
        for p, _ in dang_mo:
            p.dong_du_an(phat=False)
        try:
            with self._khoa:  # giữ khóa để không ai mở lại cơ sở dữ liệu trợ lý giữa chừng
                if self._tl_db:
                    self._tl_db.dong()
                    self._tl_db = None
                cu = self.cd.du_lieu
                moi, xong, bo = sao_luu.khoi_phuc(tep, DL_APP, kien_thuc.KHO_KY_NANG, cu["du_an_gan_day"])
                # thứ thuộc về máy này thì giữ: điện thoại đã ghép, nơi sao lưu, đường dẫn CLI. Dự án thêm sau bản sao vẫn còn trong danh sách
                giu = {k: cu[k] for k in ("dien_thoai", "sao_luu", "lenh_ai", "du_an_dang_mo", "du_an_mo")}
                co = {os.path.normcase(x) for x in moi.get("du_an_gan_day", [])}
                moi["du_an_gan_day"] = [*moi.get("du_an_gan_day", []), *(x for x in cu["du_an_gan_day"] if os.path.normcase(x) not in co)]
                self.cd.thay({**moi, **giu})
                self.gioi_han.cap_nhat_han_muc(self.cd["gioi_han_moi_gio"])
        finally:
            for p, duong in dang_mo:
                p.mo_du_an(duong, phat=False)
            self._phat({"loai": "tai_lai"})
        return {"chu": "Đã khôi phục" + (f": {', '.join(xong)}." if xong else " phần chung của app.")
                + (f" Bỏ qua vì không thấy thư mục trên máy: {', '.join(bo)}." if bo else "")}

    def sao_luu_hang_ngay(self):
        """Mỗi ngày một lần khi app mở và không AI nào chạy. Lỗi thì 10 phút sau thử lại, báo một lần mỗi ngày."""
        def chay():
            da_bao = ""
            while True:
                sl, hom_nay = self.cd["sao_luu"], time.strftime("%Y-%m-%d")
                if sl["thu_muc"] and time.strftime("%Y-%m-%d", time.localtime(sl["lan_cuoi"])) != hom_nay and not self.co_ai_dang_chay():
                    self.sao_luu_ngay()
                    if self.cd["sao_luu"]["loi"] and da_bao != hom_nay:
                        da_bao = hom_nay
                        self._phat({"loai": "bao", "chu": self.cd["sao_luu"]["loi"]})
                time.sleep(600 if sl["thu_muc"] else 60)
        threading.Thread(target=chay, name="sao_luu", daemon=True).start()

    def lenh_sao_luu(self, d):
        """Xem, đổi thư mục (có "thu_muc"), hoặc lưu ngay (có "ngay")."""
        if "thu_muc" in d:
            tm = str(d["thu_muc"] or "").strip().strip('"')
            if tm and not (os.path.isabs(tm) and Path(tm).is_dir()):
                raise LoiDuAn("Thư mục không tồn tại.")
            if tm and any(trong(tm, x) for x in (str(GOC_APP), *self.cd["du_an_gan_day"])):
                raise LoiDuAn("Đừng chọn thư mục của app hay của dự án: bản sao có nội dung chat, dễ bị đưa lên GitHub cùng code.")
            with self._khoa_sl:  # đang lưu dở thì chờ, kẻo kết quả của thư mục cũ ghi đè
                self.cd.dat("sao_luu", {"thu_muc": tm, "lan_cuoi": 0, "loi": ""})
        if d.get("ngay"):
            if not self.cd["sao_luu"]["thu_muc"]:
                raise LoiDuAn("Hãy chọn thư mục sao lưu trước.")
            self.sao_luu_ngay()
        sl = self.cd["sao_luu"]
        ds = [*sao_luu.ds_ban(sl["thu_muc"]), *sao_luu.ds_ban(sl["thu_muc"], sao_luu.TEN_TRUOC)] if sl["thu_muc"] else []
        return {**sl, "so_ban": sum(bool(sao_luu.TEN_TEP.fullmatch(f.name)) for f in ds), "ds": [f.name for f in ds], "onedrive": os.environ.get("OneDrive", ""),
                "dam_may": bool(re.search(r"onedrive|google ?drive|my drive|drive của tôi|dropbox", sl["thu_muc"], re.I))}

    # ---------- một lượt riêng (rà soát độc lập, người cải tiến, bài thử) ----------
    def _mot_luot(self, ai: str, cwd: str, loi_dan_chu: str, tin: str, cong_cu: str, chinh_sach,
                  thoi_han: float = THOI_HAN_MOT_LUOT, mo_hinh: str = "", muc_nghi: str = "") -> dict:
        self.cho_mo_ai.wait()
        ma_rieng, la_claude = secrets.token_urlsafe(18), ai in ("claude", "deepseek")
        mcp = {"command": _python_cho_mcp(), "args": [str(FILE_MCP)],
               "env": {"VP_URL": self.url_app, "VP_MA": ma_rieng, "VP_VAI": "ra_soat", "PYTHONIOENCODING": "utf-8"}}
        dl = Path(self.du_an["duong_dan"]) / THU_MUC_DU_LIEU
        tk = self.db.lay_cd("tai_khoan_claude", "") if ai == "claude" else ""
        kn = tao_ket_noi(f"tam-{ma_rieng[:6]}", ai, lenh_cho_ai(ai, self.cd["lenh_ai"]), cwd, loi_dan_chu, NgheDuAn(self),
                         thu_muc_nk=dl / "luot", la_truong_nhom=(cong_cu == "chi_doc" and not la_claude),
                         mcp=mcp if la_claude else None,
                         env_them=tai_khoan.env_ai(DL_APP, ai, tk), mo_hinh=mo_hinh, muc_nghi=muc_nghi, thu_muc_tam=dl / "tam")
        kn.loai, kn.ma_tv, kn.ma_viec, kn.ma_rieng, kn.chinh_sach = "mot_luot", "", 0, ma_rieng, chinh_sach
        kn.cong_cu_rieng = "Read,Grep,Glob" if cong_cu == "chi_doc" else "Read,Grep,Glob,Edit,Write"
        kn.ket_qua, kn.xong_su_kien = None, threading.Event()
        self.ma_kn[ma_rieng] = kn
        try:
            kn.start()
            kn.gui(tin)
            if not kn.xong_su_kien.wait(thoi_han):
                kn.dung_luot()
                kn.xong_su_kien.wait(30)
                kn.ket_qua = kn.ket_qua or {"loi": "Quá thời gian."}
        except Exception as e:
            kn.ket_qua = {"loi": str(e)}
        finally:
            self.ma_kn.pop(ma_rieng, None)
            kn.dong()
        return kn.ket_qua or {"loi": "Không có kết quả."}

    @staticmethod
    def _chinh_sach_chi_doc(cwd: str):
        return PhanThem._chinh_sach(cwd, ("Read", "Grep", "Glob"), "Lượt này chỉ được đọc trong thư mục của việc.")

    @staticmethod
    def _chinh_sach_bai_thu(cwd: str):
        return PhanThem._chinh_sach(cwd, ("Read", "Grep", "Glob", "Edit", "Write", "MultiEdit"),
                                    "Trong bài thử chỉ làm trong thư mục này và không chạy lệnh; app tự chạy lệnh kiểm.")

    @staticmethod
    def _chinh_sach(cwd: str, cong_cu: tuple, ly_do: str):
        def cs(yc):
            dv = yc.get("dau_vao") or {}
            p = os.path.join(cwd, str(dv.get("file_path") or dv.get("path") or ""))
            return ("cho_phep", "") if yc["loai"] == "claude" and yc.get("ten") in cong_cu and trong(p, cwd) else ("tu_choi", ly_do)
        return cs

    # ---------- rà soát độc lập (mục 11) ----------
    def ra_soat_doc_lap(self, ma: int):
        v = self.viec(ma)
        if not v or v["trang_thai"] != "cho_duyet":
            raise LoiDuAn("Việc này không còn chờ duyệt.")
        nguoi_lam = self.tv(v["nguoi"])
        ai = next((a for a in ("claude", "antigravity", "codex") if a != (nguoi_lam or {}).get("ai") and self._ai_dung_duoc(a)), "")
        if not ai:
            raise LoiDuAn("Rà độc lập cần một AI khác hãng với người làm. Chưa có AI nào như vậy còn lượt trong dự án này.")
        for x in self.ds_the():
            if x["loai"] == "gop" and x.get("viec") == ma:
                self.sua_the(x["id"], {"ra_soat": "dang"})
        self._nen(self._ra_soat, v, ai)

    def sua_the(self, id_: int, them: dict):
        the = self.lay_the(id_)
        if the and self.db and self.db.mot("SELECT id FROM the WHERE id=?", (id_,)):
            du_lieu = {k: v for k, v in the.items() if k not in ("id", "loai")}
            du_lieu.update(them)
            self.db.sua("the", "id", id_, {"du_lieu": du_lieu})
            self.phat_phan("the")

    def _ra_soat(self, v: dict, ai: str):
        du_an = self.du_an["duong_dan"]
        ten = f"Người rà độc lập ({self.ten_ai(ai)})"
        self.he_thong(f"{ten} đang rà việc #{v['ma']}.", ma_viec=v["ma"])
        ld = ("Bạn là người rà soát độc lập. Chỉ đọc, không sửa gì. Trả lời bằng tiếng Việt. "
              "Liệt kê từng lỗi một dòng: '- [nghiêm trọng|nên sửa|nhỏ] mô tả (tệp:dòng)'. Không thấy lỗi thì ghi 'Không thấy lỗi.'")
        tin = (f"Yêu cầu của việc #{v['ma']}: {v['tieu_de']}\nMục tiêu: {v['muc_tieu']}\nTiêu chí xong:\n"
               + "\n".join(f"- {x}" for x in v["tieu_chi"]) + "\n\nPhần code đã đổi:\n```diff\n"
               + git_viec.diff(du_an, self.nhanh_chinh(), v["nhanh"]) + "\n```")
        kq = self._mot_luot(ai, v["thu_muc"], ld, tin, "chi_doc", self._chinh_sach_chi_doc(v["thu_muc"]))
        for x in self.ds_the():
            if x["loai"] == "gop" and x.get("viec") == v["ma"]:
                self.sua_the(x["id"], {"ra_soat": "xong"})
        if kq.get("loi"):
            self.he_thong(f"{ten} không rà được: {str(kq['loi'])[:300]}", ma_viec=v["ma"])
            return
        nhan_xet = (kq.get("van_ban") or "").strip() or "(không có nhận xét)"
        self.them_tin("tin", "he_thong", f"{ten} nhận xét việc #{v['ma']}:\n{nhan_xet}", ma_viec=v["ma"])
        tn = self.truong_nhom()
        self.xep_hang(tn["ma"], 0, f"{ten} nhận xét việc #{v['ma']} «{v['tieu_de']}»:\n{nhan_xet}\n\n"
                                   "Trả lời từng lỗi. Đồng ý thì tra_lai_viec với các lỗi đó; không đồng ý thì nói lý do. "
                                   "Lỗi nào hai bên không thống nhất thì hỏi người dùng bằng hoi_nguoi_dung. Hết lỗi thì de_xuat_gop lại.",
                       tu_nguoi_dung=True)

    # ---------- bộ nhớ, bài học, bài thử ----------
    def lenh_kien_thuc(self, d):
        self.can_du_an()
        du_an = self.du_an["duong_dan"]
        return {"bo_nho": kien_thuc.ds_bo_nho(du_an, [t["ma"] for t in self.ds_tv()]),
                "bai_hoc": kien_thuc.ds_bai_hoc(du_an), "bai_thu": kien_thuc.ds_bai_thu(du_an),
                "kinh_nghiem": kien_thuc.ds_kinh_nghiem(self._tep_kn),
                "loi_dan_them": kien_thuc.loi_dan_them(du_an), "lich_su": kien_thuc.lich_su_nang_cap(du_an)}

    def lenh_ghi_bo_nho(self, d):
        self.can_du_an()
        if not (d.get("tep") or "").strip():
            raise LoiDuAn("Hãy đặt tên tệp.")
        kien_thuc.ghi_bo_nho(self.du_an["duong_dan"], d.get("pham_vi", "chung"), d.get("ma_tv", ""), d["tep"],
                             d.get("mo_ta", ""), d.get("noi_dung", ""), d.get("thay_cho", ""))

    def lenh_xoa_bo_nho(self, d):
        self.can_du_an()
        kien_thuc.xoa_bo_nho(self.du_an["duong_dan"], d.get("pham_vi", "chung"), d.get("ma_tv", ""), d.get("tep", ""))

    def lenh_sua_bai_hoc(self, d):
        self.can_du_an()
        kien_thuc.sua_bai_hoc(self.du_an["duong_dan"], d.get("ma", ""), None if d.get("xoa") else d)

    @property
    def _tep_kn(self):
        return DL_APP / "kinh-nghiem.json"

    def _ten_cac_du_an(self) -> list[str]:
        return [Path(x).name for x in self.cd["du_an_gan_day"]]

    def ghi_kinh_nghiem(self, ts: dict, v: dict | None) -> str:
        """Trưởng nhóm tự duyệt (người dùng chọn 19/12/2026), nên phải có việc làm bằng chứng và luôn báo ra phòng chung."""
        if not v or v["trang_thai"] == "cho_lam":
            raise LoiDuAn("Kinh nghiệm chung cần ma_viec của một việc đã làm trong dự án này để làm bằng chứng.")
        ten = " ".join(str(ts["vai_chung"]).split())
        vai = {k: x["ten"] for k, x in kho_vai.ds(self._tep_vai).items()} | {kho_vai.khoa(t): t["vai"] for t in self.ds_tv() if t["vai"]}
        vai.pop(kho_vai.TRUONG_NHOM, None)  # bài chỉ kèm vào việc của nhân viên
        k = kien_thuc.slug(ten, "")
        if k not in vai:
            raise LoiDuAn(f"Không có vai “{ten}”. Các vai: {', '.join(sorted(vai.values()))}.")
        try:
            b = kien_thuc.ghi_kinh_nghiem(self._tep_kn, k, vai[k], ts, {"du_an": self.du_an["ten"], "viec": v["ma"]},
                                          self._ten_cac_du_an(), str(ts.get("thay_cho") or "").strip())
        except ValueError as e:
            raise LoiDuAn(str(e)) from e
        self.he_thong(f"Trưởng nhóm ghi kinh nghiệm chung {b['ma']} cho vai {vai[k]}: {b['quy_tac']} (sửa, xóa ở trang Bộ nhớ)")
        khac = [x for x in kien_thuc.ds_kinh_nghiem(self._tep_kn) if x["vai"] == k and not x["thay_boi"] and x["ma"] != b["ma"]][-15:]
        return f"Đã ghi kinh nghiệm chung {b['ma']}." + ("\nCác bài khác của vai này (trùng ý thì lần sau dùng thay_cho):\n"
                                                        + "\n".join(f"- {x['ma']}: {x['quy_tac']}" for x in khac) if khac else "")

    def lenh_sua_kinh_nghiem(self, d):
        try:
            kien_thuc.sua_kinh_nghiem(self._tep_kn, str(d.get("ma") or ""), None if d.get("xoa") else str(d.get("quy_tac") or ""),
                                      self._ten_cac_du_an())
        except ValueError as e:
            raise LoiDuAn(str(e)) from e

    def lenh_xoa_bai_thu(self, d):
        self.can_du_an()
        kien_thuc.xoa_bai_thu(self.du_an["duong_dan"], d.get("tep", ""))

    def lenh_sua_loi_dan_them(self, d):
        self.can_du_an()
        kien_thuc.dat_loi_dan_them(self.du_an["duong_dan"], d)
        self.he_thong("Đã đổi lời dặn thêm. Lượt sau mỗi người mở phiên mới kèm bản bàn giao.")

    def lenh_nho_viet_bai_thu(self, d):
        self.can_du_an()
        tn = self.truong_nhom()
        self.them_tin("tin", "nguoi_dung", "Nhờ trưởng nhóm viết bộ bài thử cho tự nâng cấp.", den=tn["ma"])
        self.xep_hang(tn["ma"], 0, "Hãy đọc các bài học trong .van-phong-ai/kien-thuc/bai-hoc.jsonl và viết 5–10 bài thử nhỏ bằng "
                                   "công cụ ghi_bai_thu: mỗi bài là một việc mẫu dựng từ một lỗi từng gặp, kèm tệp mẫu (nếu cần), "
                                   "phạm vi tệp và lệnh kiểm (đạt thì thoát 0). Bài thử phải chạy được độc lập trong vài phút.",
                       tu_nguoi_dung=True)

    # ---------- kỹ năng ----------
    def lenh_ky_nang(self, d):
        rieng = [{**k, "ma_tv": t["ma"], "script": [{"ten": f.name, "noi_dung": f.read_text("utf-8-sig", errors="replace")}
                                                    for f in kien_thuc.ds_script(kho / k["ten"])]}
                 for t in self.ds_tv() for kho in [kien_thuc.kho_rieng(self.du_an["duong_dan"], t["ma"])]
                 for k in kien_thuc.ds_ky_nang(kho)] if self.db else []
        return {"kho": kien_thuc.ds_ky_nang(), "rieng": rieng}

    @property
    def _tep_vai(self):
        return DL_APP / "phan-vai.json"

    def lenh_kho_ky_nang(self, d):
        """Trang Kho kỹ năng của cả app, mở được khi chưa có dự án."""
        vai = {k: {"khoa": k, "ten": v["ten"], "ky_nang": v["ky_nang"], "co_san": k in kho_vai.CO_SAN} for k, v in kho_vai.ds(self._tep_vai).items()}
        for t in self.ds_tv():
            if (k := kho_vai.khoa(t)) and k not in vai:
                vai[k] = {"khoa": k, "ten": t["vai"], "ky_nang": [], "co_san": True}  # chưa có gì để quên
        return {"kho": kien_thuc.ds_ky_nang(), "vai": list(vai.values())}

    def lenh_gan_vai(self, d):
        ten_vai, ten = " ".join(str(d.get("vai") or "").split()), str(d.get("ten") or "")
        k = kien_thuc.slug(ten_vai, "")
        if not k:
            raise LoiDuAn("Hãy ghi tên vai.")
        if ten not in {x["ten"] for x in kien_thuc.ds_ky_nang()}:
            raise LoiDuAn("Kho không có kỹ năng này.")
        kho_vai.gan(self._tep_vai, k, ten_vai, ten, bool(d.get("co", True)))

    def lenh_quen_vai(self, d):
        kho_vai.quen(self._tep_vai, str(d.get("khoa") or ""))

    def lenh_chia_ky_nang(self, d):
        self.can_du_an()
        return {"chu": "Đã chia kỹ năng theo vai." if self.chia_ky_nang() else "Có vai hoặc kỹ năng mới, trưởng nhóm đang chọn (một lượt)."}

    def chia_ky_nang(self, ma: list[str] | None = None, xong=None) -> bool:
        """Chia kỹ năng trong kho theo vai, chỉ thêm, không gỡ (ma: chỉ những người này). Vai hay kỹ năng chưa xét thì nhờ
        trưởng nhóm chọn một lần rồi nhớ: trả False, chọn xong mới gọi xong()."""
        self._gan_theo_vai(ma)
        kho = [k["ten"] for k in kien_thuc.ds_ky_nang()]
        hoi = {}
        for t in self.ds_tv():
            k = kho_vai.khoa(t)
            if k and (ma is None or t["ma"] in ma) and (xet := kho_vai.can_xet(self._tep_vai, k, kho)):
                hoi[k] = {"ten": "Trưởng nhóm" if t["la_truong_nhom"] else t["vai"], "nhiem_vu": t["nhiem_vu"], "xet": xet}
        if hoi:
            self.he_thong("Trưởng nhóm đang chọn kỹ năng trong kho cho: " + ", ".join(v["ten"] for v in hoi.values()) + ".")
            self._nen(self._hoi_ky_nang, hoi, ma, xong)
        elif xong:
            xong()
        return not hoi

    def _hoi_ky_nang(self, hoi: dict, ma: list[str] | None, xong):
        try:
            tn, goc = self.truong_nhom(), self.du_an["duong_dan"]
            can = {x for v in hoi.values() for x in v["xet"]}
            tin = ("Chọn kỹ năng cho từng vai trong đội. Chỉ chọn cái vai đó thật sự dùng khi làm việc, tối đa 8 mỗi vai, không có thì để []. "
                   "Trưởng nhóm chỉ điều phối và rà soát, không làm phần chuyên môn của nhân viên.\n\nCác vai:\n"
                   + "\n".join(f"- {k}: {v['ten']}. {v['nhiem_vu']}" for k, v in hoi.items())
                   + "\n\nKỹ năng:\n" + kien_thuc.muc_luc_ky_nang(list(can))
                   + '\n\nChỉ trả lời đúng một khối, đủ mọi vai:\n<<<KY_NANG\n{"mã-vai": ["tên-kỹ-năng"]}\nKY_NANG>>>')
            kq = self._mot_luot(tn["ai"], goc, "Bạn phân công kỹ năng cho đội. Không cần đọc tệp nào.", tin, "chi_doc",
                                self._chinh_sach_chi_doc(goc), mo_hinh=tn["mo_hinh"] or "", muc_nghi=tn["muc_nghi"])
            m = KHOI_VAI.search(kq.get("van_ban") or "")
            try:
                r = json.loads(m.group(1)) if m else {}
            except ValueError:
                r = {}
            duoc = {k: r[k] for k in hoi if isinstance(r.get(k), list)}
            for k, chon in duoc.items():
                kho_vai.nho(self._tep_vai, k, hoi[k]["ten"], hoi[k]["xet"], [x for x in hoi[k]["xet"] if x in chon][:8])
            self._gan_theo_vai(ma)
            chu = "; ".join(f"{hoi[k]['ten']}: {', '.join(kho_vai.cua(self._tep_vai, k)) or 'không có cái nào hợp'}" for k in duoc)
            self.he_thong(f"Đã chia kỹ năng và nhớ cho lần sau. {chu}." if duoc else
                          "Chưa chọn được kỹ năng cho vai mới. Vào trang Kỹ năng bấm “Chia theo vai” để thử lại. " + str(kq.get("loi") or "")[:200])
        finally:
            if xong:
                xong()

    def _gan_theo_vai(self, ma: list[str] | None = None):
        kho, tep = {k["ten"] for k in kien_thuc.ds_ky_nang()}, self._tep_vai
        if ma is None:
            self.db.dat_cd("ky_nang_chung", list(dict.fromkeys(self.db.lay_cd("ky_nang_chung", []) + [x for x in kho_vai.cua(tep, kho_vai.CA_DOI) if x in kho])))
        for t in self.ds_tv():
            them = [x for x in kho_vai.cua(tep, kho_vai.khoa(t)) if x in kho and x not in (t["ky_nang"] or [])]
            if them and (ma is None or t["ma"] in ma):
                self.db.sua("thanh_vien", "ma", t["ma"], {"ky_nang": (t["ky_nang"] or []) + them})
        self.phat_phan("doi", "du_an")

    def phat_ky_nang(self, ten: str, vai: list[str]) -> list[str]:
        """Gắn một kỹ năng vừa lưu cho các vai có trong đội, trả tên những người nhận."""
        nhan, vai = [], {kien_thuc.slug(v, "") for v in vai}
        for t in self.ds_tv():
            k = kho_vai.khoa(t)
            if k and k in vai:
                kho_vai.gan(self._tep_vai, k, t["vai"], ten)
                self._gan_theo_vai([t["ma"]])
                nhan.append(t["ten"])
        return nhan

    def lenh_xoa_ky_nang_rieng(self, d):
        self.can_du_an()
        kien_thuc.xoa_ky_nang_rieng(self.du_an["duong_dan"], d.get("ma_tv", ""), d.get("ten", ""))

    def lenh_them_ky_nang(self, d):
        try:
            ten = kien_thuc.them_ky_nang_tu_thu_muc(d.get("duong_dan", ""))
        except ValueError as e:
            raise LoiDuAn(str(e))
        return {"ten": ten}

    # ---------- tài khoản (mục 12) ----------
    def lenh_tai_khoan(self, d):
        lenh = self.cd["lenh_ai"]
        ds = [{"ten": "", "nhan": "Mặc định của máy", **tai_khoan.trang_thai("claude", lenh)}]
        for x in self.cd["tai_khoan_claude"]:
            ds.append({"ten": x["ten"], "nhan": x["ten"],
                       **tai_khoan.trang_thai("claude", lenh, tai_khoan.env_tai_khoan(DL_APP, x["ten"]))})
        return {"claude": ds, "agy": tai_khoan.trang_thai("antigravity", lenh),
                "codex": tai_khoan.trang_thai("codex", lenh, tai_khoan.env_ai(DL_APP, "codex")), "phien_ban": self.goc.phien_ban_cli,
                "deepseek": {"co_khoa": deepseek.co_khoa(DL_APP), "so_du": self.so_luot.lay("deepseek")["chu"] if self.so_luot.lay("deepseek").get("luc") else ""},
                "dang_chon": self.db.lay_cd("tai_khoan_claude", "") if self.db else ""}

    def lenh_cap_nhat_ai(self, d):
        """Chỉ chạy khi người dùng bấm. Lượt AI mới (cho_mo_ai.wait) chờ tới khi cập nhật xong."""
        if not self._khoa_cn.acquire(blocking=False):
            raise LoiDuAn("Đang cập nhật rồi, chờ chút nhé.")
        try:
            self.cho_mo_ai.clear()
            if self.co_ai_dang_chay():
                raise LoiDuAn("Đang có AI làm việc. Chờ xong hoặc bấm dừng rồi cập nhật.")
            self._tl_dong()
            for p in self.cac_phong():
                for k in list(p.kn.values()):  # kết nối nằm chờ còn chạy bản cũ; lượt sau tự mở lại và nối tiếp phiên
                    p._dong_kn(k)
            kq = [{"ten": self.ten_ai(ai), "chu": cap_nhat(ai, self.cd["lenh_ai"])} for ai in ("claude", "antigravity")]
            self._kiem_phien_ban()
            return {"ds": kq}
        finally:
            self.cho_mo_ai.set()
            self._khoa_cn.release()

    def lenh_them_tai_khoan(self, d):
        ten = " ".join((d.get("ten") or "").split())[:40]
        if not ten:
            raise LoiDuAn("Hãy đặt tên cho tài khoản (ví dụ Công ty, Cá nhân).")
        if any(kien_thuc.slug(x["ten"]) == kien_thuc.slug(ten) for x in self.cd["tai_khoan_claude"]):
            raise LoiDuAn("Đã có tài khoản tên này.")
        tai_khoan.thu_muc_tai_khoan(DL_APP, ten).mkdir(parents=True, exist_ok=True)
        self.cd.dat("tai_khoan_claude", self.cd["tai_khoan_claude"] + [{"ten": ten}])
        return {"chu": self._dang_nhap("claude", ten, False)}

    def lenh_luu_khoa_deepseek(self, d):
        """Thử key bằng cách hỏi số dư rồi mới lưu. Không ghi key vào nhật ký hay trả về giao diện."""
        khoa = deepseek.kiem_khoa(d.get("khoa", ""))
        so = deepseek.so_du(khoa)
        deepseek.luu_khoa(DL_APP, khoa)
        self.so_luot.dat("deepseek", so)
        if self.db and "deepseek" not in self.ai_dung():
            self.db.dat_cd("ai_dung", self.ai_dung() + ["deepseek"])
        self._dong_deepseek()
        self._phat({"loai": "tai_lai"})
        return {"chu": f"Đã lưu key DeepSeek. {so['chu']}." + (" Dự án này đã bật DeepSeek, bấm ⚙ ở từng người để chọn." if self.db else "")}

    def lenh_xoa_khoa_deepseek(self, d):
        deepseek.xoa_khoa(DL_APP)
        self._dong_deepseek()

    def _dong_deepseek(self):
        """Key vừa đổi: tiến trình đang mở còn giữ key cũ."""
        for p in self.cac_phong():
            for t in p.ds_tv() if p.db else []:
                if t["ai"] == "deepseek":
                    p.dong_ket_noi_tv(t["ma"])

    def lenh_dang_nhap(self, d):
        return {"chu": self._dang_nhap(d.get("ai", "claude"), d.get("ten", ""), bool(d.get("doi")))}

    def _dang_nhap(self, ai: str, ten: str, doi: bool) -> str:
        try:
            return tai_khoan.mo_cua_so_dang_nhap(ai, self.cd["lenh_ai"],
                                                 tai_khoan.env_ai(DL_APP, ai, ten), doi)
        except FileNotFoundError:
            raise LoiDuAn(f"Máy chưa cài {self.ten_ai(ai)}. Bấm “Tải” để cài.")

    def lenh_tai_ai(self, d):
        tai_khoan.mo_trang_tai(d.get("ai", "claude") if d.get("ai") in tai_khoan.TRANG_TAI else "claude")

    def chon_tai_khoan_du_an(self, ten: str):
        if ten and not any(x["ten"] == ten for x in self.cd["tai_khoan_claude"]):
            raise LoiDuAn("Không có tài khoản này.")
        cu = self.db.lay_cd("tai_khoan_claude", "")
        self.db.dat_cd("tai_khoan_claude", ten)
        if cu != ten:
            for t in self.ds_tv():
                if t["ai"] == "claude":
                    self.dong_ket_noi_tv(t["ma"])
            self.he_thong(f"Dự án này giờ dùng tài khoản Claude: {ten or 'mặc định của máy'}. Lượt sau mở phiên mới kèm bản bàn giao.")

    # ---------- tự nâng cấp tầng 2 (mục 17): chỉ khi người dùng bấm ----------
    def lenh_nang_cap(self, d):
        self.can_du_an()
        bai = kien_thuc.ds_bai_thu(self.du_an["duong_dan"])
        if not bai:
            raise LoiDuAn("Chưa có bài thử nào. Bấm “Nhờ trưởng nhóm viết bài thử” trước.")
        if getattr(self, "_dang_nang_cap", False):
            raise LoiDuAn("Đang chạy một lần tự nâng cấp.")
        so_luot = 1 + 2 * len(bai)
        if not d.get("xac_nhan"):
            return {"can_xac_nhan": True, "chu": f"Lần này sẽ tốn khoảng {so_luot} lượt AI (1 lượt đề xuất + {len(bai)} bài thử × 2 cấu hình)."
                    + (" Nên có 5–15 bài thử để kết quả đáng tin." if len(bai) < 5 else "")}
        self._dang_nang_cap = True
        self._nen(self._nang_cap, bai)
        return {"chu": "Đã bắt đầu. Kết quả sẽ hiện thành thẻ khi xong."}

    def _nang_cap(self, bai: list):
        try:
            self._nang_cap_that(bai)
        except Exception as e:
            self.he_thong(f"Tự nâng cấp dừng giữa chừng: {e}")
        finally:
            self._dang_nang_cap = False

    def _nang_cap_that(self, bai: list):
        du_an = self.du_an["duong_dan"]
        tn = self.truong_nhom()
        cu = kien_thuc.loi_dan_them(du_an)
        bh = kien_thuc.ds_bai_hoc(du_an)[-40:]
        tra = self.db.nhieu("SELECT noi_dung FROM tin WHERE loai='tra_lai' ORDER BY id DESC LIMIT 30")
        self.he_thong(f"Tự nâng cấp: {self.ten_ai(tn['ai'])} đang đọc {len(bh)} bài học và {len(tra)} lần trả lại để đề xuất.")
        tin = ("Bạn là người cải tiến của văn phòng AI. Dựa vào bài học và lịch sử trả lại dưới đây, đề xuất phần 'lời dặn thêm' "
               "mới cho trưởng nhóm và cho nhân viên (ngắn, cụ thể, mỗi quy tắc một dòng, tối đa 40 dòng mỗi phần), để giảm lỗi lặp lại. "
               "Trả lời bằng đúng một khối:\n<<<DE_XUAT\n{\"truong_nhom\": \"...\", \"nhan_vien\": \"...\", \"ly_do\": \"...\"}\nDE_XUAT>>>\n\n"
               f"Lời dặn thêm hiện tại:\n{json.dumps(cu, ensure_ascii=False)}\n\nBài học:\n"
               + "\n".join(f"- [{b.get('ma')}] {b.get('linh_vuc')}: {b.get('trieu_chung')} → {b.get('quy_tac')}" for b in bh)
               + "\n\nCác lần trả lại gần đây:\n" + "\n".join(f"- {r['noi_dung'][:400]}" for r in tra))
        kq = self._mot_luot(tn["ai"], du_an, "Trả lời bằng tiếng Việt. Chỉ đọc, không sửa tệp.", tin, "chi_doc",
                            self._chinh_sach_chi_doc(du_an))
        m = DE_XUAT.search(kq.get("van_ban") or "")
        try:
            de_xuat = json.loads(m.group(1)) if m else None
        except ValueError:
            de_xuat = None
        if not de_xuat:
            self.he_thong("Tự nâng cấp: người cải tiến không trả về đề xuất đúng mẫu. " + str(kq.get("loi") or "")[:200])
            return
        moi = {"truong_nhom": str(de_xuat.get("truong_nhom", "")), "nhan_vien": str(de_xuat.get("nhan_vien", ""))}
        nv = next((t for t in self.ds_tv() if not t["la_truong_nhom"]), tn)
        ma_lan = time.strftime("%Y%m%d-%H%M%S")
        diem, chi_tiet = {"cu": 0, "moi": 0}, []
        token = {"cu": 0, "moi": 0}
        for i, b in enumerate(bai):
            for cau_hinh, them in (("cu", cu["nhan_vien"]), ("moi", moi["nhan_vien"])):
                self.he_thong(f"Tự nâng cấp: bài thử {i + 1}/{len(bai)} «{b.get('ten') or b['tep']}» với cấu hình {cau_hinh}.")
                r = self._chay_bai_thu(nv, b, them, f"{ma_lan}/{i}-{cau_hinh}")
                diem[cau_hinh] += int(r["dat"])
                token[cau_hinh] += r["token"]
                chi_tiet.append({"bai": b.get("ten") or b["tep"], "cau_hinh": cau_hinh, **r})
        tot_hon = diem["moi"] > diem["cu"] or (diem["moi"] == diem["cu"] and token["moi"] < token["cu"])
        kien_thuc.ghi_lich_su_nang_cap(du_an, {"diem_cu": diem["cu"], "diem_moi": diem["moi"], "token_cu": token["cu"],
                                               "token_moi": token["moi"], "so_bai": len(bai), "luot": 1 + 2 * len(bai),
                                               "ap_dung": None if tot_hon else False, "ly_do": de_xuat.get("ly_do", "")})
        if not tot_hon:
            self.he_thong(f"Tự nâng cấp: bản đề xuất đạt {diem['moi']}/{len(bai)}, bản cũ {diem['cu']}/{len(bai)}. "
                          "Không tốt hơn nên đã bỏ đề xuất.")
            return
        self.them_the("nang_cap", {"de_xuat": moi, "cu": cu, "ly_do": str(de_xuat.get("ly_do", ""))[:1000],
                                   "diem_cu": diem["cu"], "diem_moi": diem["moi"], "so_bai": len(bai),
                                   "token_cu": token["cu"], "token_moi": token["moi"],
                                   "chi_tiet": [{k: x[k] for k in ("bai", "cau_hinh", "dat", "ly_do")} for x in chi_tiet]})

    def _chay_bai_thu(self, nv: dict, b: dict, them: str, ten_tm: str) -> dict:
        du_an = self.du_an["duong_dan"]
        tm = str(Path(du_an) / THU_MUC_DU_LIEU / "thu" / ten_tm)
        Path(tm).parent.mkdir(parents=True, exist_ok=True)
        ma, ra = git(du_an, "worktree", "add", "--detach", tm, self.nhanh_chinh())
        if ma != 0:
            return {"dat": False, "token": 0, "ly_do": f"Không tạo được thư mục thử: {ra[:200]}"}
        try:
            for duong, nd in (b.get("tep_mau") or {}).items():
                f = Path(tm) / duong
                if trong(str(f), tm):
                    f.parent.mkdir(parents=True, exist_ok=True)
                    f.write_text(str(nd), "utf-8")
            git(tm, "add", "-A")
            git(tm, *TEN_GIT, "commit", "--no-verify", "--allow-empty", "-m", "Tệp mẫu của bài thử")
            gia = {"ma": "bai_thu", "ten": "Nhân viên thử", "vai": nv["vai"] or "Lập trình", "nhiem_vu": nv["nhiem_vu"],
                   "la_truong_nhom": 0, "ky_nang": []}  # bài thử không có công cụ mở kỹ năng
            ld = loi_dan.loi_dan_nhan_vien(du_an, gia, self.ds_tv(), False, them_rieng=them)
            tin = (f"Đây là bài thử (không có công cụ vanphong, không cần báo cáo). Làm xong thì trả lời 'XONG' và dừng.\n"
                   f"Mục tiêu: {b['muc_tieu']}\nPhạm vi tệp được sửa:\n"
                   + ("\n".join(f"- {x}" for x in b.get("pham_vi") or []) or "- không giới hạn"))

            kq = self._mot_luot(nv["ai"], tm, ld, tin, "sua", self._chinh_sach_bai_thu(tm))
            u = kq.get("usage") or {}
            tok = sum(u.get(k) or 0 for k in ("moi", "dem_doc", "dem_tao", "ra"))
            git(tm, "add", "-A")
            tep = [d[3:].strip() for d in git(tm, "status", "--porcelain")[1].splitlines() if d.strip()]
            ngoai = git_viec.ngoai_pham_vi(tep, b.get("pham_vi") or [])
            ma_k, ra_k = cong_kiem.chay_lenh_shell(b["lenh_kiem"], tm, thoi_gian=300)
            dat = ma_k == 0 and not ngoai and not kq.get("loi")
            ly_do = "đạt" if dat else (f"sửa ngoài phạm vi: {', '.join(ngoai[:3])}" if ngoai else
                                       f"lỗi: {str(kq.get('loi'))[:120]}" if kq.get("loi") else f"lệnh kiểm không đạt: {ra_k[-200:]}")
            return {"dat": dat, "token": tok, "ly_do": ly_do}
        finally:
            git_viec.xoa_worktree(du_an, tm)

    def the_nang_cap(self, the: dict, d: dict):
        du_an = self.du_an["duong_dan"]
        if d.get("chon") == "ap_dung":
            kien_thuc.dat_loi_dan_them(du_an, the["de_xuat"])
            kien_thuc.ghi_lich_su_nang_cap(du_an, {"ap_dung": True, "diem_cu": the["diem_cu"], "diem_moi": the["diem_moi"]})
            self.he_thong("Đã áp dụng lời dặn thêm mới. Lượt sau mỗi người mở phiên mới kèm bản bàn giao.")
        else:
            self.he_thong("Đã bỏ đề xuất tự nâng cấp.")
        return True
