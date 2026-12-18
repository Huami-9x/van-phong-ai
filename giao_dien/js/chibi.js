// Ảnh đại diện theo chức danh: bộ 42 ảnh chibi trong giao_dien/anh-vai. Người dùng đổi riêng từng người (cột anh).
import { html } from "../thu-vien/preact-htm.module.js";

// [tệp, tên, từ khóa không dấu tìm trong chức danh]. Dòng đứng trước thắng, nên nghề hẹp đặt trước nghề rộng.
const ANH = [
  ["tong-giam-doc-ceo", "Tổng Giám đốc (CEO)", ["tong giam doc", "ceo"]],
  ["giam-doc-cong-nghe-cto", "Giám đốc Công nghệ (CTO)", ["giam doc cong nghe", "cto"]],
  ["giam-doc-marketing-cmo", "Giám đốc Marketing (CMO)", ["giam doc marketing", "cmo"]],
  ["giam-doc-tai-chinh-cfo", "Giám đốc Tài chính (CFO)", ["giam doc tai chinh", "cfo"]],
  ["giam-doc-van-hanh-coo", "Giám đốc Vận hành (COO)", ["giam doc van hanh", "coo"]],
  ["giam-doc-kinh-doanh", "Giám đốc Kinh doanh", ["giam doc kinh doanh"]],
  ["tro-ly-tong-giam-doc", "Trợ lý Tổng Giám đốc", ["tro ly tong giam doc", "tro ly giam doc", "thu ky"]],
  ["tro-ly-dieu-hanh", "Trợ lý Điều hành", ["tro ly dieu hanh"]],
  ["tro-ly-ca-nhan", "Trợ lý Cá nhân", ["tro ly"]],
  ["quan-ly-du-an-it-pm", "Quản lý Dự án IT (PM)", ["truong nhom", "quan ly du an", "pm", "leader", "lap ke hoach"]],
  ["ky-su-du-lieu", "Kỹ sư Dữ liệu", ["ky su du lieu", "du lieu", "data", "database", "co so du lieu"]],
  ["ky-su-ai", "Kỹ sư AI", ["ky su ai", "ai", "ml", "machine learning", "tri tue nhan tao", "prompt"]],
  ["thiet-ke-ui-ux", "Thiết kế UI-UX", ["ui", "ux", "giao dien", "trai nghiem"]],
  ["kiem-thu-phan-mem-qa", "Kiểm thử Phần mềm (QA)", ["kiem thu", "test", "tester", "qa", "kiem tra", "ra soat", "kiem duyet"]],
  ["ky-su-he-thong-devops", "Kỹ sư Hệ thống (DevOps)", ["devops", "he thong", "ha tang", "bao mat", "server", "may chu"]],
  ["lap-trinh-vien-full-stack", "Lập trình viên Full-stack", ["lap trinh", "developer", "dev", "code", "coder", "frontend", "backend", "full stack", "phan mem"]],
  ["chuyen-vien-seo", "Chuyên viên SEO", ["seo", "tu khoa"]],
  ["chay-quang-cao-ads", "Chạy Quảng cáo (Ads)", ["quang cao", "ads"]],
  ["quay-dung-video", "Quay dựng Video", ["video", "quay", "dung phim", "youtube", "tiktok"]],
  ["thiet-ke-do-hoa", "Thiết kế Đồ họa", ["do hoa", "thiet ke", "hinh anh", "hoa si", "design", "designer", "sang tao"]],
  ["quan-tri-mang-xa-hoi", "Quản trị Mạng xã hội", ["mang xa hoi", "social", "fanpage", "facebook", "cong dong"]],
  ["chuyen-vien-pr", "Chuyên viên PR", ["pr", "truyen thong", "bao chi", "thuong hieu", "quan he cong chung"]],
  ["giam-doc-marketing-cmo", "Giám đốc Marketing (CMO)", ["marketing", "chien luoc"]],
  ["chuyen-vien-noi-dung", "Chuyên viên Nội dung", ["noi dung", "viet", "bien tap", "copywriter", "content", "kich ban", "bien kich", "writer", "bien dich", "dich thuat", "y tuong"]],
  ["tu-van-telesales", "Tư vấn Telesales", ["telesales", "tu van"]],
  ["cham-soc-khach-hang", "Chăm sóc Khách hàng", ["cham soc", "khach hang", "cskh", "ho tro", "support"]],
  ["quan-ly-san-tmdt", "Quản lý Sàn TMĐT", ["tmdt", "san tmdt", "thuong mai dien tu", "shopee", "lazada", "gian hang"]],
  ["phat-trien-doi-tac-bd", "Phát triển Đối tác (BD)", ["doi tac", "bd"]],
  ["van-hanh-don-hang", "Vận hành Đơn hàng", ["don hang", "van hanh", "kho hang", "thu kho", "giao hang", "logistics"]],
  ["phan-tich-dau-tu", "Phân tích Đầu tư", ["dau tu", "chung khoan"]],
  ["phan-tich-kinh-doanh", "Phân tích Kinh doanh", ["phan tich", "bao cao", "thong ke", "so lieu", "nghien cuu", "khao sat", "research", "thu thap"]],
  ["chuyen-vien-kinh-doanh", "Chuyên viên Kinh doanh", ["kinh doanh", "ban hang", "sale", "sales", "san pham"]],
  ["kiem-toan-noi-bo", "Kiểm toán Nội bộ", ["kiem toan"]],
  ["chuyen-vien-thue", "Chuyên viên Thuế", ["thue"]],
  ["thu-quy", "Thủ quỹ", ["thu quy"]],
  ["ke-toan-tong-hop", "Kế toán Tổng hợp", ["ke toan", "so sach", "tai chinh"]],
  ["chuyen-vien-phap-che", "Chuyên viên Pháp chế", ["phap che", "phap ly", "luat", "hop dong"]],
  ["kiem-soat-rui-ro", "Kiểm soát Rủi ro", ["rui ro", "kiem soat", "tuan thu"]],
  ["chuyen-vien-tuyen-dung", "Chuyên viên Tuyển dụng", ["tuyen dung"]],
  ["luong-thuong-phuc-loi", "Lương thưởng & Phúc lợi", ["luong", "phuc loi"]],
  ["dao-tao-phat-trien", "Đào tạo & Phát triển", ["dao tao", "giao duc", "giao vien", "bai giang", "giang day", "giao an", "gia su", "chuong trinh"]],
  ["quan-ly-nhan-su-hr", "Quản lý Nhân sự (HR)", ["nhan su", "hr"]],
  ["hanh-chinh-van-phong", "Hành chính Văn phòng", ["hanh chinh", "van phong"]],
  // từ rộng: chỉ dùng khi không khớp nghề nào ở trên
  ["quan-ly-du-an-it-pm", "Quản lý Dự án IT (PM)", ["quan ly", "manager", "truong phong"]],
  ["ky-su-he-thong-devops", "Kỹ sư Hệ thống (DevOps)", ["ky thuat", "ky su"]],
];
const CHUNG = "hanh-chinh-van-phong";
export const ANH_TRUONG_NHOM = "quan-ly-du-an-it-pm", ANH_TRO_LY = "tro-ly-tong-giam-doc", ANH_CEO = "tong-giam-doc-ceo";

