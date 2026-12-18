// Mục "Điều khiển từ điện thoại" trong Cài đặt (docs/thiet-ke/DIEN-THOAI.md, CLOUDFLARE.md): bật/tắt, mã QR một lần, đổi mã.
import { html, useEffect, useState } from "../thu-vien/preact-htm.module.js";
import { ngay_gio } from "./tien-ich.js";

// qrcode: thư viện qrcode-generator nạp bằng thẻ script trong index.html
const anh_qr = (chu) => { const q = qrcode(0, "M"); q.addData(chu); q.make(); return q.createDataURL(6, 4); };

function CaiDatCloudflare({ tt, lenh, luu, dang }) {
  const [dia_chi, dat_dia_chi] = useState(tt.dia_chi);
  const [chu, dat_chu] = useState("");
  const [da_chep, dat_da_chep] = useState(false);
  const chep = async () => {
    const kq = await lenh("dien_thoai_huong_dan");
    if (!kq.ok) return;
    dat_chu(kq.cau);
    try { await navigator.clipboard.writeText(kq.cau); dat_da_chep(true); } catch (_) { dat_da_chep(false); }
  };
  return html`<p class="ghi-chu"><b>Lần đầu:</b> bấm nút dưới đây, dán câu đó cho một AI bất kỳ (Claude, ChatGPT, Gemini…). AI chỉ bạn từng bước, cuối cùng bạn có một địa chỉ để dán vào ô bên dưới.</p>
    <div class="nhom-nut"><button class="nut nho" onClick=${chep}>Chép câu hướng dẫn cho AI</button>
      ${chu && html`<span class="ghi-chu" role="status">${da_chep ? "Đã chép." : "Chưa chép được. Bấm vào ô dưới rồi nhấn Ctrl+C."}</span>`}</div>
    ${chu && html`<textarea class="o-chu" style="flex: none" rows="5" readonly aria-label="Câu hướng dẫn cho AI" onFocus=${(e) => e.target.select()}>${chu}</textarea>`}
    <div class="hang-so" style="flex-wrap: nowrap"><input class="o-chu" style="flex: 1; min-width: 0" value=${dia_chi} disabled=${dang}
        placeholder="https://van-phong-ai.ten-ban.workers.dev" aria-label="Địa chỉ Cloudflare" onInput=${(e) => dat_dia_chi(e.target.value)} />
      <button class="nut nho" disabled=${dang || !dia_chi.trim() || dia_chi.trim() === tt.dia_chi} onClick=${() => luu(dia_chi)}>Lưu địa chỉ</button></div>
    ${tt.dia_chi && !tt.host && html`<p class="ghi-chu">Đã lưu: ${tt.dia_chi}</p>`}`;
}

export function CaiDatDienThoai({ lenh }) {
  const [tt, dat_tt] = useState(null);
  const [qr, dat_qr] = useState(null);
  const [hoi_doi, dat_hoi_doi] = useState(false);
  const [loi, dat_loi] = useState("");  // thông báo nổi tự tắt, câu lỗi nối Cloudflare thì để lại trong hộp
  const [dang, dat_dang] = useState(false);  // Tailscale có thể đứng chờ tới 30 giây, Cloudflare 15 giây
  const goi_d = async (ten, d) => { const kq = await lenh(ten, d, ten === "dien_thoai"); if (kq.ok) dat_tt(kq); return kq; };
  const goi = (ten) => goi_d(ten, {});
  useEffect(() => { goi("dien_thoai"); }, []);
  useEffect(() => { if (!qr) return; const h = setTimeout(() => dat_qr(null), 120000); return () => clearTimeout(h); }, [qr]);
  if (!tt) return null;
  const cf = tt.cach === "cloudflare", ten_noi = cf ? "Cloudflare" : "Tailscale";
  const doi = async (ten, d) => {
    dat_dang(true); dat_qr(null);
    const kq = await goi_d(ten, d);
    if (!kq.ok) await goi("dien_thoai");
    dat_loi(kq.ok ? "" : kq.loi || ""); dat_dang(false);
    return kq.ok;
  };
  const mo_qr = async () => { const kq = await lenh("dien_thoai_qr"); if (kq.ok) dat_qr(kq.link); };
  return html`<label class="nhan">Điều khiển từ điện thoại</label>
    <label class="cong-tac"><input type="checkbox" checked=${tt.bat} disabled=${dang}
      onChange=${async (e) => { const o = e.target; if (!(await doi(o.checked ? "dien_thoai_bat" : "dien_thoai_tat", {}))) o.checked = tt.bat; }} />
      Bật điều khiển từ điện thoại</label>
    ${dang && html`<p class="canh-bao" role="status">Đang nối, có thể mất tới 30 giây. Đừng đóng hộp này.</p>`}
    <fieldset class="chon-cach" disabled=${dang}><legend class="ghi-chu">Cách nối</legend>
      ${[["rieng", "Chỉ mạng riêng", "Máy tính và điện thoại đều phải cài và bật Tailscale. Người ngoài không thấy app."],
         ["moi_noi", "Mở từ mọi nơi", "Máy tính cài Tailscale, điện thoại không cần cài gì. Địa chỉ mở ra Internet, ai không có mã thì bị chặn."],
         ["cloudflare", "Cloudflare (bản thử)", "Không máy nào phải cài phần mềm chạy nền. Cần tài khoản Cloudflare miễn phí, cài đặt một lần. Cloudflare về kỹ thuật đọc được dữ liệu đi qua."]]
        .map(([id, ten, ghi]) => html`<label key=${id} class="cong-tac"><input type="radio" name="cach-noi" checked=${tt.cach === id}
          onChange=${() => doi("dien_thoai_cach", { cach: id })} />
          <span><b>${ten}</b>: ${ghi}</span></label>`)}</fieldset>
    ${cf && html`<${CaiDatCloudflare} tt=${tt} lenh=${lenh} dang=${dang} luu=${(dc) => doi("dien_thoai_dia_chi", { dia_chi: dc })} />`}
    <p class="ghi-chu">Máy tính phải bật, không ngủ, và để app mở.</p>
    ${!cf && tt.link_bat && html`<p class="canh-bao">Mạng Tailscale của bạn chưa bật tính năng ${tt.cach === "moi_noi" ? "Funnel" : "Serve"}. Mở link dưới đây bằng trình duyệt
      (đăng nhập Tailscale nếu nó hỏi), bấm bật, rồi đánh dấu lại ô trên.</p>
      <div class="hang-so" style="flex-wrap: nowrap"><input class="o-chu" style="flex: 1; min-width: 0" readonly value=${tt.link_bat}
        aria-label="Link bật Serve của Tailscale" onFocus=${(e) => e.target.select()} />
        <button class="nut nho" onClick=${() => navigator.clipboard.writeText(tt.link_bat)}>Sao chép</button></div>`}
    ${cf && !dang && !tt.da_noi && (loi || tt.loi_noi) && html`<p class="canh-bao" role="status">${loi || tt.loi_noi}</p>`}
    ${tt.bat && !tt.da_noi && html`<p class="canh-bao">Đã bật nhưng chưa nối được ${ten_noi}. ${cf ? "" : "Mở Tailscale trên máy tính rồi bấm"}
      <button class="nut nho" disabled=${dang} onClick=${() => doi("dien_thoai_bat", {})}>Thử lại</button></p>`}
    ${tt.host && html`<p class="ghi-chu">Địa chỉ${tt.cach === "rieng" ? " trong mạng Tailscale" : ""}: https://${tt.host}</p>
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
