// Trang Kỹ năng, Bộ nhớ (bộ nhớ, bài học, bài thử, tự nâng cấp tầng 2), Tài khoản.
import { html, useEffect, useState } from "../thu-vien/preact-htm.module.js";
import { chon_thu_muc } from "./api.js";

function dung_du_lieu(lenh, ten, d = {}) {
  const [kq, dat] = useState(null);
  const tai = async () => { const r = await lenh(ten, d, true); if (r.ok) dat(r); };
  useEffect(() => { tai(); }, []);
  return [kq, tai];
}

// ---------------- Kỹ năng ----------------
const NhanBo = ({ chu, nhan_bo, bo }) => html`<span class="nhan-nho xam nhan-ky-nang">${chu}
  <button aria-label=${nhan_bo} title=${nhan_bo} onClick=${bo}>×</button></span>`;

// Trang của dự án: chỉ kỹ năng của đội này, và kỹ năng riêng từng người tự ghi.
export function TrangKyNang({ tt, lenh, bao }) {
  const [kq, tai] = dung_du_lieu(lenh, "ky_nang");
  if (!kq) return html`<main class="trang"><p class="dang-tai">Đang tải…</p></main>`;
  const mo_ta = Object.fromEntries(kq.kho.map((k) => [k.ten, k.mo_ta]));
  const chung = tt.du_an.ky_nang_chung;
  const hang = (ma, ten, vai, ds, luu) => html`<tr key=${ma}>
    <td><b>${ten}</b><div class="ghi-chu">${vai}</div></td>
    <td><div class="hang-so">${ds.filter((x) => x in mo_ta).map((x) => html`<span key=${x} title=${mo_ta[x]}><${NhanBo} chu=${x} nhan_bo=${`Bỏ ${x} khỏi ${ten}`} bo=${() => luu(ds.filter((y) => y !== x))} /></span>`)}
      <select class="o-chu" style="width: auto" aria-label=${`Thêm kỹ năng cho ${ten}`} value="" onChange=${(e) => { const x = e.target.value; e.target.value = ""; if (x) luu([...ds, x]); }}>
        <option value="">+ Thêm…</option>${kq.kho.filter((k) => !ds.includes(k.ten) && !chung.includes(k.ten)).map((k) => html`<option key=${k.ten} value=${k.ten}>${k.ten}</option>`)}</select>
    </div></td></tr>`;
  return html`<main class="trang" id="noi-dung">
    <div class="dau-trang"><h1>Kỹ năng</h1><span class="phu">Của đội trong dự án này</span><span class="gian"></span>
      <button class="nut" onClick=${() => lenh("chia_ky_nang")}>Chia theo vai</button></div>
    <section class="phong" aria-label="Kỹ năng theo vai">
      <p class="ghi-chu">Mỗi người chỉ thấy tên kỹ năng của mình, cần cái nào mới mở cái đó nên đỡ tốn token. “Chia theo vai” thêm kỹ năng từ Kho kỹ năng của app cho đúng vai, không gỡ gì.</p>
      <table class="bang"><thead><tr><th>Người</th><th>Kỹ năng</th></tr></thead><tbody>
        ${hang("", "Cả đội", "Ai cũng có", chung, (ds) => lenh("du_an_cai_dat", { ky_nang_chung: ds }))}
        ${tt.doi.map((t) => hang(t.ma, t.ten, t.vai, t.ky_nang, (ds) => lenh("sua_thanh_vien", { ma: t.ma, ky_nang: ds })))}</tbody></table>
    </section>
    <section class="phong" aria-label="Kỹ năng riêng">
      <b>Kỹ năng riêng từng người</b>
      <p class="ghi-chu">Mỗi người tự đúc kết khi làm việc, chỉ người đó dùng, chỉ trong dự án này. Lưu không cần bạn duyệt; chạy script kèm theo thì vẫn xét duyệt như mọi lệnh.</p>
      ${!kq.rieng.length && html`<p class="trong-rong">Chưa ai ghi kỹ năng nào.</p>`}
      ${tt.doi.map((t) => [t, kq.rieng.filter((k) => k.ma_tv === t.ma)]).filter(([, ds]) => ds.length).map(([t, ds]) => html`<div key=${t.ma}>
        <h3>${t.ten}</h3>
        ${ds.map((k) => html`<details key=${k.ten}><summary><b>${k.ten}</b> <span class="ghi-chu">${k.mo_ta}</span></summary>
          <pre class="ds-tep">${k.noi_dung}</pre>
          ${k.script.map((f) => html`<p key=${f.ten}><b>Script ${f.ten}</b></p><pre class="ds-tep">${f.noi_dung}</pre>`)}
          <button class="nut nho" onClick=${async () => { if ((await lenh("xoa_ky_nang_rieng", { ma_tv: t.ma, ten: k.ten })).ok) { bao(`Đã bỏ ${k.ten}, bản cũ nằm trong lưu trữ.`); tai(); } }}>Bỏ kỹ năng này</button>
        </details>`)}</div>`)}
    </section>
  </main>`;
}

