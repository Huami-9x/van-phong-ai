// Dòng thời gian trong ngày. Thanh là giờ chạy thật (tt.luot_ngay), bên phải vạch hiện tại là việc chưa tới.
// DongGio: mỗi người một hàng (bố cục Văn phòng). GioGiaiDoan: mỗi giai đoạn và mỗi việc một hàng (bố cục Dòng thời gian).
import { html, useEffect, useRef, useState } from "../thu-vien/preact-htm.module.js";
import { AnhVai } from "./chibi.js";
import { BUOC, buoc_viec, cac_giai_doan, phu_giai_doan, tinh_viec } from "./so-do-viec.js";
import { ten_the } from "./the.js";
import { BT, dai, gio, ten_nguoi } from "./tien-ich.js";

const PHUT_HEP = 3;  // ít nhất 3px một phút, dài quá thì cuộn ngang
const KET = { loi: "lỗi", dung: "đã dừng", mat: "dở khi tắt app" };

// Khung cuộn: bề rộng đang có, và bám giờ hiện tại trừ khi người dùng đã kéo về trước
function dung_khung() {
  const khung = useRef(null), bam = useRef(true), [rong, dat_rong] = useState(0), [, dem] = useState(0);
  useEffect(() => {
    const xem = new ResizeObserver(() => dat_rong(khung.current.clientWidth));
    xem.observe(khung.current);
    const h = setInterval(() => dem((n) => n + 1), 30000);  // vạch hiện tại và thanh đang chạy dài dần
    return () => { xem.disconnect(); clearInterval(h); };
  }, []);
  useEffect(() => { if (bam.current) khung.current.scrollLeft = khung.current.scrollWidth; });
  return { khung, rong, cuon: (e) => { const o = e.target; bam.current = o.scrollWidth - o.clientWidth - o.scrollLeft < 8; } };
}

// Trục giờ: cho là số px dành cho phần đã qua
function lap_truc(luot, cho) {
  const nay = Date.now() / 1000, dau = Math.min(nay - 3600, ...luot.map((x) => x.bat_dau - 300));
  const ti_le = Math.max(PHUT_HEP, cho / ((nay - dau) / 60));
  const x_cua = (luc) => (luc - dau) / 60 * ti_le, x_nay = x_cua(nay);
  const buoc = [5, 10, 15, 30, 60].find((b) => b * ti_le >= 84) || 60;
  const lech = new Date().getTimezoneOffset() * 60, moc = [];  // mốc tròn theo giờ máy
  for (let m = Math.ceil((dau - lech) / (buoc * 60)) * buoc * 60 + lech; x_cua(m) < x_nay - 48; m += buoc * 60) if (x_cua(m) > 18) moc.push(m);
  const ke = html`${moc.map((m) => html`<i key=${m} class="ke" style=${`left: ${x_cua(m)}px`}></i>`)}<i class="ke nay" style=${`left: ${x_nay}px`}></i>`;
  const hang_gio = html`<div class="hang-gio truc" aria-hidden="true"><div class="o-nguoi"></div><div class="ray">
    ${moc.map((m) => html`<span key=${m} style=${`left: ${x_cua(m)}px`}>${gio(m)}</span>`)}<b style=${`left: ${x_nay}px`}>${gio(nay)}</b></div></div>`;
  return { nay, x_cua, x_nay, ke, hang_gio };
}

// Các thanh trên một hàng; ten(l), chu_dau(l): chữ trên thanh và chữ đọc trước, mo(l): bấm vào thanh
const cac_thanh = ({ nay, x_cua, x_nay }, ds, ten, mo, chu_dau) => ds.map((l, i) => {
  const x = x_cua(l.bat_dau), w = Math.max(6, x_cua(l.ket_thuc || nay) - x), toi = i + 1 < ds.length ? x_cua(ds[i + 1].bat_dau) : x_nay;
  const phu = l.ket_thuc ? [dai(l.ket_thuc - l.bat_dau), KET[l.trang_thai]].filter(Boolean).join(", ") : "đang làm";
  const chu = `${ten(l)}, ${gio(l.bat_dau)} đến ${l.ket_thuc ? gio(l.ket_thuc) : "bây giờ"}, ${phu}`;
  const ngoai = w < 76;  // thanh ngắn thì chữ nằm ngay sau thanh, nếu còn chỗ
  const cho_chu = ngoai ? toi - x - w - 10 : w;
  return html`<button key=${l.nguoi + l.bat_dau} class=${`thanh-gio ${l.ai}${l.trang_thai === "loi" ? " hong" : ""}${ngoai ? " ngoai" : ""}`} style=${`left: ${x}px; width: ${w}px`}
    title=${chu} aria-label=${`${chu_dau(l)}: ${chu}`} onClick=${() => mo(l)}>
    ${cho_chu >= 64 && html`<span style=${ngoai ? `width: ${Math.min(cho_chu, 180)}px` : ""}><b>${ten(l)}</b><small>${phu}</small></span>`}</button>`;
});