const khong_dau = (s) => ` ${(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replaceAll("đ", "d").replace(/[^a-z0-9]+/g, " ").trim()} `;

// Chức danh chưa có hoặc lạ thì thử theo tên, vẫn không khớp thì dùng ảnh "Hành chính Văn phòng".
export function tim_anh(vai, ten) {
  for (const chu of [khong_dau(vai), khong_dau(ten)]) {
    const n = ANH.find(([, , tu]) => tu.some((k) => chu.includes(` ${k} `)));
    if (n) return n[0];
  }
  return CHUNG;
}

export const duong_anh = (tep) => `/tinh/anh-vai/${tep}.png`;

// anh: "vai:<tệp>" (chọn trong bộ có sẵn) hoặc "anh:<tệp>" (tải lên); trống thì theo chức danh.
export function nguon_anh({ vai, ten, la_truong_nhom, anh }) {
  if (anh && anh.startsWith("anh:")) return "/anh/" + anh.slice(4);
  return duong_anh(anh && anh.startsWith("vai:") ? anh.slice(4) : la_truong_nhom ? ANH_TRUONG_NHOM : tim_anh(vai, ten));
}

export const Chibi = (p) => html`<img class="chibi" src=${nguon_anh(p)} alt="" draggable="false" />`;

// Ảnh nhỏ cạnh ô chọn chức danh, đổi ngay khi gõ. ai: màu nền theo AI.
export const AnhVai = ({ ai, ...p }) => html`<span class=${"av nho-av " + (ai || "")} aria-hidden="true"><${Chibi} ...${p} /></span>`;
// Bộ ảnh để chọn (mỗi tệp một lần) và gợi ý chức danh
export const DS_ANH = [...new Map(ANH.map(([tep, ten]) => [tep, ten])).entries()];
export const TEN_NGHE = DS_ANH.map(([, ten]) => ten);
