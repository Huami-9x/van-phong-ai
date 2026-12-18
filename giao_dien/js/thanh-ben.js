import { html } from "../thu-vien/preact-htm.module.js";
import { BT } from "./tien-ich.js";

const MENU = [
  { id: "van_phong", ten: "Văn phòng", bt: BT.van_phong },
  { id: "bang_viec", ten: "Bảng việc", bt: BT.bang_viec },
  { id: "ky_nang", ten: "Kỹ năng", bt: BT.ky_nang },
  { id: "bo_nho", ten: "Bộ nhớ", bt: BT.bo_nho },
  { id: "kiem_dinh", ten: "Kiểm định", bt: BT.kiem_dinh },
];
const SAP_XEP = [["co_dinh", "Giữ nguyên thứ tự"], ["moi_nhat", "Làm việc mới nhất"], ["a_z", "Tên A–Z"]];
const CHAN = [{ id: "kho_ky_nang", ten: "Kho kỹ năng", bt: BT.kho }, { id: "tai_khoan", ten: "Tài khoản", bt: BT.tai_khoan }];

export function ThanhBen({ tt, trang, chon_trang, mo_hop, lenh, goi_tro_ly }) {
  const thu_gon = tt.giao_dien.thu_gon_thanh_ben;
  const muc = (m) => html`<button key=${m.id} class=${"muc" + (trang === m.id ? " dang-chon" : "")} title=${thu_gon ? m.ten : undefined}
    aria-current=${trang === m.id ? "page" : undefined} onClick=${() => chon_trang(m.id)}>${m.bt}<span class="chu-muc">${m.ten}</span></button>`;
  // các trang nằm trong dự án đang mở: chỉ trang đang xem được tô sáng
  const du_an = (d) => html`<div key=${d.duong_dan}>
    <div class=${"du-an-dong" + (d.dang_mo ? " dang-mo" : "")}>
      <button class="muc" title=${d.dang_mo ? `${d.ten} (đang mở)\n${d.duong_dan}` : `Chuyển sang ${d.ten}\n${d.duong_dan}`} disabled=${!d.con}
        aria-current=${d.dang_mo ? "true" : undefined}
        onClick=${() => { chon_trang("van_phong"); if (!d.dang_mo) lenh("mo_du_an", { duong_dan: d.duong_dan }); }}>
        <span class="chu-dau" aria-hidden="true">${[...d.ten][0].toUpperCase()}</span>
        <span class="chu-muc">${d.ten}${d.con ? "" : " (không còn)"}</span></button>
      <button class=${"nut-bieu-tuong bo" + (d.ghim ? " da-ghim" : "")} aria-pressed=${d.ghim} aria-label=${"Ghim " + d.ten} title=${d.ghim ? "Bỏ ghim" : "Ghim lên đầu"}
        onClick=${() => lenh("ghim_du_an", { duong_dan: d.duong_dan, ghim: !d.ghim })}>${BT.ghim}</button>
      <button class="nut-bieu-tuong bo" aria-label=${"Bỏ " + d.ten + " khỏi danh sách"} title="Bỏ khỏi danh sách"
        onClick=${() => lenh("bo_gan_day", { duong_dan: d.duong_dan })}>${BT.dong}</button>
    </div>
    ${d.dang_mo && html`<nav class="nhom-muc trang-du-an" aria-label=${"Các trang của " + d.ten}>${MENU.map(muc)}</nav>`}
  </div>`;
  // nút nằm ngoài thanh bên để luôn ở một chỗ, thu nhỏ hay mở rộng đều bấm được
  return html`<button class="nut-bieu-tuong nut-thanh-ben" aria-label=${thu_gon ? "Mở rộng thanh bên" : "Thu nhỏ thanh bên"} title=${thu_gon ? "Mở rộng thanh bên" : "Thu nhỏ thanh bên"}
      aria-expanded=${!thu_gon} onClick=${() => lenh("giao_dien", { thu_gon_thanh_ben: !thu_gon })}>${BT.thanh_ben}</button>
  <aside class="thanh-ben" aria-label="Thanh bên">
    <div class="dau"><img src="/tinh/logo.svg" alt="" width="24" height="24" /><span class="ten-app">Văn phòng AI</span></div>

    <div class="nhom-muc">
      <div class="tieu-de-muc"><span>DỰ ÁN</span>
        <button class="nut-bieu-tuong" popovertarget="sap-xep-du-an" aria-label="Sắp xếp dự án" title="Sắp xếp dự án">${BT.sap_xep}</button>
        <div id="sap-xep-du-an" popover="auto" class="bang-han-muc bang-sap-xep" role="group" aria-label="Sắp xếp dự án">
          ${SAP_XEP.map(([id, ten]) => html`<button key=${id} class=${"muc" + (tt.giao_dien.sap_xep_du_an === id ? " dang-chon" : "")}
            aria-pressed=${tt.giao_dien.sap_xep_du_an === id} popovertarget="sap-xep-du-an" popovertargetaction="hide"
            onClick=${() => lenh("giao_dien", { sap_xep_du_an: id })}>${ten}</button>`)}
          <p>Dự án đã ghim luôn ở trên cùng.</p>
        </div></div>
      ${tt.gan_day.map(du_an)}
    </div>
    <div class="nhom-muc them-du-an">
      <button class="muc" title="Mở thư mục" onClick=${() => mo_hop("mo_thu_muc")}>${BT.thu_muc}<span class="chu-muc">Mở thư mục</span></button>
      <button class="muc" title="Dự án mới" onClick=${() => mo_hop("du_an_moi")}>${BT.cong}<span class="chu-muc">Dự án mới</span></button>
    </div>

    <div class="nhom-muc chan">
      <button class="muc" title=${thu_gon ? "Trợ lý" : undefined} onClick=${goi_tro_ly}>${BT.tro_ly}<span class="chu-muc">Trợ lý</span></button>
      ${CHAN.map(muc)}
      <button class="muc" title=${thu_gon ? "Cài đặt" : undefined} onClick=${() => mo_hop("cai_dat")}>${BT.cai_dat}<span class="chu-muc">Cài đặt</span></button>
    </div>
  </aside>`;
}
