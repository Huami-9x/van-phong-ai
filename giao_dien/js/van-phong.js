// Trang chính (mẫu G): thẻ cần bạn quyết, bàn của từng người. Phòng chung nằm ở cột phải (popup.js).
import { html, useEffect, useRef, useState } from "../thu-vien/preact-htm.module.js";
import { ANH_CEO, Chibi, duong_anh } from "./chibi.js";
import { DongGio, GioGiaiDoan } from "./dong-gio.js";
import { cac_giai_doan, KeHoach, SoDoViec, tinh_viec, viec_ke_hoach } from "./so-do-viec.js";
import { KhoiQuyet, the_gap } from "./the.js";
import { AnhTin, BT, chu_con, chu_dep, chu_tat, con_bao_lau, con_lai, dang_lam, gio, gon, ngay_gio, muc_con, muc_dung, nhip, ten_cua_so, ten_nguoi } from "./tien-ich.js";

export function Avatar({ t, nho, vong }) {
  return html`<span class=${`av ${t.ai}${nho ? " nho-av" : ""}`} aria-hidden="true"><${Chibi} ...${t} />
    ${vong || html`<span class=${"cham " + t.luot.muc} title=${t.luot.chu}></span>`}
    ${t.chua_doc > 0 && html`<span class="dem">${t.chua_doc}</span>`}</span>`;
}

const nhan_han_muc = (t) => `Hạn mức của ${t.ten}: ` + (t.luot.cua_so.map((c) =>
  `lượt ${c.ten} ${c.dung == null ? "đã tới giờ mở lại, chưa có số mới" : `còn ${con_lai(c)}%`}`).join(", ") || t.luot.chu);

// Vòng đầy là còn nguyên lượt, dùng tới đâu rút tới đó.
const cung = (c, r) => html`<g class=${muc_con(con_lai(c))}><circle cx="25" cy="25" r=${r} /><circle class="day" cx="25" cy="25" r=${r}
  pathLength="100" stroke-dasharray=${`${con_lai(c) || 0} 100`} /></g>`;
const Vong = ({ c }) => html`<svg class="vong" viewBox="0 0 50 50">${cung(c, 23)}</svg>`;

// "◎ 95% / 43%": lượt 5 giờ (vòng ngoài) / lượt tuần (vòng trong). Codex miễn phí chỉ có một số.
export function SoHanMuc({ tt, t, mo_hop, lenh, id }) {
  const ds = t.luot.cua_so.slice(0, 2);
  return html`${ds.length > 0 && html`<button class="so-han-muc" popovertarget=${id} aria-label=${nhan_han_muc(t)} title=${nhan_han_muc(t)}>
      <svg class="vong-doi" viewBox="0 0 50 50" aria-hidden="true">${ds.map((c, i) => cung(c, i ? 11 : 21))}</svg>
      ${ds.map((c, i) => html`${i > 0 && html`<i>/</i>`}<b class=${muc_con(con_lai(c))}>${chu_con(c)}</b>`)}</button>`}
    <${BangHanMuc} tt=${tt} t=${t} mo_hop=${mo_hop} lenh=${lenh} id=${id} />`;
}

