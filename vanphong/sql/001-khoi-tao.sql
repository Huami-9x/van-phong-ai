-- Cơ sở dữ liệu của một dự án: <dự án>/.van-phong-ai/van-phong.db
CREATE TABLE IF NOT EXISTS thanh_vien (
  ma TEXT PRIMARY KEY,            -- truong_nhom, laptrinh1, ...
  ten TEXT NOT NULL,
  ai TEXT NOT NULL,               -- claude | antigravity | codex
  vai TEXT NOT NULL DEFAULT '',
  nhiem_vu TEXT NOT NULL DEFAULT '',
  la_truong_nhom INTEGER NOT NULL DEFAULT 0,
  nguong_token INTEGER,           -- trống: dùng ngưỡng chung
  ky_nang TEXT NOT NULL DEFAULT '[]',
  mo_hinh TEXT NOT NULL DEFAULT '',
  thu_tu INTEGER NOT NULL DEFAULT 0,
  nguoi_dung_tao INTEGER NOT NULL DEFAULT 0,  -- người dùng tự sắp: tự phân vai không đụng tới
  luc_tao REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS viec (
  ma INTEGER PRIMARY KEY AUTOINCREMENT,
  tieu_de TEXT NOT NULL,
  muc_tieu TEXT NOT NULL DEFAULT '',
  tieu_chi TEXT NOT NULL DEFAULT '[]',
  pham_vi TEXT NOT NULL DEFAULT '[]',   -- mẫu tệp được sửa; [] = không giới hạn (việc giao thẳng)
  linh_vuc TEXT NOT NULL DEFAULT '',
  nguoi TEXT,
  giai_doan INTEGER NOT NULL DEFAULT 1,
  bi_chan_boi TEXT NOT NULL DEFAULT '[]',
  trang_thai TEXT NOT NULL,             -- cho_lam | dang_lam | bi_chan | cho_duyet | dang_sua_lai | xong | huy
  so_tra_lai INTEGER NOT NULL DEFAULT 0,
  ket INTEGER NOT NULL DEFAULT 0,       -- kẹt hẳn: giai đoạn dừng lại
  nhanh TEXT,
  thu_muc TEXT,
  giao_thang INTEGER NOT NULL DEFAULT 0,
  khoa_luot TEXT,                       -- lượt chạy đang giữ khóa việc
  tep_doc TEXT NOT NULL DEFAULT '[]',
  tep_doi TEXT NOT NULL DEFAULT '[]',
  cong TEXT,                            -- kết quả cổng kiểm tra gần nhất
  tom_tat TEXT NOT NULL DEFAULT '',
  can_cap_nhat INTEGER NOT NULL DEFAULT 0,
  luc_tao REAL NOT NULL,
  luc_cap_nhat REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS tin (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  loai TEXT NOT NULL,     -- tin | he_thong | giao_viec | hoi | tra_loi | bao_cao | tra_lai | duyet | nhat_ky
  nguoi TEXT NOT NULL,
  den TEXT NOT NULL DEFAULT '',
  ma_viec INTEGER,
  noi_dung TEXT NOT NULL,
  du_lieu TEXT,
  luc REAL NOT NULL,
  luc_doc REAL
);
CREATE INDEX IF NOT EXISTS tin_viec ON tin(ma_viec);

CREATE TABLE IF NOT EXISTS luot (
  ma TEXT PRIMARY KEY,
  ma_viec INTEGER,
  thanh_vien TEXT NOT NULL,
  ai TEXT NOT NULL,
  bat_dau REAL NOT NULL,
  ket_thuc REAL,
  trang_thai TEXT NOT NULL,   -- dang_chay | xong | loi | dung | mat
  token INTEGER NOT NULL DEFAULT 0,
  tom_tat TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS phien (
  thanh_vien TEXT NOT NULL,
  ma_viec INTEGER NOT NULL,   -- 0: cuộc trò chuyện chính (trưởng nhóm, chat thẳng)
  ai TEXT NOT NULL,
  ma_phien TEXT NOT NULL,
  tai_khoan TEXT NOT NULL DEFAULT '',
  mo_hinh TEXT NOT NULL DEFAULT '',
  bam_loi_dan TEXT NOT NULL DEFAULT '',
  tong_token INTEGER NOT NULL DEFAULT 0,
  dem_truoc INTEGER NOT NULL DEFAULT 0,
  luc_cuoi REAL NOT NULL,
  PRIMARY KEY (thanh_vien, ma_viec)
);

CREATE TABLE IF NOT EXISTS hang_doi (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  thanh_vien TEXT NOT NULL,
  ma_viec INTEGER NOT NULL DEFAULT 0,
  noi_dung TEXT NOT NULL,
  tu_nguoi_dung INTEGER NOT NULL DEFAULT 0,
  ma_luot TEXT,               -- đang gửi trong lượt này; lượt hỏng thì gửi lại
  luc REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS the (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  loai TEXT NOT NULL,
  du_lieu TEXT NOT NULL,
  luc REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS cai_dat_du_an (
  khoa TEXT PRIMARY KEY,
  gia_tri TEXT NOT NULL
);
