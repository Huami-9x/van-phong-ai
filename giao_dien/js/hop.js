// Hộp thoại: Cài đặt, Mở thư mục, Dự án mới.
import { AnhVai, Chibi, DS_ANH, duong_anh, TEN_NGHE } from "./chibi.js";
import { ChonMoHinh } from "./chon-mo-hinh.js";
import { CaiDatTroLy } from "./tro-ly.js";
import { CaiDatDienThoai } from "./dien-thoai.js";
import { html, useEffect, useRef, useState } from "../thu-vien/preact-htm.module.js";
import { chon_thu_muc, goi } from "./api.js";
import { MAU_THU } from "./chu-de.js";
import { BT, ChonAI, doc_anh, gon, muc_dung, ngay_gio } from "./tien-ich.js";
import { DongHanMuc } from "./van-phong.js";

export function Hop({ tieu_de, dong, children, rong }) {
  const ref = useRef(null);
  useEffect(() => {
    const truoc = document.activeElement;
    const dau = ref.current && ref.current.querySelector("input, button:not(.dong-hop), select, textarea");
    dau && dau.focus();
    const phim = (e) => { if (e.key === "Escape") dong(); };
    document.addEventListener("keydown", phim);
    return () => { document.removeEventListener("keydown", phim); truoc && truoc.focus && truoc.focus(); };
  }, []);
  return html`<div class="phu-man" onClick=${(e) => e.target === e.currentTarget && dong()}>
    <div class=${"hop" + (rong ? " rong" : "")} role="dialog" aria-modal="true" aria-label=${tieu_de} ref=${ref}>
      <div class="dau-hop"><h2 style="flex: 1">${tieu_de}</h2>
        <button class="nut-bieu-tuong dong-hop" aria-label="Đóng" onClick=${dong}>${BT.dong}</button></div>
      ${children}
    </div>
  </div>`;
}

const BO_CUC = [
  ["van_phong", "Văn phòng", "Việc cần bạn quyết ở trên, đội ở dưới, chat mở sẵn bên phải."],
  ["co_dien", "Văn phòng cổ điển", "Phòng chung ở giữa, dãy bàn của đội ở đáy, bấm vào bàn thì mở cửa sổ chat nổi."],
  ["tro_chuyen", "Trò chuyện", "Danh sách người bên trái, chat ở giữa, kế hoạch bên phải."],
  ["dong_gio", "Dòng thời gian", "Trục giờ của cả đội chiếm hết trang, chat mở khi bạn bấm vào một người."],
  ["so_do", "Sơ đồ việc", "Các việc nối với nhau theo thứ tự phải đợi, chat mở khi bạn bấm vào một người."],
];

// Nhóm gập trong hộp cài đặt: đóng vẫn giữ chữ đang gõ dở bên trong.
const Nhom = ({ ten, mo_ta, mo, children }) => html`<details class="nhom-cd" open=${mo}>
  <summary><span><b>${ten}</b><small>${mo_ta}</small></span><i class="mui">${BT.mui}</i></summary><div>${children}</div></details>`;

const ten_ban = (x) => { const [, truoc, n, t, d, g, p] = /(truoc khoi phuc )?(\d+)-(\d+)-(\d+) (\d+)-(\d+)/.exec(x);
  return `${g}:${p} ngày ${d}/${t}/${n}${truoc ? " (lưu trước lần khôi phục)" : ""}`; };