// Trang của cả app: kho dùng cho mọi dự án, vai nào dùng kỹ năng nào.
export function TrangKhoKyNang({ lenh, bao }) {
  const [kq, tai] = dung_du_lieu(lenh, "kho_ky_nang");
  const [duong, dat_duong] = useState("");
  const [loc, dat_loc] = useState("");
  if (!kq) return html`<main class="trang"><p class="dang-tai">Đang tải…</p></main>`;
  const them = async () => {
    const r = await lenh("them_ky_nang", { duong_dan: duong });
    if (r.ok) { bao(`Đã thêm kỹ năng ${r.ten}.`); dat_duong(""); tai(); }
  };
  const gan = async (ten, vai, co) => { if ((await lenh("gan_vai", { ten, vai, co })).ok) tai(); };
  const cua = (ten) => kq.vai.filter((v) => v.ky_nang.includes(ten));
  const chon = kq.vai.find((v) => v.khoa === loc);
  const ds = kq.kho.filter((k) => !loc || (loc === "?" ? !cua(k.ten).length : cua(k.ten).some((v) => v.khoa === loc)));
  return html`<main class="trang" id="noi-dung">
    <div class="dau-trang"><h1>Kho kỹ năng</h1><span class="phu">Của cả app, mọi dự án dùng chung</span></div>
    <section class="phong">
      <b>Thêm kỹ năng từ một thư mục trên máy</b>
      <p class="ghi-chu">Thư mục phải có tệp SKILL.md. App chép thư mục vào kho.</p>
      <div class="hang-so" style="flex-wrap: nowrap">
        <label class="an-chu" for="kn-duong">Thư mục kỹ năng</label>
        <input id="kn-duong" class="o-chu" style="width: auto; flex: 1" placeholder="Ví dụ: C:\\ky-nang\\viet-test" value=${duong} onInput=${(e) => dat_duong(e.target.value)} />
        <button class="nut" onClick=${async () => { const d = await chon_thu_muc(); if (d) dat_duong(d); }}>Chọn…</button>
        <button class="nut chinh" onClick=${them}>Thêm</button>
      </div>
    </section>
    <section class="phong" aria-label="Kho kỹ năng">
      <div class="hang-so"><label>Xem theo vai <select class="o-chu" style="width: auto" value=${loc} onChange=${(e) => dat_loc(e.target.value)}>
          <option value="">Tất cả (${kq.kho.length})</option><option value="?">Chưa gắn vai nào</option>
          ${kq.vai.map((v) => html`<option key=${v.khoa} value=${v.khoa}>${v.ten} (${v.ky_nang.length})</option>`)}</select></label>
        ${chon && !chon.co_san && html`<button class="nut nho" onClick=${async () => { if ((await lenh("quen_vai", { khoa: loc })).ok) { bao(`Đã quên vai ${chon.ten}.`); dat_loc(""); tai(); } }}>Quên vai này</button>`}</div>
      <p class="ghi-chu">Lập dự án hay thêm người thì app chia kỹ năng theo vai ở đây, không tốn lượt. Vai mới, hoặc kỹ năng chưa gắn vai nào, thì trưởng nhóm chọn một lần rồi app nhớ.</p>
      <datalist id="ds-vai">${kq.vai.map((v) => html`<option key=${v.khoa} value=${v.ten} />`)}</datalist>
      <table class="bang"><thead><tr><th>Kỹ năng</th><th>Vai được dùng</th></tr></thead>
        <tbody>${ds.map((k) => html`<tr key=${k.ten}>
          <td><details><summary><b>${k.ten}</b><div class="ghi-chu">${k.mo_ta}</div></summary><pre class="ds-tep">${k.noi_dung}</pre></details></td>
          <td><div class="hang-so">${cua(k.ten).map((v) => html`<${NhanBo} key=${v.khoa} chu=${v.ten} nhan_bo=${`Bỏ ${k.ten} khỏi vai ${v.ten}`} bo=${() => gan(k.ten, v.ten, false)} />`)}
            <form class="hang-so" style="flex-wrap: nowrap" onSubmit=${(e) => { e.preventDefault(); const o = e.target.elements.vai; if (o.value.trim()) gan(k.ten, o.value, true); o.value = ""; }}>
              <input name="vai" list="ds-vai" class="o-chu" maxlength="40" placeholder="Thêm vai…" aria-label=${`Thêm vai cho ${k.ten}`} /><button class="nut nho" type="submit">Gắn</button></form>
          </div></td></tr>`)}</tbody></table>
      ${!ds.length && html`<p class="trong-rong">Không có kỹ năng nào.</p>`}
    </section>
  </main>`;
}

