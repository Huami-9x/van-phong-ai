// Sơ đồ việc (bố cục "Sơ đồ việc") và cột Kế hoạch (bố cục "Trò chuyện"): nhìn theo việc, không theo người.
import { html, useEffect, useRef, useState } from "../thu-vien/preact-htm.module.js";
import { AnhVai } from "./chibi.js";
import { ten_the } from "./the.js";
import { dang_lam, TEN_TT_VIEC, ten_nguoi } from "./tien-ich.js";

const dong = (v) => ["xong", "huy"].includes(v.trang_thai);
const mo_viec = (mo_hop, v) => mo_hop({ loai: "nhat_ky_viec", ma: v.ma, tieu_de: `Việc #${v.ma} ${v.tieu_de}` });

// Việc của kế hoạch đang làm: đúng những việc thanh tiến độ đang đếm (p_viec.xem_tien_do lấy các mã mới nhất).
export function viec_ke_hoach(tt) {
  const so = tt.tien_do.xong + tt.tien_do.mo;
  return so ? tt.viec.filter((v) => v.trang_thai !== "huy").sort((a, b) => a.ma - b.ma).slice(-so) : [];
}

// Thẻ đang đợi người dùng của một việc. Thẻ xin quyền, câu hỏi không ghi mã việc: tính cho việc người đó đang làm.
const the_cua = (tt, v) => tt.the.find((x) => x.viec ? x.viec === v.ma
  : x.nguoi && x.nguoi === v.nguoi && ["dang_lam", "dang_sua_lai", "bi_chan"].includes(v.trang_thai));

// kieu: xong | doi (đợi người dùng) | ket | lam | cho
export function tinh_viec(tt, v) {
  const the = the_cua(tt, v), t = tt.doi.find((x) => x.id === v.nguoi);
  if (dong(v)) return { kieu: "xong", chu: TEN_TT_VIEC[v.trang_thai] };
  if (the) return { kieu: "doi", chu: ten_the(the), the };
  if (v.ket) return { kieu: "ket", chu: "Bị kẹt" };
  if (v.trang_thai === "cho_lam") return { kieu: "cho", chu: v.chua_mo || "chưa tới" };
  return { kieu: "lam", chu: t && t.dang_chay && v.trang_thai !== "cho_duyet" ? dang_lam(tt, t).chu : TEN_TT_VIEC[v.trang_thai] };
}

// AI đang chạy đúng việc này: tia cầu vồng chạy theo viền ô từ trái sang phải rồi theo dây sang việc sau
const dang_sang = (tt, v) => tinh_viec(tt, v).kieu === "lam" && ["dang_lam", "dang_sua_lai"].includes(v.trang_thai)
  && tt.doi.some((x) => x.id === v.nguoi && x.dang_chay);

// Một tia gồm 12 khúc màu nối đuôi, từ cam ở đầu qua đỏ, tím tới xanh dương; dai là độ dài đường, để tia dài như nhau trên mọi đường.
const tia = (d, dai, o_day = "") => Array.from({ length: 12 }, (_, k) => html`<path key=${d + k} class=${"tia " + o_day} pathLength=${dai} style=${`stroke: hsl(${398 - k * 16} 92% 60%); --k: ${k}; --dai: ${dai}px`} d=${d} />`);
// hai nửa viền của ô 256×84: từ giữa cạnh trái vòng lên trên và vòng xuống dưới, gặp nhau giữa cạnh phải
const VIEN = ["M1 42V18A17 17 0 0 1 18 1H238A17 17 0 0 1 255 18V42", "M1 42V66A17 17 0 0 0 18 83H238A17 17 0 0 0 255 66V42"];

const RONG = 256, CAO = 116;  // bề rộng một ô và chiều cao một hàng; RONG khớp .o-viec trong app.css