function CaiDatSaoLuu({ lenh, bao }) {
  const [tt, dat_tt] = useState(null);
  const [duong, dat_duong] = useState("");
  const [dang, dat_dang] = useState(false);
  const [chon, dat_chon] = useState("");
  const [kp, dat_kp] = useState(null);  // bản sao đang hỏi khôi phục
  const goi_sl = async (d, im) => {
    dat_dang(true);
    const kq = await lenh("sao_luu", d, im);
    dat_dang(false);
    if (kq.ok) { dat_tt(kq); dat_duong(kq.thu_muc || kq.onedrive); }
    return kq;
  };
  useEffect(() => { goi_sl({}, true); }, []);
  if (!tt) return null;
  const luu_ngay = async (d) => { const kq = await goi_sl({ ...d, ngay: true }); if (kq.ok && !kq.loi) bao("Đã sao lưu xong."); };
  const xem_ban = async () => { const kq = await lenh("khoi_phuc", { ten: chon, xem: true }); if (kq.ok) dat_kp(kq); };
  const khoi_phuc = async () => { dat_dang(true); const kq = await lenh("khoi_phuc", { ten: chon }); dat_kp(null); if (kq.ok) dat_chon(""); await goi_sl({}, true); };
  return html`
    <p class="ghi-chu">Mỗi ngày một lần khi mở app, giữ 10 bản gần nhất. Có: chat, việc, bộ nhớ, bài học, kỹ năng, cài đặt. <b>Không có: code của dự án</b>, key và đăng nhập của các AI.</p>
    <${OThuMuc} id="sl-duong" gia_tri=${duong} dat=${dat_duong} nhan="Thư mục để bản sao" />
    <p class="ghi-chu">Nên chọn thư mục OneDrive hoặc Google Drive để máy hỏng vẫn còn bản sao. Khi đó nội dung chat cũng lên đám mây của bạn.</p>
    <div class="nhom-nut">
      ${duong.trim() !== tt.thu_muc && html`<button class="nut nho chinh" disabled=${dang || !duong.trim()} onClick=${() => luu_ngay({ thu_muc: duong })}>Dùng thư mục này và sao lưu</button>`}
      ${tt.thu_muc && html`<button class="nut nho" disabled=${dang} onClick=${() => luu_ngay({})}>Sao lưu ngay</button>
        <button class="nut nho" disabled=${dang} onClick=${() => goi_sl({ thu_muc: "" })}>Tắt sao lưu</button>`}
    </div>
    <p class="ghi-chu" style="overflow-wrap: anywhere" role="status">${dang ? "Đang làm…" : !tt.thu_muc ? "Chưa bật sao lưu."
      : `Đang lưu vào ${tt.thu_muc}. ${tt.lan_cuoi ? `Lần gần nhất: ${ngay_gio(tt.lan_cuoi)}, đang có ${tt.so_ban} bản.` : "Chưa có bản nào."}`}</p>
    ${tt.thu_muc && !tt.dam_may && html`<p class="canh-bao">Bản sao chỉ nằm trên máy này. Máy hỏng là mất cả bản sao.</p>`}
    ${tt.loi && html`<p class="canh-bao" role="alert">${tt.loi}</p>`}
    ${tt.ds.length > 0 && html`<label class="nhan" for="sl-ban">Khôi phục từ một bản sao</label>
      <select id="sl-ban" class="o-chu" value=${chon} disabled=${dang} onChange=${(e) => { dat_chon(e.target.value); dat_kp(null); }}>
        <option value="">Chọn bản sao…</option>
        ${tt.ds.map((x) => html`<option key=${x} value=${x}>${ten_ban(x)}</option>`)}</select>
      ${chon && !kp && html`<div class="nhom-nut"><button class="nut nho" disabled=${dang} onClick=${xem_ban}>Xem rồi khôi phục…</button></div>`}
      ${kp && html`<div role="alert"><p class="canh-bao">Chat, việc, bộ nhớ, bài học và cài đặt sẽ về như lúc ${ten_ban(chon)}. Code của dự án không đổi. App tự lưu hiện trạng trước để bạn quay lại được.</p>
        <p class="ghi-chu">Dự án: ${kp.du_an.map((p) => p.ten + (p.ve ? "" : " (không thấy thư mục, sẽ bỏ qua)")).join(", ") || "không có"}.${kp.thieu ? ` Bản này thiếu ${kp.thieu} tệp.` : ""}</p>
        <div class="nhom-nut"><button class="nut nho nguy" disabled=${dang} onClick=${khoi_phuc}>Khôi phục</button>
          <button class="nut nho" disabled=${dang} onClick=${() => dat_kp(null)}>Thôi</button></div></div>`}`}`;
}

