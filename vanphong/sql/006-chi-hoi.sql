-- Tin gửi bằng nút "Chỉ hỏi": trưởng nhóm trả lời, không giao việc hay sửa gì
ALTER TABLE hang_doi ADD COLUMN chi_hoi INTEGER NOT NULL DEFAULT 0;
