// Trợ lý của công ty: bong bóng kéo đi khắp app, đứng ngoài mọi dự án. "Tới đâu rồi?" do app tự trả lời, không tốn lượt AI;
// hỏi khác thì AI chọn trong Cài đặt trả lời, chỉ xem và tra cứu.
import { html, useEffect, useMemo, useRef, useState } from "../thu-vien/preact-htm.module.js";
import { goi } from "./api.js";
import { ANH_TRO_LY, duong_anh } from "./chibi.js";
import { ChonMoHinh } from "./chon-mo-hinh.js";
import { BT, chu_dep, ngay_gio } from "./tien-ich.js";

const CO = 58, LE = 10, NGUONG_KEO = 6;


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

// Một phần bộ nhớ ("Về bạn", "Về công ty"): sửa, xóa từng điều, tự thêm điều mới.
function PhanNho({ phan, p, lenh }) {
  const [sua, dat_sua] = useState(null);  // {cu, moi}
  const [moi, dat_moi] = useState("");
  const dung = p.ds.reduce((n, x) => n + x.length + 3, 0);
  const luu = async () => { if ((await lenh("tro_ly_nho", { phan, sua: sua.cu, thanh: sua.moi })).ok) dat_sua(null); };
  const them = async (e) => { e.preventDefault(); if (moi.trim() && (await lenh("tro_ly_nho", { phan, them: moi })).ok) dat_moi(""); };
  return html`<section class="phan-nho" aria-label=${p.ten}>
    <h4>${p.ten} <span class="phu">${dung}/${p.toi_da} ký tự</span></h4>
    ${!p.ds.length && html`<p class="ghi-chu">Chưa nhớ gì.</p>`}
    <ul>${p.ds.map((x) => html`<li key=${x}>${sua && sua.cu === x
      ? html`<input class="o-chu" aria-label="Sửa điều đã nhớ" value=${sua.moi} ref=${(el) => el && document.activeElement !== el && el.focus()} onInput=${(e) => dat_sua({ ...sua, moi: e.target.value })}
          onKeyDown=${(e) => { if (e.key === "Enter") luu(); if (e.key === "Escape") { e.stopPropagation(); dat_sua(null); } }} />
        <button class="nut nho chinh" onClick=${luu}>Lưu</button><button class="nut nho" onClick=${() => dat_sua(null)}>Thôi</button>`
      : html`<span>${x}</span><button class="nut nho trong" onClick=${() => dat_sua({ cu: x, moi: x })}>Sửa</button>
        <button class="nut nho trong nguy" onClick=${() => lenh("tro_ly_nho", { phan, bo: x })}>Xóa</button>`}</li>`)}</ul>
    <form class="hang-them" onSubmit=${them}><input class="o-chu" aria-label=${"Thêm điều cho trợ lý nhớ, phần " + p.ten}
      placeholder="Thêm một điều cho trợ lý nhớ…" value=${moi} onInput=${(e) => dat_moi(e.target.value)} />
      <button class="nut nho" type="submit">Thêm</button></form>
  </section>`;
}

// Mục Trợ lý trong Cài đặt: hiện bong bóng, AI, model, bộ nhớ.
export function CaiDatTroLy({ tt, lenh }) {
  const tl = tt.tro_ly;
  return html`
    <label class="cong-tac"><input role="switch" type="checkbox" checked=${!tt.giao_dien.tro_ly.an} onChange=${(e) => lenh("giao_dien", { tro_ly: { an: !e.target.checked } })} />
      Hiện bong bóng trợ lý</label>
    <label class="nhan" for="ai-tro-ly">AI của trợ lý</label>
    <select id="ai-tro-ly" class="o-chu" value=${tl.ai} onChange=${(e) => lenh("tro_ly_chon_ai", { ai: e.target.value })}>
      <option value="">Chưa chọn (chỉ dùng “Tới đâu rồi?”)</option>
      ${tl.ds_ai.map((x) => html`<option key=${x.ai} value=${x.ai} disabled=${!!x.ly_do}>${x.ten}${x.ly_do ? " (chưa dùng được)" : ""}</option>`)}
    </select>
    ${tl.ds_ai.filter((x) => x.ly_do || (x.ai === tl.ai && x.canh_bao)).map((x) => html`<p key=${x.ai} class="ghi-chu canh-bao">${x.ten}: ${x.ly_do || x.canh_bao}</p>`)}
    ${tl.ai && html`<${ChonMoHinh} ai=${tl.ai} ten_ai=${tl.ten_ai} mo_hinh=${tl.mo_hinh} muc_nghi=${tl.muc_nghi}
      lenh=${(ten, d, im) => lenh(ten, { ...d, tro_ly: true }, im)} dat=${(x) => lenh("tro_ly_mo_hinh", x)} />`}
    <p class="ghi-chu">Trợ lý chỉ xem và tra cứu, mỗi câu hỏi tính một lượt. Bộ nhớ dưới đây là của app: đổi AI hay model vẫn giữ nguyên.</p>
    ${Object.entries(tl.bo_nho).map(([phan, p]) => html`<${PhanNho} key=${phan} phan=${phan} p=${p} lenh=${lenh} />`)}`;
}