export function HopCaiDat({ tt, lenh, dong, bao }) {
  const gd = tt.giao_dien;
  const [so, dat_so] = useState({
    agy: tt.cai_dat.gioi_han_moi_gio.antigravity ?? 0, claude: tt.cai_dat.gioi_han_moi_gio.claude ?? 0,
    codex: tt.cai_dat.gioi_han_moi_gio.codex ?? 0, deepseek: tt.cai_dat.gioi_han_moi_gio.deepseek ?? 0,
    noi_bo: tt.cai_dat.toi_da_luot_noi_bo, im: tt.cai_dat.canh_treo.im_phut, toi_da: tt.cai_dat.canh_treo.toi_da_phut,
    nk: tt.cai_dat.giu_nhat_ky_ngay, nguong: tt.cai_dat.nguong_token, tdt: tt.cai_dat.tu_danh_thuc_moi_ngay });
  const o = (k, nhan, ghi) => html`<label class="hang-so">
    <input type="number" min="0" class="o-chu" value=${so[k]} onInput=${(e) => dat_so({ ...so, [k]: e.target.value })} />
    <span>${nhan}${ghi && html` <span class="ghi-chu">${ghi}</span>`}</span></label>`;
  const luoi = (loai, khoa) => html`<div class="luoi-chu-de" role="group" aria-label=${loai === "sang" ? "Chủ đề sáng" : "Chủ đề tối"}>
    ${tt.chu_de.filter((c) => c.loai === loai).map((c) => html`<button key=${c.id} class="o-chu-de" aria-pressed=${gd[khoa] === c.id}
      onClick=${() => lenh("giao_dien", { [khoa]: c.id })}>
      <span class="mau-thu" aria-hidden="true">${(MAU_THU[c.id] || []).map((m) => html`<span style=${"background:" + m}></span>`)}</span>
      <span>${c.ten}</span></button>`)}</div>`;
  const luu = async () => {
    const kq = await lenh("cai_dat", {
      gioi_han_moi_gio: { antigravity: +so.agy || 0, claude: +so.claude || 0, codex: +so.codex || 0, deepseek: +so.deepseek || 0 }, toi_da_luot_noi_bo: +so.noi_bo || 8,
      canh_treo: { im_phut: +so.im || 5, toi_da_phut: +so.toi_da || 60 }, giu_nhat_ky_ngay: +so.nk || 0,
      nguong_token: +so.nguong || 80000, tu_danh_thuc_moi_ngay: +so.tdt || 0 });
    if (kq.ok) { bao("Đã lưu cài đặt."); dong(); }
  };
  return html`<${Hop} tieu_de="Cài đặt" dong=${dong}>
    <${Nhom} ten="Giao diện" mo_ta="Bố cục, sáng tối, chủ đề màu" mo=${true}>
    <label class="nhan">Bố cục trang Văn phòng</label>
    <div class="chon-che-do" role="group" aria-label="Bố cục trang Văn phòng">
      ${BO_CUC.map(([id, ten]) => html`<button key=${id} class="nut"
        aria-pressed=${gd.bo_cuc === id} onClick=${() => lenh("giao_dien", { bo_cuc: id })}>${ten}</button>`)}
    </div>
    <p class="ghi-chu">${(BO_CUC.find(([id]) => id === gd.bo_cuc) || BO_CUC[0])[2]} Điện thoại và cửa sổ hẹp luôn dùng bố cục Văn phòng.</p>
    <label class="nhan">Sáng và tối</label>
    <div class="chon-che-do" role="group" aria-label="Chế độ sáng tối">
      ${[["sang", "Sáng"], ["toi", "Tối"], ["he_thong", "Theo hệ thống"]].map(([id, ten]) => html`<button key=${id} class="nut"
        aria-pressed=${gd.che_do === id} onClick=${() => lenh("giao_dien", { che_do: id })}>${ten}</button>`)}
    </div>
    <p class="ghi-chu">“Theo hệ thống” dùng chủ đề sáng khi Windows đang sáng và chủ đề tối khi Windows đang tối. Bấm chủ đề là đổi ngay.</p>
    <label class="nhan">Chủ đề sáng</label>${luoi("sang", "chu_de_sang")}
    <label class="nhan">Chủ đề tối</label>${luoi("toi", "chu_de_toi")}
    </${Nhom}>
    <${Nhom} ten="Thông báo" mo_ta="Khi app không ở trước mặt">
    ${[["taskbar", "Làm sáng biểu tượng app ở thanh tác vụ"], ["noi", "Hiện thông báo nổi của Windows"], ["tin", "Báo cả khi AI nhắn tin cho bạn, không chỉ khi cần bạn quyết"]].map(([k, chu]) => html`
      <label key=${k} class="cong-tac"><input role="switch" type="checkbox" checked=${gd.thong_bao[k]} onChange=${(e) => lenh("giao_dien", { thong_bao: { [k]: e.target.checked } })} />
        ${chu}</label>`)}
    <p class="ghi-chu">Có trong cửa sổ app, không có khi mở bằng trình duyệt hay điện thoại. Windows đang bật Không làm phiền thì thông báo nổi không hiện.</p>
    </${Nhom}>
    <${Nhom} ten="Trợ lý" mo_ta="AI, model, những điều trợ lý nhớ"><${CaiDatTroLy} tt=${tt} lenh=${lenh} /></${Nhom}>
    <${Nhom} ten="Điều khiển từ điện thoại" mo_ta="Qua Cloudflare của bạn"><${CaiDatDienThoai} lenh=${lenh} /></${Nhom}>
    <${Nhom} ten="Sao lưu" mo_ta="Thư mục để bản sao, khôi phục"><${CaiDatSaoLuu} lenh=${lenh} bao=${bao} /></${Nhom}>
    <${Nhom} ten="Giới hạn và làm việc" mo_ta="Lượt gọi mỗi giờ, khi nào tạm dừng, nén, nhật ký">
    <label class="nhan">Giới hạn lượt gọi trong 60 phút (0 = không giới hạn)</label>
    ${o("agy", "Antigravity")}${o("claude", "Claude")}${o("codex", "Codex")}${o("deepseek", "DeepSeek")}
    <label class="nhan">Làm việc</label>
    ${o("noi_bo", "tin nội bộ liên tiếp giữa các AI thì tạm dừng chờ bạn")}
    ${o("im", "phút AI im lặng trong một lượt thì hỏi bạn có dừng không")}
    ${o("toi_da", "phút một lượt chạy thì app tự dừng")}
    ${o("nk", "ngày giữ nhật ký từng lượt chạy", "(0 = giữ mãi)")}
    ${o("nguong", "token ngữ cảnh thì AI tự nén (tóm tắt) rồi làm tiếp ở phiên mới", "(mỗi người đặt riêng được trong ⚙)")}
    ${o("tdt", "lần app tự nhắc AI làm tiếp mỗi ngày", "(0 = không tự nhắc)")}
    <div class="nhom-nut" style="justify-content: flex-end"><button class="nut chinh" onClick=${luu}>Lưu</button></div>
    </${Nhom}>
  </${Hop}>`;
}

function OThuMuc({ id, gia_tri, dat, nhan }) {
  return html`<label class="nhan" for=${id}>${nhan}</label>
    <div class="hang-so" style="flex-wrap: nowrap">
      <input id=${id} class="o-chu" style="flex: 1; width: auto; min-width: 0" placeholder="Ví dụ: C:\\du-an\\du-an-cua-toi" value=${gia_tri} onInput=${(e) => dat(e.target.value)} />
      <button class="nut" type="button" onClick=${async () => { const d = await chon_thu_muc(); if (d) dat(d); }}
        title="Chọn bằng hộp thư mục của Windows (chỉ có trong cửa sổ app)">Chọn…</button>
    </div>`;
}

export function HopMoThuMuc({ lenh, dong }) {
  const [duong, dat] = useState("");
  const [loi, dat_loi] = useState("");
  useEffect(() => { chon_thu_muc().then((d) => { if (d) mo(d); }); }, []);
  const mo = async (d) => {
    const kq = await lenh("mo_du_an", { duong_dan: d || duong }, true);
    if (kq.ok) dong(); else dat_loi(kq.loi);
  };
  return html`<${Hop} tieu_de="Mở thư mục dự án" dong=${dong}>
    <${OThuMuc} id="mo-duong" gia_tri=${duong} dat=${dat} nhan="Thư mục dự án" />
    ${loi && html`<p class="canh-bao" role="alert">${loi}</p>`}
    <div class="nhom-nut" style="justify-content: flex-end"><button class="nut chinh" onClick=${() => mo()}>Mở</button></div>
  </${Hop}>`;
}

function ChonNhieuAI({ tt, ds, chon, dat }) {
  return html`<div class="nhom-nut" role="group" aria-label="Các AI dùng trong dự án">${ds.map((x) => html`<label class="cong-tac" key=${x.ai}>
    <input role="switch" type="checkbox" checked=${chon.includes(x.ai)} onChange=${(e) => dat(e.target.checked ? [...chon, x.ai] : chon.filter((a) => a !== x.ai))} /> ${tt.ten_ai[x.ai]}</label>`)}</div>`;
}

