import { html } from "../thu-vien/preact-htm.module.js";

export const gio = (luc) => {
  const d = new Date((luc || 0) * 1000);
  return `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
};

export const so = (n) => (n || 0).toLocaleString("vi-VN");

export const chu_tat = (ten) => (ten || "?").split(/\s+/).filter(Boolean).map((t) => t[0]).join("").slice(0, 2).toUpperCase();

export function ten_nguoi(tt, id) {
  if (id === "nguoi_dung") return "Bạn";
  if (id === "he_thong" || id === "cong") return "Hệ thống";
  return (tt.doi.find((t) => t.id === id) || {}).ten || id;
}

const net = (d) => html`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
export const BT = {
  menu: net(html`<path d="M4 6h16M4 12h16M4 18h16"/>`),
  van_phong: net(html`<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>`),
  bang_viec: net(html`<rect x="3" y="4" width="5" height="16" rx="1"/><rect x="10" y="4" width="5" height="11" rx="1"/><rect x="17" y="4" width="4" height="7" rx="1"/>`),
  ky_nang: net(html`<path d="M12 3l2.5 5 5.5.8-4 3.9.9 5.5L12 15.6 7.1 18.2l.9-5.5-4-3.9 5.5-.8z"/>`),
  bo_nho: net(html`<path d="M5 4h11l3 3v13H5z"/><path d="M9 4v5h6V4"/>`),
  tai_khoan: net(html`<circle cx="12" cy="8" r="4"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"/>`),
  cai_dat: net(html`<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1"/>`),
  thu_muc: net(html`<path d="M3 6h6l2 2h10v11H3z"/>`),
  cong: net(html`<path d="M12 5v14M5 12h14"/>`),
  dong: net(html`<path d="M6 6l12 12M18 6L6 18"/>`),
  thu_nho: net(html`<path d="M5 12h14"/>`),
  mo_rong: net(html`<path d="M6 15l6-6 6 6"/>`),
  gui: net(html`<path d="M4 12l16-8-6 16-2-6z"/>`),
  dung: net(html`<rect x="6" y="6" width="12" height="12" rx="2"/>`),
  banh_rang: net(html`<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>`),
  lam_moi: net(html`<path d="M20 11a8 8 0 1 0-2.3 5.7M20 4v7h-7"/>`),
};

export const sap_lua_chon = (lc) =>
  lc.map((l, i) => ({ ...l, i })).sort((a, b) => (b.khuyen_dung ? 1 : 0) - (a.khuyen_dung ? 1 : 0));

export const TEN_TT_VIEC = {
  cho_lam: "Chờ làm", dang_lam: "Đang làm", bi_chan: "Bị chặn", cho_duyet: "Chờ duyệt",
  dang_sua_lai: "Đang sửa lại", xong: "Xong", huy: "Đã hủy",
};

// Chữ của AI: hiện **đậm** và `mã` cho dễ đọc (không chạy HTML trong tin).
export function chu_dep(chu) {
  return String(chu || "").split(/(\*\*[^*\n]+\*\*|`[^`\n]+`)/g).map((p) =>
    p.startsWith("**") && p.endsWith("**") && p.length > 4 ? html`<b>${chu_dep(p.slice(2, -2))}</b>`
      : p.startsWith("`") && p.endsWith("`") && p.length > 2 ? html`<code>${p.slice(1, -1)}</code>` : p);
}