// Tin trợ lý soạn để nhờ một phòng: chỉ người dùng bấm Gửi mới gửi. Phòng đóng thì chờ, mở phòng thì hỏi lại.
function TheTinCho({ m, lenh }) {
  const [sua, dat_sua] = useState(null);
  const luu = async () => { if ((await lenh("tro_ly_tin_cho", { id: m.id, chon: "sua", noi_dung: sua })).ok) dat_sua(null); };
  return html`<div class="bong-tin the-tin-cho">
    <b>Nhờ phòng ${m.ten_phong}</b><span class="phu">${m.dang_mo ? "Gửi cho trưởng nhóm như bạn tự nhắn"
      : m.trang_thai === "cho_mo" ? "Phòng đang đóng: mở phòng thì gửi được" : "Phòng đang đóng"}</span>
    ${sua === null ? html`<div class="noi">${chu_dep(m.noi_dung)}</div>`
      : html`<textarea class="o-chu" rows="4" aria-label="Sửa tin" value=${sua} onInput=${(e) => dat_sua(e.target.value)}></textarea>`}
    <div class="nhom-nut">${sua === null ? html`
      ${(m.dang_mo || m.trang_thai !== "cho_mo") && html`<button class="nut nho chinh" onClick=${() => lenh("tro_ly_tin_cho", { id: m.id, chon: "gui" })}>
        ${m.dang_mo ? "Gửi" : "Gửi khi mở phòng"}</button>`}
      <button class="nut nho" onClick=${() => dat_sua(m.noi_dung)}>Sửa</button>
      <button class="nut nho" onClick=${() => lenh("tro_ly_tin_cho", { id: m.id, chon: "bo" })}>Bỏ</button>`
      : html`<button class="nut nho chinh" onClick=${luu}>Lưu</button><button class="nut nho" onClick=${() => dat_sua(null)}>Thôi</button>`}</div></div>`;
}

// Kỹ năng trợ lý soạn: người dùng xem, bỏ bớt vai, bấm Lưu thì app mới ghi vào kho chung.
function TheKyNang({ k, lenh }) {
  const [vai, dat_vai] = useState(k.vai);
  return html`<div class="bong-tin the-ky-nang">
    <b>Kỹ năng “${k.ten}”</b><span class="phu">${k.mo_ta}</span>
    ${k.trung && html`<p class="canh-bao">Kho đã có kỹ năng cùng tên. Lưu sẽ ghi đè bản cũ.</p>`}
    <details><summary>Xem nội dung</summary><pre>${k.noi_dung}</pre></details>
    ${k.vai.length ? html`<fieldset><legend>Gắn cho vai (nhân viên vai này ở mọi dự án sẽ có kỹ năng)</legend>
      ${k.vai.map((v) => html`<label key=${v} class="cong-tac"><input role="switch" type="checkbox" checked=${vai.includes(v)}
        onChange=${(e) => dat_vai(e.target.checked ? [...vai, v] : vai.filter((x) => x !== v))} />${v}</label>`)}</fieldset>`
      : html`<p class="phu">Chưa gắn vai nào. Gắn sau ở trang Kho kỹ năng.</p>`}
    <div class="nhom-nut"><button class="nut nho chinh" onClick=${() => lenh("tro_ly_ky_nang", { id: k.id, chon: "luu", vai })}>Lưu vào kho</button>
      <button class="nut nho" onClick=${() => lenh("tro_ly_ky_nang", { id: k.id, chon: "bo" })}>Bỏ</button></div></div>`;
}

