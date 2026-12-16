-- Mức suy nghĩ đi kèm model của từng người; trống là theo mặc định của AI
ALTER TABLE thanh_vien ADD COLUMN muc_nghi TEXT NOT NULL DEFAULT '';
ALTER TABLE thanh_vien ADD COLUMN muc_nghi_goc TEXT NOT NULL DEFAULT '';
