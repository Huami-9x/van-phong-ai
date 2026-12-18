// Trang Kiểm định (docs/thiet-ke/KIEM-DINH.md mục 4): các đợt, người rà, bảng lỗi lọc theo trạng thái, cuộc trao đổi của từng lỗi.
import { html, useEffect, useState } from "../thu-vien/preact-htm.module.js";
import { gio } from "./tien-ich.js";

const DOT = { dang_ra: ["Đang rà", "xanh-duong"], dang_gop: ["Đang gộp lỗi", "xanh-duong"], dang_ban: ["Đang bàn", "vang"],
  kd_xem: ["Trưởng kiểm định đang xét", "vang"], cho_ban: ["Chờ bạn quyết", "do"], cho_sua: ["Đang sửa", "vang"],
  kiem_lai: ["Đang kiểm lại", "xanh-duong"], xong: ["Xong", "xanh"] };
const LOI = { dang_ban: ["Đang bàn", "vang"], cho_kd: ["Trưởng kiểm định đang xét", "vang"], cho_ban: ["Chờ bạn", "do"],
  se_sua: ["Sẽ sửa", "xanh-duong"], dang_sua: ["Đang sửa", "xanh-duong"], da_sua: ["Đã sửa, chưa kiểm lại", "xanh-duong"],
  dat: ["Sửa đạt", "xanh"], bac_bo: ["Rút sau khi bàn", "xam"], bo_qua: ["Bạn bỏ qua", "xam"], loai: ["Bỏ lúc gộp", "xam"] };
const NGUOI_RA = { dang_ra: "đang rà", xong: "xong", loi: "không rà được" };
const BEN = { du_an: "Trưởng nhóm dự án", kiem_dinh: "Trưởng kiểm định", app: "App", nguoi_dung: "Bạn", kiem_lai: "Kiểm lại" };

const ngay = (luc) => { const d = new Date(luc * 1000); return `${d.getDate()}/${d.getMonth() + 1} ${gio(luc)}`; };
const Nhan = ({ m, bang }) => { const [chu, mau] = bang[m] || [m, "xam"]; return html`<span class=${"nhan-nho " + mau}>${chu}</span>`; };

