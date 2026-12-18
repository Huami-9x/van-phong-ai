// Dòng thời gian trong ngày: mỗi người một hàng, thanh là giờ chạy thật (tt.luot_ngay), bên phải vạch hiện tại là việc chưa tới.
import { html, useEffect, useRef, useState } from "../thu-vien/preact-htm.module.js";
import { ten_the } from "./the.js";
import { gio, ten_nguoi } from "./tien-ich.js";

const PHUT_HEP = 3;  // ít nhất 3px một phút, dài quá thì cuộn ngang
const KET = { loi: "lỗi", dung: "đã dừng", mat: "dở khi tắt app" };
const dai = (giay) => {
  const p = Math.round(giay / 60), g = Math.floor(p / 60);
  return !p ? "dưới 1 phút" : [g && `${g} giờ`, p % 60 && `${p % 60} phút`].filter(Boolean).join(" ");
};

// o_nguoi(t): ô bên trái của từng người; mo_the(id): mở thẻ đang chờ người dùng; lon: bố cục Dòng thời gian, chiếm hết trang và có đường nối
export function DongGio({ tt, o_nguoi, lon, mo_chat, mo_hop, mo_the, chon_trang }) {
  const khung = useRef(null), bam = useRef(true);
  const [rong, dat_rong] = useState(0), [, dem] = useState(0);
  useEffect(() => {
    const xem = new ResizeObserver(() => dat_rong(khung.current.clientWidth));
    xem.observe(khung.current);
    const h = setInterval(() => dem((n) => n + 1), 30000);  // vạch hiện tại và thanh đang chạy dài dần
    return () => { xem.disconnect(); clearInterval(h); };
  }, []);
  useEffect(() => { if (bam.current) khung.current.scrollLeft = khung.current.scrollWidth; });  // bám giờ hiện tại, trừ khi người dùng đã kéo về trước

  const hep = rong < 800, cot = hep ? 210 : 276, o_sau = hep ? 120 : lon ? 180 : 150, so_sau = lon && !hep ? 2 : 1;  // khớp @container trong app.css
  const nay = Date.now() / 1000, luot = tt.luot_ngay;
  const ten_viec = (ma) => { const v = tt.viec.find((x) => x.ma === ma); return `#${ma}${v ? " " + v.tieu_de : ""}`; };
  // việc của từng người ở bên phải vạch hiện tại: đang đợi người dùng trước, chưa tới sau
  const sau = (t) => [
    ...tt.the.filter((x) => x.nguoi === t.id).map((x) => ({ cho: true, khoa: "t" + x.id, ten: ten_the(x), phu: "đợi bạn quyết", mo: () => mo_the(x.id) })),
    ...tt.viec.filter((v) => v.nguoi === t.id && v.trang_thai === "cho_lam").map((v) => ({ khoa: "v" + v.ma, ten: ten_viec(v.ma), phu: v.chua_mo || "chưa tới",
      mo: () => mo_hop({ loai: "nhat_ky_viec", ma: v.ma, tieu_de: `Việc ${ten_viec(v.ma)}` }) }))];
  const ds_sau = tt.doi.map(sau), nhieu = Math.max(...ds_sau.map((x) => x.length));
  const rong_sau = nhieu ? Math.min(nhieu, so_sau) * (o_sau + 8) + (nhieu > so_sau ? 56 : 0) + 16 : 36;

  const dau = Math.min(nay - 3600, ...luot.map((x) => x.bat_dau - 300)), phut = (nay - dau) / 60;
  const ti_le = Math.max(PHUT_HEP, (rong - cot - rong_sau) / phut);
  const x_cua = (luc) => (luc - dau) / 60 * ti_le, x_nay = x_cua(nay);
  const buoc = [5, 10, 15, 30, 60].find((b) => b * ti_le >= 84) || 60;
  const lech = new Date().getTimezoneOffset() * 60, moc = [];  // mốc tròn theo giờ máy
  for (let m = Math.ceil((dau - lech) / (buoc * 60)) * buoc * 60 + lech; x_cua(m) < x_nay - 48; m += buoc * 60) if (x_cua(m) > 18) moc.push(m);

  const thanh = (t) => {
    const ds = luot.filter((x) => x.nguoi === t.id);
    return ds.map((l, i) => {
      const x = x_cua(l.bat_dau), w = Math.max(6, x_cua(l.ket_thuc || nay) - x), toi = i + 1 < ds.length ? x_cua(ds[i + 1].bat_dau) : x_nay;
      const ten = l.viec ? ten_viec(l.viec) : t.la_truong_nhom ? "Điều phối" : "Trao đổi";
      const phu = l.ket_thuc ? [dai(l.ket_thuc - l.bat_dau), KET[l.trang_thai]].filter(Boolean).join(", ") : "đang làm";
      const chu = `${ten}, ${gio(l.bat_dau)} đến ${l.ket_thuc ? gio(l.ket_thuc) : "bây giờ"}, ${phu}`;
      const ngoai = w < 76;  // thanh ngắn thì chữ nằm ngay sau thanh, nếu còn chỗ
      const cho_chu = ngoai ? toi - x - w - 10 : w;
      return html`<button key=${l.bat_dau} class=${`thanh-gio ${l.ai}${l.trang_thai === "loi" ? " hong" : ""}${ngoai ? " ngoai" : ""}`} style=${`left: ${x}px; width: ${w}px`}
        title=${chu} aria-label=${`${t.ten}: ${chu}`} onClick=${() => l.viec ? mo_hop({ loai: "nhat_ky_viec", ma: l.viec, tieu_de: `Việc ${ten}` }) : mo_chat(t.id)}>
        ${cho_chu >= 64 && html`<span style=${ngoai ? `width: ${Math.min(cho_chu, 180)}px` : ""}><b>${ten}</b><small>${phu}</small></span>`}</button>`;
    });
  };

  // Đường nối: từ lúc xong việc phải đợi tới lúc việc sau bắt đầu (hoặc ô "chưa tới" của nó). y tính theo phần trăm, mọi hàng cao bằng nhau.
  const noi = !lon ? [] : tt.viec.flatMap((v) => (v.bi_chan_boi || []).map((ma) => {
    const truoc = tt.viec.find((x) => x.ma === ma), i = tt.doi.findIndex((t) => t.id === (truoc || {}).nguoi), j = tt.doi.findIndex((t) => t.id === v.nguoi);
    if (i < 0 || j < 0 || i === j) return null;
    const dau_sau = luot.find((l) => l.viec === v.ma && l.nguoi === v.nguoi), o = ds_sau[j].slice(0, so_sau).findIndex((s) => s.khoa === "v" + v.ma);
    if (!dau_sau && o < 0) return null;
    const cuoi_truoc = luot.findLast((l) => l.viec === ma && l.nguoi === truoc.nguoi && (!dau_sau || (l.ket_thuc || nay) <= dau_sau.bat_dau));
    if (!cuoi_truoc) return null;
    const x1 = x_cua(cuoi_truoc.ket_thuc || nay), x2 = dau_sau ? x_cua(dau_sau.bat_dau) : x_nay + 12 + o * (o_sau + 8);
    const y = (k) => k / tt.doi.length * 100, mep = y(i < j ? i + 1 : i), re = Math.min(x1 + 3, (x1 + x2) / 2);
    return html`<path key=${ma + "-" + v.ma} class=${dau_sau ? "" : "cho"} d=${`M${x1} ${y(i + .5)}H${re}V${mep}H${Math.max(re, x2 - 4)}V${y(j + .5)}H${x2}`} />`;
  }));

  const hang_ai = [...new Set([...tt.doi.map((t) => t.ai), ...luot.map((l) => l.ai)])];
  return html`<section class=${"dong-gio" + (lon ? " lon" : "")} aria-label="Đội và dòng thời gian hôm nay">
    <div class="dau-gio"><h2>Đội hôm nay</h2>${!luot.length && html`<span>Chưa có lượt nào chạy hôm nay.</span>`}
      <span class="chu-thich">${hang_ai.map((a) => html`<span key=${a}><i class=${a}></i>${tt.ten_ai[a] || a}</span>`)}</span></div>
    <div class="cuon-gio" ref=${khung} style=${`--cot: ${cot}px; --o-sau: ${o_sau}px; --so-nguoi: ${tt.doi.length}`} onScroll=${(e) => { const o = e.target; bam.current = o.scrollWidth - o.clientWidth - o.scrollLeft < 8; }}>
      <div class="bang-gio" style=${`width: ${cot + x_nay + rong_sau}px`}>
        <div class="hang-gio truc" aria-hidden="true"><div class="o-nguoi"></div><div class="ray">
          ${moc.map((m) => html`<span key=${m} style=${`left: ${x_cua(m)}px`}>${gio(m)}</span>`)}<b style=${`left: ${x_nay}px`}>${gio(nay)}</b></div></div>
        <div class="cac-hang">
        ${tt.doi.map((t, i) => html`<div class="hang-gio" key=${t.id}><div class="o-nguoi">${o_nguoi(t)}</div><div class="ray">
          ${moc.map((m) => html`<i key=${m} class="ke" style=${`left: ${x_cua(m)}px`}></i>`)}<i class="ke nay" style=${`left: ${x_nay}px`}></i>
          ${thanh(t)}
          ${ds_sau[i].length > 0 && html`<div class="sau-nay" style=${`left: ${x_nay + 12}px`}>
            ${ds_sau[i].slice(0, so_sau).map((s) => html`<button key=${s.khoa} class=${s.cho ? "cho-ban" : ""} title=${`${s.ten}, ${s.phu}`} onClick=${s.mo}><b>${s.ten}</b><small>${s.phu}</small></button>`)}
            ${ds_sau[i].length > so_sau && html`<button class="con-nua" aria-label=${`${ten_nguoi(tt, t.id)} còn ${ds_sau[i].length - so_sau} việc nữa`} title="Xem các việc còn lại" onClick=${(ds_sau[i].slice(so_sau).find((s) => s.cho) || { mo: () => chon_trang("bang_viec") }).mo}>+${ds_sau[i].length - so_sau}</button>`}</div>`}
        </div></div>`)}
        ${noi.length > 0 && html`<svg class="duong-noi" aria-hidden="true" viewBox=${`0 0 ${x_nay + rong_sau} 100`} preserveAspectRatio="none" style=${`width: ${x_nay + rong_sau}px`}>${noi}</svg>`}</div>
      </div></div>
  </section>`;
}
