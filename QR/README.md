# QR Table Code Generator

Script tiện dụng giúp tạo hàng loạt mã QR cho từng bàn. Khi quét, người dùng được chuyển tới đường dẫn web kèm theo tham số `table` (hoặc tên tham số bạn chọn) để nhận diện bàn tương ứng.

## Cài đặt

```bash
cd QR
python -m venv .venv  # tùy chọn
.venv/Scripts/activate  # hoặc source .venv/bin/activate trên macOS/Linux
pip install -r requirements.txt
```

## Sử dụng

Ví dụ tạo QR cho 20 bàn, bắt đầu từ bàn 1:

```bash
python generate_qr_codes.py \
  --base-url https://example.com/order \
  --count 20 \
  --start-from 1
```

Hoặc chỉ định các bàn cụ thể bằng cú pháp danh sách và khoảng:

```bash
python generate_qr_codes.py \
  --base-url https://example.com/order \
  --tables "1-8, 10, 15"
```

Các tuỳ chọn chính:

- `--param-name`: Đổi tên tham số (mặc định `table`).
- `--label-prefix`: Thêm tiền tố vào giá trị bàn (ví dụ `--label-prefix B` → B1, B2…).
- `--output-dir`: Thư mục lưu ảnh QR (mặc định `QR/generated`).
- `--filename-template`: Mẫu tên file (dùng `{id}`, `{table}`, `{ts}`).

Sau khi chạy, mỗi mã QR được lưu dưới dạng ảnh PNG và file `manifest.csv` chứa bảng đối chiếu bàn ↔ link.

## Ghi chú

- Đảm bảo `--base-url` có đầy đủ giao thức (`https://`).
- Khi quét QR, đường dẫn trả về sẽ có tham số bàn, ví dụ `https://example.com/order?table=12`.
- Có thể thay đổi màu QR bằng `--fill-color` và `--background-color`.