// Mỗi dòng một tài liệu: link hoặc thư mục trên máy, kèm việc muốn làm với nó.
function OTaiLieu({ ds, dat }) {
  const doi = (i, thay) => dat((cu) => cu.map((x, j) => j === i ? { ...x, ...thay } : x));
  const them = async () => { const d = await chon_thu_muc(); if (d) dat((cu) => [...cu.filter((x) => x.nguon.trim() || x.yeu_cau.trim()), { nguon: d, yeu_cau: "" }]); };
  return html`<div class="ds-tai-lieu" role="group" aria-label="Tài liệu tham khảo">
    <span class="nhan">Tài liệu tham khảo (không bắt buộc)</span>
    ${ds.map((x, i) => html`<div class="dong-tai-lieu" key=${i}>
      <input class="o-chu" aria-label=${`Tài liệu ${i + 1}`} placeholder="Link repo, link bài viết hoặc C:\\thư-mục" value=${x.nguon} onInput=${(e) => doi(i, { nguon: e.target.value })} />
      <button class="nut-bieu-tuong" type="button" aria-label=${`Bỏ tài liệu ${i + 1}`} title="Bỏ dòng này" onClick=${() => dat(ds.filter((_, j) => j !== i))}>${BT.dong}</button>
      <textarea class="o-chu" rows="2" aria-label=${`Muốn làm gì với tài liệu ${i + 1}`} placeholder="Muốn làm gì với nó? Ví dụ: xem rồi lấy phần skill hợp với dự án"
        value=${x.yeu_cau} onInput=${(e) => doi(i, { yeu_cau: e.target.value })}></textarea>
    </div>`)}
    <div class="nhom-nut"><button class="nut nho" type="button" onClick=${() => dat([...ds, { nguon: "", yeu_cau: "" }])}>+ Thêm dòng</button>
      <button class="nut nho" type="button" title="Chọn bằng hộp thư mục của Windows (chỉ có trong cửa sổ app)" onClick=${them}>+ Thêm thư mục…</button></div>
    <p class="ghi-chu">Trưởng nhóm đọc trước, hỏi lại bạn rồi mới lập kế hoạch. AI chỉ đọc, không sửa tài liệu của bạn.</p>
  </div>`;
}

export function HopDuAnMoi({ tt, lenh, dong }) {
  const [cha, dat_cha] = useState(() => ((tt.gan_day[0] || {}).duong_dan || "").replace(/[\\/]+[^\\/]+[\\/]*$/, ""));
  const [muc_dich, dat_md] = useState("");
  const [tai_lieu, dat_tl] = useState([{ nguon: "", yeu_cau: "" }]);
  const [nganh, dat_nganh] = useState({ ds: [], ma: "", tu_chon: false });
  const [ai, dat_ai] = useState(null);
  const [chon, dat_chon] = useState([]);
  const [tn, dat_tn] = useState("");
  const [dp, dat_dp] = useState("");
  useEffect(() => { lenh("ai_san_sang", {}, true).then((kq) => {
    const ds = kq.ds || [], co = ds.filter((x) => x.duoc).map((x) => x.ai);
    dat_ai(ds); dat_chon(co.filter((x) => x !== "deepseek")); dat_tn(co[0] || ""); dat_dp(co[1] || "");
  }); }, []);
  useEffect(() => { const hen = setTimeout(() => lenh("nganh_nghe", { muc_dich }, true).then((kq) => kq.ok &&
    dat_nganh((n) => ({ ...n, ds: kq.ds, ma: n.tu_chon ? n.ma : kq.hop }))), 250); return () => clearTimeout(hen); }, [muc_dich]);
  const doi_chon = (ds) => { dat_chon(ds); if (!ds.includes(tn)) dat_tn(ds[0] || ""); if (!ds.includes(dp)) dat_dp(""); };
  const [ten, dat_ten] = useState("");
  const [loi, dat_loi] = useState("");
  const tao = async (e) => {
    e.preventDefault();
    const kq = await lenh("tao_du_an", { thu_muc_cha: cha, ten, muc_dich, tai_lieu, nganh: nganh.ma, ai_dung: chon, ai_truong_nhom: tn, ai_du_phong: dp === tn ? "" : dp }, true);
    if (kq.ok) dong(); else dat_loi(kq.loi);
  };
  return html`<${Hop} tieu_de="Dự án mới" dong=${dong}>
    <form onSubmit=${tao} style="display: flex; flex-direction: column; gap: 10px">
      <${OThuMuc} id="moi-cha" gia_tri=${cha} dat=${dat_cha} nhan="Đặt trong thư mục" />
      <label class="nhan" for="moi-ten">Tên dự án <small class="ghi-chu">(thư mục sẽ được đặt không dấu)</small></label>
      <input id="moi-ten" class="o-chu" placeholder="Ví dụ: web-ban-giay" value=${ten} onInput=${(e) => dat_ten(e.target.value)} />
      <label class="nhan">Mục đích dự án
        <textarea class="o-chu" rows="3" required placeholder="Ví dụ: làm SEO cho website bán giày, mục tiêu lên top 10 Google trong 3 tháng" value=${muc_dich} onInput=${(e) => dat_md(e.target.value)}></textarea></label>
      <${OTaiLieu} ds=${tai_lieu} dat=${dat_tl} />
      <label class="nhan">Ngành (app tự đoán theo mục đích, bạn đổi được)
        <select class="o-chu" value=${nganh.ma} onChange=${(e) => dat_nganh({ ...nganh, ma: e.target.value, tu_chon: true })}>
          <option value="" selected=${!nganh.ma}>Ngành khác: trưởng nhóm tra một lần rồi nhớ</option>
          ${nganh.ds.map((n) => html`<option key=${n.ma} value=${n.ma} selected=${n.ma === nganh.ma}>${n.ten}</option>`)}</select></label>
      <span class="nhan">Các AI dùng trong dự án</span>
      ${!ai ? html`<p class="ghi-chu" role="status">Đang xem máy có những AI nào…</p>` : html`
        <${ChonNhieuAI} tt=${tt} ds=${ai.filter((x) => x.duoc)} chon=${chon} dat=${doi_chon} />
        ${ai.filter((x) => !x.duoc).map((x) => html`<p class="ghi-chu" key=${x.ai}>${x.ten}: ${x.mo_ta}. Vào trang Tài khoản để cài hoặc đăng nhập.</p>`)}
        ${chon.length > 0 && html`<div class="hai-cot">
          <label class="nhan">Trưởng nhóm <${ChonAI} tt=${tt} nhan="AI làm trưởng nhóm" ds=${chon} gia_tri=${tn} dat=${dat_tn} /></label>
          <label class="nhan">Dự phòng cho trưởng nhóm <${ChonAI} tt=${tt} nhan="AI dự phòng cho trưởng nhóm" ds=${chon.filter((a) => a !== tn)} trong="Không có" gia_tri=${dp === tn ? "" : dp} dat=${dat_dp} /></label></div>`}`}
      <p class="ghi-chu">App tạo thư mục, chạy git init, rồi gợi ý đội để bạn sửa. Chưa bấm “Lập đội” thì chưa ai làm việc.</p>
      ${loi && html`<p class="canh-bao" role="alert">${loi}</p>`}
      <div class="nhom-nut" style="justify-content: flex-end"><button class="nut chinh" type="submit" disabled=${!chon.length}>Tạo dự án</button></div>
    </form>
  </${Hop}>`;
}