const ten_viec = (tt, ma) => { const v = tt.viec.find((x) => x.ma === ma); return `#${ma}${v ? " " + v.tieu_de : ""}`; };
const mo_nhat_ky = (tt, mo_hop, ma) => mo_hop({ loai: "nhat_ky_viec", ma, tieu_de: `Việc ${ten_viec(tt, ma)}` });
const ten_luot = (tt, l) => l.viec ? ten_viec(tt, l.viec) : l.nguoi === "truong_nhom" ? "Điều phối" : "Trao đổi";
const ChuThich = ({ tt }) => html`<span class="chu-thich">${[...new Set([...tt.doi.map((t) => t.ai), ...tt.luot_ngay.map((l) => l.ai)])]
  .map((a) => html`<span key=${a}><i class=${a}></i>${tt.ten_ai[a] || a}</span>`)}</span>`;

// o_nguoi(t): ô bên trái của từng người; mo_the(id): mở thẻ đang chờ người dùng
export function DongGio({ tt, o_nguoi, mo_chat, mo_hop, mo_the, chon_trang }) {
  const { khung, rong, cuon } = dung_khung(), luot = tt.luot_ngay;
  const hep = rong < 800, cot = hep ? 210 : 276, o_sau = hep ? 120 : 150;  // khớp @container trong app.css
  // việc của từng người ở bên phải vạch hiện tại: đang đợi người dùng trước, chưa tới sau
  const sau = (t) => [
    ...tt.the.filter((x) => x.nguoi === t.id).map((x) => ({ cho: true, khoa: "t" + x.id, ten: ten_the(x), phu: "đợi bạn quyết", mo: () => mo_the(x.id) })),
    ...tt.viec.filter((v) => v.nguoi === t.id && v.trang_thai === "cho_lam").map((v) => ({ khoa: "v" + v.ma, ten: ten_viec(tt, v.ma), phu: v.chua_mo || "chưa tới", mo: () => mo_nhat_ky(tt, mo_hop, v.ma) }))];
  const ds_sau = tt.doi.map(sau), nhieu = Math.max(...ds_sau.map((x) => x.length));
  const rong_sau = nhieu ? o_sau + 8 + (nhieu > 1 ? 56 : 0) + 16 : 36;
  const truc = lap_truc(luot, rong - cot - rong_sau);
  return html`<section class="dong-gio" aria-label="Đội và dòng thời gian hôm nay">
    <div class="dau-gio"><h2>Đội hôm nay</h2>${!luot.length && html`<span>Chưa có lượt nào chạy hôm nay.</span>`}<${ChuThich} tt=${tt} /></div>
    <div class="cuon-gio" ref=${khung} style=${`--cot: ${cot}px; --o-sau: ${o_sau}px`} onScroll=${cuon}>
      <div class="bang-gio" style=${`width: ${cot + truc.x_nay + rong_sau}px`}>${truc.hang_gio}
        ${tt.doi.map((t, i) => html`<div class="hang-gio" key=${t.id}><div class="o-nguoi">${o_nguoi(t)}</div><div class="ray">${truc.ke}
          ${cac_thanh(truc, luot.filter((x) => x.nguoi === t.id), (l) => ten_luot(tt, l), (l) => l.viec ? mo_nhat_ky(tt, mo_hop, l.viec) : mo_chat(t.id), () => t.ten)}
          ${ds_sau[i].length > 0 && html`<div class="sau-nay" style=${`left: ${truc.x_nay + 12}px`}>
            ${ds_sau[i].slice(0, 1).map((s) => html`<button key=${s.khoa} class=${s.cho ? "cho-ban" : ""} title=${`${s.ten}, ${s.phu}`} onClick=${s.mo}><b>${s.ten}</b><small>${s.phu}</small></button>`)}
            ${ds_sau[i].length > 1 && html`<button class="con-nua" aria-label=${`${ten_nguoi(tt, t.id)} còn ${ds_sau[i].length - 1} việc nữa`} title="Xem các việc còn lại" onClick=${(ds_sau[i].slice(1).find((s) => s.cho) || { mo: () => chon_trang("bang_viec") }).mo}>+${ds_sau[i].length - 1}</button>`}</div>`}
        </div></div>`)}
      </div></div>
  </section>`;
}

const NGAY = (giay) => new Date(giay * 1000).toLocaleDateString("vi-VN", { day: "numeric", month: "numeric" });

