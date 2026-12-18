// Các thẻ cần người dùng quyết.
import { html, useState } from "../thu-vien/preact-htm.module.js";
import { AnhVai } from "./chibi.js";
import { ChonAI, sap_lua_chon, ten_nguoi } from "./tien-ich.js";

// ---------- góc phải trên: xin quyền, duyệt kế hoạch, AI im lặng ----------
export function KhuQuyen({ the, lenh }) {
  const ds = the.filter((t) => ["quyen", "duyet_ke_hoach", "treo"].includes(t.loai));
  if (!ds.length) return null;
  return html`<div class="khu-quyen" aria-live="polite">
    ${ds.map((t) => t.loai === "duyet_ke_hoach" ? html`<${TheKeHoach} key=${t.id} t=${t} lenh=${lenh} />`
      : t.loai === "treo" ? html`<div class="the-quyen" role="dialog" aria-label=${t.chu} key=${t.id}>
          <div class="tieu-de">${t.chu}</div>
          <div class="nhom-nut">
            <button class="nut nguy" onClick=${() => lenh("tra_loi_the", { id: t.id, chon: "dung" })}>Dừng lượt này</button>
            <button class="nut" onClick=${() => lenh("tra_loi_the", { id: t.id, chon: "cho" })}>Chờ thêm</button>
          </div></div>`
      : html`<div class="the-quyen" role="dialog" aria-label=${t.ngan} key=${t.id}>
          <div class="tieu-de">${t.ngan}</div>
          ${t.chi_tiet && html`<pre>${t.chi_tiet}</pre>`}
          <div class="nhom-nut">
            <button class="nut chinh" onClick=${() => lenh("tra_loi_the", { id: t.id, chon: "cho_phep" })}>Cho phép</button>
            ${t.co_luon && html`<button class="nut" onClick=${() => lenh("tra_loi_the", { id: t.id, chon: "luon" })}>${t.nhan_luon || "Luôn cho phép"}</button>`}
            <button class="nut nguy" onClick=${() => lenh("tra_loi_the", { id: t.id, chon: "tu_choi" })}>Từ chối</button>
          </div></div>`)}
  </div>`;
}

function TheKeHoach({ t, lenh }) {
  const [ly_do, dat] = useState("");
  return html`<div class="the-quyen rong" role="dialog" aria-label=${t.ngan}>
    <div class="tieu-de">${t.ngan}</div>
    <pre class="ke-hoach">${t.chi_tiet}</pre>
    <label class="an-chu" for=${"kh-" + t.id}>Góp ý nếu chưa duyệt</label>
    <input id=${"kh-" + t.id} class="o-chu" placeholder="Góp ý nếu chưa duyệt (không bắt buộc)…" value=${ly_do} onInput=${(e) => dat(e.target.value)} />
    <div class="nhom-nut">
      <button class="nut chinh" onClick=${() => lenh("tra_loi_the", { id: t.id, chon: "cho_phep" })}>Duyệt kế hoạch</button>
      <button class="nut nguy" onClick=${() => lenh("tra_loi_the", { id: t.id, chon: "tu_choi", ly_do })}>Chưa duyệt</button>
    </div>
  </div>`;
}

