// Hai ô chọn model và mức suy nghĩ của một AI. Danh sách hỏi từ chính AI đó, lõi nhớ lại sau lần đầu.
import { html, useEffect, useState } from "../thu-vien/preact-htm.module.js";

export function ChonMoHinh({ ai, ten_ai, mo_hinh, muc_nghi, lenh, dat }) {
  const [kq, dat_kq] = useState(null);
  useEffect(() => {
    let con = true;
    dat_kq(null);
    lenh("ds_mo_hinh", { ai }, true).then((k) => con && dat_kq(k));
    return () => { con = false; };
  }, [ai]);
  const ds = (kq && kq.ds) || [];
  const chon = ds.find((m) => m.ma === mo_hinh);
  const doi = (ma) => {
    const moi = ds.find((m) => m.ma === ma);
    dat({ mo_hinh: ma, muc_nghi: moi && moi.muc.some((x) => x.ma === muc_nghi) ? muc_nghi : "" });
  };
  return html`<label class="nhan">Model
      <select class="o-chu" value=${mo_hinh} onChange=${(e) => doi(e.target.value)}>
        <option value="">Mặc định của ${ten_ai}</option>
        ${mo_hinh && !chon && html`<option value=${mo_hinh}>${mo_hinh}</option>`}
        ${ds.map((m) => html`<option key=${m.ma} value=${m.ma}>${m.ten}</option>`)}
      </select></label>
    ${chon && chon.muc.length > 0 && html`<label class="nhan">Mức suy nghĩ (cao thì kỹ hơn, nhưng chậm và tốn lượt hơn)
      <select class="o-chu" value=${muc_nghi} onChange=${(e) => dat({ mo_hinh, muc_nghi: e.target.value })}>
        <option value="">Mặc định</option>
        ${chon.muc.map((m) => html`<option key=${m.ma} value=${m.ma}>${m.ten}</option>`)}
      </select></label>`}
    ${chon && chon.ma.includes("orchestrator") && html`<p class="ghi-chu">Orchestrator dùng một model lập kế hoạch rồi model khác làm, nên chậm hơn. Hợp với việc khó.</p>`}
    ${!kq && html`<p class="ghi-chu" role="status">Đang hỏi danh sách model…</p>`}
    ${kq && !kq.ok && html`<p class="ghi-chu canh-bao" role="status">${kq.loi}</p>`}`;
}

// Nút tên model, bấm thì mở bảng chọn. Dùng ở cửa sổ chat.
export function NutModel({ tt, t, lenh, id, lop }) {
  const [mo, dat_mo] = useState(false);
  const ten = t.model_nang ? "↑ " + t.model_nang : t.ten_mo_hinh || "Model mặc định";
  const chu = t.model_nang ? `Đang tạm dùng ${t.model_nang} để sửa lỗi khó, việc xong thì về ${t.ten_mo_hinh || "model mặc định"}` : `Model: ${ten}. Bấm để đổi`;
  return html`<button class=${lop} popovertarget=${id} title=${chu} aria-label=${`Đổi model của ${t.ten}. ${chu}`}>${ten}</button>
    <div id=${id} popover="auto" class="bang-han-muc chon-model" role="dialog" aria-label=${"Model của " + t.ten} title="" onToggle=${(e) => dat_mo(e.newState === "open")}>
      ${mo && html`<${ChonMoHinh} ai=${t.ai} ten_ai=${tt.ten_ai[t.ai]} mo_hinh=${t.mo_hinh || ""} muc_nghi=${t.muc_nghi} lenh=${lenh}
        dat=${(x) => lenh("sua_thanh_vien", { ma: t.ma, ...x })} />
        ${t.model_nang && html`<p>Đang tạm dùng ${t.model_nang} để sửa lỗi khó. Model chọn ở đây dùng cho các việc khác.</p>`}
        <p>Dùng từ lượt sau. Đổi model thì app mở phiên mới kèm bản bàn giao.</p>`}</div>`;
}