// Dòng mờ "Đang … 6 giây ›", bấm thì xổ ra các bước. Hết lượt thì còn nút xem lại (chỉ ở khung chat).
export function DongLam({ tt, t, ten }) {
  const [mo, dat_mo] = useState(false), [, dem] = useState(0);
  const ds = useRef(null);
  const l = dang_lam(tt, t);
  useEffect(() => {
    if (!t.dang_chay) return;
    const h = setInterval(() => dem((x) => x + 1), 1000);
    return () => clearInterval(h);
  }, [t.dang_chay]);
  useEffect(() => { if (ds.current) ds.current.scrollTop = ds.current.scrollHeight; }, [mo, l.buoc.length]);
  if (!t.dang_chay && !l.buoc.length) return null;
  const giay = Math.max(0, Math.floor(Date.now() / 1000 - l.luc));
  return html`<div class=${"dong-lam" + (t.dang_chay ? " dang-chay" : "")}>
    <button aria-expanded=${mo} onClick=${() => dat_mo(!mo)}>
      ${t.dang_chay ? html`<i class="nhay"></i><span>${ten && html`<b>${t.ten}</b> · `}${l.chu}</span><small>${giay < 60 ? `${giay} giây` : `${Math.floor(giay / 60)} phút ${giay % 60} giây`}</small>`
        : html`<span>Xem ${l.buoc.length} bước gần đây</span>`}<i class="mui">${BT.mui}</i></button>
    ${mo && html`<ul class="hoat-dong" ref=${ds}>${t.dang_chay && ten && !t.la_truong_nhom && html`<li>Việc ${t.viec_hien_tai}</li>`}
      ${l.buoc.map((h, i) => html`<li key=${i} class=${h.loai}><span class="gio">${gio(h.luc)}</span>${h.chu}</li>`)}
      ${!l.buoc.length && html`<li>Chưa dùng công cụ nào, đang đọc tin và suy nghĩ.</li>`}</ul>`}</div>`;
}

// Bảng hạn mức ngắn, mở bằng cách bấm avatar hoặc số %. Chi tiết và ngữ cảnh nằm trong HopHanMuc.
function BangHanMuc({ tt, t, mo_hop, lenh, id }) {
  const [hoi, dat_hoi] = useState(false);
  const lam_moi = async () => { dat_hoi(true); await lenh("xem_han_muc", { ma: t.ma }); dat_hoi(false); };
  return html`<div id=${id} popover="auto" class="bang-han-muc" role="dialog" aria-label=${"Hạn mức của " + t.ten} title="">
      <div class="hang dau"><span>Hạn mức tài khoản${t.luot.luc > 0 ? " · lúc " + ngay_gio(t.luot.luc) : ""}</span>
        <button class=${"nut-bieu-tuong" + (hoi ? " dang-hoi" : "")} disabled=${hoi} onClick=${lam_moi} aria-label="Hỏi lại số mới" title="Hỏi lại số mới, không tốn lượt">${BT.lam_moi}</button></div>
      ${t.nhom_luot.map((n) => html`<section key=${n.ten}><h4 class=${n.dang_dung ? "dang-dung" : ""} title=${n.dang_dung ? "Người này đang dùng hạn mức này" : ""}>${n.ten}</h4>
        ${n.cua_so.map((c) => html`<${DongHanMuc} key=${c.ten} c=${c} />`)}
        ${!n.cua_so.length && html`<p>${n.dang_dung ? t.luot.chu : "Chưa có số liệu"}</p>`}</section>`)}
      ${t.ngu_canh > 0 && html`<section><h4>Ngữ cảnh</h4><div class="dong-muc">
        <span class="hang"><span class="ten">Đã dùng ${Math.round(t.ngu_canh / t.nguong * 100)}%</span><b>${gon(t.ngu_canh)} / ${gon(t.nguong)} token</b></span>
        <span class="vach"><span class=${"thanh-muc " + muc_dung(t.ngu_canh / t.nguong * 100)}><i style=${`width: ${Math.min(100, t.ngu_canh / t.nguong * 100)}%`}></i></span></span></div></section>`}
      <button class="hang chan" popovertarget=${id} popovertargetaction="hide" onClick=${() => mo_hop({ loai: "han_muc", ma: t.ma })}>Xem chi tiết và ngữ cảnh <i class="mui">${BT.mui}</i></button>
    </div>`;
}

