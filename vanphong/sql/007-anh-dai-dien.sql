-- Ảnh đại diện riêng: NULL = ảnh mặc định theo chức danh; "vai:<tên>" = chọn trong bộ ảnh có sẵn; "anh:<tệp>" = ảnh tải lên (thư mục ảnh của dự án)
ALTER TABLE thanh_vien ADD COLUMN anh TEXT;