export function GioGiaiDoan({ tt, mo_chat, mo_hop, mo_the }) {
  const { khung, rong, cuon } = dung_khung(), luot = tt.luot_ngay, [bam_mo, dat_bam_mo] = useState({});
  const gd = cac_giai_doan(tt), cot = rong < 900 ? 250 : 330, O_SAU = 176;
  const truc = lap_truc(luot, rong - cot - O_SAU - 24), { nay, x_cua, x_nay, ke } = truc;
  const sau = (lop, ten, phu, mo) => html`<div class="sau-nay" style=${`left: ${x_nay + 12}px`}><button class=${lop} title=${`${ten}, ${phu}`} onClick=${mo}><b>${ten}</b><small>${phu}</small></button></div>`;
  const ngoai_viec = luot.filter((l) => !l.viec);

  const hang_viec = (v) => {
    const { kieu, chu, the } = tinh_viec(tt, v), t = tt.doi.find((x) => x.id === v.nguoi), b = buoc_viec(tt, v), mo = () => mo_nhat_ky(tt, mo_hop, v.ma);
    return html`<div class=${"hang-gio viec " + kieu} key=${v.ma}><div class="o-nguoi"><button class="ten-hang" title=${`${v.tieu_de}\n${chu}`} onClick=${mo}>
        ${t && html`<${AnhVai} ...${t} />`}<span><b>${v.tieu_de}</b><small>#${v.ma} ${t ? t.ten : "Chưa giao"}${kieu === "xong" ? ", xong" : ""}</small></span></button></div>
      <div class="ray">${ke}${cac_thanh(truc, luot.filter((l) => l.viec === v.ma), (l) => ten_nguoi(tt, l.nguoi), mo, () => v.tieu_de)}
        ${the ? sau("cho-ban", ten_the(the), "bấm để quyết", () => mo_the(the.id)) : kieu === "ket" ? sau("ket", "Bị kẹt", "cần xử lý", mo)
          : b >= 0 ? sau("", `Bước ${b + 1}/4: ${BUOC[b]}`, b < 3 ? `còn ${3 - b} bước nữa` : "bước cuối", mo) : kieu !== "xong" && sau("", "Chưa tới", v.chua_mo || "đợi tới lượt", mo)}</div></div>`;
  };
  return html`<section class="dong-gio gd" aria-label="Các giai đoạn và dòng thời gian hôm nay">
    <div class="dau-gio"><h2>Tiến trình dự án</h2>${!luot.length && html`<span>Chưa có lượt nào chạy hôm nay.</span>`}<${ChuThich} tt=${tt} /></div>
    <div class="cuon-gio" ref=${khung} style=${`--cot: ${cot}px; --o-sau: ${O_SAU}px`} onScroll=${cuon}>
      <div class="bang-gio" style=${`width: ${cot + x_nay + O_SAU + 24}px`}>${truc.hang_gio}
        ${ngoai_viec.length > 0 && html`<div class="hang-gio viec"><div class="o-nguoi"><span class="ten-hang"><i class="so-gd">${BT.phong}</i><span><b>Trao đổi và điều phối</b><small>Lượt không thuộc việc nào</small></span></span></div>
          <div class="ray">${ke}${cac_thanh(truc, ngoai_viec, (l) => ten_nguoi(tt, l.nguoi), (l) => mo_chat(tt.doi.some((t) => t.id === l.nguoi) ? l.nguoi : "truong_nhom"), (l) => ten_luot(tt, l))}</div></div>`}
        ${gd.map((g, i) => {
          const mo = bam_mo[g.so] ?? (g.kieu === "lam" || (g.kieu === "xong" && i === gd.length - 1)), ma = new Set(g.viec.map((v) => v.ma)), ds = luot.filter((l) => ma.has(l.viec));
          const x1 = ds.length && x_cua(ds[0].bat_dau), x2 = ds.length && Math.max(...ds.map((l) => x_cua(l.ket_thuc || nay)));
          const chu = g.kieu === "xong" ? "Có: " + g.viec.map((v) => v.tieu_de).join(", ") : `Xong ${g.xong} trên ${g.viec.length} việc`;
          return html`<div class=${"hang-gio hang-gd " + g.kieu} key=${"gd" + g.so}><div class="o-nguoi"><button class="ten-hang" aria-expanded=${mo} disabled=${!g.viec.length} onClick=${() => dat_bam_mo({ ...bam_mo, [g.so]: !mo })}>
              <i class="so-gd">${g.kieu === "xong" ? BT.dau_tich : g.so || BT.gui}</i><span><b>${g.ten}</b><small>${phu_giai_doan(g)}</small></span>${g.viec.length > 0 && html`<i class="mui">${BT.mui}</i>`}</button></div>
            <div class="ray">${ke}${ds.length ? html`<span class="thanh-gd" title=${chu} style=${`left: ${x1}px; width: ${Math.max(8, x2 - x1)}px`}><i style=${`width: ${g.xong / g.viec.length * 100}%`}></i>${x2 - x1 > 90 && html`<b>${chu}</b>`}</span>`
              : g.kieu === "xong" && html`<span class="xong-truoc">Xong ${NGAY(Math.max(...g.viec.map((v) => v.luc_cap_nhat)))}. ${chu}</span>`}
              ${g.kieu === "cho" && html`<div class="sau-nay" style=${`left: ${x_nay + 12}px`}><span>${g.viec.length ? "Mở khi giai đoạn trước xong" : "Trưởng nhóm chia khi tới đây"}</span></div>`}</div></div>
            ${mo && g.viec.map(hang_viec)}`;
        })}
      </div>
      ${!gd.length && html`<p class="trong-so-do">Chưa có việc nào. Nhắn Trưởng nhóm mô tả việc bạn muốn làm, các giai đoạn sẽ hiện ở đây.</p>`}</div>
  </section>`;
}