export function HopCaiDatDuAn({ tt, lenh, dong, bao }) {
  const da = tt.du_an;
  const [test, dat_test] = useState(da.lenh_kiem.test || "");
  const [kiem, dat_kiem] = useState(da.lenh_kiem.kiem_loi || "");
  const [build, dat_build] = useState(da.lenh_build || "");
  const [muc_dich, dat_md] = useState(da.muc_dich);
  const [tai_lieu, dat_tl] = useState(da.tai_lieu);
  const [ai_dung, dat_ai_dung] = useState(da.ai_dung);
  const goi_y = async () => {
    if (!(await lenh("du_an_cai_dat", { muc_dich, ai_dung })).ok) return;
    const { hop } = await lenh("nganh_nghe", { muc_dich });
    if ((await lenh("goi_y_doi", { nganh: hop })).ok) dong();
  };
  const luu = async () => {
    const kq = await lenh("du_an_cai_dat", { muc_dich, tai_lieu, ai_dung, lenh_kiem: { test, kiem_loi: kiem }, lenh_build: build });
    if (kq.ok) { bao("Đã lưu cài đặt dự án."); dong(); }
  };
  return html`<${Hop} tieu_de=${"Cài đặt dự án " + da.ten} dong=${dong}>
    <label class="nhan">Mục đích dự án
      <textarea class="o-chu" rows="2" placeholder="Dự án này để làm gì? Cả đội sẽ đọc câu này." value=${muc_dich} onInput=${(e) => dat_md(e.target.value)}></textarea></label>
    <button class="nut nho" style="align-self: flex-start" disabled=${!muc_dich.trim()} onClick=${goi_y}>Gợi ý đội theo mục đích</button>
    <${OTaiLieu} ds=${tai_lieu} dat=${dat_tl} />
    <span class="nhan">Các AI được dùng trong dự án</span>
    <${ChonNhieuAI} tt=${tt} ds=${Object.keys(tt.ten_ai).map((a) => ({ ai: a }))} chon=${ai_dung} dat=${dat_ai_dung} />
    <${Nhom} ten="Lệnh kiểm tra và build" mo_ta=${[test && "test", kiem && "kiểm lỗi", build && "build"].filter(Boolean).join(", ") || "Chưa đặt lệnh nào"}>
    <label class="nhan" for="da-test">Lệnh test (cổng kiểm tra)</label>
    <input id="da-test" class="o-chu mono" value=${test} placeholder="ví dụ: python -B -m unittest" onInput=${(e) => dat_test(e.target.value)} />
    <label class="nhan" for="da-kiem">Lệnh kiểm lỗi hoặc kiểm kiểu</label>
    <input id="da-kiem" class="o-chu mono" value=${kiem} placeholder="ví dụ: npm run lint" onInput=${(e) => dat_kiem(e.target.value)} />
    <p class="ghi-chu">Chạy trong thư mục của việc khi nhân viên báo xong (trước khi trưởng nhóm đọc code), và chạy lại trên dự án chính sau khi gộp. Hỏng thì app hoàn tác lần gộp.</p>
    <label class="nhan" for="da-build">Lệnh build (nút “Chạy build”, không tốn token)</label>
    <input id="da-build" class="o-chu mono" value=${build} placeholder="ví dụ: npm run build" onInput=${(e) => dat_build(e.target.value)} />
    </${Nhom}>
    <label class="cong-tac"><input role="switch" type="checkbox" checked=${da.truong_nhom_sua_code} onChange=${(e) => lenh("du_an_cai_dat", { truong_nhom_sua_code: e.target.checked })} />
      Cho trưởng nhóm sửa code trong dự án chính</label>
    <label class="cong-tac"><input role="switch" type="checkbox" checked=${da.tu_phan_vai} onChange=${(e) => lenh("du_an_cai_dat", { tu_phan_vai: e.target.checked })} />
      Tự phân vai (trưởng nhóm tự sắp đội rồi báo lại)</label>
    <label class="cong-tac"><input role="switch" type="checkbox" checked=${da.thu_giai_doan} onChange=${(e) => lenh("du_an_cai_dat", { thu_giai_doan: e.target.checked })} />
      Chạy thử cuối mỗi giai đoạn</label>
    <p class="ghi-chu">Người vai Kiểm thử chạy thử phần vừa xong rồi mới mở giai đoạn sau. Tốn thêm 1 lượt mỗi giai đoạn; có lỗi thì thêm lượt để sửa và thử lại một lần.</p>
    <p class="ghi-chu">Thư mục dự án: ${da.duong_dan}</p>
    <div class="nhom-nut" style="justify-content: flex-end"><button class="nut chinh" onClick=${luu}>Lưu</button></div>
  </${Hop}>`;
}

