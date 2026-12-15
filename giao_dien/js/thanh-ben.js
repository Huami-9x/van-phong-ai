import { html } from "../thu-vien/preact-htm.module.js";
import { BT } from "./tien-ich.js";

const MENU = [
  { id: "van_phong", ten: "Văn phòng", bt: BT.van_phong },
  { id: "bang_viec", ten: "Bảng việc", bt: BT.bang_viec },
  { id: "ky_nang", ten: "Kỹ năng", bt: BT.ky_nang },
  { id: "bo_nho", ten: "Bộ nhớ", bt: BT.bo_nho },
  { id: "tai_khoan", ten: "Tài khoản", bt: BT.tai_khoan },
];

export function ThanhBen({ tt, trang, chon_trang, mo_hop, lenh }) {
  const thu_gon = tt.giao_dien.thu_gon_thanh_ben;
  return html`<aside class="thanh-ben" aria-label="Thanh bên">
    <div class="dau">
      <button class="nut-bieu-tuong" aria-label=${thu_gon ? "Mở rộng thanh bên" : "Thu gọn thanh bên"} title=${thu_gon ? "Mở rộng" : "Thu gọn"}
        onClick=${() => lenh("giao_dien", { thu_gon_thanh_ben: !thu_gon })}>${BT.menu}</button>
      <span class="ten-app">Văn phòng AI</span>
    </div>

    <div class="nhom-muc">
      <div class="tieu-de-muc">DỰ ÁN</div>
      ${tt.gan_day.map((d) => html`<div class="du-an-dong" key=${d.duong_dan}>
        <button class=${"muc" + (d.dang_mo ? " dang-chon" : "")} title=${d.duong_dan} disabled=${!d.con}
          onClick=${() => lenh("mo_du_an", { duong_dan: d.duong_dan })}>
          <span class="chu-muc">${d.ten}${d.con ? "" : " (không còn)"}</span></button>
        <button class="nut-bieu-tuong bo" aria-label=${"Bỏ " + d.ten + " khỏi danh sách"} title="Bỏ khỏi danh sách"
          onClick=${() => lenh("bo_gan_day", { duong_dan: d.duong_dan })}>${BT.dong}</button>
      </div>`)}
      <button class="muc" title="Mở thư mục" onClick=${() => mo_hop("mo_thu_muc")}>${BT.thu_muc}<span class="chu-muc">Mở thư mục</span></button>
      <button class="muc" title="Dự án mới" onClick=${() => mo_hop("du_an_moi")}>${BT.cong}<span class="chu-muc">Dự án mới</span></button>
    </div>

    <nav class="nhom-muc" aria-label="Các trang">
      ${MENU.map((m) => html`<button key=${m.id} class=${"muc" + (trang === m.id ? " dang-chon" : "")} title=${m.ten}
        aria-current=${trang === m.id ? "page" : undefined} onClick=${() => chon_trang(m.id)}>
        ${m.bt}<span class="chu-muc">${m.ten}</span>${m.sau && html`<span class="phu">${m.sau}</span>`}</button>`)}
      <button class="muc" title="Cài đặt" onClick=${() => mo_hop("cai_dat")}>${BT.cai_dat}<span class="chu-muc">Cài đặt</span></button>
    </nav>
  </aside>`;
}
