# Mobile QR Dining Web

Ứng dụng web tối ưu cho thiết bị di động, hiển thị nội dung khi khách quét mã QR tại bàn.

## Cài đặt & chạy

```bash
cd Mobile_web
npm install
npm run dev
```

Ứng dụng sẽ chạy ở địa chỉ `http://localhost:5174`.

## Cấu hình môi trường

Tạo file `.env` trong thư mục `Mobile_web` (tùy chọn) với các biến sau:

```
VITE_ORDER_URL=https://ten-mien-cua-ban/menu
VITE_TABLE_PARAM_NAME=table
VITE_SUPPORT_PHONE=0912345678
```

- `VITE_ORDER_URL`: Link trang đặt món hoặc menu. Khi nhấn “Đặt món ngay”, hệ thống chuyển hướng tới đây và tự động gắn tham số bàn.
- `VITE_TABLE_PARAM_NAME`: Tên tham số truyền kèm số bàn (mặc định là `table`).
- `VITE_SUPPORT_PHONE`: Số điện thoại để gọi hỗ trợ trực tiếp từ giao diện.

## Tính năng chính

- Tự nhận diện số bàn từ query string `?table=...`.
- Cho phép cập nhật thủ công số bàn và đồng bộ lại lên URL hiện tại.
- Nút “Đặt món ngay” chuyển hướng tới trang menu đã cấu hình, kèm số bàn.
- Nút “Gọi nhân viên” kích hoạt cuộc gọi điện tới số hỗ trợ.
- Cho phép sao chép nhanh đường link hiện tại để chia sẻ cho thiết bị khác.

## Build sản phẩm

```bash
npm run build
npm run preview
```

Thư mục `dist/` chứa sản phẩm đã sẵn sàng deploy lên hosting tĩnh.
