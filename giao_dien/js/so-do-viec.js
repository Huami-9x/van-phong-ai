// Sơ đồ việc (bố cục "Sơ đồ việc") và cột Kế hoạch (bố cục "Trò chuyện"): nhìn theo việc, không theo người.
import { html, useEffect, useRef, useState } from "../thu-vien/preact-htm.module.js";
import { AnhVai } from "./chibi.js";
import { ten_the } from "./the.js";
import { BT, dai, dang_lam, TEN_TT_VIEC, ten_nguoi } from "./tien-ich.js";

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
  const dl = t && t.dang_chay && v.trang_thai !== "cho_duyet" && dang_lam(tt, t);
  return { kieu: "lam", chu: dl ? dl.chu + (dl.da && `, đã ${dl.da}`) : TEN_TT_VIEC[v.trang_thai], da: dl ? dl.da : "" };
}

// Bước của một việc: 0 làm, 1 cổng kiểm tra đang chạy, 2 trưởng nhóm rà soát, 3 đợi đưa vào dự án chính. Việc chạy thử và việc chưa mở thì không có bước.
export const BUOC = ["làm", "kiểm tra", "rà soát", "đưa vào dự án"];
export function buoc_viec(tt, v) {
  if (v.thu || v.trang_thai === "cho_lam" || dong(v)) return -1;
  if (tt.the.some((x) => x.loai === "gop" && x.viec === v.ma)) return 3;
  return v.trang_thai !== "cho_duyet" ? 0 : v.cong_dat == null ? 1 : 2;
}

// Các giai đoạn của kế hoạch đang làm: { so, ten, viec, xong, kieu: xong | lam | cho, giay }. so = 0: việc giao thẳng, nằm ngoài kế hoạch.
export function cac_giai_doan(tt) {
  const ke = viec_ke_hoach(tt), ten = tt.tien_do.ten_gd, trong = ke.filter((v) => !v.giao_thang);
  const ngoai = [...ke.filter((v) => v.giao_thang), ...tt.viec.filter((v) => !dong(v) && !ke.includes(v))];
  const cuoi = Math.max(0, ...trong.map((v) => v.giai_doan)), kq = [];
  for (let so = 1; so <= Math.max(ten.length, cuoi); so++) {
    const viec = trong.filter((v) => v.giai_doan === so);
    if (viec.length || so > cuoi) kq.push({ so, ten: ten[so - 1] || "Giai đoạn " + so, viec });  // số bị bỏ qua thì không vẽ
  }
  if (ngoai.length) kq.push({ so: 0, ten: "Việc giao thẳng", viec: ngoai });
  let mo = true;  // mọi giai đoạn trước đã xong
  for (const g of kq) {
    g.xong = g.viec.filter((v) => v.trang_thai === "xong").length;
    g.giay = g.viec.reduce((a, v) => a + v.giay_lam, 0);
    const het = g.viec.length > 0 && g.xong === g.viec.length;
    g.kieu = het ? "xong" : g.viec.length && (mo || !g.so || g.viec.some((v) => v.trang_thai !== "cho_lam")) ? "lam" : "cho";
    if (g.so) mo = mo && het;
  }
  return kq;
}
export const phu_giai_doan = (g) => !g.viec.length ? "Chưa chia việc" : [`${g.xong}/${g.viec.length} việc`, g.giay >= 60 && `đã làm ${dai(g.giay)}`].filter(Boolean).join(", ");

// AI đang chạy đúng việc này: tia cầu vồng chạy theo viền ô từ trái sang phải rồi theo dây sang việc sau
const dang_sang = (tt, v) => tinh_viec(tt, v).kieu === "lam" && ["dang_lam", "dang_sua_lai"].includes(v.trang_thai)
  && tt.doi.some((x) => x.id === v.nguoi && x.dang_chay);

// Một tia gồm 12 khúc màu nối đuôi, từ cam ở đầu qua đỏ, tím tới xanh dương; dai là độ dài đường, để tia dài như nhau trên mọi đường.
const tia = (d, dai, o_day = "") => Array.from({ length: 12 }, (_, k) => html`<path key=${d + k} class=${"tia " + o_day} pathLength=${dai} style=${`stroke: hsl(${398 - k * 16} 92% 60%); --k: ${k}; --dai: ${dai}px`} d=${d} />`);
// hai nửa viền của ô 84×84: từ giữa cạnh trái vòng lên trên và vòng xuống dưới, gặp nhau giữa cạnh phải
const VIEN = ["M1 42V21A20 20 0 0 1 21 1H63A20 20 0 0 1 83 21V42", "M1 42V63A20 20 0 0 0 21 83H63A20 20 0 0 0 83 63V42"];

