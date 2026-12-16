// Avatar chibi theo chức danh, tự vẽ bằng SVG nên không cần tải ảnh. Mỗi nghề có tóc, áo và một món đồ riêng.
import { html } from "../thu-vien/preact-htm.module.js";

const TOC = {  // [phần tóc sau đầu, mái]
  ngan: ["", "M13 31C10 13 20 7 32 7s22 6 19 24c-3-2-5-6-6-10-5 5-13 6-19 5-5 0-9 2-13 5z"],
  dung: ["", "M13 31C10 17 14 12 17 12l1-6 6 4 4-6 5 5 6-4 1 6 7-1-1 6c5 3 6 8 5 15-3-2-5-5-6-8-5 3-13 4-19 3-5 0-9 2-13 5z"],
  dai: ["M10 30C8 2 56 2 54 30l1 22H9z", "M13 31C10 13 20 7 32 7s22 6 19 24c-4-3-7-7-8-12-8 7-18 7-22 4-3 2-6 5-8 8z"],
  bui: ["M32 1a7 7 0 1 0 .1 0z", "M13 31C10 13 20 7 32 7s22 6 19 24c-2-5-6-9-12-12-8 0-19 3-26 12z"],
  hai_duoi: ["M12 20C0 18 0 40 6 46c3-4 7-10 8-18zM52 20c12-2 12 20 6 26-3-4-7-10-8-18z", "M13 31C10 13 20 7 32 7s22 6 19 24c-3-2-6-6-7-11l-6 5-6-5-6 5-6-4c-1 4-4 8-7 10z"],
  bob: ["M11 31C8 3 56 3 53 31l-1 13H12z", "M13 30C11 13 21 7 32 7s21 6 19 23c-2-3-3-5-3-8H16c0 3-1 5-3 8z"],
};
const KINH = html`<g fill="#fff" fill-opacity=".35" stroke="#3B2F2F" stroke-width="1.6"><circle cx="24" cy="33" r="6"/><circle cx="40" cy="33" r="6"/><path d="M30 33h4" fill="none"/></g>`;

