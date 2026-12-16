// Nói chuyện với lõi: mọi việc đi qua một cửa POST /api/lenh, sự kiện đẩy về qua SSE.
const MA = document.querySelector('meta[name="ma-giao-dien"]').content;

export async function goi(lenh, du_lieu = {}) {
  try {
    const r = await fetch("/api/lenh", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Token": MA },
      body: JSON.stringify({ ...du_lieu, lenh }),
    });
    return await r.json();
  } catch (e) {
    return { ok: false, loi: "Mất kết nối với app. Hãy mở lại app." };
  }
}

export function nghe_su_kien(xu_ly, khi_noi_lai) {
  let nguon = null, da_mat = false;
  const mo = () => {
    nguon = new EventSource(`/api/su-kien?t=${encodeURIComponent(MA)}`);
    nguon.onmessage = (e) => { try { xu_ly(JSON.parse(e.data)); } catch (_) { /* bỏ qua tin hỏng */ } };
    nguon.onopen = () => { if (da_mat) khi_noi_lai(); da_mat = false; };  // sự kiện lúc mất kết nối đã trôi qua
    nguon.onerror = () => { nguon.close(); da_mat = true; setTimeout(mo, 2000); };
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
