-- Phòng Kiểm định (docs/thiet-ke/KIEM-DINH.md)
CREATE TABLE IF NOT EXISTS kiem_dinh (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  moc TEXT,                                  -- commit nhánh chính lúc duyệt kế hoạch
  truong_kd TEXT,                            -- AI làm trưởng nhóm kiểm định
  trang_thai TEXT NOT NULL DEFAULT 'dang_ra', -- dang_ra | dang_gop | dang_ban | xong
  luc REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS kd_nguoi_ra (
  kd INTEGER NOT NULL,
  ai TEXT NOT NULL,
  trang_thai TEXT NOT NULL DEFAULT 'dang_ra', -- dang_ra | xong | loi
  nhan_xet TEXT,
  giay REAL,
  PRIMARY KEY (kd, ai)
);
CREATE TABLE IF NOT EXISTS kd_loi (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  kd INTEGER NOT NULL,
  muc TEXT NOT NULL,            -- nghiêm trọng | nên sửa | nhỏ
  vi_tri TEXT NOT NULL,
  mo_ta TEXT NOT NULL,
  cach_sua TEXT NOT NULL DEFAULT '',
  nguoi_tim TEXT NOT NULL,      -- các AI tìm ra, cách nhau ", "
  trang_thai TEXT NOT NULL,     -- dang_ban | loai (trưởng kiểm định bỏ) | ... (bước 3, 4)
  vong INTEGER NOT NULL DEFAULT 0,
  viec INTEGER
);
CREATE TABLE IF NOT EXISTS kd_trao_doi (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  loi INTEGER NOT NULL,
  ben TEXT NOT NULL,            -- kiem_dinh | du_an | nguoi_dung
  noi_dung TEXT NOT NULL,
  luc REAL NOT NULL
);
