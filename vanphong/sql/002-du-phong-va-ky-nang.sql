-- AI dự phòng của từng người; kỹ năng trưởng nhóm chọn cho từng việc
ALTER TABLE thanh_vien ADD COLUMN ai_du_phong TEXT NOT NULL DEFAULT '';
ALTER TABLE thanh_vien ADD COLUMN ai_goc TEXT NOT NULL DEFAULT '';       -- khác trống: đang tạm dùng AI khác, đây là AI ban đầu
ALTER TABLE thanh_vien ADD COLUMN mo_hinh_goc TEXT NOT NULL DEFAULT '';  -- model của AI ban đầu (tên model không dùng chung giữa các hãng)
ALTER TABLE viec ADD COLUMN ky_nang TEXT NOT NULL DEFAULT '[]';
