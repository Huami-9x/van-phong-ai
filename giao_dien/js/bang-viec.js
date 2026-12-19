// Trang Bảng việc: phiếu việc theo giai đoạn và trạng thái.
import { html } from "../thu-vien/preact-htm.module.js";
import { BT, TEN_TT_VIEC, ten_nguoi } from "./tien-ich.js";

const COT = [
  { id: "cho_lam", ten: "Chờ làm", gom: ["cho_lam"] },
  { id: "dang_lam", ten: "Đang làm", gom: ["dang_lam", "dang_sua_lai", "bi_chan"] },
  { id: "cho_duyet", ten: "Chờ rà soát, duyệt", gom: ["cho_duyet"] },
  { id: "xong", ten: "Xong", gom: ["xong", "huy"] },
];

function Phieu({ tt, v, lenh, mo_hop }) {
  const mo = !["xong", "huy"].includes(v.trang_thai);
  return html`<article class=${"phieu" + (v.ket ? " ket" : "")} key=${v.ma}>
    <b>#${v.ma} ${v.tieu_de}</b>
    <span class="phu">${v.nguoi ? ten_nguoi(tt, v.nguoi) : "Chưa giao"} · ${v.thu ? "chỉ chạy thử, không sửa tệp" : v.pham_vi.length ? v.pham_vi.join(", ") : "không giới hạn phạm vi"}</span>
    <span class="nhom-nut">
      ${v.trang_thai !== "cho_lam" && html`<span class=${"nhan-nho " + (v.trang_thai === "xong" ? "xanh" : v.trang_thai === "huy" ? "xam" : "xanh-duong")}>${TEN_TT_VIEC[v.trang_thai]}</span>`}
      ${v.chua_mo && html`<span class="nhan-nho vang">${v.chua_mo}</span>`}
      ${v.ket && html`<span class="nhan-nho do">kẹt</span>`}
      ${v.so_tra_lai > 0 && html`<span class="nhan-nho vang">trả lại ${v.so_tra_lai} lần</span>`}
      ${v.giao_thang && html`<span class="nhan-nho xam">giao thẳng</span>`}
      ${v.ky_nang.map((k) => html`<span class="nhan-nho xam" key=${k} title="Kỹ năng nạp cho việc này">☆ ${k}</span>`)}
      ${v.cong_dat === false && html`<span class="nhan-nho do">${v.thu ? "thử còn lỗi" : "cổng trượt"}</span>`}
    </span>
    <span class="nhom-nut">
      <button class="nut trong nho" onClick=${() => mo_hop({ loai: "nhat_ky_viec", ma: v.ma, tieu_de: `Việc #${v.ma}: ${v.tieu_de}` })}>Chi tiết</button>
      ${mo && v.thu_muc && html`<button class="nut trong nho" onClick=${() => mo_hop({ loai: "quay_lai", ma: v.ma })} title="Đưa tệp của việc này về một mốc trước đó">Quay lại</button>`}
      ${mo && !v.ket && html`<button class="nut trong nho" onClick=${() => lenh("danh_dau_ket", { ma: v.ma })} title="Giữ việc ở trạng thái bị chặn; giai đoạn này dừng lại">Kẹt</button>`}
      ${mo && html`<button class="nut trong nho nguy" onClick=${() => lenh("huy_viec", { ma: v.ma })}>Hủy</button>`}
    </span>
  </article>`;
}

// Tệp đang khóa: phạm vi của việc chưa xong. App không cho giao việc khác có phạm vi chồng lên (p_viec.tao_viec);
// việc xong (đã gộp) hay hủy thì phạm vi tự mở.
const DANG_GIU = ["cho_lam", "dang_lam", "bi_chan", "cho_duyet", "dang_sua_lai"];

function KhoaTep({ tt }) {
  const giu = tt.viec.filter((v) => DANG_GIU.includes(v.trang_thai) && v.pham_vi.length);
  if (!giu.length) return null;
  return html`<section class="khoa-tep" aria-label="Tệp đang khóa">
    <h2>${BT.khoa} Tệp đang khóa</h2>
    <p class="phu">Nhân viên khác không được giao sửa các tệp này cho tới khi việc giữ chúng xong và được gộp.</p>
    <ul>${giu.flatMap((v) => v.pham_vi.map((p) => html`<li key=${v.ma + p}>
      ${BT.khoa}<code>${p}</code><span class="phu">${v.nguoi ? ten_nguoi(tt, v.nguoi) : "chưa giao"} · việc #${v.ma} ${v.tieu_de} · ${TEN_TT_VIEC[v.trang_thai]}</span></li>`))}</ul>
  </section>`;
}

export function BangViec({ tt, lenh, mo_hop }) {
  const giai_doan = [...new Set(tt.viec.map((v) => v.giai_doan))].sort((a, b) => a - b);
  return html`<main class="trang" id="noi-dung">
    <div class="dau-trang"><h1>Bảng việc</h1><span class="phu">${tt.du_an.ten} · ${tt.viec.length} việc</span><span class="gian"></span>
      <button class="nut nho" onClick=${() => mo_hop({ loai: "quay_lai", ma: 0 })} title="Đưa dự án chính về trước một lần gộp">${BT.quay_lai} Quay lại mốc cũ</button></div>
    <${KhoaTep} tt=${tt} />
    ${!tt.viec.length && html`<div class="bang-mau" role="note">Chưa có việc nào. Nhắn cho Trưởng nhóm mô tả việc bạn muốn làm; trưởng nhóm sẽ lập kế hoạch và chia việc.</div>`}
    ${giai_doan.map((g) => {
      const ds = tt.viec.filter((v) => v.giai_doan === g);
      const xong = ds.filter((v) => ["xong", "huy"].includes(v.trang_thai)).length;
      return html`<section class="giai-doan" key=${g} aria-label=${"Giai đoạn " + g}>
        <h2>Giai đoạn ${g}: ${xong}/${ds.length} việc xong</h2>
        <div class="cot-viec">
          ${COT.map((c) => {
            const o = ds.filter((v) => c.gom.includes(v.trang_thai));
            return html`<section class="cot" key=${c.id} aria-label=${c.ten}>
              <h3><span>${c.ten}</span><span class="phu">${o.length}</span></h3>
              ${o.map((v) => html`<${Phieu} key=${v.ma} tt=${tt} v=${v} lenh=${lenh} mo_hop=${mo_hop} />`)}
              ${!o.length && html`<span class="trong-rong">Trống</span>`}
            </section>`;
          })}
        </div>
      </section>`;
    })}
  </main>`;
}