// BUOC_X, HANG: khoảng cách hai cột, hai hàng; LE: từ mép khung tới giữa ô đầu; TREN: đầu khung; KHE: chỗ của chốt giữa hai giai đoạn
const BUOC_X = 144, HANG = 206, LE = 98, TREN = 92, KHE = 48, O = 42, MAX_HANG = 4;

// Xếp việc trong một giai đoạn: cột theo thứ tự phải đợi, mỗi cột tối đa MAX_HANG ô. Việc chạy thử đợi mọi việc khác.
function xep_giai_doan(g) {
  const ds = g.kieu === "xong" ? g.viec.slice(-6) : [...g.viec.filter((v) => dong(v)).slice(-6), ...g.viec.filter((v) => !dong(v))];
  const theo_ma = new Map(ds.map((v) => [v.ma, v]));
  const doi = (v) => (v.bi_chan_boi || []).filter((m) => m !== v.ma && theo_ma.has(m));
  const truoc = (v) => {
    if (!v.thu) return doi(v);
    const khac = ds.filter((x) => (x.thu || 0) < v.thu);
    return khac.filter((x) => !khac.some((y) => doi(y).includes(x.ma) || (y.thu > (x.thu || 0)))).map((x) => x.ma);
  };
  const sau_bac = new Map();
  const bac = (v, qua = []) => {
    if (sau_bac.has(v.ma)) return sau_bac.get(v.ma);
    if (qua.includes(v.ma)) return 0;  // hai việc chờ vòng nhau
    const b = Math.max(0, ...truoc(v).map((m) => bac(theo_ma.get(m), [...qua, v.ma]) + 1));
    sau_bac.set(v.ma, b);
    return b;
  };
  ds.forEach((v) => bac(v));
  // việc phải đợi nào đã nối gián tiếp qua việc khác thì thôi vẽ dây
  const toi = (a, b, qua = new Set()) => truoc(theo_ma.get(b)).some((m) => m === a || (!qua.has(m) && toi(a, m, qua.add(m))));
  const noi = new Map(ds.map((v) => [v.ma, truoc(v).filter((m) => !truoc(v).some((x) => x !== m && toi(m, x) && !toi(x, m)))]));
  const dem = ds.reduce((a, v) => a.set(sau_bac.get(v.ma), (a.get(sau_bac.get(v.ma)) || 0) + 1), new Map());
  const cao = Math.min(MAX_HANG, Math.max(1, ...dem.values()));
  const hang = new Map(), cot = [];
  for (let b = 0; b <= Math.max(-1, ...sau_bac.values()); b++) {
    const tb = (v) => { const h = truoc(v).map((m) => hang.get(m)).filter((x) => x != null); return h.length ? h.reduce((x, y) => x + y) / h.length : 0; };
    const lop = ds.filter((v) => sau_bac.get(v.ma) === b).sort((x, y) => tb(x) - tb(y) || x.ma - y.ma);  // gần việc phải đợi để dây ít cắt nhau
    for (let i = 0; i < lop.length; i += MAX_HANG) {
      const c = lop.slice(i, i + MAX_HANG);
      const du = (cao - c.length) / 2, lech = Math.max(-du, Math.min(du, c.reduce((a, v) => a + tb(v), 0) / c.length));  // cột ngắn thì đứng ngang việc phải đợi
      c.forEach((v, h) => hang.set(v.ma, h - (c.length - 1) / 2 + lech));
      cot.push(c);
    }
  }
  return { ds, cot, noi, hang, theo_ma, an: g.viec.length - ds.length, rong: 2 * LE + Math.max(0, cot.length - 1) * BUOC_X };
}