export function SoDoViec({ tt, mo_the, mo_hop, chon_trang }) {
  const khung = useRef(null), [rong, dat_rong] = useState(0);
  useEffect(() => {
    const xem = new ResizeObserver(() => dat_rong(khung.current.clientWidth));
    xem.observe(khung.current);
    return () => xem.disconnect();
  }, []);
  // mọi tia chung một nhịp, để tia trên dây nối tiếp đúng lúc tia trên viền tới cạnh phải
  useEffect(() => khung.current.getAnimations({ subtree: true }).forEach((a) => { if (/^tia-/.test(a.animationName)) a.startTime = 0; }));

  const mo = tt.viec.filter((v) => !dong(v)), can = new Set(mo.flatMap((v) => v.bi_chan_boi || []));
  const xong = tt.viec.filter((v) => v.trang_thai === "xong");
  const hien = mo.length ? tt.viec.filter((v) => !dong(v) || (v.trang_thai === "xong" && can.has(v.ma))) : xong.slice(-6);
  const theo_ma = new Map(hien.map((v) => [v.ma, v]));
  const truoc = (v) => (v.bi_chan_boi || []).filter((m) => m !== v.ma && theo_ma.has(m));
  const gd = [...new Set(hien.map((v) => v.giai_doan))].sort((a, b) => a - b);
  // Chỉ một giai đoạn thì việc không nối với ai xếp riêng thành lưới ở dưới, khỏi thành một cột dài.
  const co_noi = new Set(hien.flatMap((v) => truoc(v).length ? [v.ma, ...truoc(v)] : []));
  const roi = gd.length > 1 ? [] : hien.filter((v) => !co_noi.has(v.ma)), noi = hien.filter((v) => !roi.includes(v));

  // cột = sau mọi việc phải đợi, và sau mọi việc của giai đoạn trước
  const cot = new Map();
  const xep = (v, qua = []) => {
    if (cot.has(v.ma)) return cot.get(v.ma);
    if (qua.includes(v.ma)) return 0;  // hai việc chờ vòng nhau
    const phai_doi = [...truoc(v).map((m) => theo_ma.get(m)), ...noi.filter((x) => x.giai_doan < v.giai_doan)];
    const c = Math.max(0, ...phai_doi.map((x) => xep(x, [...qua, v.ma]) + 1));
    cot.set(v.ma, c);
    return c;
  };
  noi.forEach((v) => xep(v));
  const so_cot = noi.length ? Math.max(...cot.values()) + 1 : 0;
  const cac_cot = Array.from({ length: so_cot }, (_, c) => noi.filter((v) => cot.get(v.ma) === c));
  const cao = Math.max(0, ...cac_cot.map((c) => c.length)) * CAO, vi_tri = new Map();
  const khe = Math.max(64, Math.min(150, (rong - 56 - so_cot * RONG) / Math.max(1, so_cot - 1)));
  cac_cot.forEach((ds, c) => {
    const tb = (v) => {
      const y = truoc(v).map((m) => vi_tri.get(m)).filter(Boolean).map((p) => p.y);
      return y.length ? y.reduce((a, b) => a + b) / y.length : cao / 2;
    };
    ds.sort((a, b) => tb(a) - tb(b) || a.ma - b.ma);  // gần việc phải đợi để đường nối ít cắt nhau
    ds.forEach((v, i) => vi_tri.set(v.ma, { x: c * (RONG + khe), y: (cao - ds.length * CAO) / 2 + (i + .5) * CAO }));
  });

  const o = (v, cho) => {
    const { kieu, chu, the } = tinh_viec(tt, v), t = tt.doi.find((x) => x.id === v.nguoi), ten = t ? t.ten : "Chưa giao";
    return html`<button key=${v.ma} class=${`o-viec ${kieu} ${t ? t.ai : ""}`} style=${cho ? `left: ${cho.x}px; top: ${cho.y}px` : ""}
      title=${`#${v.ma} ${v.tieu_de}\n${ten}, ${chu}`} onClick=${() => the ? mo_the(the.id) : mo_viec(mo_hop, v)}>
      ${dang_sang(tt, v) && html`<svg class="vien-tia" viewBox="0 0 256 84" preserveAspectRatio="none" aria-hidden="true">${VIEN.map((d) => tia(d, 321))}</svg>`}
      ${t && html`<${AnhVai} ...${t} />`}<span class="chu-o"><b>${v.tieu_de}</b><small>#${v.ma} ${ten}</small>
      <small class="tinh">${the ? "Bấm để quyết" : chu}</small></span></button>`;
  };
  const duong = noi.flatMap((v) => truoc(v).map((m) => {
    const a = vi_tri.get(m), b = vi_tri.get(v.ma), x1 = a.x + RONG, g = Math.max(28, Math.min(80, (b.x - x1) / 2));
    const d = `M${x1} ${a.y}C${x1 + g} ${a.y} ${b.x - g} ${b.y} ${b.x} ${b.y}`;
    return html`<g key=${m + "-" + v.ma}><path class=${dong(theo_ma.get(m)) ? "da-xong" : ""} d=${d} />
      ${dang_sang(tt, theo_ma.get(m)) && html`<mask id=${`dut-${m}-${v.ma}`} maskUnits="userSpaceOnUse" x="0" y="0" width="100%" height="100%"><path class="khe" d=${d} /></mask>
        <g mask=${`url(#dut-${m}-${v.ma})`}>${tia(d, Math.round(Math.hypot(b.x - x1, b.y - a.y)), "ra-day")}</g>`}</g>`;
  }));
  const an = xong.length - hien.filter((v) => v.trang_thai === "xong").length;
  return html`<section class="so-do-viec" ref=${khung} aria-label="Sơ đồ việc">
    ${!hien.length && html`<p class="trong-so-do">Chưa có việc nào. Nhắn Trưởng nhóm mô tả việc bạn muốn làm, các việc được chia sẽ hiện ở đây.</p>`}
    ${noi.length > 0 && html`<div class="ban-do" style=${`width: ${so_cot * (RONG + khe) - khe}px`}>
      ${gd.length > 1 && html`<div class="dau-gd">${gd.map((g) => html`<span key=${g}
        style=${`left: ${Math.min(...noi.filter((v) => v.giai_doan === g).map((v) => cot.get(v.ma))) * (RONG + khe)}px`}>Giai đoạn ${g}</span>`)}</div>`}
      <div class="cac-o" style=${`height: ${cao}px`}><svg aria-hidden="true" width="100%" height=${cao}>${duong}</svg>
        ${noi.map((v) => o(v, vi_tri.get(v.ma)))}</div></div>`}
    ${roi.length > 0 && html`<div class="viec-roi">${noi.length > 0 && html`<h2>Việc không phải đợi nhau</h2>`}<div>${roi.map((v) => o(v))}</div></div>`}
    ${an > 0 && html`<button class="nut nho trong" onClick=${() => chon_trang("bang_viec")}>${an} việc khác đã xong, xem ở Bảng việc</button>`}
  </section>`;
}