// ---------------- Bộ nhớ ----------------
function SuaBoNho({ tt, muc, lenh, xong }) {
  const [d, dat] = useState(muc || { pham_vi: "chung", ma_tv: "", tep: "", mo_ta: "", noi_dung: "" });
  const o = (k, v) => dat({ ...d, [k]: v });
  return html`<div class="the-hoi">
    <div class="hang-so">
      <label>Thuộc <select class="o-chu" value=${d.pham_vi + ":" + d.ma_tv} disabled=${!!muc}
        onChange=${(e) => { const [p, m] = e.target.value.split(":"); dat({ ...d, pham_vi: p, ma_tv: m || "" }); }}>
        <option value="chung:">Bộ nhớ chung</option>${tt.doi.map((t) => html`<option value=${"rieng:" + t.ma}>Sổ tay của ${t.ten}</option>`)}
      </select></label>
      <label style="flex: 1">Tên tệp <input class="o-chu" value=${d.tep} disabled=${!!muc} onInput=${(e) => o("tep", e.target.value)} /></label>
    </div>
    <label>Mô tả một dòng (hiện trong mục lục) <input class="o-chu" value=${d.mo_ta} onInput=${(e) => o("mo_ta", e.target.value)} /></label>
    <label>Nội dung <textarea class="o-chu" rows="6" value=${d.noi_dung} onInput=${(e) => o("noi_dung", e.target.value)}></textarea></label>
    <div class="nhom-nut"><button class="nut chinh nho" onClick=${async () => { if ((await lenh("ghi_bo_nho", d)).ok) xong(); }}>Lưu</button>
      <button class="nut trong nho" onClick=${() => xong(false)}>Hủy</button></div>
  </div>`;
}

