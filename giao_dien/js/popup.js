// Cột phải của trang Văn phòng: tab Chat (mỗi lúc một người) và tab Phòng chung.
import { html, useEffect, useRef, useState } from "../thu-vien/preact-htm.module.js";
import { NutModel } from "./chon-mo-hinh.js";
import { KhoiQuyet, TheHoi } from "./the.js";
import { Avatar, DongLam, PhongChung, SoHanMuc } from "./van-phong.js";
import { AnhTin, BT, chu_dep, doc_anh, gon } from "./tien-ich.js";

const TOI_DA_ANH = 6;

function Chat({ tt, id, an, hep, bo_cuc, lenh, mo_hop, xac_nhan, bao }) {
  const t = tt.doi.find((x) => x.id === id);
  const [chu, dat_chu] = useState("");
  const [anh, dat_anh] = useState([]);
  const [chi_hoi, dat_chi_hoi] = useState(false);
  const [keo, dat_keo] = useState(false);
  const cuon = useRef(null), chon_tep = useRef(null);
  const tin = tt.tin.filter((m) => m.nguoi === id || m.den === id);
  // màn rộng và Văn phòng cổ điển thì thẻ hỏi đã nằm ngay bên cạnh; hiện hai bản cùng lúc thì ô chọn giành nhau
  const hoi = hep && bo_cuc !== "co_dien" ? tt.the.filter((x) => x.loai === "hoi" && x.nguoi === id) : [];
  useEffect(() => { if (cuon.current) cuon.current.scrollTop = cuon.current.scrollHeight; }, [tin.length, an, hoi.length]);
  useEffect(() => { if (t && !an && t.chua_doc) lenh("da_doc", { nguoi: id }, true); }, [an, t && t.chua_doc]);
  if (!t || an) return null;  // vẫn giữ tin đang gõ dở
  const st = (tt.trang_thai_ten[t.trang_thai] || {}).ten || "";
  const da = tt.du_an;
  const viec = t.la_truong_nhom ? null : tt.viec.find((v) => v.nguoi === id && ["dang_lam", "dang_sua_lai", "bi_chan", "cho_duyet"].includes(v.trang_thai));
  const gui = async (e) => {
    e && e.preventDefault();
    if (!chu.trim() && !anh.length) return;
    dat_chu(""); dat_anh([]);
    const kq = await lenh("gui_tin", { den: id, noi_dung: chu, chi_hoi, anh: anh.map((x) => x.slice(x.indexOf(",") + 1)) });
    if (kq.ok) dat_chi_hoi(false);
    else { dat_chu((c) => c || chu); dat_anh((a) => a.length ? a : anh); }  // gửi hỏng thì trả lại, khỏi gõ lại
  };
  const them_anh = async (ds) => {
    const tep = [...ds].filter((f) => f.type.startsWith("image/"));
    if (!tep.length) return;
    try {
      const moi = await Promise.all(tep.map((f) => doc_anh(f)));
      dat_anh((a) => [...a, ...moi].slice(0, TOI_DA_ANH));
      if (anh.length + moi.length > TOI_DA_ANH) bao(`Mỗi tin gửi tối đa ${TOI_DA_ANH} ảnh.`, null, "loi");
    } catch (_) { bao("Không đọc được ảnh này.", null, "loi"); }
  };
  const dan = (e) => { const f = [...e.clipboardData.files]; if (f.some((x) => x.type.startsWith("image/"))) { e.preventDefault(); them_anh(f); } };
  const ket_noi_lai = async () => {
    const kq = await lenh("ket_noi_lai", { ma: id });
    if (kq.can_xac_nhan && await xac_nhan(kq.chu)) lenh("ket_noi_lai", { ma: id, xac_nhan: true });
  };
  const loi = ["mat_ket_noi", "loi"].includes(t.trang_thai);
  return html`<section class=${"popup" + (keo ? " keo-anh" : "")} aria-label=${"Chat với " + t.ten}
    onDragOver=${(e) => { if (e.dataTransfer.types.includes("Files")) { e.preventDefault(); dat_keo(true); } }}
    onDragLeave=${(e) => { if (!e.currentTarget.contains(e.relatedTarget)) dat_keo(false); }}
    onDrop=${(e) => { e.preventDefault(); dat_keo(false); them_anh(e.dataTransfer.files); }}>
    <div class="dau-pop">
      <${Avatar} t=${t} nho=${true} />
      <div class="ten"><b>${t.ten}</b><small>${tt.ten_ai[t.ai]} · ${st}${t.la_truong_nhom ? (da.truong_nhom_sua_code ? " · được sửa code" : " · không sửa code") : ""}</small></div>
      ${t.dang_chay && html`<button class="nut-bieu-tuong" aria-label="Dừng lượt đang chạy" title="Dừng" onClick=${() => lenh("dung", { ma: id })}>${BT.dung}</button>`}
      <button class="nut-bieu-tuong" aria-label=${"Cài đặt " + t.ten} title="Cài đặt thành viên" onClick=${() => mo_hop({ loai: "thanh_vien", ma: id })}>${BT.banh_rang}</button>
    </div>
      ${t.la_truong_nhom && html`<div class="cong-cu">
        <button class="nut nho" onClick=${() => lenh("lap_ke_hoach")}>${BT.ke_hoach} Lập kế hoạch</button>
        <button class="nut nho" onClick=${() => lenh("nho_phan_vai")}>${BT.ky_nang} Nhờ phân vai</button>
        <label class="cong-tac" title="Bật: Trưởng nhóm tự sắp xếp đội rồi báo lại (giữ người bạn tự sắp). Tắt: Trưởng nhóm đề xuất, bạn duyệt.">
          <input type="checkbox" checked=${da.tu_phan_vai} onChange=${(e) => lenh("du_an_cai_dat", { tu_phan_vai: e.target.checked })} /> Tự phân vai</label>
        <label class="cong-tac" title="Tắt: mọi lệnh sửa tệp của trưởng nhóm bị từ chối, việc sửa code giao cho nhân viên.">
          <input type="checkbox" checked=${da.truong_nhom_sua_code} onChange=${(e) => lenh("du_an_cai_dat", { truong_nhom_sua_code: e.target.checked })} /> Cho trưởng nhóm sửa code</label>
      </div>`}
      <div class="dong-trang-thai">
        <span>${t.viec_hien_tai}</span>
        ${viec && html`<button class="nut nho" title="Đưa tệp của việc này về một mốc trước đó" onClick=${() => mo_hop({ loai: "quay_lai", ma: viec.ma })}>${BT.quay_lai} Quay lại</button>`}
        <${NutModel} tt=${tt} t=${t} lenh=${lenh} id=${"model-" + id} lop="nut nho" />
        <${SoHanMuc} tt=${tt} t=${t} mo_hop=${mo_hop} lenh=${lenh} id=${"han-muc-chat-" + id} />
        ${t.ngu_canh > 0 && html`<span class="phu" title=${`${gon(t.ngu_canh)} / ${gon(t.nguong)} token`}>Ngữ cảnh ${Math.round(t.ngu_canh / t.nguong * 100)}%</span>`}
        ${t.dem_nguoi && html`<span class="canh-bao">Bộ nhớ đệm đã nguội</span>`}
        ${loi && html`<button class="nut nho chinh" onClick=${ket_noi_lai}>Kết nối lại</button>`}
        ${!loi && t.ket_noi && html`<button class="nut nho trong" onClick=${ket_noi_lai} title="Tắt kết nối rồi mở lại">${BT.lam_moi}</button>`}
      </div>
      <div class="ds-tin" ref=${cuon} aria-live="polite">
        ${!t.la_truong_nhom && html`<div class="bong-tin he-thong">Nhắn thẳng cho ${t.ten}: tin vào việc đang làm, hoặc thành việc giao thẳng nếu đang rảnh. Trưởng nhóm sẽ được báo.</div>`}
        ${tin.slice(-80).map((m) => html`<div key=${m.id} class=${"bong-tin" + (m.nguoi === "nguoi_dung" ? " cua-toi" : ["he_thong", "nhat_ky"].includes(m.loai) || m.nguoi === "he_thong" ? " he-thong" : m.nguoi !== id ? " khac" : "")}>${m.ma_viec ? html`<span class="ma-viec">#${m.ma_viec}</span> ` : ""}${chu_dep(m.noi_dung)}<${AnhTin} m=${m} /></div>`)}
        ${hoi.map((h) => html`<${TheHoi} key=${h.id} t=${h} lenh=${lenh} />`)}
      </div>
      <${DongLam} tt=${tt} t=${t} />
      ${anh.length > 0 && html`<div class="anh-cho">${anh.map((x, i) => html`<span key=${i}><img src=${x} alt=${"Ảnh " + (i + 1) + " sắp gửi"} />
        <button type="button" aria-label=${"Bỏ ảnh " + (i + 1)} title="Bỏ ảnh" onClick=${() => dat_anh(anh.filter((_, k) => k !== i))}>${BT.dong}</button></span>`)}</div>`}
      <form class="o-nhap" onSubmit=${gui}>
        <input type="file" accept="image/*" multiple hidden ref=${chon_tep} onChange=${(e) => { them_anh(e.target.files); e.target.value = ""; }} />
        <button class="nut-bieu-tuong" type="button" aria-label="Gửi ảnh" title="Gửi ảnh (hoặc dán bằng Ctrl+V, kéo thả vào đây)" onClick=${() => chon_tep.current.click()}>${BT.anh}</button>
        <label class="an-chu" for=${"nhap-" + id}>Nhắn cho ${t.ten}</label>
        ${t.la_truong_nhom && html`<button class=${"nut nho nut-hoi" + (chi_hoi ? " bat" : "")} type="button" aria-pressed=${chi_hoi} onClick=${() => dat_chi_hoi(!chi_hoi)}
          title="Bật: trưởng nhóm chỉ trả lời và nêu phương án, app chặn giao việc và sửa tệp trong lượt này. Gửi xong tự tắt.">Chỉ hỏi</button>`}
        <textarea id=${"nhap-" + id} rows="1" title="Enter gửi, Shift+Enter xuống dòng" placeholder=${chi_hoi ? "Hỏi " + t.ten + "…" : "Nhắn cho " + t.ten + "…"} value=${chu}
          onInput=${(e) => dat_chu(e.target.value)} onPaste=${dan}
          onKeyDown=${(e) => { if (e.key === "Enter" && !e.shiftKey) gui(e); }}></textarea>
        <button class="nut chinh" type="submit" aria-label="Gửi">${BT.gui}</button>
      </form>
  </section>`;
}

