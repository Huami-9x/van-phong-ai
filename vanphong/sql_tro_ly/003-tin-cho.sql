-- Tin trợ lý soạn để nhờ một phòng: chờ người dùng bấm Gửi; phòng đang đóng thì chờ mở phòng
CREATE TABLE IF NOT EXISTS tin_cho (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  duong_dan TEXT NOT NULL,
  ten_phong TEXT NOT NULL,
  noi_dung TEXT NOT NULL,
  trang_thai TEXT NOT NULL DEFAULT 'soan',  -- soan | cho_mo
  luc REAL NOT NULL
);
