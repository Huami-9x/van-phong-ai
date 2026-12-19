import { html, useEffect, useState } from "../thu-vien/preact-htm.module.js";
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

const HEP = window.matchMedia("(max-width: 760px)");  // giống @media trong app.css

export function ThanhBen({ tt, trang, chon_trang, mo_hop, lenh, xac_nhan, goi_tro_ly }) {
  const thu_gon = tt.giao_dien.thu_gon_thanh_ben;
  // màn hẹp (điện thoại): thanh bên thành menu trượt, mở/đóng chỉ ở máy này, không đổi cài đặt thu nhỏ của máy tính
  const [hep, dat_hep] = useState(HEP.matches);
  const [mo_ngan, dat_mo_ngan] = useState(false);
  useEffect(() => { const f = () => dat_hep(HEP.matches); HEP.addEventListener("change", f); return () => HEP.removeEventListener("change", f); }, []);
  const muc = (m) => html`<button key=${m.id} class=${"muc" + (trang === m.id ? " dang-chon" : "")} title=${thu_gon ? m.ten : undefined}
    aria-current=${trang === m.id ? "page" : undefined} onClick=${() => chon_trang(m.id)}>${m.bt}<span class="chu-muc">${m.ten}</span></button>`;
  const dong_du_an = async (d) => {
    if (!d.chay || await xac_nhan(`Dự án ${d.ten} đang có AI làm việc. Đóng thì các AI dừng lại, việc dở giữ nguyên để lần sau làm tiếp. Đóng luôn?`))
      lenh("dong_du_an", { duong_dan: d.duong_dan });
  };
  const tinh_trang = (d) => [d.chay && "đang làm", d.cho > 0 && `${d.cho} thẻ chờ bạn`, !d.chay && !d.cho && "đang mở"].filter(Boolean).join(", ");
  // các trang nằm trong dự án đang mở: chỉ trang đang xem được tô sáng
  const du_an = (d) => html`<div key=${d.duong_dan}>
    <div class=${"du-an-dong" + (d.dang_mo ? " dang-mo" : "")}>
      <button class="muc" title=${(d.dang_mo ? d.ten : `Chuyển sang ${d.ten}`) + (d.mo ? ` (${tinh_trang(d)})` : "") + `\n${d.duong_dan}`} disabled=${!d.con}
        aria-current=${d.dang_mo ? "true" : undefined}
        onClick=${() => { chon_trang("van_phong"); if (!d.dang_mo) lenh("mo_du_an", { duong_dan: d.duong_dan }); }}>
        <span class=${"chu-dau" + (d.chay ? " chay" : "")} aria-hidden="true">${[...d.ten][0].toUpperCase()}${d.cho > 0 && html`<i class="so-cho">${d.cho}</i>`}</span>
        <span class="chu-muc">${d.ten}${d.con ? "" : " (không còn)"}${d.mo && html`<small>${tinh_trang(d)}</small>`}</span></button>
      <button class=${"nut-bieu-tuong bo" + (d.ghim ? " da-ghim" : "")} aria-pressed=${d.ghim} aria-label=${"Ghim " + d.ten} title=${d.ghim ? "Bỏ ghim" : "Ghim lên đầu"}
        onClick=${() => lenh("ghim_du_an", { duong_dan: d.duong_dan, ghim: !d.ghim })}>${BT.ghim}</button>
      ${d.mo ? html`<button class="nut-bieu-tuong bo tat" aria-label=${"Đóng dự án " + d.ten} title="Đóng dự án: tắt các AI của dự án này"
        onClick=${() => dong_du_an(d)}>${BT.dung}</button>` : html`<button class="nut-bieu-tuong bo" aria-label=${"Bỏ " + d.ten + " khỏi danh sách"} title="Bỏ khỏi danh sách"
        onClick=${() => lenh("bo_gan_day", { duong_dan: d.duong_dan })}>${BT.dong}</button>`}
    </div>
    ${d.dang_mo && html`<nav class="nhom-muc trang-du-an" aria-label=${"Các trang của " + d.ten}>${MENU.map(muc)}</nav>`}
  </div>`;
  // nút nằm ngoài thanh bên để luôn ở một chỗ, thu nhỏ hay mở rộng đều bấm được
  const ten_nut = hep ? (mo_ngan ? "Đóng menu" : "Mở menu") : thu_gon ? "Mở rộng thanh bên" : "Thu nhỏ thanh bên";
  return html`<button class="nut-bieu-tuong nut-thanh-ben" aria-label=${ten_nut} title=${ten_nut} aria-expanded=${hep ? mo_ngan : !thu_gon}
      onClick=${() => hep ? dat_mo_ngan(!mo_ngan) : lenh("giao_dien", { thu_gon_thanh_ben: !thu_gon })}>${BT.thanh_ben}</button>
  ${hep && mo_ngan && html`<button class="man-che" aria-label="Đóng menu" onClick=${() => dat_mo_ngan(false)}></button>`}
  <aside class=${"thanh-ben" + (mo_ngan ? " mo-ngan" : "")} aria-label="Thanh bên"
    onClick=${(e) => { if (hep && e.target.closest(".muc")) dat_mo_ngan(false); }}>
    <div class="dau"><img src="/tinh/logo.png" alt="" width="24" height="24" /><span class="ten-app">HM Ai Office</span></div>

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
