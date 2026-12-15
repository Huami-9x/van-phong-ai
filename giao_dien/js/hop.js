// Hộp thoại: Cài đặt, Mở thư mục, Dự án mới.
import { html, useEffect, useRef, useState } from "../thu-vien/preact-htm.module.js";
import { chon_thu_muc, goi } from "./api.js";
import { MAU_THU } from "./chu-de.js";
import { BT } from "./tien-ich.js";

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

export function HopCaiDat({ tt, lenh, dong, bao }) {
  const gd = tt.giao_dien;
  const [so, dat_so] = useState({
    agy: tt.cai_dat.gioi_han_moi_gio.antigravity ?? 0, claude: tt.cai_dat.gioi_han_moi_gio.claude ?? 0,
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
      gioi_han_moi_gio: { antigravity: +so.agy || 0, claude: +so.claude || 0 }, toi_da_luot_noi_bo: +so.noi_bo || 8,
      canh_treo: { im_phut: +so.im || 5, toi_da_phut: +so.toi_da || 60 }, giu_nhat_ky_ngay: +so.nk || 0,
      nguong_token: +so.nguong || 80000, tu_danh_thuc_moi_ngay: +so.tdt || 0 });
    if (kq.ok) { bao("Đã lưu cài đặt."); dong(); }
  };
  return html`<${Hop} tieu_de="Cài đặt" dong=${dong}>
    <label class="nhan">Giao diện</label>
    <div class="chon-che-do" role="group" aria-label="Chế độ sáng tối">
      ${[["sang", "Sáng"], ["toi", "Tối"], ["he_thong", "Theo hệ thống"]].map(([id, ten]) => html`<button key=${id} class="nut"
        aria-pressed=${gd.che_do === id} onClick=${() => lenh("giao_dien", { che_do: id })}>${ten}</button>`)}
    </div>
    <p class="ghi-chu">“Theo hệ thống” dùng chủ đề sáng khi Windows đang sáng và chủ đề tối khi Windows đang tối. Bấm chủ đề là đổi ngay.</p>
    <label class="nhan">Chủ đề sáng</label>${luoi("sang", "chu_de_sang")}
    <label class="nhan">Chủ đề tối</label>${luoi("toi", "chu_de_toi")}
    <label class="nhan">Giới hạn lượt gọi trong 60 phút (0 = không giới hạn)</label>
    ${o("agy", "Antigravity")}${o("claude", "Claude")}
    <label class="nhan">Làm việc</label>
    ${o("noi_bo", "tin nội bộ liên tiếp giữa các AI thì tạm dừng chờ bạn")}
    ${o("im", "phút AI im lặng trong một lượt thì hỏi bạn có dừng không")}
    ${o("toi_da", "phút một lượt chạy thì app tự dừng")}
    ${o("nk", "ngày giữ nhật ký từng lượt chạy", "(0 = giữ mãi)")}
    ${o("nguong", "token ngữ cảnh thì mở phiên mới kèm bản bàn giao", "(mỗi người đặt riêng được trong ⚙)")}
    ${o("tdt", "lần app tự nhắc AI làm tiếp mỗi ngày", "(0 = không tự nhắc)")}
    <div class="nhom-nut" style="justify-content: flex-end"><button class="nut chinh" onClick=${luu}>Lưu</button></div>
  </${Hop}>`;
}

