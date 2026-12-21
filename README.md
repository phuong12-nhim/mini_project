# Mini project

- [Tuần 1](tuan1/) — API xác thực. Chạy các lệnh của tuần 1 từ thư mục `tuan1`.
- [Tuần 2](tuan2/) — Dashboard Next.js, FastAPI, Nginx, MySQL, MongoDB và Redis.

## Chạy tuần 2 bằng PowerShell

```powershell
cd tuan2
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Đặt mật khẩu riêng cho từng biến mật khẩu trong `.env` trước lần chạy đầu tiên.

```powershell
docker compose -f docker-compose.dev.yml up -d --build
```

Mở http://localhost và chọn **Check all services**. Kiểm tra API tại http://localhost/api/services.
