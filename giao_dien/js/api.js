// Nói chuyện với lõi: mọi việc đi qua một cửa POST /api/lenh, sự kiện đẩy về qua SSE.
const MA = document.querySelector('meta[name="ma-giao-dien"]').content;

let du_an_hien = "";  // dự án màn hình này đang hiện: gửi kèm mỗi lệnh để máy khác vừa đổi dự án thì lệnh vẫn về đúng chỗ
export const dat_du_an_hien = (d) => { du_an_hien = d || ""; };

export async function goi(lenh, du_lieu = {}) {
  try {
    const r = await fetch("/api/lenh", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Token": MA },
      body: JSON.stringify({ ...du_lieu, lenh, _du_an: du_an_hien }),
    });
    return await r.json();
  } catch (e) {
    return { ok: false, loi: "Mất kết nối với app. Hãy mở lại app." };
  }
}

export function nghe_su_kien(xu_ly, khi_noi_lai) {
  let nguon = null, da_mat = false, cho = 2000;
  const mo = () => {
    nguon = new EventSource(`/api/su-kien?t=${encodeURIComponent(MA)}`);
    nguon.onmessage = (e) => { try { xu_ly(JSON.parse(e.data)); } catch (_) { /* bỏ qua tin hỏng */ } };
    nguon.onopen = () => { if (da_mat) khi_noi_lai(); da_mat = false; cho = 2000; };  // sự kiện lúc mất kết nối đã trôi qua
    nguon.onerror = () => { nguon.close(); da_mat = true; setTimeout(mo, cho); cho = Math.min(cho * 2, 30000); };  // thưa dần: máy tính tắt thì điện thoại không gõ cửa cả ngày
  };
  mo();
  return () => nguon && nguon.close();
}

export async function chon_thu_muc() {
  // Cửa sổ riêng (pywebview) có hộp chọn thư mục của Windows; trình duyệt thì không.
  const api = window.pywebview && window.pywebview.api;
  if (api && api.chon_thu_muc) return (await api.chon_thu_muc()) || "";
  return null;
}
