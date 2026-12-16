-- Ảnh người dùng gửi kèm tin: tên tệp trong .van-phong-ai/anh
ALTER TABLE hang_doi ADD COLUMN anh TEXT NOT NULL DEFAULT '[]';