export function DongHanMuc({ c }) {
  const n = nhip(c), con = con_lai(c);
  return html`<div class="dong-muc">
    <span class="hang"><span class="ten">${ten_cua_so(c.ten)}</span><span title=${c.gio ? "Mở lại lúc " + c.gio : ""}>${con == null ? "Đã tới giờ mở lại" : c.mo_lai ? "Mở lại sau " + con_bao_lau(c.mo_lai) : ""}</span><b>${chu_con(c)}</b></span>
    <span class="vach"><span class=${"thanh-muc " + muc_con(con)}><i style=${`width: ${con || 0}%`}></i></span>
      ${n && n.ngay && html`<i class="moc" style=${`left: ${n.moc}%`} title=${`Dùng đều mỗi ngày thì giờ này còn ${Math.round(n.moc)}%`}></i>`}</span>
    ${n && n.ngay && html`<span class="hang phu"><span>${n.ngay}</span><span class=${n.lech < 0 ? "vuot" : ""}>${n.lech < 0 ? `Vượt ${-n.lech}%` : n.lech ? `Dư ${n.lech}%` : "Đúng nhịp"}</span></span>
      <span class="hang phu"><span>${n.deu}</span><span>${n.doan}</span></span>`}</div>`;
}

// o_day: bàn ở dãy đáy trang, hạn mức là một thanh dài
function Ban({ tt, t, mo, mo_chat, lenh, mo_hop, o_day }) {
  const st = tt.trang_thai_ten[t.trang_thai] || { ten: t.trang_thai, mau: "xam" };
  const phu = `${tt.ten_ai[t.ai] || t.ai}${t.ai_goc ? ` (tạm thay ${tt.ten_ai[t.ai_goc]})` : ""} · ${t.vai || "chưa có vai"}` + (t.thu_muc ? ` · ${t.thu_muc}` : "");
  // vòng quanh avatar: lượt 5 giờ (Codex miễn phí chỉ có lượt 30 ngày)
  const dl = dang_lam(tt, t), lam = t.dang_chay ? (dl.da && dl.da + " · ") + dl.chu : t.trang_thai === "ranh" ? phu : t.viec_hien_tai;
  const id = "han-muc-" + t.id, id_doi = "doi-ai-" + t.id;
  const doi_duoc = t.doi_sang.length > 0 && !tt.the.some((x) => x.loai === "het_luot" && x.nguoi === t.ma);
  return html`<div class=${"ban" + (t.dang_chay ? " vien-sang" : "") + (t.la_truong_nhom ? " truong-nhom" : "") + (mo ? " dang-mo" : "") + (o_day ? " " + t.ai + (tt.the.some((x) => x.nguoi === t.id) ? " doi-ban" : "") : "")}
    title=${`${t.ten} · ${phu}\n${t.viec_hien_tai}${t.dang_chay ? "\n" + lam : ""}\n${nhan_han_muc(t)}${t.dem_nguoi ? "\nBộ nhớ đệm đã nguội, lượt này tốn hơn: " + t.dem_nguoi : ""}`}>
    <button class="nut-av" popovertarget=${id} aria-label=${nhan_han_muc(t)}>
      <${Avatar} t=${t} vong=${html`<${Vong} c=${t.luot.cua_so[0]} />`} /></button>
    <button class="mo" aria-pressed=${mo} aria-label=${`Mở chat với ${t.ten}. ${st.ten}. ${t.viec_hien_tai}` + (t.chua_doc ? `. ${t.chua_doc} tin chưa đọc` : "")}
      onClick=${() => mo_chat(t.id)}>
      <b>${t.ten}</b>
      <span class="dong-2"><span class=${"nhan-nho " + st.mau}>${st.ten}</span><span>${lam}</span></span>
    </button>
    ${!o_day && html`<${SoHanMuc} tt=${tt} t=${t} mo_hop=${mo_hop} lenh=${lenh} id=${id} />`}
    ${doi_duoc && html`<button class="nut-bieu-tuong" popovertarget=${id_doi} aria-label=${"Đổi AI cho " + t.ten} title="Đổi AI">${BT.doi}</button>
      <div id=${id_doi} popover="auto" class="bang-han-muc bang-doi" role="dialog" aria-label=${"Đổi AI cho " + t.ten} title="">
        ${t.doi_sang.map((a) => html`<button key=${a} class="nut nho" popovertarget=${id_doi} popovertargetaction="hide"
          onClick=${() => lenh("doi_nhanh", { ma: t.ma, ai: a })}>${a === t.ai_goc ? "Về" : "Đổi sang"} ${tt.ten_ai[a]}</button>`)}
        <p>Phiên mới đọc bản bàn giao rồi làm tiếp.</p></div>`}
    ${o_day && html`<button class="con-luot" popovertarget=${id} aria-label=${nhan_han_muc(t)}>${t.luot.cua_so.length ? html`
        <span class="thanh-muc"><i style=${`width: ${con_lai(t.luot.cua_so[0]) || 0}%`}></i></span><span>${tt.ten_ai[t.ai] || t.ai} còn ${chu_con(t.luot.cua_so[0])}</span>`
        : html`<span>${tt.ten_ai[t.ai] || t.ai}: ${t.luot.chu}</span>`}</button>
      <${BangHanMuc} tt=${tt} t=${t} mo_hop=${mo_hop} lenh=${lenh} id=${id} />`}
  </div>`;
}

