// Trợ lý của công ty: bong bóng kéo đi khắp app, đứng ngoài mọi dự án. "Tới đâu rồi?" do app tự trả lời, không tốn lượt AI;
// hỏi khác thì AI chọn trong Cài đặt trả lời, chỉ xem và tra cứu.
import { html, useEffect, useRef, useState } from "../thu-vien/preact-htm.module.js";
import { goi } from "./api.js";
import { BT, chu_dep, ngay_gio } from "./tien-ich.js";

const CO = 58, LE = 10, NGUONG_KEO = 6;

const MAT = html`<svg viewBox="0 0 34 34" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><rect x="6" y="10" width="22" height="16" rx="7"/><path d="M17 10V5M3 17v3M31 17v3M13 21c2 2 6 2 8 0"/><g fill="currentColor"><circle cx="17" cy="4" r="1.2"/><circle cx="13" cy="16.5" r=".8"/><circle cx="21" cy="16.5" r=".8"/></g></svg>`;

function Phong({ p }) {
  return html`<section class="phong-tom-tat">
    <div class="dong-dau"><b>${p.ten}</b>${p.dang_mo && html`<span class="phu">đang mở</span>`}
      ${p.tong > 0 && html`<span class="so">${p.xong}/${p.tong} việc xong</span>`}</div>
    ${p.tong > 0 && html`<progress max=${p.tong} value=${p.xong} aria-label=${`${p.ten}: xong ${p.xong} trên ${p.tong} việc`} />`}
    ${p.loi ? html`<p class="canh-bao">${p.loi}</p>` : !p.tong && html`<p class="phu">Chưa có việc nào.</p>`}
    ${p.viec.slice(0, 5).map((v) => html`<p key=${v.ma}>#${v.ma} ${v.tieu_de}<span class="phu"> · ${v.nguoi ? v.nguoi + " " : ""}${!p.dang_mo && v.trang_thai === "đang làm" ? "làm dở" : v.trang_thai}${v.ket ? ", bị kẹt" : ""}</span></p>`)}
    ${p.viec.length > 5 && html`<p class="phu">và ${p.viec.length - 5} việc khác</p>`}
    ${p.cho > 0 && html`<p class="canh-bao">${p.cho} thẻ chờ bạn bấm</p>`}
    ${!p.dang_mo && p.luc > 0 && html`<p class="phu">Đang đóng, hoạt động lần cuối ${ngay_gio(p.luc)}</p>`}
  </section>`;
}

// Kỹ năng trợ lý soạn: người dùng xem, bỏ bớt vai, bấm Lưu thì app mới ghi vào kho chung.
function TheKyNang({ k, lenh }) {
  const [vai, dat_vai] = useState(k.vai);
  return html`<div class="bong-tin the-ky-nang">
    <b>Kỹ năng “${k.ten}”</b><span class="phu">${k.mo_ta}</span>
    ${k.trung && html`<p class="canh-bao">Kho đã có kỹ năng cùng tên. Lưu sẽ ghi đè bản cũ.</p>`}
    <details><summary>Xem nội dung</summary><pre>${k.noi_dung}</pre></details>
    ${k.vai.length ? html`<fieldset><legend>Gắn cho vai (nhân viên vai này ở mọi dự án sẽ có kỹ năng)</legend>
      ${k.vai.map((v) => html`<label key=${v} class="cong-tac"><input type="checkbox" checked=${vai.includes(v)}
        onChange=${(e) => dat_vai(e.target.checked ? [...vai, v] : vai.filter((x) => x !== v))} />${v}</label>`)}</fieldset>`
      : html`<p class="phu">Chưa gắn vai nào. Gắn sau ở trang Kho kỹ năng.</p>`}
    <div class="nhom-nut"><button class="nut nho chinh" onClick=${() => lenh("tro_ly_ky_nang", { id: k.id, chon: "luu", vai })}>Lưu vào kho</button>
      <button class="nut nho" onClick=${() => lenh("tro_ly_ky_nang", { id: k.id, chon: "bo" })}>Bỏ</button></div></div>`;
}

export function TroLy({ tt, lenh, bao, mo, dat_mo, mo_cai_dat }) {
  const dat = tt.giao_dien.tro_ly, tl = tt.tro_ly;
  const [chu, dat_chu] = useState("");
  const [cua, dat_cua] = useState({ w: innerWidth, h: innerHeight });
  const [keo, dat_keo] = useState(null);  // chỗ bong bóng khi đang kéo
  const [phong, dat_phong] = useState([]);
  const [tin, dat_tin] = useState([]);
  const nam = useRef(null), vua_keo = useRef(false), nut = useRef(null), cuon = useRef(null), o_chat = useRef(null);

  const xem = async () => {
    const kq = await goi("tro_ly_tien_do");
    if (kq.ok) dat_phong(kq.phong);
    return kq;
  };
  useEffect(() => {
    const doi = () => dat_cua({ w: innerWidth, h: innerHeight });
    addEventListener("resize", doi);
    return () => removeEventListener("resize", doi);
  }, []);
  useEffect(() => { xem(); }, [tt.du_an && tt.du_an.duong_dan, tt.gan_day.length]);
  useEffect(() => dat_keo(null), [dat]);  // chỗ mới đã về tới nơi: thôi kéo lúc này thì bong bóng không giật về chỗ cũ
  useEffect(() => { if (mo && !dat.an && o_chat.current) o_chat.current.querySelector("textarea, .goi button").focus(); }, [mo, dat.an]);
  useEffect(() => { if (cuon.current) cuon.current.scrollTop = cuon.current.scrollHeight; }, [tin, mo, tl.tin.length, tl.dang]);

  if (dat.an) return null;
  const kep = (v, tran) => Math.max(LE, Math.min(tran - LE, v));
  const x = keo ? keo.x : dat.phai ? cua.w - CO - LE : LE;
  const y = keo ? keo.y : kep(dat.y * cua.h, cua.h - CO);
  const trung = !!keo && Math.hypot(x + CO / 2 - cua.w / 2, y + CO / 2 - (cua.h - 58)) < 70;
  // thẻ của phòng đang mở lấy từ trạng thái sống, phòng đang đóng thì theo lần xem gần nhất
  const cho = tt.the.length + phong.reduce((n, p) => n + (p.dang_mo ? 0 : p.cho), 0);
  const luu = (d) => lenh("giao_dien", { tro_ly: d }, true);
  const dong = () => { dat_mo(false); nut.current.focus(); };

  const nhan = (e) => {
    if (e.button) return;
    e.currentTarget.setPointerCapture(e.pointerId);
    vua_keo.current = false;
    nam.current = { dx: e.clientX - x, dy: e.clientY - y, x0: e.clientX, y0: e.clientY };
  };
  const dich = (e) => {
    const n = nam.current;
    if (!n || (!keo && Math.hypot(e.clientX - n.x0, e.clientY - n.y0) < NGUONG_KEO)) return;
    vua_keo.current = true;
    dat_keo({ x: e.clientX - n.dx, y: e.clientY - n.dy });
  };
  const tha = async () => {
    nam.current = null;
    if (!keo) return;
    if (trung) {
      dat_mo(false);
      await luu({ an: true });
      bao("Đã ẩn trợ lý. Bấm “Trợ lý” ở thanh bên để hiện lại.");
    } else if (!(await luu({ phai: x + CO / 2 >= cua.w / 2, y: kep(y, cua.h - CO) / cua.h })).ok) dat_keo(null);
  };
  const bo_keo = () => { nam.current = null; dat_keo(null); };
  const phim = (e) => {
    const d = { ArrowUp: { y: kep(y - 40, cua.h - CO) / cua.h }, ArrowDown: { y: kep(y + 40, cua.h - CO) / cua.h },
      ArrowLeft: { phai: false }, ArrowRight: { phai: true } }[e.key];
    if (d) { e.preventDefault(); luu(d); }
  };
  const toi_dau = async () => {
    const kq = await xem();
    const luc = Date.now() / 1000;  // để xếp chung với tin chat AI theo giờ
    dat_tin((ds) => [...ds, { hoi: "Tới đâu rồi?", luc }, kq.ok ? { phong: kq.phong, luc } : { loi: kq.loi || "Có lỗi.", luc }]);
  };

  const gui = async (e) => {
    e.preventDefault();
    if (!chu.trim() || tl.ban) return;
    if ((await lenh("tro_ly_gui", { noi_dung: chu })).ok) dat_chu("");
  };
  const moi = async () => { if ((await lenh("tro_ly_moi", {})).ok) dat_tin([]); };

  const hien = mo && !keo, cao = Math.min(540, cua.h - 2 * LE), rong = Math.min(380, cua.w - 2 * LE);
  const cx = x > cua.w / 2 ? x - rong - LE : x + CO + LE;
  const khung = `left:${kep(cx, cua.w - rong)}px;top:${kep(y + CO / 2 - cao / 2, cua.h - cao)}px;width:${rong}px;height:${cao}px`;
  return html`<div class="tro-ly" onKeyDown=${(e) => { if (e.key === "Escape" && mo) { e.stopPropagation(); dong(); } }}>
    ${keo && html`<div class=${"bo-tro-ly" + (trung ? " trung" : "")} aria-hidden="true">${BT.dong}</div>`}
    <button ref=${nut} class=${"bong-tro-ly" + (keo ? " keo" : "")} style=${`transform:translate(${x}px,${y}px)`} title="Trợ lý" aria-expanded=${hien}
      aria-label=${`Trợ lý.${cho ? ` ${cho} thẻ chờ bạn.` : ""} Enter để mở, phím mũi tên để dời`}
      onPointerDown=${nhan} onPointerMove=${dich} onPointerUp=${tha} onPointerCancel=${bo_keo} onKeyDown=${phim}
      onClick=${() => { if (vua_keo.current) vua_keo.current = false; else dat_mo(!mo); }}>
      ${MAT}${cho > 0 && html`<span class="so-cho">${cho > 99 ? "99+" : cho}</span>`}</button>
    ${hien && html`<section ref=${o_chat} class="popup khung-tro-ly" style=${khung} role="dialog" aria-label="Chat với trợ lý">
      <div class="dau-pop"><div class="ten"><b>Trợ lý</b><small>${tl.ai ? tl.ten_ai + " · chỉ xem, không sửa dự án" : "Chỉ xem, không sửa dự án"}</small></div>
        ${tl.tin.length > 0 && html`<button class="nut nho" title="Bắt đầu cuộc chat mới. Chat cũ vẫn giữ để trợ lý tra lại." onClick=${moi} disabled=${tl.ban}>Chuyện mới</button>`}
        <button class="nut-bieu-tuong" aria-label="Thu về bong bóng" title="Thu về bong bóng" onClick=${dong}>${BT.thu_nho}</button></div>
      <div class="ds-tin" ref=${cuon} aria-live="polite">
        <div class="bong-tin">Chào bạn. Bấm “Tới đâu rồi?” để xem việc của mọi phòng${tl.ai ? ", hoặc hỏi mình bất cứ điều gì." : "."}</div>
        ${[...tl.tin, ...tin.map((m, i) => ({ ...m, i }))].sort((a, b) => a.luc - b.luc).map((m) => m.noi_dung !== undefined
          ? html`<div key=${"t" + m.id} class=${"bong-tin" + (m.nguoi === "nguoi_dung" ? " cua-toi" : m.nguoi === "he_thong" ? " he-thong" : m.nguoi === "canh_bao" ? " canh-bao" : "")}>${chu_dep(m.noi_dung)}</div>`
          : m.hoi ? html`<div key=${m.i} class="bong-tin cua-toi">${m.hoi}</div>`
          : m.loi ? html`<div key=${m.i} class="bong-tin canh-bao">${m.loi}</div>`
          : html`<div key=${m.i} class="bong-tin tom-tat">${m.phong.length ? m.phong.map((p) => html`<${Phong} key=${p.duong_dan} p=${p} />`) : "Chưa có phòng nào. Hãy mở một dự án."}</div>`)}
        ${tl.ky_nang.map((k) => html`<${TheKyNang} key=${k.id} k=${k} lenh=${lenh} />`)}
        ${tl.hoi && html`<div class="bong-tin the-hoi-trang">Trợ lý muốn mở trang <b>${tl.hoi.url}</b>
          <div class="nhom-nut"><button class="nut nho chinh" onClick=${() => lenh("tro_ly_tra_loi", { id: tl.hoi.id, cho: true })}>Cho mở</button>
            <button class="nut nho" onClick=${() => lenh("tro_ly_tra_loi", { id: tl.hoi.id, cho: false })}>Không</button></div></div>`}
        ${tl.ban && html`<div class="bong-tin he-thong dang-nghi">${tl.dang || "Đang suy nghĩ"}…</div>`}
      </div>
      <div class="goi"><button class="nut nho" onClick=${toi_dau}>Tới đâu rồi?</button></div>
      ${tl.ai ? html`<form class="o-nhap" onSubmit=${gui}>
          <label class="an-chu" for="nhap-tro-ly">Hỏi trợ lý</label>
          <textarea id="nhap-tro-ly" rows="1" title="Enter gửi, Shift+Enter xuống dòng" placeholder="Hỏi trợ lý…" value=${chu}
            onInput=${(e) => dat_chu(e.target.value)} onKeyDown=${(e) => { if (e.key === "Enter" && !e.shiftKey) gui(e); }}></textarea>
          ${tl.ban ? html`<button class="nut" type="button" onClick=${() => lenh("tro_ly_dung", {})}>Dừng</button>`
            : html`<button class="nut chinh" type="submit" aria-label="Gửi">${BT.gui}</button>`}
        </form>`
        : html`<p class="ghi-chu">Muốn hỏi đáp bằng AI thì <button class="nut-chu" onClick=${mo_cai_dat}>chọn AI cho trợ lý trong Cài đặt</button>.</p>`}
    </section>`}
  </div>`;
}
