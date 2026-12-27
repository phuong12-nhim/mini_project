# Nginx đưa giao diện và API về cùng một địa chỉ

[README](../README.md) · [Cấu hình Nginx](../nginx/nginx.conf) · [Xử lý lỗi](OPERATIONS.md)

Mở [trang đăng nhập](http://localhost/) và [API ping](http://localhost/api/ping). Cả hai cùng dùng `localhost`. Nginx nhìn vào đường dẫn để chọn nơi nhận request.

```text
Trình duyệt → Nginx (HTTP 80 hoặc HTTPS 443)
                ├── /api/ping → backend:8000/ping
                └── /         → frontend:3000/
```

## 1. Thử trên máy

Nếu chưa bật dự án, làm [bước khởi động](DATABASES.md). Trong PowerShell ở thư mục gốc, chạy lần lượt:

```powershell
docker compose exec nginx nginx -t
curl.exe http://localhost/api/ping
curl.exe -k https://localhost/api/ping
```

Lệnh đầu kiểm tra cú pháp và cần hiện `test is successful`. Hai lệnh tiếp theo đều phải trả về `{"message":"pong from Docker"}`.

**Vì sao Chrome cảnh báo HTTPS?** Khi khởi động, [entrypoint.sh](../nginx/entrypoint.sh) tạo chứng chỉ tự ký cho localhost và lưu vào volume `nginx_tls`. Trình duyệt có thể chưa tin chứng chỉ này. Chỉ dùng `-k` cho phép thử local trên vì nó bỏ qua xác minh chứng chỉ.

## 2. Đọc cấu hình qua một ví dụ

Đây là phần rút gọn của cấu hình dev. Bạn không cần chép vào dự án.

```nginx
upstream api {
    server backend:8000;
}

upstream web {
    server frontend:3000;
}

server {
    location /api/ {
        proxy_pass http://api/;
    }
    location / {
        proxy_pass http://web;
    }
}
```

Khi mở `/api/ping`, Nginx thực hiện ba bước.

1. **location** chọn quy tắc khớp đường dẫn cụ thể nhất. Ở đây là `/api/`.
2. **proxy_pass** chuyển request đến nhóm `api`. Dấu `/` cuối `http://api/` thay tiền tố `/api/` bằng `/`. FastAPI nhận `/ping`.
3. **upstream** cho Nginx biết nhóm `api` có máy chủ `backend:8000`. Docker tìm địa chỉ của backend trong mạng `auth_network`.

Form gửi `POST /api/auth/login` cùng origin. Nginx chuyển tới `http://backend:8000/auth/login` và trả nguyên Set-Cookie từ FastAPI. Cookie sử dụng đường dẫn ngoài trình duyệt có tiền tố /api. Với Swagger, dùng `POST /api/login` để nhận JWT dạng Bearer.

## 3. Sau khi sửa nginx.conf

```powershell
docker compose exec nginx nginx -t
```

Nếu kiểm tra thành công, nạp lại cấu hình:

```powershell
docker compose exec nginx nginx -s reload
```

| Lỗi | Kiểm tra trước |
|---|---|
| 400 khi mở cổng 443 | Nhập `https://localhost`. Cổng 443 cần HTTPS. |
| 404 tại /api/ping | Kiểm tra dấu / cuối proxy_pass. |
| 502 hoặc 504 | [Kiểm tra kết nối từ Nginx tới ứng dụng](OPERATIONS.md). |

## Production có gì khác?

Trong production, Nginx đọc trực tiếp giao diện đã build từ `/usr/share/nginx/html`. Không có `frontend:3000`. HTML được kiểm tra lại mỗi lần truy cập. Tài nguyên có tên theo hash dưới `/_next/static/` được cache một năm. Đường dẫn `/api/` vẫn gọi `backend:8000`.

Bản production dùng [template riêng](../nginx/prod.conf.template), chuyển HTTP sang HTTPS và cần chứng chỉ của tên miền thật. Xem [triển khai](DEPLOY.md).