function OThuMuc({ id, gia_tri, dat, nhan }) {
  return html`<label class="nhan" for=${id}>${nhan}</label>
    <div class="hang-so" style="flex-wrap: nowrap">
      <input id=${id} class="o-chu" placeholder="Ví dụ: C:\\Claude\\du-an-cua-toi" value=${gia_tri} onInput=${(e) => dat(e.target.value)} />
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

export function HopDuAnMoi({ lenh, dong }) {
  const [cha, dat_cha] = useState("C:\\Claude");
  const [ten, dat_ten] = useState("");
  const [loi, dat_loi] = useState("");
  const tao = async (e) => {
    e.preventDefault();
    const kq = await lenh("tao_du_an", { thu_muc_cha: cha, ten }, true);
    if (kq.ok) dong(); else dat_loi(kq.loi);
  };
  return html`<${Hop} tieu_de="Dự án mới" dong=${dong}>
    <form onSubmit=${tao} style="display: flex; flex-direction: column; gap: 10px">
      <${OThuMuc} id="moi-cha" gia_tri=${cha} dat=${dat_cha} nhan="Đặt trong thư mục" />
      <label class="nhan" for="moi-ten">Tên dự án</label>
      <input id="moi-ten" class="o-chu" placeholder="Ví dụ: quay-video-dong-hang" value=${ten} onInput=${(e) => dat_ten(e.target.value)} />
      <p class="ghi-chu">App tạo thư mục, chạy git init và tạo commit đầu tiên.</p>
      ${loi && html`<p class="canh-bao" role="alert">${loi}</p>`}
      <div class="nhom-nut" style="justify-content: flex-end"><button class="nut chinh" type="submit">Tạo dự án</button></div>
    </form>
  </${Hop}>`;
}

export function HopCaiDatDuAn({ tt, lenh, dong, bao }) {
  const da = tt.du_an;
  const [test, dat_test] = useState(da.lenh_kiem.test || "");
  const [kiem, dat_kiem] = useState(da.lenh_kiem.kiem_loi || "");
  const [build, dat_build] = useState(da.lenh_build || "");
  const luu = async () => {
    const kq = await lenh("du_an_cai_dat", { lenh_kiem: { test, kiem_loi: kiem }, lenh_build: build });
    if (kq.ok) { bao("Đã lưu cài đặt dự án."); dong(); }
  };
  return html`<${Hop} tieu_de=${"Cài đặt dự án " + da.ten} dong=${dong}>
    <label class="nhan" for="da-test">Lệnh test (cổng kiểm tra)</label>
    <input id="da-test" class="o-chu mono" value=${test} placeholder="ví dụ: python -B -m unittest" onInput=${(e) => dat_test(e.target.value)} />
    <label class="nhan" for="da-kiem">Lệnh kiểm lỗi hoặc kiểm kiểu</label>
    <input id="da-kiem" class="o-chu mono" value=${kiem} placeholder="ví dụ: npm run lint" onInput=${(e) => dat_kiem(e.target.value)} />
    <p class="ghi-chu">Chạy trong thư mục của việc khi nhân viên báo xong (trước khi trưởng nhóm đọc code), và chạy lại trên dự án chính sau khi gộp. Hỏng thì app hoàn tác lần gộp.</p>
    <label class="nhan" for="da-build">Lệnh build (nút “Chạy build”, không tốn token)</label>
    <input id="da-build" class="o-chu mono" value=${build} placeholder="ví dụ: npm run build" onInput=${(e) => dat_build(e.target.value)} />
    <label class="cong-tac"><input type="checkbox" checked=${da.truong_nhom_sua_code} onChange=${(e) => lenh("du_an_cai_dat", { truong_nhom_sua_code: e.target.checked })} />
      Cho trưởng nhóm sửa code trong dự án chính</label>
    <label class="cong-tac"><input type="checkbox" checked=${da.tu_phan_vai} onChange=${(e) => lenh("du_an_cai_dat", { tu_phan_vai: e.target.checked })} />
      Tự phân vai (trưởng nhóm tự sắp đội rồi báo lại)</label>
    <p class="ghi-chu">Thư mục dự án: ${da.duong_dan}</p>
    <div class="nhom-nut" style="justify-content: flex-end"><button class="nut chinh" onClick=${luu}>Lưu</button></div>
  </${Hop}>`;
}

export function HopThanhVien({ tt, ma, lenh, dong, bao, xac_nhan }) {
  const t = ma ? tt.doi.find((x) => x.ma === ma) : null;
  const [d, dat] = useState(() => t ? { ten: t.ten, vai: t.vai, nhiem_vu: t.nhiem_vu, ai: t.ai, mo_hinh: t.mo_hinh || "",
    nguong_token: t.nguong_token || "" } : { ten: "", vai: "Lập trình", nhiem_vu: "", ai: "claude", mo_hinh: "", nguong_token: "" });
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
      <label class="nhan">Vai <input class="o-chu" list="vai-co-san" value=${d.vai} onInput=${(e) => o("vai", e.target.value)} /></label>
      <datalist id="vai-co-san"><option value="Lập trình" /><option value="Kiểm thử" /><option value="Thiết kế" /></datalist>
      <label class="nhan">Nhiệm vụ <textarea class="o-chu" rows="2" value=${d.nhiem_vu} onInput=${(e) => o("nhiem_vu", e.target.value)}></textarea></label>
      <label class="nhan">AI ngồi ghế này
        <select class="o-chu" value=${d.ai} onChange=${(e) => o("ai", e.target.value)}>
          <option value="claude">Claude</option><option value="antigravity">Antigravity</option><option value="codex">Codex</option></select></label>
      ${t && t.ai !== d.ai && html`<p class="ghi-chu">Đổi AI: phiên mới sẽ đọc bản bàn giao rồi làm tiếp, việc đang dở được giữ lại.</p>`}
      <label class="nhan">Model (để trống = mặc định) <input class="o-chu" value=${d.mo_hinh} onInput=${(e) => o("mo_hinh", e.target.value)} /></label>
      ${t && html`<label class="nhan">Ngưỡng token riêng (để trống = dùng ngưỡng chung ${tt.cai_dat.nguong_token.toLocaleString("vi-VN")})
        <input class="o-chu" type="number" min="10000" step="1000" value=${d.nguong_token} onInput=${(e) => o("nguong_token", e.target.value)} /></label>`}
      <div class="nhom-nut" style="justify-content: space-between">
        <span>${t && !t.la_truong_nhom && html`<button type="button" class="nut nguy" onClick=${xoa}>Bỏ khỏi đội</button>`}</span>
        <button class="nut chinh" type="submit">${t ? "Lưu" : "Thêm"}</button></div>
    </form>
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