const LOC = [
  { id: "tat_ca", ten: "Tất cả tin" }, { id: "truong_nhom", ten: "Trưởng nhóm" }, { id: "nhan_vien", ten: "Nhân viên" },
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

const cung_ngay = (a, b) => new Date(a * 1000).toDateString() === new Date(b * 1000).toDateString();
function ten_ngay(luc) {
  const nay = Date.now() / 1000, d = new Date(luc * 1000);
  return cung_ngay(luc, nay) ? "Hôm nay" : cung_ngay(luc, nay - 86400) ? "Hôm qua" : `${d.getDate()}/${d.getMonth() + 1}/${d.getFullYear()}`;
}

// truoc: tin ngay phía trên. Cùng người, cùng việc, cách dưới 5 phút thì không lặp lại tên.
function DongTin({ tt, t, truoc }) {
  const ngay = (!truoc || !cung_ngay(truoc.luc, t.luc)) && html`<div class="moc-ngay">${ten_ngay(t.luc)}</div>`;
  const ma = t.ma_viec ? html`<span class="ma-viec">#${t.ma_viec}</span> ` : "";
  if (t.nguoi === "he_thong" || ["he_thong", "nhat_ky"].includes(t.loai))
    return html`${ngay}<div class="dong-tin he-thong"><span class="noi">${ma}${chu_dep(t.noi_dung)}</span><span class="gio">${gio(t.luc)}</span></div>`;
  const tiep = !ngay && ["nguoi", "den", "loai", "ma_viec"].every((k) => truoc[k] === t[k]) && t.luc - truoc.luc < 300;
  const ten = ten_nguoi(tt, t.nguoi), tv = tt.doi.find((x) => x.id === t.nguoi);
  return html`${ngay}<div class=${"dong-tin" + (tiep ? " tiep" : "")}>
    ${tiep ? html`<span class="cho-av"></span>` : html`<span class=${"av nho-av " + (tv ? tv.ai : "")} aria-hidden="true">${tv ? html`<${Chibi} ...${tv} />` : t.nguoi === "nguoi_dung" ? html`<img class="chibi" src=${duong_anh(ANH_CEO)} alt="" />` : chu_tat(ten)}</span>`}
    <div class="noi">
      ${!tiep && html`<div class="dau-tin"><b>${ten}</b>${NHAN_LOAI[t.loai] && html`<span class=${"nhan-nho " + MAU_LOAI[t.loai]}>${NHAN_LOAI[t.loai]}</span>`}
        ${ma}${t.den && html`<span>→ ${ten_nguoi(tt, t.den)}</span>`}<span class="gio">${gio(t.luc)}</span></div>`}
      <div class="chu-tin">${chu_dep(t.noi_dung)}</div><${AnhTin} m=${t} />
    </div>
  </div>`;
}

// Thanh tiến độ ở đầu trang: vàng dưới nửa, xanh dương từ nửa trở lên, xanh lá khi xong hết, đỏ khi có việc kẹt.
// vach: mỗi việc một vạch màu thay cho thanh phần trăm, khi kế hoạch không quá dài
function TienDo({ tt, mo, vach, gd }) {
  const td = tt.tien_do;
  const tong = td.xong + td.mo + td.chua_giao;
  if (!tong) return html`<button class="nut nho" onClick=${mo} title="Mở Bảng việc">Chưa có việc</button>`;
  const pt = Math.floor(td.xong / tong * 100), so_gd = gd ? cac_giai_doan(tt).filter((g) => g.so) : [];
  const mau = td.ket ? "do" : pt === 100 ? "xanh" : pt >= 50 ? "xanh-duong" : "vang";
  const chu = [`${td.xong} việc xong`, td.mo && `${td.mo} việc đang mở`, td.chua_giao && `${td.chua_giao} bước trong kế hoạch chưa giao`, td.ket && "có việc bị kẹt"].filter(Boolean).join(", ");
  return html`<button class="nut nho tien-do" onClick=${mo} title=${`${chu}. Bấm để mở Bảng việc`} aria-label=${`Tiến độ ${pt}%: ${chu}. Mở Bảng việc`}>
    ${so_gd.length > 1 && html`<b>Giai đoạn ${Math.min(so_gd.length, so_gd.filter((g) => g.kieu === "xong").length + 1)}/${so_gd.length}</b>`}<span>Xong ${td.xong}/${tong}</span>${vach && tong <= 14
      ? html`<span class="vach-viec">${viec_ke_hoach(tt).map((v) => html`<i key=${v.ma} class=${tinh_viec(tt, v).kieu}></i>`)}${Array.from({ length: td.chua_giao }, () => html`<i></i>`)}</span>`
      : html`<span class=${"thanh-muc " + mau}><i style=${`width: ${pt}%`}></i></span><b>${pt}%</b>`}</button>`;
}

// cuoi: phần đặt ngay dưới tin mới nhất (khối việc cần quyết ở bố cục cổ điển)
export function PhongChung({ tt, lenh, them_tin_cu, cuoi }) {
  const [het_o, dat_het_o] = useState(0);  // mã tin cũ nhất khi máy chủ đã hết tin cũ hơn
  // Phần giữa luôn bám tin mới nhất, trừ khi người dùng đã cuộn lên đọc tin cũ.
  const cuon = useRef(null), trong = useRef(null);
  const bam = useRef(true), giu = useRef(null);  // giu: khoảng cách tới đáy cần giữ nguyên khi nạp thêm tin cũ
  const vi_tri = useRef(0);
  const [xa, dat_xa] = useState(false);
  const xuong_day = () => { bam.current = true; cuon.current.scrollTop = cuon.current.scrollHeight; };
  useEffect(() => {
    const xem = new ResizeObserver(() => {
      if (giu.current !== null) { cuon.current.scrollTop = cuon.current.scrollHeight - giu.current; giu.current = null; }
      else if (bam.current) xuong_day();
    });
    xem.observe(cuon.current); xem.observe(trong.current);
    return () => xem.disconnect();
  }, []);
  const khi_cuon = () => {
    const o = cuon.current, cach = o.scrollHeight - o.scrollTop - o.clientHeight;
    // chỉ thôi bám khi người dùng kéo lên; nội dung dài ra cũng làm xa đáy nhưng không tính
    if (cach < 40) bam.current = true; else if (o.scrollTop < vi_tri.current) bam.current = false;
    vi_tri.current = o.scrollTop; dat_xa(cach > 200);
  };
  const [loc, dat_loc] = useState("tat_ca");
  const [so_hien, dat_so_hien] = useState(120);
  const tin = tt.tin.filter((t) => hop_loc(t, loc));
  const dau = tt.tin.length ? tt.tin[0].id : 0;
  const con_cu = tt.tin.length >= 200 && dau !== het_o;
  const hien = tin.slice(-so_hien);
  const xem_cu = async () => {
    const cach_day = () => cuon.current.scrollHeight - cuon.current.scrollTop;
    if (con_cu && tin.length <= so_hien + 200) {
      const kq = await lenh("tin_cu", { truoc: dau });
      if (!kq.ok) return;
      giu.current = cach_day();
      if (kq.tin.length) them_tin_cu(kq.tin); else dat_het_o(dau);
    } else giu.current = cach_day();
    dat_so_hien(so_hien + 200);
  };
  return html`<section class="phong-chung" aria-label="Phòng chung">
    <div class="loc-tin"><select class="o-chu" aria-label="Lọc tin" value=${loc} onChange=${(e) => { dat_loc(e.target.value); bam.current = true; }}>
      ${LOC.map((l) => html`<option key=${l.id} value=${l.id}>${l.ten}</option>`)}</select></div>
    <div class="cuon" ref=${cuon} onScroll=${khi_cuon} tabindex="0" role="region" aria-label="Tin của cả phòng"><div class="cot-tin" ref=${trong}>
      ${(tin.length > so_hien || con_cu) && html`<button class="nut trong nho" onClick=${xem_cu}>Xem tin cũ hơn</button>`}
      ${hien.map((t, i) => html`<${DongTin} key=${t.id} tt=${tt} t=${t} truoc=${hien[i - 1]} />`)}
      ${!tin.length && html`<div class="trong-rong">${loc === "tat_ca" ? cuoi ? "Chưa có tin nào. Bấm vào Trưởng nhóm ở hàng dưới rồi mô tả việc bạn muốn làm." : "Chưa có tin nào. Nhắn cho Trưởng nhóm ở tab Chat việc bạn muốn làm." : "Không có tin nào thuộc nhóm này."}</div>`}
      ${tt.doi.filter((t) => t.dang_chay).map((t) => html`<${DongLam} key=${"lam-" + t.id} tt=${tt} t=${t} ten=${true} />`)}
      ${cuoi}
    </div></div>
    ${xa && html`<button class="nut nho ve-day" onClick=${xuong_day}>${BT.xuong} Mới nhất</button>`}
  </section>`;
}

// Đáy bố cục Dòng thời gian và Sơ đồ việc: trưởng nhóm đang nói gì và ô nhắn nhanh. Cột chat mở thì ẩn đi nhưng giữ chữ đang gõ.
// an: cột chat đang mở nên khỏi ô nhắn nhanh; children: cả đội, bấm vào ai thì mở chat với người đó
function NhanNhanh({ tt, an, lenh, children }) {
  const [chu, dat_chu] = useState("");
  const t = tt.doi.find((x) => x.la_truong_nhom);
  const gui = async (e) => {
    e.preventDefault();
    if (!chu.trim()) return;
    dat_chu("");
    if (!(await lenh("gui_tin", { den: t.id, noi_dung: chu, chi_hoi: false, anh: [] })).ok) dat_chu((c) => c || chu);
  };
  return html`<footer class="nhan-nhanh">
    <div class="dai-doi" role="group" aria-label="Đội">${children}</div>
    <form class="o-nhap" hidden=${an} onSubmit=${gui}><label class="an-chu" for="nhan-nhanh">Nhắn ${t.ten}</label>
      <textarea id="nhan-nhanh" rows="1" title="Enter gửi, Shift+Enter xuống dòng" placeholder=${`Nhắn ${t.ten} việc cần làm…`} value=${chu} onInput=${(e) => dat_chu(e.target.value)}
        onKeyDown=${(e) => { if (e.key === "Enter" && !e.shiftKey) gui(e); }}></textarea>
      <button class="nut chinh" type="submit" aria-label="Gửi">${BT.gui}</button></form>
  </footer>`;
}

// bo_cuc: van_phong | co_dien | tro_chuyen | dong_gio | so_do, chọn trong Cài đặt (màn hẹp luôn là van_phong).
// Dòng thời gian và Sơ đồ việc (rong_gio): khối việc cần quyết đóng sẵn, bấm ô vàng hoặc nút ở đầu trang mới mở; AI xin quyền thì tự mở.
// Trò chuyện: chat ở giữa vẫn là CotPhai (popup.js), trang này chỉ vẽ đầu trang, danh sách người và kế hoạch; app.css xếp vào lưới.
const TU_DUYET = [["Tắt", "Hỏi bạn trước khi chạy lệnh và trước khi đưa việc vào dự án chính.", BT.tai_khoan],
  ["Bật", "Lệnh trong dự án chạy luôn, việc đã rà soát tự vào dự án chính. Việc nguy hiểm vẫn hỏi bạn.", BT.dau_tich],
  ["Trợ lý", "Như mức Bật. Thêm: bạn không thao tác trong app 1 phút thì Trợ lý đọc thẻ rồi quyết thay.", BT.tro_ly]];

function NutTuDuyet({ muc, lenh }) {
  return html`<button class=${"nut-tu-duyet muc-" + muc} popovertarget="chon-tu-duyet" aria-label=${"Tự duyệt: " + TU_DUYET[muc][0]} title=${TU_DUYET[muc][1]}>
      <i class="o-muc">${TU_DUYET[muc][2]}</i><span class="an-hep">Tự duyệt:</span> ${TU_DUYET[muc][0]}<i class="mui">${BT.mui}</i></button>
    <div id="chon-tu-duyet" popover="auto" class="bang-han-muc bang-tu-duyet" role="group" aria-label="Tự duyệt">
      ${TU_DUYET.map(([ten, mo_ta, hinh], i) => html`<button key=${i} class=${"muc-" + i} aria-pressed=${i === muc} popovertarget="chon-tu-duyet" popovertargetaction="hide"
        onClick=${() => i !== muc && lenh("du_an_cai_dat", { tu_duyet: i })}><i class="o-muc">${hinh}</i><span><b>${ten}</b><small>${mo_ta}</small></span></button>`)}
      <p>Mức nào cũng chờ bạn: sửa tệp hệ thống, gửi dữ liệu ra ngoài, thanh toán, mật khẩu, đổi cài đặt Windows. Mức Trợ lý còn khóa cả tải và cài phần mềm.</p>
    </div>`;
}

export function VanPhong({ tt, dang_chat, mo_chat, mo_phong, o_phong, mo_cot, bo_cuc, lenh, mo_hop, chon_trang, them_tin_cu }) {
  const so_do = bo_cuc === "so_do", co_dien = bo_cuc === "co_dien", tro_chuyen = bo_cuc === "tro_chuyen", rong_gio = so_do || bo_cuc === "dong_gio";
  const cuon = useRef(null), khoi = useRef(null), the_dang = useRef(null), [mo_khoi, dat_mo_khoi] = useState(false), [, ve_lai] = useState(0);
  const len_dau = () => {
    if (co_dien) return khoi.current.scrollIntoView({ block: "start" });
    cuon.current.scrollTop = 0; dat_mo_khoi(true);
  };
  const mo_the = (id) => { the_dang.current = id; ve_lai((n) => n + 1); len_dau(); };
  useEffect(() => { if (!tt.the.length) dat_mo_khoi(false); }, [tt.the.length]);
  const gap = the_gap(tt);
  useEffect(() => { if (rong_gio && gap) len_dau(); }, [gap && gap.id, rong_gio]);  // xin quyền thì khối tự mở, không đợi bấm
  const da = tt.du_an;
  const can_quyet = tt.the.length;
  const dang_chay = tt.doi.some((t) => t.dang_chay);
  const ban = (o_day) => (t) => html`<${Ban} key=${t.id} tt=${tt} t=${t} o_day=${o_day} mo=${dang_chat === t.id} mo_chat=${mo_chat} lenh=${lenh} mo_hop=${mo_hop} />`;
  const day_ban = () => html`<section class="day-ban" aria-label="Đội">${tt.doi.map(ban(true))}</section>`;
  const khoi_quyet = html`<${KhoiQuyet} tt=${tt} lenh=${lenh} mo_hop=${mo_hop} dang=${the_dang} />`;
  return html`<main class=${"trang van-phong" + (rong_gio ? " rong-gio" : "") + (so_do ? " so-do" : co_dien ? " co-dien" : "")} id="noi-dung">
    <div class="dau-trang">
      <h1 title=${da.ten + (da.nhanh ? "\nNhánh " + da.nhanh : "")}>${da.ten}</h1>
      <${TienDo} tt=${tt} vach=${co_dien} gd=${rong_gio} mo=${() => chon_trang("bang_viec")} />
      ${can_quyet > 0 && !tro_chuyen && html`<button class="nut nho chinh" aria-expanded=${rong_gio ? mo_khoi : null} onClick=${rong_gio && mo_khoi ? () => dat_mo_khoi(false) : len_dau}
        title="Xem các thẻ đang chờ bạn">${rong_gio && mo_khoi ? "Thu gọn thẻ" : html`${can_quyet} thẻ chờ<span class="an-hep"> bạn quyết</span>`}</button>`}
      <span class="gian"></span>
      <${NutTuDuyet} muc=${da.tu_duyet} lenh=${lenh} />
      ${mo_phong && !tro_chuyen && html`<button class="nut nho nut-phong" aria-label="Phòng chung" title="Phòng chung" onClick=${mo_phong}>${BT.phong}<span class="an-hep"> Phòng chung</span></button>`}
      ${da.lenh_build && html`<button class="nut nho" onClick=${() => lenh("chay_build")} title=${da.lenh_build}>Chạy build</button>`}
      <button class="nut-bieu-tuong" aria-label="Thêm nhân viên" title="Thêm nhân viên" onClick=${() => mo_hop({ loai: "thanh_vien" })}>${BT.them_nguoi}</button>
      <button class="nut-bieu-tuong" aria-label="Cài đặt dự án" title="Cài đặt dự án" onClick=${() => mo_hop({ loai: "cai_dat_du_an" })}>${BT.banh_rang}</button>
      <button class=${dang_chay ? "nut nho nguy" : "nut-bieu-tuong"} aria-label="Dừng cả nhóm" onClick=${() => lenh("dung", { ma: "tat_ca" })}
        title="Dừng cả nhóm: dừng lượt đang chạy của mọi người và bỏ các tin đang chờ">${BT.dung}${dang_chay && html`<span class="an-hep"> Dừng cả nhóm</span>`}</button>
    </div>

    ${tro_chuyen ? html`
      <section class="ds-doi" aria-label="Đội">
        <button class="muc" aria-pressed=${o_phong} onClick=${mo_phong}>${BT.phong}<span>Phòng chung</span></button>${tt.doi.map(ban(false))}</section>
      <${KeHoach} tt=${tt} mo_hop=${mo_hop} />`
    : co_dien ? html`<${PhongChung} tt=${tt} lenh=${lenh} them_tin_cu=${them_tin_cu} cuoi=${html`<div ref=${khoi}>${khoi_quyet}</div>`} />${day_ban()}`
    : html`<div class="cuon" ref=${cuon}>
      <div hidden=${rong_gio && !mo_khoi}>${khoi_quyet}</div>
      ${so_do ? html`<${SoDoViec} tt=${tt} mo_the=${mo_the} mo_hop=${mo_hop} chon_trang=${chon_trang} />`
      : rong_gio ? html`<${GioGiaiDoan} tt=${tt} mo_chat=${mo_chat} mo_hop=${mo_hop} mo_the=${mo_the} />`
      : html`<div class="cot-giua"><${DongGio} tt=${tt} mo_chat=${mo_chat} mo_hop=${mo_hop} chon_trang=${chon_trang} mo_the=${mo_the} o_nguoi=${ban(false)} /></div>`}
    </div>
    ${rong_gio && html`<${NhanNhanh} tt=${tt} an=${mo_cot} lenh=${lenh}>${tt.doi.map(ban(false))}</${NhanNhanh}>`}`}
  </main>`;
}
