// Mục "Điều khiển từ điện thoại" trong Cài đặt (docs/thiet-ke/DIEN-THOAI.md): bật/tắt, mã QR một lần, đổi mã.
import { html, useEffect, useState } from "../thu-vien/preact-htm.module.js";
import { ngay_gio } from "./tien-ich.js";

// qrcode: thư viện qrcode-generator nạp bằng thẻ script trong index.html
const anh_qr = (chu) => { const q = qrcode(0, "M"); q.addData(chu); q.make(); return q.createDataURL(6, 4); };

export function CaiDatDienThoai({ lenh }) {
  const [tt, dat_tt] = useState(null);
  const [qr, dat_qr] = useState(null);
  const [hoi_doi, dat_hoi_doi] = useState(false);
  const [dang, dat_dang] = useState(false);  // Tailscale có thể đứng chờ tới 30 giây
  const goi_d = async (ten, d) => { const kq = await lenh(ten, d, ten === "dien_thoai"); if (kq.ok) dat_tt(kq); return kq; };
  const goi = (ten) => goi_d(ten, {});
  useEffect(() => { goi("dien_thoai"); }, []);
  useEffect(() => { if (!qr) return; const h = setTimeout(() => dat_qr(null), 120000); return () => clearTimeout(h); }, [qr]);
  if (!tt) return null;
  const mo_qr = async () => { const kq = await lenh("dien_thoai_qr"); if (kq.ok) dat_qr(kq.link); };
  return html`<label class="nhan">Điều khiển từ điện thoại</label>
    <label class="cong-tac"><input type="checkbox" checked=${tt.bat} disabled=${dang}
      onChange=${async (e) => { dat_qr(null); dat_dang(true); const o = e.target;
        if (!(await goi(o.checked ? "dien_thoai_bat" : "dien_thoai_tat")).ok) { o.checked = tt.bat; await goi("dien_thoai"); }
        dat_dang(false); }} />
      Bật điều khiển từ điện thoại</label>
    ${dang && html`<p class="canh-bao" role="status">Đang nối với Tailscale, có thể mất tới 30 giây. Đừng đóng hộp này.</p>`}
    <fieldset class="chon-cach" disabled=${dang}><legend class="ghi-chu">Cách nối (máy tính cần cài Tailscale)</legend>
      ${[["rieng", "Chỉ mạng riêng", "Điện thoại cũng phải cài và bật Tailscale. Người ngoài không thấy app."],
         ["moi_noi", "Mở từ mọi nơi", "Điện thoại không cần cài gì, quét QR là vào. Địa chỉ mở ra Internet, ai không có mã thì bị chặn."]]
        .map(([id, ten, ghi]) => html`<label key=${id} class="cong-tac"><input type="radio" name="cach-noi" checked=${tt.cach === id}
          onChange=${async () => { dat_dang(true); dat_qr(null); if (!(await goi_d("dien_thoai_cach", { cach: id })).ok) await goi("dien_thoai"); dat_dang(false); }} />
          <span><b>${ten}</b>: ${ghi}</span></label>`)}</fieldset>
    <p class="ghi-chu">Máy tính phải bật, không ngủ, và để app mở.</p>
    ${tt.link_bat && html`<p class="canh-bao">Mạng Tailscale của bạn chưa bật tính năng ${tt.cach === "moi_noi" ? "Funnel" : "Serve"}. Mở link dưới đây bằng trình duyệt
      (đăng nhập Tailscale nếu nó hỏi), bấm bật, rồi đánh dấu lại ô trên.</p>
      <div class="hang-so" style="flex-wrap: nowrap"><input class="o-chu" style="flex: 1; min-width: 0" readonly value=${tt.link_bat}
        aria-label="Link bật Serve của Tailscale" onFocus=${(e) => e.target.select()} />
        <button class="nut nho" onClick=${() => navigator.clipboard.writeText(tt.link_bat)}>Sao chép</button></div>`}
    ${tt.bat && !tt.host && html`<p class="canh-bao">Đã bật nhưng chưa nối được Tailscale. Mở Tailscale trên máy tính rồi bấm
      <button class="nut nho" onClick=${() => goi("dien_thoai_bat")}>Thử lại</button></p>`}
    ${tt.host && html`<p class="ghi-chu">Địa chỉ${tt.cach === "moi_noi" ? "" : " trong mạng Tailscale"}: https://${tt.host}</p>
      ${qr ? html`<div style="text-align: center">
          <img src=${anh_qr(qr)} alt="Mã QR để mở app trên điện thoại" style="max-width: 240px; width: 100%; image-rendering: pixelated" />
          <p class="ghi-chu">Mở camera điện thoại, quét mã này trong 2 phút. Mã chỉ dùng được một lần.</p>
          <button class="nut nho" onClick=${() => dat_qr(null)}>Đóng mã</button></div>`
        : html`<div class="nhom-nut"><button class="nut chinh nho" onClick=${mo_qr}>Mở trên điện thoại</button></div>`}`}
    <p class="ghi-chu">Điện thoại đã vào: ${tt.so_may}${tt.lan_cuoi ? html`. Lần cuối: ${ngay_gio(tt.lan_cuoi.luc)}, ${tt.lan_cuoi.may}` : ""}.</p>
    ${tt.so_may > 0 && html`<div class="nhom-nut">${hoi_doi
      ? html`<span class="canh-bao">Mọi điện thoại sẽ bị chặn ngay, phải quét mã mới.</span>
        <button class="nut nho nguy" onClick=${async () => { dat_hoi_doi(false); if ((await goi("dien_thoai_doi_ma")).ok) dat_qr(null); }}>Đổi mã</button>
        <button class="nut nho" onClick=${() => dat_hoi_doi(false)}>Thôi</button>`
      : html`<button class="nut nho nguy" onClick=${() => dat_hoi_doi(true)}>Đổi mã…</button>
        <span class="ghi-chu">Thấy thiết bị lạ thì bấm đây.</span>`}</div>`}`;
}
