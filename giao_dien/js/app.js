// Gốc giao diện Văn phòng AI (phương án C). Trạng thái lấy từ lõi, cập nhật qua sự kiện.
import { html, render, useEffect, useRef, useState } from "../thu-vien/preact-htm.module.js";
import { goi, nghe_su_kien } from "./api.js";
import { ap_dung } from "./chu-de.js";
import { BangViec } from "./bang-viec.js";
import { HopCaiDat, HopCaiDatDuAn, HopDiff, HopDuAnMoi, HopMoThuMuc, HopNhatKy, HopThanhVien, HopXacNhan } from "./hop.js";
import { KhuPopup } from "./popup.js";
import { ThanhBen } from "./thanh-ben.js";
import { KhuQuyen } from "./the.js";
import { TrangBoNho, TrangKyNang, TrangTaiKhoan } from "./trang-them.js";
import { VanPhong } from "./van-phong.js";
import { ten_nguoi } from "./tien-ich.js";

const TOI_DA_POPUP = 3;

function App() {
  const [tt, dat_tt] = useState(null);
  const [trang, dat_trang] = useState("van_phong");
  const [hop, dat_hop] = useState(null);
  const [hoi_xn, dat_hoi_xn] = useState(null);
  const [popup, dat_popup] = useState([]);
  const [thu_nho, dat_tn] = useState([]);
  const [bao_ds, dat_bao] = useState([]);
  const ref_popup = useRef(popup);
  ref_popup.current = popup;

  const bao = (noi_dung, mo = null, loai = "") => {
    const id = Math.random();
    dat_bao((ds) => [...ds.slice(-3), { id, noi_dung, mo, loai }]);
    setTimeout(() => dat_bao((ds) => ds.filter((b) => b.id !== id)), 12000);
  };
  const tai = async () => {
    const t = await goi("trang_thai");
    if (t && !t.loi) { ap_dung(t.giao_dien); dat_tt(t); }
  };
  const lenh = async (ten, d = {}, im_lang = false) => {
    const kq = await goi(ten, d);
    if (!kq.ok && !im_lang) bao(kq.loi || "Có lỗi.", null, "loi");
    else if (kq.ok && kq.chu && !kq.can_xac_nhan && !im_lang) bao(kq.chu);
    return kq;
  };
  const xac_nhan = (chu) => new Promise((tra) => dat_hoi_xn({ chu, tra }));

  useEffect(() => {
    tai();
    return nghe_su_kien((ev) => {
      if (ev.loai === "tai_lai") { dat_popup([]); tai(); return; }
      dat_tt((t) => {
        if (!t) return t;
        switch (ev.loai) {
          case "tin": {
            const m = ev.tin;
            const tu_ai = !["nguoi_dung", "he_thong"].includes(m.nguoi) && ["tin", "hoi"].includes(m.loai) && ["", "nguoi_dung"].includes(m.den || "");
            if (tu_ai && !ref_popup.current.includes(m.nguoi)) bao(`${ten_nguoi(t, m.nguoi)}: ${m.noi_dung.slice(0, 140)}`, m.nguoi);
            return { ...t, tin: [...t.tin, m].slice(-800) };
          }
          case "phan": return { ...t, ...ev.du_lieu };
          case "hoat_dong": {
            const ds = [...(t.hoat_dong[ev.ma_tv] || []), ev.dong].slice(-40);
            return { ...t, hoat_dong: { ...t.hoat_dong, [ev.ma_tv]: ds } };
          }
          case "gan_day": return { ...t, gan_day: ev.gan_day };
          case "cai_dat": return { ...t, cai_dat: ev.cai_dat };
          case "giao_dien": ap_dung(ev.giao_dien); return { ...t, giao_dien: ev.giao_dien };
          default: return t;
        }
      });
    }, () => {});
  }, []);

  const bat_tat = (id) => {
    if (popup.includes(id)) { dat_popup(popup.filter((x) => x !== id)); return; }
    dat_popup([...popup, id].slice(-TOI_DA_POPUP));
    dat_tn(thu_nho.filter((x) => x !== id));
    lenh("da_doc", { nguoi: id }, true);
  };
  const dat_thu_nho = (id, co) => dat_tn(co ? [...thu_nho, id] : thu_nho.filter((x) => x !== id));
  const dong_popup = (id) => dat_popup(popup.filter((x) => x !== id));
  const mo_hop = (h) => dat_hop(typeof h === "string" ? { loai: h } : h);
  const dong_hop = () => dat_hop(null);

  if (!tt) return html`<p class="dang-tai">Đang mở Văn phòng AI…</p>`;
  const p = { tt, lenh, bao, mo_hop, xac_nhan };
  let noi_dung;
  if (!tt.du_an) {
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
  else if (trang === "tai_khoan") noi_dung = html`<${TrangTaiKhoan} ...${p} />`;
  else noi_dung = html`<${VanPhong} ...${p} popup=${popup} bat_tat=${bat_tat} />`;

  const co_doi = tt.du_an && tt.doi.length > 0;
  const co_popup = co_doi && popup.some((id) => !thu_nho.includes(id));
  return html`<div class=${"khung" + (co_popup ? " co-popup" : "")}>
    <${ThanhBen} tt=${tt} trang=${trang} chon_trang=${dat_trang} mo_hop=${mo_hop} lenh=${lenh} />
    ${noi_dung}
    ${co_doi && html`<${KhuQuyen} the=${tt.the} lenh=${lenh} />`}
    ${co_doi && html`<${KhuPopup} ...${p} popup=${popup} thu_nho=${thu_nho} dat_thu_nho=${dat_thu_nho} dong=${dong_popup} />`}
    <div class="khu-bao" aria-live="polite">
      ${bao_ds.map((b) => html`<button key=${b.id} class=${"bao" + (b.loai ? " " + b.loai : "")}
        onClick=${() => { dat_bao((ds) => ds.filter((x) => x.id !== b.id)); if (b.mo && !popup.includes(b.mo)) bat_tat(b.mo); }}>${b.noi_dung}</button>`)}
    </div>
    ${hop && hop.loai === "cai_dat" && html`<${HopCaiDat} ...${p} dong=${dong_hop} />`}
    ${hop && hop.loai === "mo_thu_muc" && html`<${HopMoThuMuc} lenh=${lenh} dong=${dong_hop} />`}
    ${hop && hop.loai === "du_an_moi" && html`<${HopDuAnMoi} lenh=${lenh} dong=${dong_hop} />`}
    ${hop && hop.loai === "cai_dat_du_an" && html`<${HopCaiDatDuAn} ...${p} dong=${dong_hop} />`}
    ${hop && hop.loai === "thanh_vien" && html`<${HopThanhVien} ...${p} ma=${hop.ma} dong=${dong_hop} />`}
    ${hop && hop.loai === "diff" && html`<${HopDiff} ma=${hop.ma} tieu_de=${hop.tieu_de} dong=${dong_hop} />`}
    ${hop && hop.loai === "nhat_ky_viec" && html`<${HopNhatKy} tt=${tt} ma=${hop.ma} tieu_de=${hop.tieu_de} dong=${dong_hop} />`}
    ${hoi_xn && html`<${HopXacNhan} chu=${hoi_xn.chu} tra_loi=${(co) => { hoi_xn.tra(co); dat_hoi_xn(null); }} />`}
  </div>`;
}

render(html`<${App} />`, document.getElementById("app"));