export function TrangBoNho({ tt, lenh, bao, xac_nhan }) {
  const [kq, tai] = dung_du_lieu(lenh, "kien_thuc");
  const [sua, dat_sua] = useState(null);
  const [ld, dat_ld] = useState(null);
  useEffect(() => { if (kq && !ld) dat_ld(kq.loi_dan_them); }, [kq]);
  if (!kq) return html`<main class="trang"><p class="dang-tai">Đang tải…</p></main>`;
  const kn = kq.kinh_nghiem.filter((b) => !b.thay_boi), da_thay = kq.kinh_nghiem.filter((b) => b.thay_boi);
  const ten_tv = (m) => (tt.doi.find((t) => t.ma === m) || {}).ten || m;
  const nang_cap = async () => {
    const r = await lenh("nang_cap");
    if (r.can_xac_nhan && await xac_nhan(r.chu + " Bắt đầu?")) {
      const r2 = await lenh("nang_cap", { xac_nhan: true });
      if (r2.ok) bao(r2.chu);
    }
  };
  return html`<main class="trang" id="noi-dung">
    <div class="dau-trang"><h1>Bộ nhớ</h1><span class="phu">Lưu trong ${tt.du_an.ten}\\.van-phong-ai</span></div>

    <section class="phong" aria-label="Bộ nhớ">
      <div class="dau-phong"><b>Bộ nhớ chung và sổ tay riêng</b><span class="gian"></span>
        <button class="nut nho" onClick=${() => dat_sua("moi")}>Thêm dữ kiện</button></div>
      <p class="ghi-chu">AI chỉ được nạp mục lục (tên tệp và mô tả), cần thì tự mở tệp. Bỏ một dữ kiện thì app chuyển sang lưu trữ, không xóa.</p>
      ${sua === "moi" && html`<${SuaBoNho} tt=${tt} lenh=${lenh} xong=${(ok) => { dat_sua(null); if (ok !== false) tai(); }} />`}
      ${kq.bo_nho.map((m) => html`<div class="phieu" key=${m.pham_vi + m.ma_tv + m.tep}>
        <b>${m.tep} <span class="nhan-nho xam">${m.pham_vi === "chung" ? "chung" : "sổ tay " + ten_tv(m.ma_tv)}</span></b>
        <span class="phu">${m.mo_ta}</span>
        ${sua === m ? html`<${SuaBoNho} tt=${tt} muc=${m} lenh=${lenh} xong=${(ok) => { dat_sua(null); if (ok !== false) tai(); }} />`
          : html`<pre class="ds-tep">${m.noi_dung}</pre><span class="nhom-nut">
            <button class="nut trong nho" onClick=${() => dat_sua(m)}>Sửa</button>
            <button class="nut trong nho nguy" onClick=${async () => { await lenh("xoa_bo_nho", m); tai(); }}>Bỏ</button></span>`}
      </div>`)}
      ${!kq.bo_nho.length && html`<p class="trong-rong">Chưa có dữ kiện nào.</p>`}
    </section>

    <section class="phong" aria-label="Bài học">
      <b>Bài học (tự nâng cấp tầng 1)</b>
      <p class="ghi-chu">App tự ghi khi việc bị trả lại, cổng kiểm tra trượt hoặc bạn trả lại; trưởng nhóm ghi thêm bằng công cụ. Khi giao việc, app kèm 3–5 bài học khớp lĩnh vực hoặc phạm vi tệp.</p>
      <table class="bang"><thead><tr><th>Mã</th><th>Lĩnh vực</th><th>Triệu chứng</th><th>Quy tắc rút ra</th><th></th></tr></thead>
        <tbody>${kq.bai_hoc.slice().reverse().map((b) => html`<tr key=${b.ma}>
          <td>${b.ma}</td><td>${b.linh_vuc}</td><td>${b.trieu_chung}</td>
          <td><textarea class="o-chu" rows="2" aria-label=${"Quy tắc " + b.ma} value=${b.quy_tac}
            onChange=${(e) => lenh("sua_bai_hoc", { ma: b.ma, quy_tac: e.target.value })}></textarea></td>
          <td><button class="nut trong nho nguy" onClick=${async () => { await lenh("sua_bai_hoc", { ma: b.ma, xoa: true }); tai(); }}>Xóa</button></td></tr>`)}</tbody></table>
      ${!kq.bai_hoc.length && html`<p class="trong-rong">Chưa có bài học nào.</p>`}
    </section>

    <section class="phong" aria-label="Kinh nghiệm chung">
      <b>Kinh nghiệm chung (mọi dự án)</b>
      <p class="ghi-chu">Trưởng nhóm tự ghi khi một việc thật cho thấy bài học dự án nào cũng dùng được. Khi giao việc, app kèm tối đa 3 bài của đúng vai, gần với việc nhất. Đổi AI vẫn còn.</p>
      ${[...new Set(kn.map((b) => b.ten_vai))].map((v) => html`<b key=${v}>${v}</b>
        <table class="bang"><thead><tr><th>Mã</th><th style="width: 100%">Quy tắc</th><th></th></tr></thead>
          <tbody>${kn.filter((b) => b.ten_vai === v).map((b) => html`<tr key=${b.ma}><td style="white-space: nowrap">${b.ma}</td>
            <td><textarea class="o-chu" rows="2" aria-label=${"Quy tắc " + b.ma} value=${b.quy_tac}
              onChange=${async (e) => { if ((await lenh("sua_kinh_nghiem", { ma: b.ma, quy_tac: e.target.value })).ok) tai(); }}></textarea>
              <div class="ghi-chu">Rút ra từ ${b.nguon.du_an}, việc #${b.nguon.viec}</div></td>
            <td><button class="nut trong nho nguy" onClick=${async () => { await lenh("sua_kinh_nghiem", { ma: b.ma, xoa: true }); tai(); }}>Xóa</button></td></tr>`)}</tbody></table>`)}
      ${!kn.length && html`<p class="trong-rong">Chưa có kinh nghiệm chung nào.</p>`}
      ${da_thay.length > 0 && html`<details><summary>Đã được thay (${da_thay.length})</summary>
        <ul class="ghi-chu">${da_thay.map((b) => html`<li key=${b.ma}>${b.ma} (${b.ten_vai}), thay bằng ${b.thay_boi}: ${b.quy_tac}</li>`)}</ul></details>`}
    </section>

    <section class="phong" aria-label="Tự nâng cấp tầng 2">
      <div class="dau-phong"><b>Tự nâng cấp tầng 2</b><span class="gian"></span>
        <button class="nut nho" onClick=${() => lenh("nho_viet_bai_thu").then(() => bao("Đã nhờ trưởng nhóm viết bài thử."))}>Nhờ trưởng nhóm viết bài thử</button>
        <button class="nut nho chinh" onClick=${nang_cap} disabled=${!kq.bai_thu.length}>Đề xuất cải tiến…</button></div>
      <p class="ghi-chu">Chỉ chạy khi bạn bấm. Trưởng nhóm đọc bài học và lịch sử trả lại rồi đề xuất “lời dặn thêm” mới. App chạy bộ bài thử với cả bản cũ và bản đề xuất, mỗi lần trong một thư mục dùng xong bỏ. Chỉ khi bản mới đạt nhiều bài hơn (hoặc bằng mà ít token hơn) mới hiện thẻ cho bạn duyệt.</p>
      <b>Bộ bài thử (${kq.bai_thu.length})${kq.bai_thu.length && kq.bai_thu.length < 5 ? " · nên có 5–15 bài" : ""}</b>
      ${kq.bai_thu.map((b) => html`<div class="phieu" key=${b.tep}><b>${b.ten || b.tep}</b><span class="phu">${b.muc_tieu}</span>
        <code>${b.lenh_kiem}</code><button class="nut trong nho nguy" style="align-self: flex-start" onClick=${async () => { await lenh("xoa_bai_thu", { tep: b.tep }); tai(); }}>Xóa</button></div>`)}
      ${kq.lich_su.length > 0 && html`<b>Các lần trước</b><ul class="ghi-chu">${kq.lich_su.slice().reverse().map((x, i) => html`<li key=${i}>${x.luc}: ${x.ap_dung === true ? "đã áp dụng" : x.ap_dung === false ? "không tốt hơn, đã bỏ" : "chờ duyệt"}${x.so_bai ? ` · mới ${x.diem_moi}/${x.so_bai}, cũ ${x.diem_cu}/${x.so_bai}, ${x.luot} lượt` : ""}</li>`)}</ul>`}
      ${ld && html`<b>Lời dặn thêm đang dùng</b>
        <label>Cho trưởng nhóm<textarea class="o-chu" rows="3" value=${ld.truong_nhom} onInput=${(e) => dat_ld({ ...ld, truong_nhom: e.target.value })}></textarea></label>
        <label>Cho nhân viên<textarea class="o-chu" rows="3" value=${ld.nhan_vien} onInput=${(e) => dat_ld({ ...ld, nhan_vien: e.target.value })}></textarea></label>
        <button class="nut nho" style="align-self: flex-start" onClick=${() => lenh("sua_loi_dan_them", ld).then((r) => r.ok && bao("Đã lưu lời dặn thêm."))}>Lưu lời dặn thêm</button>`}
    </section>
  </main>`;
}