export function HopThanhVien({ tt, ma, lenh, dong, bao, xac_nhan }) {
  const t = ma ? tt.doi.find((x) => x.ma === ma) : null;
  const [d, dat] = useState(() => t ? { ten: t.ten, vai: t.vai, nhiem_vu: t.nhiem_vu, ai: t.ai, ai_du_phong: t.ai_du_phong, mo_hinh: t.mo_hinh || "", muc_nghi: t.muc_nghi,
    nguong_token: t.nguong_token || "" } : { ten: "", vai: "Lập trình", nhiem_vu: "", ai: tt.du_an.ai_dung[0], ai_du_phong: "", mo_hinh: "", muc_nghi: "", nguong_token: "" });
  const o = (k, v) => dat({ ...d, [k]: v });
  const luu = async (e) => {
    e.preventDefault();
    const kq = t ? await lenh("sua_thanh_vien", { ma, ...d, nguong_token: d.nguong_token ? +d.nguong_token : null })
      : await lenh("them_thanh_vien", d);
    if (kq.ok) { bao(t ? "Đã lưu." : `Đã thêm ${d.ten}.`); dong(); }
  };
  const xoa = async () => {
    if (await xac_nhan(`Bỏ ${t.ten} khỏi đội?`) && (await lenh("xoa_thanh_vien", { ma })).ok) dong();
  };
  return html`<${Hop} tieu_de=${t ? "Cài đặt " + t.ten : "Thêm nhân viên"} dong=${dong}>
    <form onSubmit=${luu} style="display: flex; flex-direction: column; gap: 10px">
      <label class="nhan">Tên <input class="o-chu" value=${d.ten} onInput=${(e) => o("ten", e.target.value)} /></label>
      <label class="nhan">Vai <span class="o-vai"><${AnhVai} ...${d} la_truong_nhom=${t && t.la_truong_nhom} anh=${t && t.anh} />
        <input class="o-chu" list="vai-co-san" value=${d.vai} onInput=${(e) => o("vai", e.target.value)} /></span></label>
      ${t && html`<${ChonAnh} t=${t} lenh=${lenh} />`}
      <datalist id="vai-co-san">${TEN_NGHE.map((x) => html`<option key=${x} value=${x} />`)}</datalist>
      <label class="nhan">Nhiệm vụ <textarea class="o-chu" rows="2" value=${d.nhiem_vu} onInput=${(e) => o("nhiem_vu", e.target.value)}></textarea></label>
      <label class="nhan">AI ngồi ghế này
        <${ChonAI} tt=${tt} nhan="AI ngồi ghế này" ds=${tt.du_an.ai_dung} gia_tri=${d.ai} dat=${(v) => dat({ ...d, ai: v, mo_hinh: "", muc_nghi: "" })} /></label>
      <${ChonMoHinh} ai=${d.ai} ten_ai=${tt.ten_ai[d.ai]} mo_hinh=${d.mo_hinh} muc_nghi=${d.muc_nghi} lenh=${lenh} dat=${(x) => dat({ ...d, ...x })} />
      <label class="nhan">AI dự phòng khi hết lượt
        <${ChonAI} tt=${tt} nhan="AI dự phòng" ds=${tt.du_an.ai_dung.filter((a) => a !== d.ai)} trong="Không có" gia_tri=${d.ai_du_phong} dat=${(v) => o("ai_du_phong", v)} /></label>
      ${t && t.ai !== d.ai && html`<p class="ghi-chu">Đổi AI: phiên mới sẽ đọc bản bàn giao rồi làm tiếp, việc đang dở được giữ lại.</p>`}
      ${t && html`<label class="nhan">Ngưỡng token riêng (để trống = dùng ngưỡng chung ${gon(tt.cai_dat.nguong_token)})
        <input class="o-chu" type="number" min="10000" step="1000" value=${d.nguong_token} onInput=${(e) => o("nguong_token", e.target.value)} /></label>`}
      <div class="nhom-nut" style="justify-content: space-between">
        <span>${t && !t.la_truong_nhom && html`<button type="button" class="nut nguy" onClick=${xoa}>Bỏ khỏi đội</button>`}</span>
        <button class="nut chinh" type="submit">${t ? "Lưu" : "Thêm"}</button></div>
    </form>
  </${Hop}>`;
}

