-- Việc sửa 2 lần chưa hết lỗi thì làm bằng model mạnh nhất của AI đó: 0 chưa, 1 đang dùng, 2 đã thử mà model đó không chạy được
ALTER TABLE viec ADD COLUMN nang_model INTEGER NOT NULL DEFAULT 0;
