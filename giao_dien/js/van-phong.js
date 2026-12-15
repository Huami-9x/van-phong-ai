// Trang chính (phương án C): bàn làm việc của từng người, thẻ cần bạn quyết, phòng làm việc.
import { html, useState } from "../thu-vien/preact-htm.module.js";
import { KhuThe, TheGop } from "./the.js";
import { chu_dep, chu_tat, gio, so, ten_nguoi } from "./tien-ich.js";

export function Avatar({ t, nho }) {
  return html`<span class=${`av ${t.ai}${nho ? " nho-av" : ""}`} aria-hidden="true">${chu_tat(t.ten)}
    <span class=${"cham " + t.luot.muc} title=${t.luot.chu}></span>
    ${t.chua_doc > 0 && html`<span class="dem">${t.chua_doc}</span>`}</span>`;
}

function Ban({ tt, t, mo, bat_tat, lenh }) {
  const st = tt.trang_thai_ten[t.trang_thai] || { ten: t.trang_thai, mau: "xam" };
  const phu = `${tt.ten_ai[t.ai] || t.ai} · ${t.vai || "chưa có vai"}` + (t.thu_muc ? ` · ${t.thu_muc}` : "");
  return html`<div class=${"ban" + (t.la_truong_nhom ? " truong-nhom" : "") + (mo ? " dang-mo" : "")}
    title=${`${t.ten} (${tt.ten_ai[t.ai]}): ${t.viec_hien_tai}\nLượt: ${t.luot.chu}`}>
    <button class="mo" aria-pressed=${mo} aria-label=${`${mo ? "Ẩn" : "Mở"} chat với ${t.ten}. ${st.ten}. Lượt: ${t.luot.chu}` + (t.chua_doc ? `. ${t.chua_doc} tin chưa đọc` : "")}
      onClick=${() => bat_tat(t.id)}>
      <${Avatar} t=${t} />
      <span class="ten-ban"><b>${t.ten}</b><span>${phu}</span></span>
      <span class=${"nhan-nho " + st.mau}>${st.ten}</span>
    </button>
    <p class="viec">${t.viec_hien_tai}</p>
    <div class="luot">Lượt: ${t.luot.chu}${t.ngu_canh ? ` · ngữ cảnh ${so(t.ngu_canh)}/${so(t.nguong)} token` : ""}</div>
    ${t.dem_nguoi && html`<div class="luot canh-bao" title=${"Lý do đoán được: " + t.dem_nguoi}>Bộ nhớ đệm đã nguội, lượt này tốn hơn</div>`}
    ${t.la_truong_nhom && html`<div class="hanh-dong">
      <button class="nut nho" onClick=${() => lenh("lap_ke_hoach")}>Lập kế hoạch</button>
      <button class="nut nho" onClick=${() => lenh("nho_phan_vai")}>Nhờ phân vai</button>
    </div>`}
  </div>`;
}

const LOC = [
  { id: "tat_ca", ten: "Tất cả" }, { id: "truong_nhom", ten: "Trưởng nhóm" }, { id: "nhan_vien", ten: "Nhân viên" },
  { id: "ban", ten: "Bạn" }, { id: "he_thong", ten: "Hệ thống" },
];

function hop_loc(t, loc) {
  if (loc === "tat_ca") return true;
  if (loc === "truong_nhom") return t.nguoi === "truong_nhom";
  if (loc === "ban") return t.nguoi === "nguoi_dung";
  if (loc === "he_thong") return t.nguoi === "he_thong";
  return !["truong_nhom", "nguoi_dung", "he_thong"].includes(t.nguoi);
}

const NHAN_LOAI = { giao_viec: "giao việc", hoi: "hỏi", tra_loi: "trả lời", bao_cao: "báo cáo", tra_lai: "trả lại", duyet: "đã duyệt" };
const MAU_LOAI = { giao_viec: "xanh-duong", hoi: "vang", tra_loi: "xanh", bao_cao: "xanh-duong", tra_lai: "do", duyet: "xanh" };