const DAU = { xong: "✓", doi: "!", ket: "!" };

export function KeHoach({ tt, mo_hop }) {
  const ds = viec_ke_hoach(tt), { xong, chua_giao } = tt.tien_do, tong = ds.length + chua_giao;
  return html`<section class="ke-hoach-ben" aria-label="Kế hoạch">
    <h2>Kế hoạch</h2>
    <p>${tong ? `Xong ${xong} trên ${tong} việc` : "Chưa có việc nào. Nhắn Trưởng nhóm việc bạn muốn làm."}</p>
    ${tong > 0 && html`<span class="thanh-muc xanh-duong"><i style=${`width: ${xong / tong * 100}%`}></i></span>`}
    <ol>${ds.map((v) => {
      const { kieu, chu, the } = tinh_viec(tt, v);
      return html`<li key=${v.ma}><button class=${"buoc " + kieu} onClick=${() => mo_viec(mo_hop, v)}><i aria-hidden="true">${DAU[kieu]}</i>
        <span><b>${v.tieu_de}</b><small>${[v.nguoi && ten_nguoi(tt, v.nguoi), the ? "đợi bạn quyết" : chu[0].toLowerCase() + chu.slice(1)].filter(Boolean).join(", ")}</small></span></button></li>`;
    })}</ol>
    ${chua_giao > 0 && html`<p>Còn ${chua_giao} bước trong kế hoạch chưa giao.</p>`}
  </section>`;
}