function DongLoi({ x, ten_ai, mo, dat_mo, lenh }) {
  return html`<tr key=${x.id} onClick=${() => dat_mo(mo ? null : x.id)} style="cursor: pointer" aria-expanded=${mo}>
      <td>K${x.id}</td><td>${x.muc}</td><td>${x.vi_tri}</td><td>${x.mo_ta}</td>
      <td>${x.nguoi_tim.split(", ").map((a) => ten_ai[a] || a).join(", ")}</td>
      <td><${Nhan} m=${x.trang_thai} bang=${LOI} />${x.viec ? html` <span class="ghi-chu">#${x.viec}</span>` : ""}</td></tr>
    ${mo && html`<tr key=${x.id + "-td"}><td colspan="6">
      ${x.cach_sua && html`<p class="ghi-chu">Cách sửa người rà đề xuất: ${x.cach_sua}</p>`}
      ${x.trao_doi.length ? html`<ul>${x.trao_doi.map((r, i) => html`<li key=${i}><b>${BEN[r.ben] || r.ben}</b> <span class="ghi-chu">${gio(r.luc)}</span>: ${r.noi_dung}</li>`)}</ul>`
        : html`<p class="ghi-chu">Chưa có trao đổi nào.</p>`}
      ${x.trang_thai === "cho_ban" && html`<div class="nhom-nut">
        <button class="nut chinh nho" onClick=${() => lenh("kd_quyet", { loi: x.id, chon: "sua" })}>Sửa</button>
        <button class="nut nho" onClick=${() => lenh("kd_quyet", { loi: x.id, chon: "bo_qua" })}>Bỏ qua</button></div>`}
    </td></tr>`}`;
}

export function TrangKiemDinh({ tt, lenh }) {
  const [kq, dat_kq] = useState(null);
  const [chon, dat_chon] = useState(null);
  const [loc, dat_loc] = useState("");
  const [mo, dat_mo] = useState(null);
  const tai = async () => { const r = await lenh("kiem_dinh", {}, true); if (r.ok) dat_kq(r); };
  useEffect(() => { tai(); }, [tt.tin.length, tt.the.length]);  // đợt chạy nền: mỗi bước đều có tin hệ thống hoặc thẻ mới
  if (!kq) return html`<main class="trang"><p class="dang-tai">Đang tải…</p></main>`;
  const dot = kq.dot.find((d) => d.id === chon) || kq.dot[0];
  const dem = {};
  (dot ? dot.loi : []).forEach((x) => { dem[x.trang_thai] = (dem[x.trang_thai] || 0) + 1; });
  const ds = dot ? dot.loi.filter((x) => !loc || x.trang_thai === loc) : [];
  return html`<main class="trang" id="noi-dung">
    <div class="dau-trang"><h1>Kiểm định</h1><span class="phu">Các AI rà độc lập toàn dự án khi kế hoạch xong</span></div>
    ${!kq.dot.length && html`<p class="trong-rong">Chưa có đợt kiểm định nào. Khi kế hoạch xong, app sẽ hỏi bạn có đưa dự án vào phòng Kiểm định không.</p>`}
    ${kq.dot.length > 1 && html`<div class="nhom-nut">${kq.dot.map((d) => html`<button key=${d.id} class=${"nut nho" + (d.id === dot.id ? " chinh" : "")}
      onClick=${() => { dat_chon(d.id); dat_loc(""); dat_mo(null); }}>Đợt ${d.id} · ${ngay(d.luc)}</button>`)}</div>`}
    ${dot && html`<section class="phong" aria-label=${"Đợt kiểm định " + dot.id}>
      <div class="dau-phong"><b>Đợt ${dot.id} · ${ngay(dot.luc)}</b><${Nhan} m=${dot.trang_thai} bang=${DOT} />
        ${dot.truong_kd && html`<span class="ghi-chu">Trưởng kiểm định: ${tt.ten_ai[dot.truong_kd] || dot.truong_kd}</span>`}</div>
      <p class="ghi-chu">Người rà: ${dot.nguoi_ra.map((r) => `${tt.ten_ai[r.ai] || r.ai} (${NGUOI_RA[r.trang_thai] || r.trang_thai}${r.giay ? `, ${Math.round(r.giay)} giây` : ""})`).join(" · ")}</p>
      ${dot.loi.length > 0 && html`<div class="nhom-nut" role="group" aria-label="Lọc theo trạng thái">
        <button class=${"nut nho" + (!loc ? " chinh" : "")} aria-pressed=${!loc} onClick=${() => dat_loc("")}>Tất cả (${dot.loi.length})</button>
        ${Object.keys(LOI).filter((k) => dem[k]).map((k) => html`<button key=${k} class=${"nut nho" + (loc === k ? " chinh" : "")} aria-pressed=${loc === k}
          onClick=${() => dat_loc(k)}>${LOI[k][0]} (${dem[k]})</button>`)}</div>
      <div style="overflow-x: auto"><table class="bang"><thead><tr><th>Mã</th><th>Mức</th><th>Vị trí</th><th>Mô tả</th><th>Ai tìm ra</th><th>Trạng thái</th></tr></thead>
        <tbody>${ds.map((x) => html`<${DongLoi} key=${x.id} x=${x} ten_ai=${tt.ten_ai} mo=${mo === x.id} dat_mo=${dat_mo}
          lenh=${async (l, d) => { await lenh(l, d); tai(); }} />`)}</tbody></table></div>
      <p class="ghi-chu">Bấm vào một lỗi để xem hai bên đã trao đổi gì.</p>`}
      ${!dot.loi.length && html`<p class="trong-rong">${["dang_ra", "dang_gop"].includes(dot.trang_thai) ? "Đang chờ các AI rà xong." : "Không thấy lỗi nào."}</p>`}
    </section>`}
  </main>`;
}
