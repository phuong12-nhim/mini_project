Hệ thống **xác thực và quản lý người dùng** gồm **FastAPI** (JWT), **Next.js 16** (SSR + CSR), **MySQL 8.4**, **MongoDB 8.0**, **Redis 7.4** và **Nginx Reverse Proxy** (HTTP 80, HTTPS 443). Docker Compose khởi chạy cả sáu dịch vụ trên cùng mạng nội bộ.

![Auth API](docs/login.png)

## Tổng quan kiến trúc hệ thống

```text
Trình duyệt
    │  HTTP :80  /  HTTPS :443
    ▼
┌─────────────────────────────────────────────────────────┐
│                   Nginx Reverse Proxy                   │
│  /        →  frontend:3000    /api/  →  backend:8000    │
└───────────┬────────────────────────────────┬────────────┘
            │          auth_network          │
            ▼                                ▼
┌──────────────────────┐        ┌─────────────────────────┐
│ Next.js 16           │  HTTP  │ FastAPI                 │
│ SSR + CSR            ├───────►│ Uvicorn / Gunicorn      │
│ /ui/auth/login       │        │ /login, /ping, /users/me│
└──────────────────────┘        └────────────┬────────────┘
                                             │
           ┌─────────────────────┬───────────┴─────────┐
           ▼                     ▼                     ▼
     MySQL :3306           MongoDB :27017         Redis :6379
     mysql_data            mongo_data             redis_data
```

- **Giao diện** — Trình duyệt mở `/`. Next.js render HTML trên server, sau đó React xử lý thao tác đăng ký và đăng nhập. Khi người dùng gửi form, Next.js gọi FastAPI qua `API_URL=http://backend:8000`.
- **API** — Nginx bỏ tiền tố `/api/` trước khi chuyển tiếp. Ví dụ, `/api/ping` tới `http://backend:8000/ping`. Chỉ Nginx mở cổng ra máy host.
- **Dữ liệu** — MySQL lưu tài khoản và refresh token. Script kiểm tra kết nối dùng MongoDB và thử ghi, đọc, kiểm tra thời hạn cache trên Redis. Hai dịch vụ này chưa tham gia luồng đăng nhập.

## Cấu trúc thư mục dự án

```text
auth_api/
├── main.py                     # Khởi tạo FastAPI, CORS và router
├── database.py                 # Kết nối SQLAlchemy và quản lý session
├── dependencies/               # Xác thực JWT và kiểm tra quyền
├── routers/                    # Đăng ký, đăng nhập, refresh, logout, users
├── schemas/                    # Kiểm tra dữ liệu vào và ra bằng Pydantic
├── models/                     # Bảng User và RefreshToken
├── utils/                      # JWT, băm mật khẩu, worker Gunicorn
├── requirements.txt            # Thư viện Python
├── Dockerfile.dev              # Backend dev với Uvicorn reload
├── Dockerfile.prod             # Backend production với Gunicorn
├── frontend/                   # Next.js 16, React và TypeScript
│   ├── app/
│   │   ├── layout.tsx          # Render HTML theo request
│   │   ├── page.tsx            # Form đăng ký và đăng nhập
│   │   └── ui/auth/[action]/   # Gọi FastAPI qua mạng Docker
│   ├── dockerfile.dev          # Chạy next dev
│   └── dockerfile.prod         # Build nhiều giai đoạn, chạy standalone
├── nginx/
│   ├── Dockerfile              # Nginx Alpine và OpenSSL
│   ├── entrypoint.sh           # Tự tạo chứng chỉ HTTPS local
│   ├── nginx.conf              # Reverse proxy cho dev
│   └── prod.conf.template      # Cấu hình HTTPS theo tên miền
├── scripts/
│   ├── init_db_env.py          # Tạo khóa JWT và mật khẩu còn thiếu
│   ├── check_services.py       # Kiểm tra MySQL, MongoDB và Redis
│   └── make_admin.py           # Cấp quyền admin cho tài khoản chỉ định
├── deploy/
│   ├── mongo-init.js           # Tạo tài khoản ứng dụng trên MongoDB
│   ├── init_env.py             # Tạo file môi trường triển khai
│   └── check_proxy.py          # Kiểm tra proxy, Swagger và CORS
├── docker-compose.yml          # Sáu dịch vụ, network và volume
├── docker-compose.prod.yml     # Ghi đè cấu hình khi chạy production
├── .env                        # Cấu hình local, không commit
├── .dockerignore               # Loại file khỏi ngữ cảnh build
├── .gitignore                  # Loại file khỏi Git
├── docs/                       # Hướng dẫn triển khai và vận hành
└── README.md
```