// ---------- đưa vào dự án chính ----------
export function TheGop({ t, lenh, mo_hop }) {
  const [tra, dat_tra] = useState(false);
  const [ly_do, dat_ly_do] = useState("");
  const them = t.tep.reduce((s, f) => s + f.them, 0), bot = t.tep.reduce((s, f) => s + f.bot, 0);
  return html`<section class="the-gop" aria-label=${"Việc #" + t.viec + " sẵn sàng đưa vào dự án chính"}>
    <div class="hang">
      <div class="noi-dung">
        <b style="font-size: 15px">Việc #${t.viec} ${t.tieu_de} sẵn sàng đưa vào dự án chính</b>
        <p>${t.giao_thang ? "Nhân viên báo: " : "Trưởng nhóm đã rà soát: "}${t.tom_tat}</p>
        <p>${t.tep.length} tệp · <span class="them">+${them}</span> <span class="bot">−${bot}</span> · nhánh <code>${t.nhanh}</code></p>
        ${(t.canh_bao || []).map((c) => html`<p class="canh-bao">⚠ ${c}</p>`)}
        ${t.ra_soat === "dang" && html`<p class="ghi-chu">Người rà độc lập đang rà…</p>`}
        ${t.ra_soat === "xong" && html`<p class="ghi-chu">Người rà độc lập đã gửi nhận xét cho trưởng nhóm.</p>`}
      </div>
      <div class="nhom-nut">
        <button class="nut chinh" onClick=${() => lenh("tra_loi_the", { id: t.id, chon: "dua_vao" })}>Đưa vào dự án chính</button>
        <button class="nut" onClick=${() => mo_hop({ loai: "diff", ma: t.viec, tieu_de: `Việc #${t.viec}: phần đã đổi` })}>Xem thay đổi</button>
        <button class="nut nguy" aria-expanded=${tra} onClick=${() => dat_tra(!tra)}>Trả lại</button>
        ${!t.ra_soat && html`<button class=${"nut" + (t.goi_y_ra_soat ? " dam" : " trong")} title="Một AI khác hãng với người làm đọc phần code đã đổi"
          onClick=${() => lenh("tra_loi_the", { id: t.id, chon: "ra_soat" })}>Nhờ rà độc lập${t.goi_y_ra_soat ? " (nên làm)" : ""}</button>`}
      </div>
    </div>
    <div class="ds-tep">${t.tep.map((f) => html`<div>${f.ten} <span class="them">+${f.them}</span> <span class="bot">−${f.bot}</span></div>`)}</div>
    ${t.cong && html`<pre class="ds-tep nho">${t.cong}</pre>`}
    ${tra && html`<form class="hang" onSubmit=${(e) => { e.preventDefault(); lenh("tra_loi_the", { id: t.id, chon: "tra_lai", ly_do }); }}>
      <label class="an-chu" for=${"ly-do-" + t.id}>Lý do trả lại</label>
      <input id=${"ly-do-" + t.id} class="o-chu" style="flex: 1 1 320px" placeholder="Lý do trả lại (nhân viên và trưởng nhóm sẽ đọc)…" value=${ly_do} onInput=${(e) => dat_ly_do(e.target.value)} />
      <button class="nut nguy" type="submit">Gửi trả lại</button>
    </form>`}
  </section>`;
}

export function TheGit({ t, lenh }) {
  return html`<section class="the-gop" aria-label="Dự án chưa có git">
    <div class="hang">
      <div class="noi-dung">
        <b style="font-size: 15px">Dự án này chưa có git</b>
        <p>Mỗi việc làm trong một thư mục riêng (git worktree), nên dự án cần git. App sẽ chạy git init và tạo commit đầu tiên với các tệp đang có. Thư mục .van-phong-ai được git bỏ qua.</p>
      </div>
      <button class="nut chinh" onClick=${() => lenh("khoi_tao_git")}>Tạo git cho dự án</button>
    </div>
  </section>`;
}

export function TheLenhKiem({ t, lenh }) {
  const [test, dat_test] = useState(t.test || "");
  const [kiem, dat_kiem] = useState(t.kiem_loi || "");
  return html`<section class="the-gop" aria-label="Lệnh kiểm tra cho cổng">
    <b style="font-size: 15px">Lệnh kiểm tra cho cổng tự động</b>
    <p class="ghi-chu">Mỗi việc nhân viên báo xong, app chạy các lệnh này trong thư mục của việc trước khi trưởng nhóm đọc code (không tốn lượt AI), và chạy lại trên dự án chính sau khi gộp. App đã đoán sẵn, bạn sửa nếu cần. Để trống là bỏ qua.</p>
    <label class="nhan" for=${"lk-t-" + t.id}>Lệnh test</label>
    <input id=${"lk-t-" + t.id} class="o-chu mono" value=${test} placeholder="ví dụ: python -B -m unittest" onInput=${(e) => dat_test(e.target.value)} />
    <label class="nhan" for=${"lk-k-" + t.id}>Lệnh kiểm lỗi</label>
    <input id=${"lk-k-" + t.id} class="o-chu mono" value=${kiem} placeholder="ví dụ: npm run lint" onInput=${(e) => dat_kiem(e.target.value)} />
    <div class="nhom-nut">
      <button class="nut chinh" onClick=${() => lenh("tra_loi_the", { id: t.id, chon: "duyet", test, kiem_loi: kiem })}>Duyệt</button>
      <button class="nut trong" onClick=${() => lenh("tra_loi_the", { id: t.id, chon: "bo_qua" })}>Bỏ qua, chỉ kiểm phạm vi tệp</button>
    </div>
  </section>`;
}

const NUT_THE = {
  tam_dung: (t) => t.ly_do === "khoi_dong" ? [["tiep", "Làm tiếp", "chinh"], ["bo", "Bỏ", ""]] : [["tiep", "Cho nhóm làm tiếp", "chinh"]],
  het_luot: (t, tt) => [...t.doi_sang.map((a, i) => ["doi:" + a, `Đổi sang ${tt.ten_ai[a]}`, i ? "" : "chinh"]), ["giu", t.het ? "Đợi" : "Giữ nguyên", ""]],
  tinh_tien: () => [["tiep", "Chạy tiếp (có thể bị tính tiền)", "nguy"], ["doi", "Đợi", ""]],
  ket: () => [["tiep", "Cho làm tiếp", "chinh"], ["huy", "Hủy việc", "nguy"]],
  thong_bao: () => [["ok", "Đã hiểu", ""]],
};

export function TheChung({ t, lenh, tt }) {
  const nut = (NUT_THE[t.loai] || NUT_THE.thong_bao)(t, tt);
  return html`<section class=${"the-chung " + t.loai} role="status">
    <span class="noi-dung">${t.chu}${t.loai === "tinh_tien" ? " Tài khoản đang dùng lượt mua thêm: chạy tiếp có thể bị tính tiền." : ""}</span>
    <span class="nhom-nut">${nut.map(([chon, nhan, kieu]) => html`<button class=${"nut nho " + kieu} onClick=${() => lenh("tra_loi_the", { id: t.id, chon })}>${nhan}</button>`)}</span>
  </section>`;
}

export function ThePhanVai({ t, lenh, tt }) {
  return html`<section class="the-gop" aria-label="Phương án phân vai">
    <b style="font-size: 15px">${ten_nguoi(tt, t.nguoi)} đề xuất phân vai</b>
    ${t.ly_do && html`<p class="ghi-chu">${t.ly_do}</p>`}
    <table class="bang"><thead><tr><th>Tên</th><th>Vai</th><th>Nhiệm vụ</th><th>AI</th></tr></thead>
      <tbody>${t.doi.map((p) => html`<tr><td>${p.ten}${p.ma ? "" : html` <span class="nhan-nho xanh">mới</span>`}</td><td><span class="o-vai"><${AnhVai} ...${p} />${p.vai}</span></td><td>${p.nhiem_vu}</td><td>${tt.ten_ai[p.ai] || p.ai || "Claude"}</td></tr>`)}</tbody></table>
    <p class="ghi-chu">Người bạn tự sắp sẽ được giữ nguyên.</p>
    <div class="nhom-nut">
      <button class="nut chinh" onClick=${() => lenh("tra_loi_the", { id: t.id, chon: "ap_dung" })}>Áp dụng (khuyên dùng)</button>
      <button class="nut" onClick=${() => lenh("tra_loi_the", { id: t.id, chon: "giu" })}>Giữ đội hiện tại</button>
    </div>
  </section>`;
}

// Đội gợi ý theo ngành: sửa từng ô, bỏ bớt người, rồi bấm Lập đội.
function TheLapDoi({ t, lenh, tt }) {
  const [doi, dat] = useState(t.doi);
  if (t.dang) return html`<section class="the-gop" role="status"><b>Trưởng nhóm đang tìm chức danh hợp với ngành này…</b>
    <p class="ghi-chu">Chỉ tra một lần. Tìm xong app nhớ lại, dự án sau cùng ngành không tốn lượt nữa.</p></section>`;
  const o = (i, k, v) => dat(doi.map((p, j) => (j === i ? { ...p, [k]: v, ...(k === "ai" && v === p.ai_du_phong ? { ai_du_phong: "" } : {}) } : p)));
  const nhap = (p, i, k, nhan) => html`<input class="o-chu" aria-label=${`${nhan} của người ${i + 1}`} value=${p[k]} onInput=${(e) => o(i, k, e.target.value)} />`;
  return html`<section class="the-gop" aria-label="Gợi ý đội">
    <b style="font-size: 15px">Gợi ý đội cho dự án${t.ten_nganh ? ` · ${t.ten_nganh}` : ""}</b>
    <p class="ghi-chu">Sửa tên, chức danh, AI tùy ý. Bỏ chọn người không cần. Bấm “Lập đội” thì trưởng nhóm bắt đầu: đọc tài liệu (nếu có), hỏi lại bạn rồi trình kế hoạch.</p>
    <div style="overflow-x: auto"><table class="bang lap-doi"><thead><tr><th>Chọn</th><th>Tên</th><th>Chức danh</th><th>Nhiệm vụ</th><th>AI</th><th>Dự phòng</th></tr></thead>
      <tbody>${doi.map((p, i) => html`<tr key=${i} class=${p.chon ? "" : "bo-chon"}>
        <td><input type="checkbox" aria-label=${`Chọn ${p.ten}`} checked=${p.chon} onChange=${(e) => o(i, "chon", e.target.checked)} /></td>
        <td>${nhap(p, i, "ten", "Tên")}</td><td><span class="o-vai"><${AnhVai} ...${p} />${nhap(p, i, "vai", "Chức danh")}</span></td><td>${nhap(p, i, "nhiem_vu", "Nhiệm vụ")}</td>
        <td><${ChonAI} tt=${tt} nhan=${`AI của ${p.ten}`} ds=${tt.du_an.ai_dung} gia_tri=${p.ai} dat=${(v) => o(i, "ai", v)} /></td>
        <td><${ChonAI} tt=${tt} nhan=${`AI dự phòng của ${p.ten}`} ds=${tt.du_an.ai_dung.filter((a) => a !== p.ai)} trong="Không có" gia_tri=${p.ai_du_phong} dat=${(v) => o(i, "ai_du_phong", v)} /></td>
      </tr>`)}</tbody></table></div>
    <div class="nhom-nut">
      <button class="nut chinh" disabled=${!doi.some((p) => p.chon)} onClick=${() => lenh("tra_loi_the", { id: t.id, chon: "lap", doi })}>Lập đội (${doi.filter((p) => p.chon).length} người)</button>
      <button class="nut" onClick=${() => dat([...doi, { ten: "Người mới", vai: "", nhiem_vu: "", ai: tt.du_an.ai_dung[0], ai_du_phong: "", chon: true }])}>Thêm người</button>
      <button class="nut trong" onClick=${() => lenh("tra_loi_the", { id: t.id, chon: "bo" })}>Để sau</button>
    </div>
  </section>`;
}

export function TheKyNang({ t, lenh }) {
  const [xem, dat] = useState(false);
  return html`<section class="the-gop" aria-label="Kỹ năng mới">
    <b style="font-size: 15px">Kỹ năng mới: ${t.ten}</b><p class="ghi-chu">${t.mo_ta}</p>
    <button class="nut trong nho" style="align-self: flex-start" aria-expanded=${xem} onClick=${() => dat(!xem)}>${xem ? "Ẩn nội dung" : "Xem nội dung"}</button>
    ${xem && html`<pre class="ds-tep">${t.noi_dung}</pre>`}
    <div class="nhom-nut">
      <button class="nut chinh" onClick=${() => lenh("tra_loi_the", { id: t.id, chon: "luu" })}>Lưu vào kho</button>
      <button class="nut" onClick=${() => lenh("tra_loi_the", { id: t.id, chon: "bo" })}>Bỏ</button>
    </div>
  </section>`;
}

export function TheNangCap({ t, lenh }) {
  const [xem, dat] = useState(false);
  return html`<section class="the-gop" aria-label="Đề xuất tự nâng cấp">
    <b style="font-size: 15px">Đề xuất tự nâng cấp: đạt ${t.diem_moi}/${t.so_bai} bài thử (bản cũ ${t.diem_cu}/${t.so_bai})</b>
    <p class="ghi-chu">${t.ly_do} · Token: ${t.token_moi.toLocaleString("vi-VN")} (cũ ${t.token_cu.toLocaleString("vi-VN")})</p>
    <button class="nut trong nho" style="align-self: flex-start" aria-expanded=${xem} onClick=${() => dat(!xem)}>${xem ? "Ẩn chi tiết" : "Xem lời dặn mới và từng bài"}</button>
    ${xem && html`<div class="hai-cot">
      <div><b>Lời dặn thêm mới cho trưởng nhóm</b><pre class="ds-tep">${t.de_xuat.truong_nhom || "(trống)"}</pre></div>
      <div><b>Lời dặn thêm mới cho nhân viên</b><pre class="ds-tep">${t.de_xuat.nhan_vien || "(trống)"}</pre></div></div>
      <ul class="ghi-chu">${t.chi_tiet.map((x) => html`<li>${x.bai} (${x.cau_hinh === "moi" ? "mới" : "cũ"}): ${x.dat ? "✅" : "❌"} ${x.ly_do}</li>`)}</ul>`}
    <div class="nhom-nut">
      <button class="nut chinh" onClick=${() => lenh("tra_loi_the", { id: t.id, chon: "ap_dung" })}>Áp dụng</button>
      <button class="nut" onClick=${() => lenh("tra_loi_the", { id: t.id, chon: "bo" })}>Bỏ</button>
    </div>
  </section>`;
}

export function TheHoi({ t, lenh }) {
  const n = t.cau_hoi.length;
  const [buoc, dat_buoc] = useState(0);
  const [rieng] = useState(() => Math.random());  // một câu hỏi có thể hiện ở hai chỗ, trùng tên nhóm thì hai bản giành nút chọn của nhau
  // Lựa chọn nên dùng được chọn sẵn; người dùng đổi được.
  const [tra_loi, dat_tra_loi] = useState(() => t.cau_hoi.map((c) => ({
    chon: c.lua_chon.map((l, i) => (l.khuyen_dung ? i : -1)).filter((i) => i >= 0).slice(0, c.nhieu ? 99 : 1), khac: "" })));
  const cau = t.cau_hoi[buoc], tl = tra_loi[buoc];
  const doi = (i) => dat_tra_loi(tra_loi.map((x, k) => k !== buoc ? x : {
    ...x, chon: cau.nhieu ? (x.chon.includes(i) ? x.chon.filter((j) => j !== i) : [...x.chon, i]) : [i] }));
  const dat_khac = (v) => dat_tra_loi(tra_loi.map((x, k) => (k === buoc ? { ...x, khac: v } : x)));
  const tiep = (bo_qua) => {
    const moi = bo_qua ? tra_loi.map((x, k) => (k === buoc ? { chon: [], khac: "" } : x)) : tra_loi;
    if (bo_qua) dat_tra_loi(moi);
    if (buoc < n - 1) dat_buoc(buoc + 1);
    else lenh("tra_loi_the", { id: t.id, tra_loi: moi });
  };
  const ten_nhom = rieng + `hoi-${t.id}-${buoc}`;
  return html`<div class="the-hoi" role="group" aria-label=${t.tieu_de || "Câu hỏi"}>
    <div class="buoc">Câu ${buoc + 1}/${n}${t.tieu_de ? " · " + t.tieu_de : ""}</div>
    <div class="cau" id=${ten_nhom}>${cau.hoi}${cau.nhieu ? html` <span class="buoc">(chọn được nhiều)</span>` : ""}</div>
    ${sap_lua_chon(cau.lua_chon).map((l) => html`<label key=${l.i} class=${"lua-chon" + (tl.chon.includes(l.i) ? " chon" : "")}>
      <input type=${cau.nhieu ? "checkbox" : "radio"} name=${ten_nhom} checked=${tl.chon.includes(l.i)} onChange=${() => doi(l.i)} />
      <span><b>${l.nhan}</b>${l.khuyen_dung ? " (khuyên dùng)" : ""}${l.mo_ta && html`<span class="mo-ta">${l.mo_ta}</span>`}</span>
    </label>`)}
    <label class="an-chu" for=${ten_nhom + "-khac"}>Khác</label>
    <input id=${ten_nhom + "-khac"} class="o-chu" placeholder="Khác: tự gõ…" value=${tl.khac} onInput=${(e) => dat_khac(e.target.value)} />
    <div class="nhom-nut" style="justify-content: space-between">
      <span class="nhom-nut">
        ${buoc > 0 && html`<button class="nut trong nho" onClick=${() => dat_buoc(buoc - 1)}>‹ Câu trước</button>`}
        <button class="nut trong nho" onClick=${() => tiep(true)}>Bỏ qua câu này</button>
      </span>
      <button class="nut chinh nho" onClick=${() => tiep(false)}>${buoc < n - 1 ? "Câu tiếp ›" : "Gửi trả lời"}</button>
    </div>
  </div>`;
}

// Các thẻ hiện ở trang Văn phòng, theo thứ tự quan trọng
export function KhuThe({ tt, lenh, mo_hop }) {
  const the = tt.the;
  const chung = the.filter((t) => ["tam_dung", "het_luot", "tinh_tien", "ket", "thong_bao"].includes(t.loai));
  return html`
    ${chung.map((t) => html`<${TheChung} key=${t.id} t=${t} lenh=${lenh} tt=${tt} />`)}
    ${the.filter((t) => t.loai === "git").map((t) => html`<${TheGit} key=${t.id} t=${t} lenh=${lenh} />`)}
    ${the.filter((t) => t.loai === "lenh_kiem").map((t) => html`<${TheLenhKiem} key=${t.id} t=${t} lenh=${lenh} />`)}
    ${the.filter((t) => t.loai === "hoi").map((t) => html`<section class="the-gop" key=${t.id}><b>${ten_nguoi(tt, t.nguoi)} cần bạn trả lời</b><${TheHoi} t=${t} lenh=${lenh} /></section>`)}
    ${the.filter((t) => t.loai === "phan_vai").map((t) => html`<${ThePhanVai} key=${t.id} t=${t} lenh=${lenh} tt=${tt} />`)}
    ${the.filter((t) => t.loai === "lap_doi").map((t) => html`<${TheLapDoi} key=${t.id} t=${t} lenh=${lenh} tt=${tt} />`)}
    ${the.filter((t) => t.loai === "ky_nang").map((t) => html`<${TheKyNang} key=${t.id} t=${t} lenh=${lenh} />`)}
    ${the.filter((t) => t.loai === "nang_cap").map((t) => html`<${TheNangCap} key=${t.id} t=${t} lenh=${lenh} />`)}
    ${the.filter((t) => t.loai === "kiem_dinh").map((t) => html`<section class="the-gop" key=${t.id} aria-label=${t.ngan}>
      <b style="font-size: 15px">${t.ngan}</b><p class="ghi-chu">${t.chi_tiet}</p>
      <div class="nhom-nut"><button class="nut chinh" onClick=${() => lenh("tra_loi_the", { id: t.id, chon: "kiem_dinh" })}>Kiểm định</button>
        <button class="nut" onClick=${() => lenh("tra_loi_the", { id: t.id, chon: "khong" })}>Không cần</button></div></section>`)}
    ${the.filter((t) => t.loai === "kd_cho_ban").map((t) => html`<section class="the-gop" key=${t.id} aria-label=${t.ngan}>
      <b style="font-size: 15px">${t.ngan}</b>
      <p class="ghi-chu">Hai bên đã bàn mà chưa thống nhất. Chọn Sửa thì trưởng nhóm sẽ giao người sửa; Bỏ qua thì giữ nguyên.</p>
      ${t.loi.map((x) => html`<div key=${x.ma} style="border-top: 1px solid var(--vien); padding-top: 8px">
        <b>K${x.ma} · ${x.muc} · ${x.vi_tri}</b><p>${x.mo_ta}</p>${x.cach_sua && html`<p class="ghi-chu">Cách sửa đề xuất: ${x.cach_sua}</p>`}
        <ul class="ghi-chu">${x.trao_doi.map((r, i) => html`<li key=${i}><b>${r.ben}:</b> ${r.noi_dung}</li>`)}</ul>
        <div class="nhom-nut"><button class="nut chinh nho" onClick=${() => lenh("tra_loi_the", { id: t.id, loi: x.ma, chon: "sua" })}>Sửa</button>
          <button class="nut nho" onClick=${() => lenh("tra_loi_the", { id: t.id, loi: x.ma, chon: "bo_qua" })}>Bỏ qua</button></div></div>`)}</section>`)}
    ${the.filter((t) => t.loai === "kd_kiem_lai").map((t) => html`<section class="the-gop" key=${t.id} aria-label=${t.ngan}>
      <b style="font-size: 15px">${t.ngan}</b>
      ${t.da_sua.length > 0 && html`<p class="ghi-chu">Kiểm lại: AI đã tìm ra mỗi lỗi xem lỗi đó đã sửa đúng chưa (mỗi AI một lượt). Lỗi sửa chưa đạt sẽ được bàn lại với trưởng nhóm.</p>
        <ul>${t.da_sua.map((x) => html`<li key=${x.ma}>K${x.ma}: ${x.mo_ta} (việc #${x.viec})</li>`)}</ul>`}
      ${t.chua_giao.length > 0 && html`<p class="ghi-chu">Trưởng nhóm chưa giao sửa (đã nhắc một lần):</p>
        <ul>${t.chua_giao.map((x) => html`<li key=${x.ma}>K${x.ma} · ${x.muc}: ${x.mo_ta}</li>`)}</ul>`}
      <div class="nhom-nut">
        ${t.da_sua.length > 0 && html`<button class="nut chinh" onClick=${() => lenh("tra_loi_the", { id: t.id, chon: "kiem_lai" })}>Kiểm lại</button>`}
        ${t.chua_giao.length > 0 && html`<button class="nut" onClick=${() => lenh("tra_loi_the", { id: t.id, chon: "nhac" })}>Nhắc trưởng nhóm giao</button>`}
        <button class="nut" onClick=${() => lenh("tra_loi_the", { id: t.id, chon: "khong" })}>Kết thúc kiểm định</button></div></section>`)}`;
}