// Đổi ảnh đại diện của một người: chọn trong bộ ảnh có sẵn, tải ảnh lên, hay về ảnh theo chức danh. Lưu ngay.
function ChonAnh({ t, lenh }) {
  const [mo, dat_mo] = useState(false);
  const dat = async (x) => { if ((await lenh("dat_anh", { ma: t.ma, ...x })).ok) dat_mo(false); };
  const tai = async (e) => {
    const f = e.target.files[0];
    e.target.value = "";
    if (f) { const a = await doc_anh(f, 256); await dat({ tai: a.slice(a.indexOf(",") + 1) }); }
  };
  return html`<div class="nhan">Ảnh đại diện
    <div class="nhom-nut" style="align-items: center"><span class=${"av to-av " + t.ai}><${Chibi} ...${t} /></span>
      <button type="button" class="nut nho" aria-expanded=${mo} onClick=${() => dat_mo(!mo)}>${mo ? "Đóng" : "Đổi ảnh"}</button>
      <label class="nut nho">Tải ảnh lên<input type="file" accept="image/*" hidden onChange=${tai} /></label>
      ${t.anh && html`<button type="button" class="nut nho trong" onClick=${() => dat({ chon: "" })}>Về ảnh theo chức danh</button>`}</div>
    ${mo && html`<div class="luoi-anh">${DS_ANH.map(([tep, ten]) => html`<button type="button" key=${tep} title=${ten} aria-label=${ten}
      class=${t.anh === "vai:" + tep ? "dang-chon" : ""} onClick=${() => dat({ chon: "vai:" + tep })}><img src=${duong_anh(tep)} alt="" loading="lazy" /></button>`)}</div>`}
  </div>`;
}

// "Xem chi tiết": hạn mức và ngữ cảnh của một người. Mở là app hỏi lại số mới, không tốn lượt.
export function HopHanMuc({ tt, ma, lenh, dong, mo_hop }) {
  const t = tt.doi.find((x) => x.ma === ma);
  const [kq, dat_kq] = useState(null);
  const tai = async () => { dat_kq(null); dat_kq(await lenh("xem_han_muc", { ma })); };
  useEffect(() => { tai(); }, []);
  if (!t) return null;
  const ai = tt.ten_ai[t.ai] || t.ai, phan = (kq && kq.phan) || [];
  const tong = phan.reduce((a, x) => a + x.so, 0) || t.ngu_canh, ti_le = (n) => n / t.nguong * 100;
  const pt = (n) => ti_le(n).toLocaleString("vi-VN", { maximumFractionDigits: 1 }) + "%";
  return html`<${Hop} tieu_de=${`${t.ten} · hạn mức và ngữ cảnh`} dong=${dong}>
    <div class="dau-muc"><h3>Hạn mức còn lại</h3>
      <button class="nut nho trong" disabled=${!kq} onClick=${tai}>${kq ? "Làm mới" : "Đang hỏi…"}</button></div>
    ${t.nhom_luot.map((n) => html`<section class="nhom-han-muc" key=${n.ten}><h4 class=${n.dang_dung ? "dang-dung" : ""}>${n.ten}</h4>
      ${n.cua_so.map((c) => html`<${DongHanMuc} key=${c.ten} c=${c} />`)}</section>`)}
    ${!t.luot.cua_so.length && html`<p class="ghi-chu">${t.luot.chu}</p>`}
    <p class="ghi-chu">${kq && !kq.cap_nhat ? (t.ai === "codex" ? "Codex chỉ cho hỏi số mới khi đang kết nối. " : "Chưa hỏi được số mới. ") : ""}${t.luot.luc > 0 ? `Số cập nhật lúc ${ngay_gio(t.luot.luc)}.` : ""}</p>

    <div class="dau-muc"><h3>Ngữ cảnh</h3><span>${gon(tong)} / ${gon(t.nguong)} token</span></div>
    <span class=${"thanh-muc to " + (phan.length ? "" : muc_dung(ti_le(tong)))}>
      ${phan.length ? phan.map((x, i) => html`<i key=${x.ten} class=${"mau-" + i % 6} style=${`width: ${ti_le(x.so)}%`}></i>`)
        : html`<i style=${`width: ${Math.min(ti_le(tong), 100)}%`}></i>`}</span>
    <ul class="ds-phan">
      ${phan.map((x, i) => html`<li key=${x.ten}><i class=${"mau-" + i % 6}></i><span>${x.ten}</span><span>${gon(x.so)}</span><b>${pt(x.so)}</b></li>`)}
      ${!phan.length && html`<li><i class="mau-0"></i><span>Đã dùng</span><span>${gon(tong)}</span><b>${pt(tong)}</b></li>`}
      ${tong <= t.nguong ? html`<li><i></i><span>Còn trống tới mức nén</span><span>${gon(t.nguong - tong)}</span><b>${pt(t.nguong - tong)}</b></li>`
        : html`<li><i></i><span>Quá mức nén</span><span>${gon(tong - t.nguong)}</span><b>${pt(tong - t.nguong)}</b></li>`}
    </ul>
    ${tong > t.nguong && html`<p class="ghi-chu">AI chỉ nén được giữa hai lượt, không nén giữa chừng một lượt.${" "}
      ${t.dang_chay ? "Lượt này xong, tin kế tiếp gửi cho người này sẽ được nén trước." : "Tin kế tiếp gửi cho người này sẽ được nén trước, không cần làm gì thêm."}</p>`}
    ${kq && !phan.length && html`<p class="ghi-chu">${["claude", "deepseek"].includes(t.ai) ? "Nhắn cho người này một tin để mở kết nối thì mới xem được từng phần." : `${ai} chỉ cho biết tổng, không chia từng phần.`}</p>`}
    <div class="dau-muc"><p class="ghi-chu">Đầy ${gon(t.nguong)} token thì AI tự tóm tắt phiên cũ rồi làm tiếp ở phiên mới. Mức thấp hơn thì đỡ tốn lượt hơn.</p>
      <button class="nut nho" onClick=${() => mo_hop({ loai: "thanh_vien", ma })}>Đổi mức</button></div>
  </${Hop}>`;
}