## Hướng dẫn chạy nhanh (1 lệnh Docker Compose)

### 1. Chạy toàn bộ hệ thống (Development)

Mở Docker Desktop và PowerShell tại thư mục chứa `docker-compose.yml`. Cần Python 3 để tạo cấu hình lần đầu và chạy các bài kiểm tra trên máy.

```powershell
# Chạy lần đầu để tạo .env. Các giá trị đã có được giữ nguyên.
python scripts/init_db_env.py

# Build và chạy Nginx, Next.js, FastAPI, MySQL, MongoDB và Redis
docker compose up -d --build --wait
```

Các lần sau, khi đã có `.env` và image, chỉ cần chạy `docker compose up -d`.

| Thành phần | Địa chỉ | Kết quả mong đợi |
|---|---|---|
| Frontend | [https://localhost/](https://localhost/) | Form đăng nhập và đăng ký |
| Backend | [https://localhost/api/ping](https://localhost/api/ping) | `{"message":"pong from Docker"}` |
| Swagger UI | [https://localhost/api/docs](https://localhost/api/docs) | Danh sách API và form thử request |

Nginx tự tạo chứng chỉ tự ký cho máy dev. Nếu trình duyệt cảnh báo, bạn có thể dùng [http://localhost](http://localhost) để thử giao diện. Cả ba đường dẫn trên đều hỗ trợ HTTP ở môi trường dev.

### 2. Kiểm tra hệ thống

```powershell
# Kiểm tra cả sáu container đều healthy
docker compose ps

# Kiểm tra Nginx gọi được backend bằng tên service
docker compose exec nginx wget -qO- http://backend:8000/ping

# Kiểm tra kết nối từ FastAPI đến ba dịch vụ dữ liệu
docker compose exec backend python -m scripts.check_services

# Kiểm tra giao diện, API, Swagger và CORS qua Nginx
python deploy/check_proxy.py --dev

# Đọc 20 dòng log gần nhất của mỗi dịch vụ
docker compose logs --tail 20 nginx backend
```

Kết quả mong đợi khi kiểm tra database và cache:

```text
MySQL SELECT 1 = 1
MongoDB ping = 1.0
Redis SET/GET/TTL OK
```

### 3. Dừng và khởi động lại

```powershell
docker compose down
docker compose up -d
```

Docker giữ dữ liệu trong các volume `mysql_data`, `mongo_data`, `redis_data` và chứng chỉ dev trong `nginx_tls`. **Tránh dùng `docker compose down -v` nếu cần giữ dữ liệu.** Lưu lại `.env` để dùng đúng mật khẩu khi kết nối lại.

## Development và Production

| Thành phần | Development | Production từ mã hiện tại |
|---|---|---|
| Compose | `docker-compose.yml` | File chính kết hợp `docker-compose.prod.yml` |
| FastAPI | Uvicorn tự reload | Gunicorn với worker ASGI |
| Next.js | `next dev` | `next build` và standalone server |
| Mã nguồn | Mount thư mục local | Đóng gói trong image |
| HTTPS | Chứng chỉ tự ký | Chứng chỉ hợp lệ cho tên miền |
| Cấu hình | `.env` | `.env.prod` và volume riêng |

**Quy trình triển khai** — Build hai image frontend và backend độc lập, push lên Docker Hub rồi pull trên máy chủ. Khi khởi động, Compose đợi MySQL, MongoDB và Redis sẵn sàng trước khi chạy backend. Nginx đợi cả frontend và backend vượt qua healthcheck.

Hai image đã phát hành trong [repository private trên Docker Hub](https://hub.docker.com/r/phun12/auth-api/tags) là `phun12/auth-api:v1.0` và `phun12/auth-api:web-v1.0`. Các tag này có trước lần cập nhật Gunicorn và cấu trúc thư mục. Xem [hướng dẫn phát hành phiên bản mới và triển khai lên EC2](docs/DEPLOY.md). Dự án hiện đã chạy thử trên Docker Desktop và chưa có đường dẫn demo công khai.

## Tài liệu chi tiết

| Tài liệu | Nội dung |
|---|---|
| [Database](docs/DATABASES.md) | Biến môi trường, kết nối và lưu dữ liệu |
| [Backup & restore](docs/DATABASE_BACKUP.md) | Sao lưu và thử khôi phục volume |
| [Nginx](docs/NGINX.md) | Upstream, proxy_pass và HTTPS |
| [Triển khai](docs/DEPLOY.md) | Docker Hub, Render, Railway và EC2 |
| [Vận hành](docs/OPERATIONS.md) | Healthcheck, log, lỗi mạng và CORS |