// tu: từ khóa không dấu tìm trong chức danh. Nghề đứng trước thắng, nên nghề hẹp đặt trước nghề rộng.
const NGHE = [
  { ten: "Trưởng nhóm", tu: ["truong nhom", "truong phong", "quan ly", "leader", "manager"], toc: "ngan", mau: "#4A3428", ao: "#334155",
    do: html`<path d="M19 13l-2-11 8 5 7-7 7 7 8-5-2 11z" fill="#FBBF24" stroke="#B45309" stroke-width="1.2" stroke-linejoin="round"/><circle cx="32" cy="8" r="1.8" fill="#EF4444"/><path d="M26 48l6 5 6-5 3 3-9 8-9-8z" fill="#fff"/><path d="M30 53h4l2 11h-8z" fill="#DC2626"/>` },
  { ten: "Kiểm thử", tu: ["kiem thu", "kiem tra", "kiem duyet", "kiem soat", "soat", "test", "tester", "qa", "ra soat"], toc: "bob", mau: "#7C3F8C", ao: "#0D9488",
    do: html`${KINH}<path d="M52 54l7 8" stroke="#7C4A21" stroke-width="4.5" stroke-linecap="round"/><circle cx="46" cy="47" r="9" fill="#BAE6FD" fill-opacity=".85" stroke="#1F2937" stroke-width="3"/><path d="M41 45c1-3 3-4 5-4" stroke="#fff" stroke-width="2" fill="none" stroke-linecap="round"/>` },
  { ten: "Lập trình", tu: ["lap trinh", "developer", "dev", "code", "coder", "frontend", "backend", "phan mem"], toc: "dung", mau: "#27374D", ao: "#4F46E5",
    do: html`<path d="M11 31C9 5 55 5 53 31" fill="none" stroke="#F97316" stroke-width="3.5"/><rect x="7" y="27" width="8" height="13" rx="4" fill="#F97316"/><rect x="49" y="27" width="8" height="13" rx="4" fill="#F97316"/><path d="M15 64l3-15h28l3 15z" fill="#CBD5E1" stroke="#475569" stroke-width="1.4"/><path d="M27 53l-4 4 4 4M37 53l4 4-4 4" stroke="#2563EB" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/>` },
  { ten: "Kỹ thuật", tu: ["ky thuat", "devops", "he thong", "bao mat", "ha tang", "ky su"], toc: "ngan", mau: "#5B3A1E", ao: "#2563EB",
    do: html`<path d="M12 21C12 1 52 1 52 21z" fill="#FACC15" stroke="#A16207" stroke-width="1.2"/><path d="M28 5h8v16h-8z" fill="#FDE68A"/><rect x="8" y="19" width="48" height="5" rx="2.5" fill="#EAB308" stroke="#A16207"/><path d="M40 62l10-12" stroke="#64748B" stroke-width="5" stroke-linecap="round"/><path d="M47 43a7 7 0 1 0 10 9l-5-1-2-3z" fill="#94A3B8" stroke="#475569" stroke-width="1.2"/>` },
  { ten: "Giáo dục", tu: ["giao duc", "chuong trinh", "giao vien", "bai giang", "giang day", "dao tao", "giao an", "gia su"], toc: "dai", mau: "#3F2A1D", ao: "#7C2D12",
    do: html`<path d="M32 1L6 12l26 10 26-10z" fill="#1E293B"/><path d="M54 13v13" stroke="#FBBF24" stroke-width="2.4"/><circle cx="54" cy="28" r="3" fill="#FBBF24"/><path d="M34 50c5-3 9-3 13 0 4-3 8-3 13 0v12c-5-3-9-3-13 0-4-3-8-3-13 0z" fill="#fff" stroke="#B91C1C" stroke-width="1.8"/><path d="M47 50v12" stroke="#B91C1C" stroke-width="1.5"/>` },
  { ten: "Ý tưởng", tu: ["y tuong", "lap ke hoach"], toc: "hai_duoi", mau: "#EA7A3B", ao: "#FB7185",
    do: html`<path d="M47 36a10 10 0 0 0-6 18c1 1 2 2 2 4h8c0-2 1-3 2-4a10 10 0 0 0-6-18z" fill="#FDE047" stroke="#A16207" stroke-width="1.6"/><path d="M43 60h8" stroke="#64748B" stroke-width="3.5" stroke-linecap="round"/><path d="M44 47l3 3 3-3v7" stroke="#CA8A04" stroke-width="1.6" fill="none"/>` },
  { ten: "Thiết kế", tu: ["thiet ke", "giao dien", "hinh anh", "sang tao", "do hoa", "design", "designer", "ui", "ux", "hoa si"], toc: "bob", mau: "#D9467A", ao: "#F59E0B",
    do: html`<path d="M10 19C10 5 26 1 40 4c12 2 18 10 11 14-9 5-33 6-41 1z" fill="#DC2626" stroke="#991B1B" stroke-width="1.2"/><path d="M33 3l2-4" stroke="#991B1B" stroke-width="3" stroke-linecap="round"/><path d="M36 48c8-6 22-3 22 6 0 5-5 4-7 5s0 5-5 5c-11 0-17-10-10-16z" fill="#E7C89A" stroke="#8B5E34" stroke-width="1.4"/><circle cx="41" cy="51" r="2.6" fill="#EF4444"/><circle cx="49" cy="50" r="2.6" fill="#3B82F6"/><circle cx="41" cy="58" r="2.6" fill="#22C55E"/>` },
  { ten: "Viết nội dung", tu: ["viet", "bien tap", "bien kich", "copywriter", "noi dung", "writer", "kich ban", "bao chi", "bien dich", "dich thuat"], toc: "bui", mau: "#8B5A2B", ao: "#65A30D",
    do: html`<path d="M56 33l5 5-18 20-8 3 3-8z" fill="#FBBF24" stroke="#92400E" stroke-width="1.6" stroke-linejoin="round"/><path d="M56 33l5 5-4 4-5-5z" fill="#F472B6" stroke="#92400E" stroke-width="1.2"/><path d="M38 53l5 5-8 3z" fill="#FDE7C7"/><path d="M36.500 58.500l1.500 1.500-3 1z" fill="#1F2937"/>` },
  { ten: "Kế toán", tu: ["ke toan", "so sach", "tai chinh", "thue", "thu quy"], toc: "ngan", mau: "#1F2937", ao: "#15803D",
    do: html`${KINH}<rect x="36" y="40" width="21" height="24" rx="3" fill="#475569" stroke="#1E293B" stroke-width="1.5"/><rect x="39" y="43" width="15" height="6" rx="1" fill="#BBF7D0"/><g fill="#F8FAFC"><rect x="39" y="52" width="4" height="4" rx="1"/><rect x="44.500" y="52" width="4" height="4" rx="1"/><rect x="39" y="58" width="4" height="4" rx="1"/><rect x="44.500" y="58" width="4" height="4" rx="1"/></g><rect x="50" y="52" width="4" height="10" rx="1" fill="#F97316"/>` },
  { ten: "Phân tích", tu: ["phan tich", "so lieu", "du lieu", "bao cao", "thong ke", "data", "thu thap"], toc: "dai", mau: "#1E5F74", ao: "#E2E8F0",
    do: html`<rect x="33" y="40" width="25" height="22" rx="3" fill="#fff" stroke="#334155" stroke-width="1.6"/><rect x="37" y="52" width="4.500" height="7" fill="#3B82F6"/><rect x="43.500" y="48" width="4.500" height="11" fill="#22C55E"/><rect x="50" y="44" width="4.500" height="15" fill="#F97316"/>` },
  { ten: "Chăm sóc khách", tu: ["cham soc", "khach hang", "ho tro", "tu van", "cskh", "support"], toc: "hai_duoi", mau: "#B45309", ao: "#EC4899",
    do: html`<path d="M12 29C10 6 54 6 52 29" fill="none" stroke="#475569" stroke-width="3"/><rect x="8" y="27" width="7" height="11" rx="3.500" fill="#475569"/><rect x="49" y="27" width="7" height="11" rx="3.500" fill="#475569"/><path d="M12 38c1 6 6 7 12 7" fill="none" stroke="#475569" stroke-width="2.2"/><circle cx="25" cy="45" r="2.600" fill="#1F2937"/><path d="M47 62c-12-8-9-16-4-16 2 0 4 2 4 4 0-2 2-4 4-4 5 0 8 8-4 16z" fill="#F43F5E" stroke="#fff" stroke-width="1.600"/>` },
  { ten: "Bán hàng", tu: ["ban hang", "san pham", "gian hang", "van hanh", "don hang", "kinh doanh", "sale", "sales", "kho hang", "thu kho"], toc: "bui", mau: "#57301C", ao: "#0EA5E9",
    do: html`<path d="M40 46c0-9 12-9 12 0" fill="none" stroke="#9A3412" stroke-width="2.600"/><path d="M34 45h24l2 18H32z" fill="#FB923C" stroke="#9A3412" stroke-width="1.600" stroke-linejoin="round"/><path d="M41 52c1 5 9 5 10 0" fill="none" stroke="#fff" stroke-width="2.400" stroke-linecap="round"/>` },
  { ten: "Nghiên cứu", tu: ["nghien cuu", "tu khoa", "khao sat", "research", "seo"], toc: "dung", mau: "#64748B", ao: "#F8FAFC",
    do: html`${KINH}<path d="M43 37h9M45 38v9l-8 13c-1 2 0 4 2 4h17c2 0 3-2 2-4l-8-13v-9" fill="#E0F2FE" stroke="#334155" stroke-width="1.800" stroke-linejoin="round"/><path d="M41 55h13l4 7H37z" fill="#A855F7"/><circle cx="46" cy="52" r="1.700" fill="#A855F7"/>` },
  { ten: "Quảng cáo", tu: ["quang cao", "marketing", "chien luoc", "truyen thong", "thuong hieu", "ads"], toc: "hai_duoi", mau: "#C026D3", ao: "#FACC15",
    do: html`<path d="M34 48h7l14-9v24l-14-8h-7z" fill="#EF4444" stroke="#991B1B" stroke-width="1.600" stroke-linejoin="round"/><path d="M37 55l2 8h5l-2-8z" fill="#7F1D1D"/><path d="M59 46c2 3 2 7 0 10" fill="none" stroke="#F97316" stroke-width="2.400" stroke-linecap="round"/>` },
];
const CHUNG = { ten: "Việc chung", toc: "ngan", mau: "#92603A", ao: "#38BDF8",
  do: html`<rect x="36" y="40" width="21" height="24" rx="2.500" fill="#D6A36A" stroke="#7C4A21" stroke-width="1.500"/><rect x="39" y="44" width="15" height="18" fill="#fff"/><rect x="42" y="37" width="9" height="5" rx="2" fill="#64748B"/><path d="M42 52l3 4 6-7" fill="none" stroke="#16A34A" stroke-width="2.600" stroke-linecap="round" stroke-linejoin="round"/>` };