const TAB = [["chat", "Chat"], ["phong", "Phòng chung"]];

export function CotPhai(p) {
  const { tt, chat, hien, hep, bo_cuc, dat_tab, dong } = p;
  const id = tt.doi.some((t) => t.id === chat.id) ? chat.id : tt.doi.find((t) => t.la_truong_nhom).id;
  // ai đã mở chat thì giữ lại (ẩn đi) để không mất tin đang gõ dở
  const da_mo = useRef(new Set());
  da_mo.current.add(id);
  const nut_dong = useRef(null), the_dang = useRef(null);
  useEffect(() => { if (hep && hien) nut_dong.current.focus(); }, [hep, hien]);
  return html`<aside class="cot-phai" hidden=${!hien} aria-label="Chat và Phòng chung" onKeyDown=${(e) => { if (hep && e.key === "Escape") dong(); }}>
    <div class="tab-cot"><div role="group" aria-label="Chọn nội dung">
      ${TAB.map(([ma, ten]) => html`<button key=${ma} aria-pressed=${chat.tab === ma} onClick=${() => dat_tab(ma)}>${ten}</button>`)}</div>
      ${hep && html`<button class="nut-bieu-tuong" ref=${nut_dong} aria-label="Đóng" title="Đóng" onClick=${dong}>${BT.dong}</button>`}</div>
    ${[...da_mo.current].map((x) => html`<${Chat} key=${x} ...${p} id=${x} an=${!hien || chat.tab !== "chat" || x !== id} />`)}
    ${hien && chat.tab === "phong" && html`<${PhongChung} tt=${tt} lenh=${p.lenh} them_tin_cu=${p.them_tin_cu} />`}
    ${bo_cuc === "tro_chuyen" && (tt.the.length > 0 || tt.du_an.tam_dung) && html`<div class="quyet-chat"><${KhoiQuyet} tt=${tt} lenh=${p.lenh} mo_hop=${p.mo_hop} dang=${the_dang} /></div>`}
  </aside>`;
}
