// Gốc giao diện HM Ai Office (phương án C). Trạng thái lấy từ lõi, cập nhật qua sự kiện.
import { html, render, useEffect, useRef, useState } from "../thu-vien/preact-htm.module.js";
import { dat_du_an_hien, goi, nghe_su_kien } from "./api.js";
import { ap_dung } from "./chu-de.js";
import { BangViec } from "./bang-viec.js";
import { Hop, HopCaiDat, HopCaiDatDuAn, HopDiff, HopDuAnMoi, HopHanMuc, HopMoThuMuc, HopNhatKy, HopQuayLai, HopThanhVien, HopXacNhan } from "./hop.js";
import { CotPhai } from "./popup.js";
import { ThanhBen } from "./thanh-ben.js";
import { KhuQuyen } from "./the.js";
import { TrangBoNho, TrangKhoKyNang, TrangKyNang, TrangTaiKhoan } from "./trang-them.js";
import { TrangKiemDinh } from "./kiem-dinh.js";
import { TroLy } from "./tro-ly.js";
import { VanPhong } from "./van-phong.js";
import { ten_nguoi } from "./tien-ich.js";

const HEP_COT = window.matchMedia("(max-width: 1000px)");  // giống @media của .cot-phai trong app.css

function App() {
  const [tt, dat_tt] = useState(null), [, dem_phut] = useState(0);
  const [trang, dat_trang] = useState("van_phong");
  const [hop, dat_hop] = useState(null);
  const [hoi_xn, dat_hoi_xn] = useState(null);
  const [chat, dat_chat] = useState({ id: "truong_nhom", tab: "chat", mo: false });  // mo: chỉ dùng ở màn hẹp, cột phải phủ lên trang
  const [hep_cot, dat_hep_cot] = useState(HEP_COT.matches);
  const [mo_tro_ly, dat_mtl] = useState(false);
  const [bao_ds, dat_bao] = useState([]);
  const bo_cuc = hep_cot || !tt ? "van_phong" : tt.giao_dien.bo_cuc;  // các bố cục khác chỉ ở màn rộng
  const tro_chuyen = bo_cuc === "tro_chuyen", co_dien = bo_cuc === "co_dien";
  const dong_duoc = hep_cot || !["van_phong", "tro_chuyen"].includes(bo_cuc);  // cột phải đóng mở được, không cố định
  // người đang được đọc chat: tin của người này không cần báo nổi
  const hien_cot = trang === "van_phong" && (!dong_duoc || chat.mo);
  const ref_dang_doc = useRef("");
  ref_dang_doc.current = hien_cot && (co_dien || chat.tab === "chat") ? chat.id : "";

  const bao = (noi_dung, mo = null, loai = "") => {
    const id = Math.random();
    dat_bao((ds) => [...ds.slice(-3), { id, noi_dung, mo, loai }]);
    setTimeout(() => dat_bao((ds) => ds.filter((b) => b.id !== id)), 12000);
  };
  const tai = async () => {
    const t = await goi("trang_thai");
    if (t && !t.loi) { ap_dung(t.giao_dien); dat_du_an_hien(t.du_an && t.du_an.duong_dan); dat_tt(t); }
  };
  const lenh = async (ten, d = {}, im_lang = false) => {
    const kq = await goi(ten, d);
    if (!kq.ok && !im_lang) bao(kq.loi || "Có lỗi.", null, "loi");
    else if (kq.ok && kq.chu && !kq.can_xac_nhan && !im_lang) bao(kq.chu);
    return kq;
  };
  const xac_nhan = (chu) => new Promise((tra) => dat_hoi_xn({ chu, tra }));

  useEffect(() => {
    const xem = (e) => dat_hop({ loai: "anh", src: e.detail });
    window.addEventListener("xem-anh", xem);
    return () => window.removeEventListener("xem-anh", xem);
  }, []);
  useEffect(() => {
    const doi = () => dat_hep_cot(HEP_COT.matches);
    HEP_COT.addEventListener("change", doi);
    return () => HEP_COT.removeEventListener("change", doi);
  }, []);
  useEffect(() => {
    tai();
    return nghe_su_kien((ev) => {
      if (ev.loai === "bao") { bao(ev.chu); return; }
      if (ev.loai === "tai_lai") { dat_chat((c) => ({ ...c, id: "truong_nhom" })); tai(); return; }
      dat_tt((t) => {
        if (!t) return t;
        switch (ev.loai) {
          case "tin": {
            const m = ev.tin;
            if (t.tin.length && t.tin[t.tin.length - 1].id >= m.id) return t;  // đã có từ lần tải lại
            const tu_ai = !["nguoi_dung", "he_thong"].includes(m.nguoi) && ["tin", "hoi"].includes(m.loai) && ["", "nguoi_dung"].includes(m.den || "");
            if (tu_ai && ref_dang_doc.current !== m.nguoi) bao(`${ten_nguoi(t, m.nguoi)}: ${m.noi_dung.slice(0, 140)}`, m.nguoi);
            return { ...t, tin: [...t.tin, m].slice(-3000) };
          }
          case "phan": return { ...t, ...ev.du_lieu };
          case "hoat_dong": {
            const ds = [...(t.hoat_dong[ev.ma_tv] || []), ev.dong].slice(-80);
            return { ...t, hoat_dong: { ...t.hoat_dong, [ev.ma_tv]: ds } };
          }
          case "gan_day": return { ...t, gan_day: ev.gan_day };
          case "cai_dat": return { ...t, cai_dat: ev.cai_dat };
          case "giao_dien": ap_dung(ev.giao_dien); return { ...t, giao_dien: ev.giao_dien };
          case "tro_ly": return { ...t, tro_ly: ev.du_lieu };
          default: return t;
        }
      });
    }, tai);
  }, []);

  useEffect(() => {  // báo app biết bạn đang ngồi đây, để Trợ lý không giành duyệt thay (Tự duyệt mức 3)
    let luc = 0;
    const bao_co_mat = () => { if (Date.now() - luc > 5000) { luc = Date.now(); goi("co_mat"); } };
    const ds = ["pointerdown", "keydown", "wheel", "touchmove"];
    ds.forEach((x) => addEventListener(x, bao_co_mat, { passive: true, capture: true }));
    return () => ds.forEach((x) => removeEventListener(x, bao_co_mat, { capture: true }));
  }, []);

  const co_du_an = !!(tt && tt.du_an);
  useEffect(() => {  // số hạn mức còn đổi vì dùng AI ở ngoài app: cửa sổ đang hiện thì mỗi phút hỏi lại
    if (!co_du_an) return;
    const hoi = () => { if (document.visibilityState === "visible") { goi("lam_moi_han_muc"); dem_phut((n) => n + 1); } };  // số phút "đã chạy" cũng phải nhích
    hoi();
    const h = setInterval(hoi, 60000);
    document.addEventListener("visibilitychange", hoi);
    return () => { clearInterval(h); document.removeEventListener("visibilitychange", hoi); };
  }, [co_du_an]);

  const mo_chat = (id) => { dat_trang("van_phong"); dat_chat({ id, tab: "chat", mo: true }); };
  const mo_hop = (h) => dat_hop(typeof h === "string" ? { loai: h } : h);
  const dong_hop = () => dat_hop(null);
  const them_tin_cu = (ds) => dat_tt((t) => ({ ...t, tin: [...ds, ...t.tin] }));

  if (!tt) return html`<p class="dang-tai">Đang mở HM Ai Office…</p>`;
  const p = { tt, lenh, bao, mo_hop, xac_nhan };
  let noi_dung;
  if (trang === "kho_ky_nang") noi_dung = html`<${TrangKhoKyNang} ...${p} />`;  // của cả app, không cần mở dự án
  else if (!tt.du_an) {
    noi_dung = html`<main class="trang" id="noi-dung"><div class="chao">
      <h1>Chào bạn, mở một dự án để bắt đầu</h1>
      <p>Mỗi dự án là một thư mục trên máy. Trưởng nhóm và các nhân viên AI làm việc trong đó; mỗi việc có thư mục riêng, chỉ khi bạn duyệt thì thay đổi mới vào dự án chính.</p>
      <div class="nhom-nut"><button class="nut chinh" onClick=${() => mo_hop("mo_thu_muc")}>Mở thư mục</button>
        <button class="nut" onClick=${() => mo_hop("du_an_moi")}>Dự án mới</button></div>
    </div></main>`;
  } else if (!tt.doi.length) {
    noi_dung = html`<main class="trang" id="noi-dung"><div class="dau-trang"><h1>${tt.du_an.ten}</h1></div>
      ${tt.the.filter((t) => t.loai === "git").map((t) => html`<section class="the-gop" key=${t.id}><div class="hang"><div class="noi-dung">
        <b style="font-size: 15px">Dự án này chưa có git</b><p>Mỗi việc làm trong một thư mục riêng (git worktree), nên dự án cần git. App sẽ chạy git init và tạo commit đầu tiên với các tệp đang có.</p></div>
        <button class="nut chinh" onClick=${() => lenh("khoi_tao_git")}>Tạo git cho dự án</button></div></section>`)}</main>`;
  } else if (trang === "bang_viec") noi_dung = html`<${BangViec} ...${p} />`;
  else if (trang === "ky_nang") noi_dung = html`<${TrangKyNang} ...${p} />`;
  else if (trang === "bo_nho") noi_dung = html`<${TrangBoNho} ...${p} />`;
  else if (trang === "kiem_dinh") noi_dung = html`<${TrangKiemDinh} ...${p} />`;
  else if (trang === "tai_khoan") noi_dung = html`<${TrangTaiKhoan} ...${p} />`;
  else noi_dung = html`<${VanPhong} ...${p} chon_trang=${dat_trang} them_tin_cu=${them_tin_cu} dang_chat=${ref_dang_doc.current}
    mo_chat=${(id) => dong_duoc && ref_dang_doc.current === id ? dat_chat({ ...chat, mo: false }) : mo_chat(id)}
    bo_cuc=${bo_cuc} mo_cot=${chat.mo} o_phong=${chat.tab === "phong"}
    mo_phong=${(dong_duoc || tro_chuyen) && !co_dien && (() => dat_chat({ ...chat, tab: "phong", mo: true }))} />`;

  const co_doi = tt.du_an && tt.doi.length > 0;
  const co_cot = co_doi && hien_cot && !hep_cot && !tro_chuyen;
  return html`<div class=${"khung" + (co_cot ? " co-cot" : "") + (co_doi && hien_cot && tro_chuyen ? " tro-chuyen" : "")}>
    <${ThanhBen} tt=${tt} trang=${trang} chon_trang=${dat_trang} mo_hop=${mo_hop} lenh=${lenh} xac_nhan=${xac_nhan}
      goi_tro_ly=${async () => { if (tt.giao_dien.tro_ly.an) await lenh("giao_dien", { tro_ly: { an: false } }); dat_mtl(true); }} />
    ${noi_dung}
    ${co_doi && html`<${CotPhai} key=${tt.du_an.duong_dan} ...${p} bo_cuc=${bo_cuc} chat=${co_dien ? { ...chat, tab: "chat" } : chat} hien=${hien_cot} hep=${dong_duoc} dat_tab=${(tab) => dat_chat({ ...chat, tab })}
      dong=${() => dat_chat({ ...chat, mo: false })} them_tin_cu=${them_tin_cu} />`}
    ${co_doi && !(trang === "van_phong" && !(hep_cot && chat.mo)) && html`<${KhuQuyen} tt=${tt} lenh=${lenh} />`}
    <${TroLy} tt=${tt} lenh=${lenh} bao=${bao} mo=${mo_tro_ly} dat_mo=${dat_mtl} mo_cai_dat=${() => mo_hop("cai_dat")} co_cot=${co_cot} />
    <div class="khu-bao" aria-live="polite">
      ${bao_ds.map((b) => html`<button key=${b.id} class=${"bao" + (b.loai ? " " + b.loai : "")}
        onClick=${() => { dat_bao((ds) => ds.filter((x) => x.id !== b.id)); if (b.mo) mo_chat(b.mo); }}>${b.noi_dung}</button>`)}
    </div>
    ${hop && hop.loai === "cai_dat" && html`<${HopCaiDat} ...${p} dong=${dong_hop} />`}
    ${hop && hop.loai === "mo_thu_muc" && html`<${HopMoThuMuc} lenh=${lenh} dong=${dong_hop} />`}
    ${hop && hop.loai === "du_an_moi" && html`<${HopDuAnMoi} tt=${tt} lenh=${lenh} dong=${dong_hop} />`}
    ${hop && hop.loai === "cai_dat_du_an" && html`<${HopCaiDatDuAn} ...${p} dong=${dong_hop} />`}
    ${hop && hop.loai === "thanh_vien" && html`<${HopThanhVien} ...${p} ma=${hop.ma} dong=${dong_hop} />`}
    ${hop && hop.loai === "han_muc" && html`<${HopHanMuc} ...${p} ma=${hop.ma} dong=${dong_hop} />`}
    ${hop && hop.loai === "diff" && html`<${HopDiff} ma=${hop.ma} tieu_de=${hop.tieu_de} dong=${dong_hop} />`}
    ${hop && hop.loai === "nhat_ky_viec" && html`<${HopNhatKy} tt=${tt} ma=${hop.ma} tieu_de=${hop.tieu_de} dong=${dong_hop} />`}
    ${hop && hop.loai === "quay_lai" && html`<${HopQuayLai} tt=${tt} ma=${hop.ma} lenh=${lenh} dong=${dong_hop} />`}
    ${hop && hop.loai === "anh" && html`<${Hop} tieu_de="Ảnh" dong=${dong_hop} rong=${true}><img class="anh-lon" src=${hop.src} alt="Ảnh gửi kèm" /></${Hop}>`}
    ${hoi_xn && html`<${HopXacNhan} chu=${hoi_xn.chu} tra_loi=${(co) => { hoi_xn.tra(co); dat_hoi_xn(null); }} />`}
  </div>`;
}

render(html`<${App} />`, document.getElementById("app"));