const khong_dau = (s) => ` ${(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replaceAll("đ", "d").replace(/[^a-z0-9]+/g, " ").trim()} `;

// Chức danh chưa có hoặc lạ thì thử theo tên, vẫn không khớp thì dùng hình "việc chung".
export function tim_nghe(vai, ten) {
  for (const chu of [khong_dau(vai), khong_dau(ten)]) {
    const n = NGHE.find((x) => x.tu.some((k) => chu.includes(` ${k} `)));
    if (n) return n;
  }
  return CHUNG;
}

export function Chibi({ vai, ten, la_truong_nhom }) {
  const n = la_truong_nhom ? NGHE[0] : tim_nghe(vai, ten), [sau, mai] = TOC[n.toc];
  return html`<svg class="chibi" viewBox="0 0 64 64" aria-hidden="true">
    ${sau && html`<path d=${sau} fill=${n.mau} />`}
    <path d="M10 66c0-13 9-19 22-19s22 6 22 19z" fill=${n.ao} /><path d="M27 43h10v6c-3 3-7 3-10 0z" fill="#F3C5A5" />
    <ellipse cx="32" cy="30" rx="18" ry="17" fill="#FFE0C7" />
    <g fill="#33241F"><ellipse cx="24" cy="33" rx="3.200" ry="4.600" /><ellipse cx="40" cy="33" rx="3.200" ry="4.600" /></g>
    <g fill="#fff"><circle cx="25.200" cy="31" r="1.500" /><circle cx="41.200" cy="31" r="1.500" /><circle cx="23" cy="35.500" r=".8" /><circle cx="39" cy="35.500" r=".8" /></g>
    <g fill="#FB8FA0" opacity=".6"><ellipse cx="19" cy="39" rx="3" ry="1.800" /><ellipse cx="45" cy="39" rx="3" ry="1.800" /></g>
    <path d="M29.500 40c1.500 2 3.500 2 5 0" fill="none" stroke="#B4533C" stroke-width="1.600" stroke-linecap="round" />
    <path d=${mai} fill=${n.mau} />${n.do}</svg>`;
}

// Ảnh nhỏ cạnh ô chọn chức danh, đổi ngay khi gõ. ai: màu nền theo AI.
export const AnhVai = ({ ai, ...p }) => html`<span class=${"av nho-av " + (ai || "")} aria-hidden="true"><${Chibi} ...${p} /></span>`;
export const TEN_NGHE = NGHE.slice(1).map((x) => x.ten);
