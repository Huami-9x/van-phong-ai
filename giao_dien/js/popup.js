// Cửa sổ chat nổi, mỗi người một cửa sổ. Bấm bàn làm việc để bật/tắt.
import { html, useEffect, useRef, useState } from "../thu-vien/preact-htm.module.js";
import { TheHoi } from "./the.js";
import { Avatar } from "./van-phong.js";
import { BT, chu_dep, gio, so } from "./tien-ich.js";

function Popup({ tt, id, thu_nho, dat_thu_nho, dong, lenh, mo_hop, xac_nhan }) {
  const t = tt.doi.find((x) => x.id === id);
  const [chu, dat_chu] = useState("");
  const [xem_hd, dat_xem_hd] = useState(false);
  const cuon = useRef(null);
  const tin = tt.tin.filter((m) => m.nguoi === id || m.den === id);
  const hoi = tt.the.filter((x) => x.loai === "hoi" && x.nguoi === id);
  const hd = (tt.hoat_dong[id] || []).slice(-30);
  useEffect(() => { if (cuon.current) cuon.current.scrollTop = cuon.current.scrollHeight; }, [tin.length, thu_nho, hoi.length]);
  if (!t) return null;
  const st = (tt.trang_thai_ten[t.trang_thai] || {}).ten || "";
  const da = tt.du_an;
  const gui = (e) => {
    e && e.preventDefault();
    if (!chu.trim()) return;
    lenh("gui_tin", { den: id, noi_dung: chu });
    dat_chu("");
  };
  const ket_noi_lai = async () => {
    const kq = await lenh("ket_noi_lai", { ma: id });
    if (kq.can_xac_nhan && await xac_nhan(kq.chu)) lenh("ket_noi_lai", { ma: id, xac_nhan: true });
  };
  const loi = ["mat_ket_noi", "loi"].includes(t.trang_thai);
  return html`<section class=${"popup" + (thu_nho ? " thu-nho" : "")} role="dialog" aria-label=${"Chat với " + t.ten}>
    <div class="dau-pop">
      <${Avatar} t=${t} nho=${true} />
      <div class="ten"><b>${t.ten}</b><small>${tt.ten_ai[t.ai]} · ${st}${t.la_truong_nhom ? (da.truong_nhom_sua_code ? " · ✏️ được sửa code" : " · 🔒 không sửa code") : ""}</small></div>
      ${t.dang_chay && html`<button class="nut-bieu-tuong" aria-label="Dừng lượt đang chạy" title="Dừng" onClick=${() => lenh("dung", { ma: id })}>${BT.dung}</button>`}
      <button class="nut-bieu-tuong" aria-label=${"Cài đặt " + t.ten} title="Cài đặt thành viên" onClick=${() => mo_hop({ loai: "thanh_vien", ma: id })}>${BT.banh_rang}</button>
      <button class="nut-bieu-tuong" aria-label=${thu_nho ? "Mở rộng" : "Thu nhỏ"} title=${thu_nho ? "Mở rộng" : "Thu nhỏ"} onClick=${() => dat_thu_nho(id, !thu_nho)}>${thu_nho ? BT.mo_rong : BT.thu_nho}</button>
      <button class="nut-bieu-tuong" aria-label="Đóng" title="Đóng" onClick=${() => dong(id)}>${BT.dong}</button>
    </div>
    ${!thu_nho && html`
      ${t.la_truong_nhom && html`<div class="cong-cu">
        <button class="nut nho" onClick=${() => lenh("lap_ke_hoach")}>📝 Lập kế hoạch</button>
        <button class="nut nho" onClick=${() => lenh("nho_phan_vai")}>✨ Nhờ phân vai</button>
        <label class="cong-tac" title="Bật: Trưởng nhóm tự sắp xếp đội rồi báo lại (giữ người bạn tự sắp). Tắt: Trưởng nhóm đề xuất, bạn duyệt.">
          <input type="checkbox" checked=${da.tu_phan_vai} onChange=${(e) => lenh("du_an_cai_dat", { tu_phan_vai: e.target.checked })} /> Tự phân vai</label>
        <label class="cong-tac" title="Tắt: mọi lệnh sửa tệp của trưởng nhóm bị từ chối, việc sửa code giao cho nhân viên.">
          <input type="checkbox" checked=${da.truong_nhom_sua_code} onChange=${(e) => lenh("du_an_cai_dat", { truong_nhom_sua_code: e.target.checked })} /> Cho trưởng nhóm sửa code</label>
      </div>`}
      <div class="dong-trang-thai">
        <span>${t.viec_hien_tai}</span>
        ${t.ngu_canh > 0 && html`<span class="phu">Ngữ cảnh ${so(t.ngu_canh)}/${so(t.nguong)} token</span>`}
        ${t.dem_nguoi && html`<span class="canh-bao">Bộ nhớ đệm đã nguội</span>`}
        ${loi && html`<button class="nut nho chinh" onClick=${ket_noi_lai}>Kết nối lại</button>`}
        ${!loi && t.ket_noi && html`<button class="nut nho trong" onClick=${ket_noi_lai} title="Tắt kết nối rồi mở lại">${BT.lam_moi}</button>`}
        ${hd.length > 0 && html`<button class="nut nho trong" aria-expanded=${xem_hd} onClick=${() => dat_xem_hd(!xem_hd)}>Hoạt động (${hd.length})</button>`}
      </div>
      ${xem_hd && html`<ul class="hoat-dong">${hd.map((h, i) => html`<li key=${i} class=${h.loai}><span class="gio">${gio(h.luc)}</span>${h.chu}</li>`)}</ul>`}
      <div class="ds-tin" ref=${cuon} aria-live="polite">
        ${!t.la_truong_nhom && html`<div class="bong-tin he-thong">Nhắn thẳng cho ${t.ten}: tin vào việc đang làm, hoặc thành việc giao thẳng nếu đang rảnh. Trưởng nhóm sẽ được báo.</div>`}
        ${tin.slice(-80).map((m) => html`<div key=${m.id} class=${"bong-tin" + (m.nguoi === "nguoi_dung" ? " cua-toi" : ["he_thong", "nhat_ky"].includes(m.loai) || m.nguoi === "he_thong" ? " he-thong" : m.nguoi !== id ? " khac" : "")}>${m.ma_viec ? html`<span class="ma-viec">#${m.ma_viec}</span> ` : ""}${chu_dep(m.noi_dung)}</div>`)}
        ${hoi.map((h) => html`<${TheHoi} key=${h.id} t=${h} lenh=${lenh} />`)}
      </div>
      <form class="o-nhap" onSubmit=${gui}>
        <label class="an-chu" for=${"nhap-" + id}>Nhắn cho ${t.ten}</label>
        <textarea id=${"nhap-" + id} rows="1" placeholder=${"Nhắn cho " + t.ten + "… (Enter gửi, Shift+Enter xuống dòng)"} value=${chu}
          onInput=${(e) => dat_chu(e.target.value)}
          onKeyDown=${(e) => { if (e.key === "Enter" && !e.shiftKey) gui(e); }}></textarea>
        <button class="nut chinh" type="submit" aria-label="Gửi">${BT.gui}</button>
      </form>`}
  </section>`;
}

export function KhuPopup(p) {
  if (!p.popup.length) return null;
  return html`<div class="khu-popup">${p.popup.map((id) => html`<${Popup} key=${id} ...${p} id=${id} thu_nho=${p.thu_nho.includes(id)} />`)}</div>`;
}
