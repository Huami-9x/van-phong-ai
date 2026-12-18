-- Trợ lý của công ty: du-lieu/tro-ly/tro-ly.db
CREATE TABLE IF NOT EXISTS tin (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  chuyen INTEGER NOT NULL,   -- mỗi lần bấm "Chuyện mới" tăng một
  nguoi TEXT NOT NULL,       -- nguoi_dung | tro_ly | he_thong
  noi_dung TEXT NOT NULL,
  luc REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS tin_chuyen ON tin(chuyen);
