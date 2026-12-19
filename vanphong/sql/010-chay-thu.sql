-- Việc chạy thử cuối giai đoạn do app tự tạo: lần thử thứ mấy của giai đoạn; 0 là việc thường
ALTER TABLE viec ADD COLUMN thu INTEGER NOT NULL DEFAULT 0;