// ---------------- Tài khoản ----------------
export function TrangTaiKhoan({ tt, lenh, bao }) {
  const [kq, tai] = dung_du_lieu(lenh, "tai_khoan");
  const [ten, dat_ten] = useState("");
  const [cn, dat_cn] = useState(null);  // null | "dang" | kết quả từng AI
  const cap_nhat = async () => { dat_cn("dang"); const r = await lenh("cap_nhat_ai"); dat_cn(r.ok ? r.ds : null); if (r.ok) tai(); };
  if (!kq) return html`<main class="trang"><p class="dang-tai">Đang kiểm tra tài khoản…</p></main>`;
  const pb = kq.phien_ban || {};
  return html`<main class="trang" id="noi-dung">
    <div class="dau-trang"><h1>Tài khoản</h1><span class="gian"></span>
      <button class="nut" onClick=${cap_nhat} disabled=${cn === "dang"}>${cn === "dang" ? "Đang cập nhật…" : "Cập nhật AI"}</button>
      <button class="nut" onClick=${tai}>Kiểm tra lại</button></div>
    <div role="status">${cn === "dang" && html`<p class="ghi-chu">Đang tìm và cài bản mới cho Claude, Antigravity. Mạng chậm có thể mất vài phút. Việc mới sẽ chờ tới khi xong.</p>`}
      ${Array.isArray(cn) && html`<ul class="ghi-chu">${cn.map((x) => html`<li key=${x.ten}><b>${x.ten}:</b> ${x.chu}</li>`)}
        <li><b>Codex:</b> tự cập nhật qua Microsoft Store.</li></ul>`}</div>
    <p class="ghi-chu">Với Claude, Antigravity và Codex, app không đọc, chép hay giữ mã đăng nhập. Bạn tự đăng nhập bằng công cụ chính thức trong cửa sổ dòng lệnh app mở ra.</p>
    <section class="phong" aria-label="Claude">
      <div class="dau-phong"><b>Claude</b><span class="phu">${pb.claude || "chưa cài"}</span><span class="gian"></span>
        ${!pb.claude && html`<button class="nut nho chinh" onClick=${() => lenh("tai_ai", { ai: "claude" })}>Tải Claude Code</button>`}</div>
      <p class="ghi-chu">Mỗi tài khoản một thư mục cấu hình riêng. Mỗi dự án chọn một tài khoản và giữ nguyên (tách việc công ty và cá nhân). Đổi tài khoản thì lượt sau mở phiên mới kèm bản bàn giao.</p>
      <table class="bang"><thead><tr><th>Tài khoản</th><th>Trạng thái</th><th>Dự án này</th><th></th></tr></thead>
        <tbody>${kq.claude.map((x) => html`<tr key=${x.ten}>
          <td>${x.nhan}</td><td>${x.mo_ta}</td>
          <td><input type="radio" name="tk-du-an" aria-label=${"Dùng " + x.nhan + " cho dự án này"} checked=${kq.dang_chon === x.ten}
            onChange=${() => lenh("du_an_cai_dat", { tai_khoan_claude: x.ten }).then(tai)} /></td>
          <td><button class="nut trong nho" onClick=${() => lenh("dang_nhap", { ai: "claude", ten: x.ten, doi: x.da_dang_nhap }).then((r) => r.ok && bao(r.chu))}>${x.da_dang_nhap ? "Đăng nhập lại" : "Đăng nhập"}</button></td></tr>`)}</tbody></table>
      <div class="hang-so" style="flex-wrap: nowrap">
        <label class="an-chu" for="tk-ten">Tên tài khoản mới</label>
        <input id="tk-ten" class="o-chu" style="width: auto; flex: 1" placeholder="Tên tài khoản mới, ví dụ Công ty" value=${ten} onInput=${(e) => dat_ten(e.target.value)} />
        <button class="nut" onClick=${async () => { const r = await lenh("them_tai_khoan", { ten }); if (r.ok) { bao(r.chu); dat_ten(""); tai(); } }}>Thêm tài khoản</button>
      </div>
    </section>
    <section class="phong" aria-label="Antigravity">
      <div class="dau-phong"><b>Antigravity</b><span class="phu">${pb.antigravity || "chưa cài"}</span><span class="gian"></span>
        ${!pb.antigravity && html`<button class="nut nho chinh" onClick=${() => lenh("tai_ai", { ai: "antigravity" })}>Tải Antigravity</button>`}</div>
      <p>${kq.agy.mo_ta}</p>
      <p class="ghi-chu">Cả máy dùng chung một đăng nhập Antigravity. Đổi tài khoản: app mở cửa sổ chạy agy logout rồi agy login.</p>
      <div class="nhom-nut"><button class="nut nho" onClick=${() => lenh("dang_nhap", { ai: "antigravity", doi: kq.agy.da_dang_nhap }).then((r) => r.ok && bao(r.chu))}>${kq.agy.da_dang_nhap ? "Đổi tài khoản" : "Đăng nhập"}</button></div>
    </section>
    <section class="phong" aria-label="Codex">
      <div class="dau-phong"><b>Codex</b><span class="phu">${pb.codex || "chưa cài"}</span><span class="gian"></span>
        ${!pb.codex && html`<button class="nut nho chinh" onClick=${() => lenh("tai_ai", { ai: "codex" })}>Tải Codex</button>`}</div>
      <p>${kq.codex.mo_ta}</p>
      <p class="ghi-chu">Dùng CLI có sẵn trong app Codex, đăng nhập riêng cho HM Ai Office. Chỉ dùng cá nhân trên máy này.</p>
      <div class="nhom-nut"><button class="nut nho" onClick=${() => lenh("dang_nhap", { ai: "codex" }).then((r) => r.ok && bao(r.chu))}>${kq.codex.da_dang_nhap ? "Đăng nhập lại" : "Đăng nhập"}</button></div>
    </section>
    <section class="phong" aria-label="DeepSeek">
      <div class="dau-phong"><b>DeepSeek</b><span class="phu">${kq.deepseek.co_khoa ? "đã có key" : "chưa có key"}</span></div>
      <p class="ghi-chu">Chạy bằng Claude Code có sẵn trên máy, không dùng tới gói Claude của bạn. <b>Trả tiền theo token</b>, trừ vào số dư DeepSeek. Nội dung dự án mà AI đọc được gửi tới máy chủ DeepSeek.</p>
      ${kq.deepseek.co_khoa && html`<p>${kq.deepseek.so_du}</p>`}
      <form class="hang-so" style="flex-wrap: nowrap" onSubmit=${async (e) => { e.preventDefault(); const o = e.target.elements.khoa, khoa = o.value; o.value = "";
          const r = await lenh("luu_khoa_deepseek", { khoa }); if (r.ok) { bao(r.chu); tai(); } }}>
        <label class="an-chu" for="ds-khoa">Key DeepSeek</label>
        <input id="ds-khoa" name="khoa" type="password" autocomplete="off" class="o-chu" style="width: auto; flex: 1" placeholder=${kq.deepseek.co_khoa ? "Dán key mới để thay" : "Dán key, bắt đầu bằng sk-"} />
        <button class="nut chinh" type="submit">Lưu</button>
        ${kq.deepseek.co_khoa && html`<button class="nut" type="button" onClick=${async () => { if ((await lenh("xoa_khoa_deepseek")).ok) { bao("Đã xóa key DeepSeek khỏi máy."); tai(); } }}>Xóa key</button>`}
      </form>
      <p class="ghi-chu">Windows mã hóa key, chỉ tài khoản Windows này trên máy này mở được.</p>
    </section>
    <section class="phong"><b>Gắn sau</b><p class="ghi-chu">Copilot sẽ gắn ở bước 11 của lộ trình.</p></section>
  </main>`;
}
