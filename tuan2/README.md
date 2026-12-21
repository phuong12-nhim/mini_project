# Tuần 2 — Dashboard Docker

## Chạy thử

Dùng Docker Compose hỗ trợ `!reset`. Trên máy mới, sao chép `.env.example` thành `.env`, đặt mật khẩu riêng cho từng dịch vụ, đặt `DOCKERHUB_USERNAME=phun12` và `IMAGE_TAG=v1.0.0`. Giữ nguyên mật khẩu nếu đã có volume khởi tạo trước đó.

Chạy từ thư mục tuần 2 trong PowerShell. Dev dùng http://localhost, production local dùng http://127.0.0.1:8080. Mỗi môi trường chỉ công bố một cổng Nginx.

```powershell
docker compose -f docker-compose.dev.yml up -d --build
$env:HTTP_PORT = "127.0.0.1:8080"
docker compose -f docker-compose.prod.yml pull
docker compose -f docker-compose.prod.yml up -d --wait
docker compose -f docker-compose.prod.yml ps
docker compose -f docker-compose.prod.yml exec -T nginx nginx -t
```

## Demo khi bảo vệ

1. Mở dashboard. Next.js gọi `http://backend:8000/health` khi render phía server. Đây là kết nối nội bộ.
2. Mở Network trong DevTools, bấm **Check all services**. Trình duyệt gọi `/api/services` cùng origin. Nginx bỏ tiền tố `/api/` nhờ dấu gạch cuối trong `proxy_pass http://backend_server/`. FastAPI nhận `/services` và kiểm tra MySQL bằng SELECT 1, MongoDB và Redis bằng ping.
3. Mở `/api/docs`. FastAPI dùng `ROOT_PATH=/api` để Swagger đọc đúng `/api/openapi.json`. Đường dẫn `/api` chuyển hướng 308 sang `/api/`. Các trang còn lại đi đến frontend.
4. So sánh cột PORTS trong `docker compose ps`. Chỉ Nginx có ánh xạ cổng máy chủ. Các container tìm nhau bằng tên dịch vụ trên mạng bridge `app_network`. Mỗi dự án Compose có mạng và volume riêng.

```powershell
foreach ($base in 'http://localhost','http://127.0.0.1:8080') {
    curl.exe -fsSL "$base/api"
    curl.exe -fsS "$base/api/health"
    curl.exe -fsS "$base/api/services"
    curl.exe -fsS -o NUL -w "%{http_code}" "$base/api/docs"
}
```

## Build và khởi động

Frontend và backend có thể build độc lập. Khi chạy, Compose đợi ba database healthy, sau đó khởi động backend, frontend và Nginx. Endpoint health chỉ xác nhận backend phản hồi. Cần xem từng giá trị trong kết quả services để biết database nào lỗi.

| Thành phần | Dev | Production |
|---|---|---|
| Next.js | Mount mã nguồn, hot reload qua WebSocket | npm ci, build, chạy standalone bằng Node |
| FastAPI | Uvicorn reload | Gunicorn với 2 Uvicorn worker |
| Dữ liệu | Volume dev | Volume riêng của dự án tuan2-prod |
| Cấu hình | Dockerfile dev, bind mount | Image theo phiên bản, không mount mã ứng dụng |

Compose đọc `.env` để truyền biến cho từng dịch vụ lúc chạy. Frontend chỉ cần URL API nội bộ. Không đưa mật khẩu vào image hay Git. Đổi mật khẩu trong file không cập nhật tài khoản đã lưu trong volume MySQL hay MongoDB.

## Phát hành image

Chỉ người có quyền ghi Docker Hub mới chạy bước này. Chọn IMAGE_TAG mới cho mỗi bản phát hành. File build bổ sung Dockerfile cho hai dịch vụ ứng dụng. Người chạy bản đã phát hành chỉ cần file production, cấu hình Nginx và .env.

```powershell
docker login
docker compose -f docker-compose.prod.yml -f docker-compose.build.yml build frontend backend
docker compose -f docker-compose.prod.yml -f docker-compose.build.yml push frontend backend
```

Docker Hub lưu image. Dashboard chỉ phục vụ trên máy đang chạy các container.
