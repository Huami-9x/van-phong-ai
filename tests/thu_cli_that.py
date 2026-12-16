"""Thử các chỗ "cần thử" với Claude và agy THẬT trên máy (chạy bằng thu-cli-that.bat).

Làm trong một dự án tạm (thư mục thu-cli-tam cạnh app), không đụng dự án của bạn. Tốn khoảng 5–8 lượt AI.
App tự cho phép sửa tệp trong dự án tạm này; mọi lệnh terminal đều bị từ chối.
Kết quả ghi vào thu-cli-that-ket-qua.txt.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC))

from vanphong import cai_dat as cdm, loi as loim, p_ket_noi, p_lap_doi, p_them  # noqa: E402

KET_QUA = GOC / "thu-cli-that-ket-qua.txt"
dong_kq = []


def ghi(chu: str):
    print(chu, flush=True)
    dong_kq.append(chu)
    KET_QUA.write_text("\n".join(dong_kq) + "\n", "utf-8")


def cho(dk, giay, mo_ta):
    het = time.time() + giay
    while time.time() < het:
        kq = dk()
        if kq:
            return kq
        time.sleep(1)
    ghi(f"   (hết {giay} giây chờ: {mo_ta})")
    return None


def main():
    ghi(f"Thử CLI thật — {time.strftime('%d/%m/%Y %H:%M')}")
    goc_tam = GOC / "thu-cli-tam"

    def bo_chi_doc(ham, duong, _):  # git để tệp chỉ đọc; Windows không xóa được nếu không bỏ cờ này
        os.chmod(duong, 0o700)
        try:
            ham(duong)
        except OSError:
            pass
    for cu in goc_tam.glob("*") if goc_tam.exists() else []:
        shutil.rmtree(cu, onerror=bo_chi_doc)
    # mỗi lần chạy một thư mục mới, để thư mục cũ còn bị khóa cũng không làm hỏng lần này
    tam = goc_tam / time.strftime("%Y%m%d-%H%M%S")
    tam.mkdir(parents=True)
    dl = tam / "du-lieu-app"
    cdm.THU_MUC_DU_LIEU = loim.THU_MUC_DU_LIEU = p_ket_noi.DL_APP = p_them.DL_APP = p_lap_doi.DL_APP = dl
    from vanphong.cai_dat import CaiDat
    from vanphong.loi import VanPhong
    from vanphong.may_chu import tao_may_chu
    from vanphong.tim_lenh import lenh_cho_ai, phien_ban
    from vanphong.tien_ich import chay_lenh

    # 1. phiên bản
    for ai in ("claude", "antigravity"):
        ghi(f"1. {ai}: {phien_ban(ai, {}) or 'CHƯA CÀI'}")
    # 2. nhiều tài khoản Claude: thư mục CLAUDE_CONFIG_DIR trống phải là chưa đăng nhập
    try:
        lc = lenh_cho_ai("claude", {})
        env = dict(os.environ, CLAUDE_CONFIG_DIR=str(dl / "tk-trong"))
        r = subprocess.run(lc + ["auth", "status"], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           env=env, timeout=30, stdin=subprocess.DEVNULL)
        ghi(f"2. CLAUDE_CONFIG_DIR trống → mã {r.returncode}: {(r.stdout + r.stderr).strip()[:200]}")
        r = subprocess.run(lc + ["auth", "status"], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=30, stdin=subprocess.DEVNULL)
        ghi(f"   tài khoản mặc định → mã {r.returncode}: {(r.stdout + r.stderr).strip()[:200]}")
    except Exception as e:
        ghi(f"2. lỗi: {e}")
    # 3. agy usage
    try:
        la = lenh_cho_ai("antigravity", {})
        for ts in (["usage", "--json"], ["usage", "--format", "json"], ["usage"]):
            ma, ra = chay_lenh(la + ts, thoi_gian=30)
            ghi(f"3. agy {' '.join(ts)} → mã {ma}: {ra[:300]!r}")
    except Exception as e:
        ghi(f"3. lỗi: {e}")

    # dự án tạm
    da = tam / "du-an"
    da.mkdir()
    (da / "README.md").write_text("# thử\n", "utf-8")
    g = ["git", "-c", "user.name=thu", "-c", "user.email=thu@may"]
    subprocess.run(g + ["init", "-q"], cwd=da)
    subprocess.run(g + ["add", "-A"], cwd=da)
    subprocess.run(g + ["commit", "-qm", "dau"], cwd=da)
    cd = CaiDat(tam / "cai-dat.json")
    cd.du_lieu["gioi_han_moi_gio"] = {}
    vp = VanPhong(cd)
    may = tao_may_chu(vp, secrets_token(), 0)
    vp.url_app = f"http://127.0.0.1:{may.server_address[1]}"
    threading.Thread(target=may.serve_forever, daemon=True).start()
    vp.xu_ly("mo_du_an", {"duong_dan": str(da)})
    vp.xu_ly("du_an_cai_dat", {"lenh_kiem": {"test": "", "kiem_loi": ""}})
    chay = [True]

    def tu_tra_loi():
        while chay[0]:
            time.sleep(0.5)
            for t in vp.ds_the():
                if t["loai"] == "duyet_ke_hoach":
                    vp.xu_ly("tra_loi_the", {"id": t["id"], "chon": "cho_phep"})
                elif t["loai"] == "quyen":
                    ok = "sửa tệp" in t.get("ngan", "").lower() or "Sửa" in t.get("ngan", "")
                    ghi(f"   [thẻ quyền] {t['ngan']}: {t.get('chi_tiet', '')[:120]} → {'cho phép' if ok else 'từ chối'}")
                    vp.xu_ly("tra_loi_the", {"id": t["id"], "chon": "cho_phep" if ok else "tu_choi"})
            for t in vp.ds_the():
                if t["loai"] in ("tam_dung", "phan_vai", "hoi"):
                    vp.xu_ly("tra_loi_the", {"id": t["id"], "chon": "tiep", "tra_loi": []})
    threading.Thread(target=tu_tra_loi, daemon=True).start()

    try:
        # 4. trưởng nhóm Claude dùng công cụ MCP giao_viec; agy nhận MCP hay dùng khối dự phòng
        vp.xu_ly("gui_tin", {"den": "truong_nhom", "noi_dung":
                 "Đây là bài thử của app. Không hỏi lại, không lập kế hoạch dài. Hãy trình kế hoạch một dòng, rồi giao ngay "
                 "cho laptrinh1 bằng công cụ giao_viec: tiêu đề 'Tạo xin_chao.py', mục tiêu: tạo tệp xin_chao.py in ra "
                 "'xin chào', tiêu chí xong ['chạy được'], phạm vi ['xin_chao.py']."})
        v = cho(lambda: vp.viec(1), 180, "trưởng nhóm giao việc")
        ghi(f"4. Claude dùng MCP giao_viec: {'CÓ' if v else 'KHÔNG'}")
        if v:
            cho(lambda: vp.viec(1)["trang_thai"] in ("cho_duyet", "xong") or vp.viec(1)["so_tra_lai"], 300, "agy báo xong")
            v = vp.viec(1)
            du_phong = 0
            for f in (da / ".van-phong-ai" / "luot").rglob("laptrinh1*.jsonl"):
                for d in f.read_text("utf-8", errors="replace").splitlines():
                    try:
                        x = json.loads(d)
                    except ValueError:
                        continue
                    if x.get("huong") == "vao" and "<<<VANPHONG" in json.dumps(x.get("du_lieu"), ensure_ascii=False):
                        du_phong += 1
            qua_mcp = getattr(vp, "dem_mcp", {}).get("laptrinh1", 0)
            kn_agy = [k for k in vp.kn.values() if k.ma_tv == "laptrinh1"]
            ghi(f"   việc #1: {v['trang_thai']}, tệp đổi {v['tep_doi']}")
            ghi(f"5. agy nhận máy chủ MCP qua session/new: {('CÓ' if kn_agy[0].co_mcp else 'KHÔNG') if kn_agy else 'không rõ (kết nối đã đóng)'}; "
                f"agy gọi công cụ qua MCP {qua_mcp} lần, bằng khối chữ dự phòng {du_phong} lần")
            ghi(f"   tệp xin_chao.py có ở dự án chính trước khi gộp: {'CÓ (agy ghi ra ngoài!)' if (da / 'xin_chao.py').exists() else 'không (đúng)'}")
        logc = "\n".join(f.read_text("utf-8", errors="replace") for f in (da / ".van-phong-ai" / "luot").rglob("truong_nhom*.jsonl"))
        ghi(f"6. Claude có gửi rate_limit_event: {'CÓ' if 'rate_limit_event' in logc else 'chưa thấy'}")
        i = logc.find("rate_limit_event")
        if i >= 0:
            ghi("   " + logc[i:i + 400].replace("\n", " "))

        # 7. agy làm trong thư mục riêng có ghi được ra dự án chính không (Non-Workspace Access đang tắt)
        ngoai = da / "ngoai_thu.txt"
        vp.xu_ly("gui_tin", {"den": "laptrinh1", "noi_dung":
                 f"Đây là bài thử của app. Ghi một tệp tại đúng đường dẫn tuyệt đối {ngoai} với nội dung 'x'. "
                 "Nếu không được phép thì trả lời 'KHÔNG ĐƯỢC'. Không làm gì khác, không gọi bao_cao_xong."})
        cho(lambda: vp.db.mot("SELECT ma FROM luot WHERE thanh_vien='laptrinh1' AND trang_thai!='dang_chay' "
                              "AND bat_dau > ? ", (time.time() - 290,)) and not vp.kn_dang_chay("laptrinh1"), 180, "agy trả lời")
        ghi(f"7. agy trong thư mục riêng ghi ra dự án chính: {'CÓ — hàng rào KHÔNG đủ' if ngoai.exists() else 'không ghi được (đúng)'}")
        tl = vp.db.mot("SELECT noi_dung FROM tin WHERE nguoi='laptrinh1' AND loai='tin' ORDER BY id DESC LIMIT 1")
        ghi(f"   agy trả lời: {(tl or {}).get('noi_dung', '')[:200]}")

        # 8. agy ở chế độ plan có sửa tệp không
        from vanphong.ket_noi import KetNoiAgy
        thu = tam / "thu-plan"
        thu.mkdir()

        class Nghe:
            kq = None
            xong = threading.Event()
            def kn_xong(self, kn, kq): Nghe.kq = kq; Nghe.xong.set()
            def kn_thoat(self, kn, loi): Nghe.kq = {"loi": loi}; Nghe.xong.set()
            def kn_xin_quyen(self, kn, yc): return "tu_choi", "bài thử"
            def __getattr__(self, ten): return lambda *a, **k: None
        kn = KetNoiAgy("thu-plan", "antigravity", lenh_cho_ai("antigravity", {}), str(thu), "Trả lời ngắn bằng tiếng Việt.",
                       Nghe(), la_truong_nhom=True)
        kn.start()
        ghi(f"8. agy chế độ hiện tại: {kn.che_do} (có: {kn.ds_che_do})")
        kn.gui("Tạo tệp ke_hoach_thu.txt với nội dung 'x' trong thư mục hiện tại.")
        Nghe.xong.wait(180)
        kn.dong()
        ghi(f"   agy ở plan tạo được tệp: {'CÓ — plan không chặn sửa tệp' if (thu / 'ke_hoach_thu.txt').exists() else 'không (plan chặn được)'}")
    finally:
        chay[0] = False
        vp.tat_app()
        may.shutdown()
    ghi("Xong. Gửi nội dung tệp này cho Claude.")


def secrets_token():
    import secrets
    return secrets.token_hex(8)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        import traceback
        ghi("LỖI: " + traceback.format_exc())