export function SoDoViec({ tt, mo_the, mo_hop, chon_trang }) {
  const khung = useRef(null), [co, dat_co] = useState({ w: 0, h: 0 }), [phong, dat_phong] = useState(null);  // phong null: vừa màn hình nhưng không nhỏ quá mức đọc được; 0: vừa hẳn
  useEffect(() => {
    const xem = new ResizeObserver(() => dat_co({ w: khung.current.clientWidth, h: khung.current.clientHeight }));
    xem.observe(khung.current);
    return () => xem.disconnect();
  }, []);
  // mọi tia chung một nhịp, để tia trên dây nối tiếp đúng lúc tia trên viền tới cạnh phải
  useEffect(() => khung.current.getAnimations({ subtree: true }).forEach((a) => { if (/^tia-/.test(a.animationName)) a.startTime = 0; }));

  const gd = cac_giai_doan(tt).map((g) => ({ ...g, ...xep_giai_doan(g) }));
  const nhieu = Math.max(1, ...gd.flatMap((g) => g.cot.map((c) => c.length))), cao = TREN + nhieu * HANG + 8, giua = TREN + nhieu * HANG / 2 - 52;
  let rong = 0;
  for (const g of gd) { g.x = rong; rong += g.rong + KHE; }
  rong -= KHE;
  const vua = Math.max(.3, Math.min(1, (co.w - 48) / rong, (co.h - 76) / cao)), z = phong || (phong === 0 ? vua : Math.max(.85, vua));
  const toi_cho = () => (khung.current.querySelector(".sd-nut:is(.doi, .ket, .lam)") || khung.current.querySelector(".sd-khung:is(.lam, .cho)"))
    ?.scrollIntoView({ block: "nearest", inline: "center" });
  const co_viec = gd.length > 0, dang_o = gd.findIndex((g) => g.kieu === "lam");
  useEffect(() => { if (co.w) toi_cho(); }, [co.w > 0, co_viec, dang_o, phong]);  // sơ đồ dài hơn màn hình thì đứng ở chỗ đang làm
  // nắm nền để kéo sơ đồ, như n8n
  const keo = useRef(null);
  const nam = (e) => { if (e.pointerType === "mouse" && e.button === 0 && !e.target.closest("button")) { const k = khung.current; keo.current = [e.clientX + k.scrollLeft, e.clientY + k.scrollTop]; k.setPointerCapture(e.pointerId); } };
  const ke_theo = (e) => { if (keo.current) { khung.current.scrollLeft = keo.current[0] - e.clientX; khung.current.scrollTop = keo.current[1] - e.clientY; } };

  const day = [], o = [], cong_day = (khoa, x1, y1, x2, y2, lop, sang) => {
    const c = Math.max(16, (x2 - x1) / 2), d = `M${x1} ${y1}C${x1 + c} ${y1} ${x2 - c} ${y2} ${x2} ${y2}`;
    day.push(html`<g key=${khoa}><path class=${lop} d=${d} />${sang && html`
      <mask id=${"dut-" + khoa} maskUnits="userSpaceOnUse" x="0" y="0" width="100%" height="100%"><path class="khe" d=${d} /></mask>
      <g mask=${`url(#dut-${khoa})`}>${tia(d, Math.round(Math.hypot(x2 - x1, y2 - y1)), "ra-day")}</g>`}</g>`);
  };
  gd.forEach((g, i) => {
    const vi_tri = new Map();
    g.cot.forEach((c, k) => c.forEach((v) => vi_tri.set(v.ma, { x: g.x + LE + k * BUOC_X, y: giua + g.hang.get(v.ma) * HANG })));
    const co_sau = new Set([...g.noi.values()].flat()), mo = g.kieu !== "cho";
    for (const v of g.ds) {
      const p = vi_tri.get(v.ma), { kieu, chu, the, da } = tinh_viec(tt, v), t = tt.doi.find((x) => x.id === v.nguoi), sang = dang_sang(tt, v);
      const truoc = g.noi.get(v.ma), b = buoc_viec(tt, v), ten = t ? t.ten : "Chưa giao";
      for (const m of truoc) {
        const a = vi_tri.get(m), w = g.theo_ma.get(m);
        cong_day(m + "-" + v.ma, a.x + O, a.y, p.x - O, p.y, tinh_viec(tt, w).kieu, dang_sang(tt, w));
      }
      if (g.so && !truoc.length) cong_day("vao-" + v.ma, g.x, giua, p.x - O, p.y, mo ? "xong" : "");
      if (g.so && !co_sau.has(v.ma)) cong_day("ra-" + v.ma, p.x + O, p.y, g.x + g.rong, giua, kieu, sang);
      const phu = the ? "Bấm để quyết" : kieu === "ket" ? "Bị kẹt" : da ? `Đang chạy lệnh, đã ${da}` : b >= 0 ? `Bước ${b + 1}/4: ${BUOC[b]}` : chu[0].toUpperCase() + chu.slice(1);
      o.push(html`<button key=${v.ma} class=${`sd-nut ${kieu} ${t ? t.ai : ""}`} style=${`left: ${p.x}px; top: ${p.y}px`}
        title=${`#${v.ma} ${v.tieu_de}\n${ten}, ${chu}`} onClick=${() => the ? mo_the(the.id) : mo_viec(mo_hop, v)}>
        <span class="sd-o">${sang && html`<svg class="vien-tia" viewBox="0 0 84 84" aria-hidden="true">${VIEN.map((d) => tia(d, 147))}</svg>`}
          ${t ? html`<${AnhVai} ...${t} />` : "?"}<i class="sd-cong"></i><i class="sd-cong phai"></i>
          ${kieu === "xong" ? html`<i class="sd-goc">${BT.dau_tich}</i>` : ["doi", "ket"].includes(kieu) && html`<i class="sd-goc">!</i>`}</span>
        <b>${v.tieu_de}</b><small>#${v.ma} ${ten}</small>
        ${b >= 0 && html`<span class="sd-nac" aria-hidden="true">${BUOC.map((_, k) => html`<i key=${k} class=${k < b ? "qua" : k === b ? "day" : ""}></i>`)}</span>`}
        <small class="sd-tinh">${phu}</small></button>`);
    }
    if (!g.viec.length) {
      cong_day("vao-gd" + g.so, g.x, giua, g.x + LE - O, giua, "");
      o.push(html`<span key=${"gd" + g.so} class="sd-nut trong" style=${`left: ${g.x + LE}px; top: ${giua}px`}><span class="sd-o">${BT.cong}</span><b>Chưa có việc</b><small>Trưởng nhóm chia khi tới đây</small></span>`);
      if (gd[i + 1]?.so) cong_day("ra-gd" + g.so, g.x + LE + O, giua, g.x + g.rong, giua, "");
    }
    if (!gd[i + 1]?.so) return;
    const qua = g.kieu === "xong", cung = !qua && gd[i + 1].kieu !== "cho", chu = qua ? `Đã qua ${g.ten}` : cung ? "Hai giai đoạn đang làm cùng lúc" : `Mở khi ${g.ten} xong`;
    cong_day("chot" + g.so, g.x + g.rong, giua, gd[i + 1].x, giua, (qua ? "xong" : "") + " to");
    o.push(html`<i key=${"chot" + g.so} class=${"sd-chot" + (qua ? " xong" : "")} style=${`left: ${g.x + g.rong + KHE / 2}px; top: ${giua}px`} role="img" aria-label=${chu} title=${chu}>${qua ? BT.dau_tich : cung ? BT.mui : BT.khoa}</i>`);
  });

  return html`<section class="so-do-viec" aria-label="Sơ đồ việc">
    <div class="sd-cuon" ref=${khung} onPointerDown=${nam} onPointerMove=${ke_theo} onPointerUp=${() => { keo.current = null; }} onPointerCancel=${() => { keo.current = null; }}>
      ${!co_viec && html`<p class="trong-so-do">Chưa có việc nào. Nhắn Trưởng nhóm mô tả việc bạn muốn làm, các việc được chia sẽ hiện ở đây.</p>`}
      ${co_viec && html`<div class="sd-ban" style=${`width: ${rong}px; height: ${cao}px; zoom: ${z}`}>
        ${gd.map((g) => html`<section key=${g.so} class=${"sd-khung " + g.kieu} style=${`left: ${g.x}px; width: ${g.rong}px`} aria-label=${`${g.ten}, ${phu_giai_doan(g)}`}>
          <header><i>${g.kieu === "xong" ? BT.dau_tich : g.so || BT.gui}</i><span><b title=${g.ten}>${g.ten}</b><small>${phu_giai_doan(g)}</small></span></header>
          ${g.kieu === "lam" && html`<span class="thanh-muc xanh-duong"><i style=${`width: ${g.xong / g.viec.length * 100}%`}></i></span>`}
          ${g.an > 0 && html`<button class="nut nho trong" onClick=${() => chon_trang("bang_viec")}>${g.an} việc đã xong nữa</button>`}</section>`)}
        <svg aria-hidden="true" width=${rong} height=${cao}>${day}</svg>${o}</div>`}
    </div>
    ${co_viec && html`<div class="sd-phong"><button class="nut nho" aria-label="Thu nhỏ" title="Thu nhỏ" onClick=${() => dat_phong(Math.max(.4, z - .15))}>${BT.thu_nho}</button>
      <button class="nut nho" aria-label="Phóng to" title="Phóng to" onClick=${() => dat_phong(Math.min(1.6, z + .15))}>${BT.cong}</button>
      <button class="nut nho" onClick=${() => dat_phong(0)}>Vừa màn hình</button><button class="nut nho" onClick=${toi_cho}>Tới chỗ đang làm</button></div>
    <p class="sd-chu-thich"><span><i class="xong"></i>Đã xong</span><span><i class="lam"></i>Đang làm</span><span><i class="doi"></i>Đợi bạn</span><span><i></i>Chưa tới</span></p>`}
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
