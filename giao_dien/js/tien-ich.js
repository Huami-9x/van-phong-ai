import { html } from "../thu-vien/preact-htm.module.js";

export const gio = (luc) => {
  const d = new Date((luc || 0) * 1000);
  return `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
};

export const ngay_gio = (luc) => {
  const d = new Date(luc * 1000);
  return gio(luc) + (d.toDateString() === new Date().toDateString() ? "" : ` ${d.getDate()}/${d.getMonth() + 1}`);
};

export const gon = (n) => n >= 1000 ? (n / 1000).toLocaleString("vi-VN", { maximumFractionDigits: 1 }) + "k" : String(n);
export const so = (n) => (n || 0).toLocaleString("vi-VN");

// Màu theo mức đã dùng (ngữ cảnh: 0% lên 100%).
export const muc_dung = (dung) => dung == null ? "xam" : dung >= 90 ? "do" : dung >= 75 ? "vang" : "xanh";

// Hạn mức tài khoản thì tính phần còn lại, chạy từ 100% về 0%. null: đã tới giờ mở lại, chưa có số mới.
export const con_lai = (c) => !c || c.dung == null ? null : Math.max(0, 100 - c.dung);
export const muc_con = (con) => con == null ? "xam" : con <= 20 ? "do" : con <= 50 ? "vang" : "xanh";
export const chu_con = (c) => con_lai(c) == null ? "–" : con_lai(c) + "%";
export const ten_cua_so = (ten) => ten === "tuần" ? "Theo tuần" : "Lượt " + ten;

export function con_bao_lau(luc) {
  const phut = Math.max(0, Math.round(luc / 60 - Date.now() / 60000)), g = Math.floor(phut / 60);
  return g >= 24 ? `${Math.floor(g / 24)} ngày ${g % 24} giờ` : g ? `${g} giờ ${phut % 60} phút` : `${phut} phút`;
}

// Nhịp dùng của một cửa sổ. moc: phần trăm nên còn nếu dùng đều mỗi ngày; chỉ cửa sổ dài từ một ngày mới có lời dự tính.
export function nhip(c) {
  if (!c.dai || !c.mo_lai || c.dung == null) return null;
  const so_ngay = c.dai / 86400, toi = Math.min(so_ngay, Math.max(0, c.mo_lai - Date.now() / 1000) / 86400), qua = so_ngay - toi;
  const con = con_lai(c), moc = toi / so_ngay * 100, lech = Math.round(con - moc);
  if (so_ngay < 1) return { moc };
  const het = c.dung > 0 && qua >= .25 ? con / (c.dung / qua) : null;  // mới mở lại thì chưa đủ số để đoán
  return { moc, lech, ngay: `Ngày ${Math.min(so_ngay, Math.floor(qua) + 1)} / ${so_ngay}`,
    deu: toi >= 1 ? `Nên dùng ${Math.round(con / toi)}%/ngày` : "",
    doan: het == null || !con ? "" : het < toi ? `Ước tính còn ${het.toLocaleString("vi-VN", { maximumFractionDigits: 1 })} ngày` : "Đủ tới khi mở lại" };
}

// Người này đang làm gì, từ lúc nào, và các bước đã làm trong lượt (hoặc gần đây nếu đang nghỉ).
const VIEC_DANG = /^(Đọc|Sửa|Ghi|Tìm|Chạy|Trình|Mở|Giao|Báo|Hỏi|Trả|Đề|Xem|Xóa|Chuyển|Tải|Suy)/;
export function dang_lam(tt, t) {
  const hd = (tt.hoat_dong[t.id] || []).filter((h) => !t.dang_chay || h.luc >= t.bat_dau), cuoi = hd[hd.length - 1];
  const chu = t.trang_thai === "xin_quyen" ? "Đang chờ bạn duyệt" : cuoi && ["dang_chay", "cho"].includes(cuoi.loai) ? cuoi.chu : "Đang suy nghĩ";
  const phut = cuoi && cuoi.loai === "dang_chay" && chu === cuoi.chu ? Math.floor((Date.now() / 1000 - cuoi.luc) / 60) : 0;
  return { da: phut >= 1 ? `${phut} phút` : "", chu: VIEC_DANG.test(chu) ? "Đang " + chu[0].toLowerCase() + chu.slice(1) : chu, luc: cuoi ? cuoi.luc : t.bat_dau,
    buoc: hd.filter((h) => h.loai !== "nghi") };
}

export const chu_tat = (ten) => (ten || "?").split(/\s+/).filter(Boolean).map((t) => t[0]).join("").slice(0, 2).toUpperCase();

export function ten_nguoi(tt, id) {
  if (id === "nguoi_dung") return "Bạn";
  if (id === "he_thong" || id === "cong") return "Hệ thống";
  return (tt.doi.find((t) => t.id === id) || {}).ten || id;
}

const net = (d) => html`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
export const BT = {
  thanh_ben: net(html`<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M9 4v16"/>`),
  them_nguoi: net(html`<circle cx="9" cy="8" r="4"/><path d="M2 21c1-4 3.5-6 7-6s6 2 7 6M19 8v6M16 11h6"/>`),
  ke_hoach: net(html`<path d="M9 6h11M9 12h11M9 18h11M4 6h.01M4 12h.01M4 18h.01"/>`),
  doi: net(html`<path d="M4 8h15l-4-4M20 16H5l4 4"/>`),
  xuong: net(html`<path d="M12 5v14M6 13l6 6 6-6"/>`),
  van_phong: net(html`<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>`),
  bang_viec: net(html`<rect x="3" y="4" width="5" height="16" rx="1"/><rect x="10" y="4" width="5" height="11" rx="1"/><rect x="17" y="4" width="4" height="7" rx="1"/>`),
  ky_nang: net(html`<path d="M12 3l2.5 5 5.5.8-4 3.9.9 5.5L12 15.6 7.1 18.2l.9-5.5-4-3.9 5.5-.8z"/>`),
  tro_ly: net(html`<rect x="4" y="8" width="16" height="11" rx="5"/><path d="M12 8V4M2 13v2M22 13v2M9.5 15.5c1.5 1 3.5 1 5 0M9 12h.01M15 12h.01"/>`),
  kho: net(html`<path d="M4 4h4v16H4zM10 4h4v16h-4zM16.5 5l3.5-.8 3 15-3.5.8z"/>`),
  bo_nho: net(html`<path d="M5 4h11l3 3v13H5z"/><path d="M9 4v5h6V4"/>`),
  kiem_dinh: net(html`<path d="M12 3l8 3v6c0 4.5-3.4 8-8 9-4.6-1-8-4.5-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>`),
  khoa: net(html`<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>`),
  tai_khoan: net(html`<circle cx="12" cy="8" r="4"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"/>`),
  cai_dat: net(html`<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1"/>`),
  thu_muc: net(html`<path d="M3 6h6l2 2h10v11H3z"/>`),
  phong: net(html`<path d="M4 5h16v11H10l-5 4v-4H4z"/>`),
  cong: net(html`<path d="M12 5v14M5 12h14"/>`),
  ghim: net(html`<path d="M9 4h6l-1 6 4 4H6l4-4zM12 14v6"/>`),
  sap_xep: net(html`<path d="M4 7h16M4 12h10M4 17h5"/>`),
  dong: net(html`<path d="M6 6l12 12M18 6L6 18"/>`),
  mui: net(html`<path d="M9 5l7 7-7 7"/>`),
  dau_tich: net(html`<path d="M5 12.5l4.5 4.5L19 7.5"/>`),
  thu_nho: net(html`<path d="M5 12h14"/>`),
  gui: net(html`<path d="M4 12l16-8-6 16-2-6z"/>`),
  dung: net(html`<rect x="6" y="6" width="12" height="12" rx="2"/>`),
  banh_rang: net(html`<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>`),
  anh: net(html`<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="1.6"/><path d="M21 16l-5-5-9 9"/>`),
  quay_lai: net(html`<path d="M4 10a8 8 0 1 1 1 6M4 4v6h6M12 8v4l3 2"/>`),
  lam_moi: net(html`<path d="M20 11a8 8 0 1 0-2.3 5.7M20 4v7h-7"/>`),
};

export const sap_lua_chon = (lc) =>
  lc.map((l, i) => ({ ...l, i })).sort((a, b) => (b.khuyen_dung ? 1 : 0) - (a.khuyen_dung ? 1 : 0));

export const dai = (giay) => {
  const p = Math.round(giay / 60), g = Math.floor(p / 60);
  return !p ? "dưới 1 phút" : [g && `${g} giờ`, p % 60 && `${p % 60} phút`].filter(Boolean).join(" ");
};

export const TEN_TT_VIEC = {
  cho_lam: "Chờ làm", dang_lam: "Đang làm", bi_chan: "Bị chặn", cho_duyet: "Chờ duyệt",
  dang_sua_lai: "Đang sửa lại", xong: "Xong", huy: "Đã hủy",
};

// Chữ của AI: hiện **đậm**, `mã` và tên tệp trong [tên](file:///…) cho dễ đọc (không chạy HTML trong tin).
export function chu_dep(chu) {
  return String(chu || "").split(/(\*\*[^*\n]+\*\*|`[^`\n]+`|\[[^\]\n]+\]\(file:[^)\n]+\))/g).map((p) =>
    p.startsWith("**") && p.endsWith("**") && p.length > 4 ? html`<b>${chu_dep(p.slice(2, -2))}</b>`
      : p.startsWith("`") && p.endsWith("`") && p.length > 2 ? html`<code>${p.slice(1, -1)}</code>`
      : /^\[.+\]\(file:.+\)$/.test(p) ? html`<code>${p.slice(1, p.indexOf("](")).replaceAll("`", "")}</code>` : p);
}

// Ảnh gửi kèm tin. Thu nhỏ trước khi gửi: AI chỉ nhận ảnh cỡ vừa, và mọi kiểu ảnh đều về PNG hoặc JPEG.
export async function doc_anh(tep, toi_da = 2000) {
  const a = await createImageBitmap(tep), tl = Math.min(1, toi_da / Math.max(a.width, a.height));
  const o = document.createElement("canvas");
  o.width = Math.max(1, Math.round(a.width * tl)); o.height = Math.max(1, Math.round(a.height * tl));
  const ve = o.getContext("2d");
  ve.fillStyle = "#fff"; ve.fillRect(0, 0, o.width, o.height); ve.drawImage(a, 0, 0, o.width, o.height);
  const png = o.toDataURL("image/png");
  return png.length < 3000000 ? png : o.toDataURL("image/jpeg", .88);
}

export const AnhTin = ({ m }) => m.du_lieu && m.du_lieu.anh ? html`<span class="ds-anh">${m.du_lieu.anh.map((x) => html`<a key=${x} href=${"/anh/" + x} target="_blank" title="Xem ảnh lớn"
  onClick=${(e) => { e.preventDefault(); window.dispatchEvent(new CustomEvent("xem-anh", { detail: "/anh/" + x })); }}><img src=${"/anh/" + x} alt="Ảnh gửi kèm" loading="lazy" /></a>`)}</span>` : null;

// Ô chọn một AI. trong: chữ cho lựa chọn để trống (không có thì bắt buộc chọn).
export function ChonAI({ tt, nhan, ds, trong, gia_tri, dat }) {
  return html`<select class="o-chu" aria-label=${nhan} value=${gia_tri} onChange=${(e) => dat(e.target.value)}>
    ${trong && html`<option value="" selected=${!gia_tri}>${trong}</option>`}
    ${ds.map((a) => html`<option key=${a} value=${a} selected=${a === gia_tri}>${tt.ten_ai[a]}</option>`)}</select>`;
}