export function TroLy({ tt, lenh, bao, mo, dat_mo, mo_cai_dat, co_cot }) {
  const [chu, dat_chu] = useState("");
  const [cua, dat_cua] = useState({ w: innerWidth, h: innerHeight });
  const [keo, dat_keo] = useState(null);  // chỗ bong bóng khi đang kéo
  // điện thoại: nằm góc dưới (trang chừa sẵn chỗ ở đáy), kéo đi đâu chỉ nhớ ở máy này, không đổi chỗ trên máy tính
  const [cho_dt, dat_cho_dt] = useState({ phai: true, y: 1 }), dt = cua.w <= 760, chung = tt.giao_dien.tro_ly, tl = tt.tro_ly;
  const dat = useMemo(() => dt ? { ...chung, ...cho_dt } : chung, [dt, chung, cho_dt]);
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
  useEffect(() => { xem(); }, [tt.du_an && tt.du_an.duong_dan, tt.gan_day.map((d) => d.mo + "|" + d.cho).join()]);
  const cho_gui = tl.tin_cho.filter((m) => tt.du_an && m.duong_dan.toLowerCase() === tt.du_an.duong_dan.toLowerCase()).length;
  useEffect(() => { if (cho_gui) bao(`Trợ lý có ${cho_gui} tin chờ gửi cho phòng này. Mở trợ lý để xem.`); }, [tt.du_an && tt.du_an.duong_dan]);
  useEffect(() => dat_keo(null), [dat]);  // chỗ mới đã về tới nơi: thôi kéo lúc này thì bong bóng không giật về chỗ cũ
  useEffect(() => { if (mo && !dat.an && o_chat.current) o_chat.current.querySelector("textarea, .goi button").focus(); }, [mo, dat.an]);
  useEffect(() => { if (cuon.current) cuon.current.scrollTop = cuon.current.scrollHeight; }, [tin, mo, tl.tin.length, tl.dang]);

  // thẻ của phòng đang mở lấy từ trạng thái sống, phòng đang đóng thì theo lần xem gần nhất. Mở trợ lý là coi như đã xem hết
  const dang_mo = tt.du_an && tt.du_an.duong_dan;
  const khoa = [...tt.the.map((t) => dang_mo + "|" + t.id), ...phong.flatMap((p) => p.duong_dan === dang_mo ? [] : p.ma_the.map((m) => p.duong_dan + "|" + m)),
    ...tl.tin_cho.filter((m) => m.dang_mo).map((m) => "tin|" + m.id)];
  const cho = mo ? 0 : khoa.filter((k) => !tl.da_xem.includes(k)).length;
  useEffect(() => { if (mo && !dat.an && khoa.some((k) => !tl.da_xem.includes(k))) lenh("tro_ly_da_xem", { khoa }, true); }, [mo, dat.an, khoa.join()]);

  if (dat.an) return null;
  const kep = (v, tran) => Math.max(LE, Math.min(tran - LE, v));
  const cot = co_cot ? (cua.w < 1280 ? 340 : 380) : 0;  // bề rộng .cot-phai trong app.css; nằm cạnh cột phải, khỏi che ô nhắn tin
  const x = keo ? keo.x : dat.phai ? cua.w - CO - LE - cot : LE;
  const y = keo ? keo.y : kep(dat.y * cua.h, cua.h - CO);
  const trung = !!keo && Math.hypot(x + CO / 2 - cua.w / 2, y + CO / 2 - (cua.h - 58)) < 70;
  const dat_cho = async (d) => dt ? (dat_cho_dt({ ...cho_dt, ...d }), { ok: true }) : luu(d);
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
    } else if (!(await dat_cho({ phai: x + CO / 2 >= cua.w / 2, y: kep(y, cua.h - CO) / cua.h })).ok) dat_keo(null);
  };
  const bo_keo = () => { nam.current = null; dat_keo(null); };
  const phim = (e) => {
    const d = { ArrowUp: { y: kep(y - 40, cua.h - CO) / cua.h }, ArrowDown: { y: kep(y + 40, cua.h - CO) / cua.h },
      ArrowLeft: { phai: false }, ArrowRight: { phai: true } }[e.key];
    if (d) { e.preventDefault(); dat_cho(d); }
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
      aria-label=${`Trợ lý.${cho ? ` ${cho} thẻ mới chờ bạn.` : ""} Enter để mở, phím mũi tên để dời`}
      onPointerDown=${nhan} onPointerMove=${dich} onPointerUp=${tha} onPointerCancel=${bo_keo} onKeyDown=${phim}
      onClick=${() => { if (vua_keo.current) vua_keo.current = false; else dat_mo(!mo); }}>
      <img src=${duong_anh(ANH_TRO_LY)} alt="" draggable="false" />${cho > 0 && html`<span class="so-cho">${cho > 99 ? "99+" : cho}</span>`}</button>
    ${hien && html`<section ref=${o_chat} class="popup khung-tro-ly" style=${khung} role="dialog" aria-label="Chat với trợ lý">
      <div class="dau-pop"><div class="ten"><b>Trợ lý</b><small>${tl.ai ? tl.ten_ai + " · chỉ xem, không sửa dự án" : "Chỉ xem, không sửa dự án"}</small></div>
        ${tl.tin.length > 0 && html`<button class="nut nho" title="Bắt đầu cuộc chat mới. Chat cũ vẫn giữ để trợ lý tra lại." onClick=${moi} disabled=${tl.ban}>Chuyện mới</button>`}
        <button class="nut-bieu-tuong" aria-label="Thu về bong bóng" title="Thu về bong bóng" onClick=${dong}>${BT.thu_nho}</button></div>
      <div class="ds-tin" ref=${cuon} aria-live="polite">
        <div class="bong-tin">Chào bạn. Bấm “Tới đâu rồi?” để xem việc của mọi phòng${tl.ai ? ", hoặc hỏi mình bất cứ điều gì." : "."}${khoa.length > 0 && html`<br />Đang có <b>${khoa.length} việc chờ bạn quyết</b>, trả lời ở trang Văn phòng của từng dự án.`}</div>
        ${[...tl.tin, ...tin.map((m, i) => ({ ...m, i }))].sort((a, b) => a.luc - b.luc).map((m) => m.nguoi === "nho"
          ? html`<div key=${"t" + m.id} class="bong-tin he-thong da-nho">${m.noi_dung}${m.du_lieu.da_hoan ? html` <span>(đã hoàn lại)</span>`
            : html` <button class="nut-chu" onClick=${() => lenh("tro_ly_hoan_nho", { id: m.id })}>${m.du_lieu.dieu && !m.du_lieu.cu ? "Bỏ" : "Hoàn lại"}</button>`}</div>`
          : m.noi_dung !== undefined
          ? html`<div key=${"t" + m.id} class=${"bong-tin" + (m.nguoi === "nguoi_dung" ? " cua-toi" : m.nguoi === "he_thong" ? " he-thong" : m.nguoi === "canh_bao" ? " canh-bao" : "")}>${chu_dep(m.noi_dung)}</div>`
          : m.hoi ? html`<div key=${m.i} class="bong-tin cua-toi">${m.hoi}</div>`
          : m.loi ? html`<div key=${m.i} class="bong-tin canh-bao">${m.loi}</div>`
          : html`<div key=${m.i} class="bong-tin tom-tat">${m.phong.length ? m.phong.map((p) => html`<${Phong} key=${p.duong_dan} p=${p} />`) : "Chưa có phòng nào. Hãy mở một dự án."}</div>`)}
        ${tl.tin_cho.map((m) => html`<${TheTinCho} key=${"c" + m.id} m=${m} lenh=${lenh} />`)}
        ${tl.ky_nang.map((k) => html`<${TheKyNang} key=${k.id} k=${k} lenh=${lenh} />`)}
        ${tl.hoi && html`<div class="bong-tin the-hoi-trang">Trợ lý muốn mở trang <b>${tl.hoi.url}</b>
          <div class="nhom-nut"><button class="nut nho chinh" onClick=${() => lenh("tro_ly_tra_loi", { id: tl.hoi.id, cho: true })}>Cho mở</button>
            <button class="nut nho" onClick=${() => lenh("tro_ly_tra_loi", { id: tl.hoi.id, cho: false })}>Không</button></div></div>`}
        ${tl.ban && html`<div class="bong-tin he-thong dang-nghi">${tl.dang || "Đang suy nghĩ"}…</div>`}
      </div>
      <div class="goi"><button class="nut nho" onClick=${toi_dau}>Tới đâu rồi?</button>
        ${tl.ai && [["Tìm kỹ năng", "Tìm trong kho kỹ năng về "], ["Nhờ một phòng", "Nhờ phòng … làm: "]].map(([ten, mau]) => html`<button key=${ten} class="nut nho"
          onClick=${() => { dat_chu(mau); const o = o_chat.current.querySelector("textarea"); o.focus(); }}>${ten}</button>`)}</div>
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