export function DongTin({ tt, t }) {
  const ai = ten_nguoi(tt, t.nguoi), den = t.den ? ten_nguoi(tt, t.den) : "";
  const nhan = ["he_thong", "nhat_ky"].includes(t.loai) ? "" : `${ai}${den && t.den !== "nguoi_dung" ? " → " + den : den === "Bạn" ? " → Bạn" : ""}:`;
  return html`<div class=${"dong-tin" + (["he_thong", "nhat_ky"].includes(t.loai) ? " he-thong" : "")}>
    <span class="gio">${gio(t.luc)}</span>
    <span class="noi">${NHAN_LOAI[t.loai] && html`<span class=${"nhan-nho " + MAU_LOAI[t.loai]}>${NHAN_LOAI[t.loai]}</span> `}${t.ma_viec ? html`<span class="ma-viec">#${t.ma_viec}</span> ` : ""}${nhan && html`<b>${nhan} </b>`}${chu_dep(t.noi_dung)}</span>
  </div>`;
}

export function VanPhong({ tt, popup, bat_tat, lenh, mo_hop }) {
  const [loc, dat_loc] = useState("tat_ca");
  const [so_hien, dat_so_hien] = useState(120);
  const nhieu = tt.doi.length > 6;
  const mo_viec = tt.viec.filter((v) => v.trang_thai !== "xong" && v.trang_thai !== "huy").length;
  const tin = tt.tin.filter((t) => hop_loc(t, loc));
  const da = tt.du_an;
  return html`<main class="trang" id="noi-dung">
    <div class="dau-trang">
      <h1>Văn phòng hôm nay</h1>
      <span class="phu">${da.ten} · ${tt.doi.length} người · ${mo_viec} việc đang mở${da.nhanh ? " · nhánh " + da.nhanh : ""}</span>
      <span class="gian"></span>
      ${da.lenh_build && html`<button class="nut" onClick=${() => lenh("chay_build")} title=${da.lenh_build}>Chạy build</button>`}
      <button class="nut" onClick=${() => mo_hop({ loai: "thanh_vien" })}>Thêm nhân viên</button>
      <button class="nut" onClick=${() => mo_hop({ loai: "cai_dat_du_an" })}>Cài đặt dự án</button>
      <button class="nut nguy" onClick=${() => lenh("dung", { ma: "tat_ca" })} title="Dừng lượt đang chạy của mọi người và bỏ các tin đang chờ">Dừng cả nhóm</button>
      <button class="nut dam" aria-pressed=${popup.includes("truong_nhom")} onClick=${() => bat_tat("truong_nhom")}>Chat với Trưởng nhóm</button>
    </div>

    ${da.tam_dung && !tt.the.some((t) => t.loai === "tam_dung") && html`<div class="bang-mau" role="status">
      <span style="flex: 1 1 300px">${da.tam_dung}. Nhắn cho nhóm để làm tiếp.</span></div>`}

    <${KhuThe} tt=${tt} lenh=${lenh} mo_hop=${mo_hop} />

    <section aria-label="Bàn làm việc" class=${"luoi-ban" + (nhieu ? " nho" : "")}>
      ${tt.doi.map((t) => html`<${Ban} key=${t.id} tt=${tt} t=${t} mo=${popup.includes(t.id)} bat_tat=${bat_tat} lenh=${lenh} />`)}
    </section>

    ${tt.the.filter((t) => t.loai === "gop").map((t) => html`<${TheGop} key=${t.id} t=${t} lenh=${lenh} mo_hop=${mo_hop} />`)}

    <section class="phong" aria-label="Phòng làm việc">
      <div class="dau-phong">
        <b>Phòng làm việc</b><span class="gian"></span>
        <span class="loc nhom-nut" role="group" aria-label="Lọc tin">
          ${LOC.map((l) => html`<button key=${l.id} class=${"nut nho" + (loc === l.id ? " dang-chon" : "")} aria-pressed=${loc === l.id}
            onClick=${() => dat_loc(l.id)}>${l.ten}</button>`)}
        </span>
      </div>
      ${tin.length > so_hien && html`<button class="nut trong nho" onClick=${() => dat_so_hien(so_hien + 200)}>Xem tin cũ hơn</button>`}
      ${tin.length ? tin.slice(-so_hien).map((t) => html`<${DongTin} key=${t.id} tt=${tt} t=${t} />`)
        : html`<div class="trong-rong">Chưa có tin nào. Nhắn cho Trưởng nhóm để bắt đầu: mô tả việc bạn muốn làm.</div>`}
    </section>
  </main>`;
}