export function HopXacNhan({ chu, tra_loi }) {
  return html`<${Hop} tieu_de="Xác nhận" dong=${() => tra_loi(false)}>
    <p>${chu}</p>
    <div class="nhom-nut" style="justify-content: flex-end">
      <button class="nut" onClick=${() => tra_loi(false)}>Thôi</button>
      <button class="nut chinh" onClick=${() => tra_loi(true)}>Đồng ý</button></div>
  </${Hop}>`;
}

export function HopDiff({ ma, tieu_de, dong }) {
  const [diff, dat] = useState("Đang tải…");
  useEffect(() => { goi("xem_diff", { ma }).then((kq) => dat(kq.ok ? kq.diff || "(không có thay đổi)" : kq.loi)); }, []);
  return html`<${Hop} tieu_de=${tieu_de} dong=${dong} rong=${true}>
    <pre class="diff">${diff.split("\n").map((d) => html`<span class=${d.startsWith("+") && !d.startsWith("+++") ? "them" : d.startsWith("-") && !d.startsWith("---") ? "bot" : d.startsWith("@@") ? "phu" : ""}>${d || " "}</span>`)}</pre>
  </${Hop}>`;
}

export function HopQuayLai({ tt, ma, lenh, dong }) {
  const [ds, dat] = useState(null), [chon, dat_chon] = useState(null), [dang, dat_dang] = useState(false);
  useEffect(() => { goi("ds_moc", { ma }).then((k) => dat(k.moc || [])); }, []);
  const v = tt.viec.find((x) => x.ma === ma);
  const ve = async () => {
    dat_dang(true);
    const kq = await lenh("quay_lai", { ma, id: chon.id });
    dat_dang(false);
    if (kq.ok) dong();
  };
  return html`<${Hop} tieu_de=${ma ? `Quay lại: việc #${ma}` : "Quay lại: dự án chính"} dong=${dong} rong=${true}>
    <p class="ghi-chu">${ma ? `${v ? v.tieu_de + ". " : ""}Chọn một mốc để đưa tệp của việc về đúng lúc đó. Nhân viên sẽ dừng lại, được báo là bạn bỏ hướng vừa làm, và chờ bạn nhắn hướng mới.`
      : "Mỗi lần đưa một việc vào dự án chính là một mốc. Quay lại thì cả nhóm dừng và chờ bạn nhắn hướng mới."} Bản hiện tại cũng được giữ thành một mốc, đổi ý thì lấy lại được.</p>
    ${!ds ? html`<p>Đang tải…</p>` : ds.length < 2 ? html`<p>Chưa có mốc nào để quay lại. ${ma ? "App tự lưu mốc sau mỗi lượt làm có đổi tệp, và khoảng mỗi phút khi đang làm." : "Mỗi lần bạn đưa một việc vào dự án chính thì có thêm một mốc."}</p>` : html`
      <div class="ds-moc" role="radiogroup" aria-label="Các mốc">${ds.map((m, i) => html`<label key=${m.id} class=${chon === m ? "chon" : ""}>
        <input type="radio" name="moc" checked=${chon === m} onChange=${() => dat_chon(m)} disabled=${!ma && i === 0} />
        <span class="gio">${ngay_gio(m.luc)}</span>
        <span class="noi"><b>${m.ten}</b>${i === 0 && html` <span class="nhan-nho xanh">${ma ? "Mới nhất" : "Hiện tại"}</span>`}
          ${m.tep.length > 0 && html`<small>Đổi: ${m.tep.slice(0, 4).join(", ")}${m.tep.length > 4 ? ` và ${m.tep.length - 4} tệp nữa` : ""}</small>`}</span></label>`)}</div>
      <div class="nhom-nut"><button class="nut chinh" disabled=${!chon || dang} onClick=${ve}>${dang ? "Đang quay lại…" : chon ? `Quay lại mốc ${ngay_gio(chon.luc)}` : "Chọn một mốc"}</button>
        <button class="nut" onClick=${dong}>Thôi</button></div>`}
  </${Hop}>`;
}

export function HopNhatKy({ tt, ma, tieu_de, dong }) {
  const [kq, dat] = useState(null);
  useEffect(() => { goi("nhat_ky_viec", { ma }).then(dat); }, []);
  const v = tt.viec.find((x) => x.ma === ma);
  return html`<${Hop} tieu_de=${tieu_de} dong=${dong} rong=${true}>
    ${v && html`<div class="ghi-chu">Mục tiêu: ${v.muc_tieu}<br />Tiêu chí xong: ${v.tieu_chi.join("; ") || "—"}<br />
      Phạm vi: ${v.pham_vi.join(", ") || "không giới hạn"} · Thư mục: ${v.thu_muc || "—"} · Nhánh: ${v.nhanh || "—"}</div>`}
    ${v && v.cong && html`<pre class="ds-tep nho">${v.cong}</pre>`}
    ${!kq ? html`<p>Đang tải…</p>` : html`
      <b>Bản bàn giao</b>
      <pre class="ds-tep nho">${Object.entries(kq.ban_giao || {}).map(([k, x]) => `## ${k}\n${x || "(chưa có)"}\n`).join("\n")}</pre>
      <b>Nhật ký</b>
      <div class="phong-nho">${(kq.tin || []).map((m) => html`<div class="dong-tin" key=${m.id}><span class="gio">${new Date(m.luc * 1000).toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" })}</span>
        <span class="noi"><b>${m.nguoi === "nguoi_dung" ? "Bạn" : m.nguoi === "he_thong" ? "Hệ thống" : (tt.doi.find((t) => t.ma === m.nguoi) || {}).ten || m.nguoi}: </b>${m.noi_dung}</span></div>`)}</div>`}
  </${Hop}>`;
}
