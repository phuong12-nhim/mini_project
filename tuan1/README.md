Hệ thống **xác thực và quản lý người dùng** gồm **FastAPI** (JWT), **Next.js 16** (Static Export + CSR), **MySQL 8.4**, **MongoDB 8.0**, **Redis 7.4** và **Nginx Reverse Proxy** (HTTP 80, HTTPS 443). Dev chạy 7 container. Production chạy 6 container vì Nginx phục vụ luôn giao diện tĩnh.

Xem [bài thực hành quản lý sản phẩm siêu thị](docs/SUPERMARKET.md) để triển khai phân quyền, migration, cache, đồng bộ và benchmark.

![Auth API](docs/login.png)

## Kiến trúc development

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
│ Next.js 16           │        │ FastAPI                 │
│ HTML + React         │        │ Uvicorn / Gunicorn      │
│ Form đăng nhập       │        │ /auth/login, /users/me  │
└──────────────────────┘        └────────────┬────────────┘
                                             │
           ┌─────────────────────┬───────────┴─────────┐
           ▼                     ▼                     ▼
     MySQL :3306           MongoDB :27017         Redis :6379
     mysql_data            mongo_data             redis_data
```

- **Giao diện** — React gọi `/api/auth/login` cùng origin. Nginx chuyển đến FastAPI. Next.js build HTML tĩnh khi chạy production, không đọc hoặc ghi JWT.
- **API** — Nginx bỏ tiền tố `/api/` trước khi chuyển tiếp. Ví dụ, `/api/ping` tới `http://backend:8000/ping`. Chỉ Nginx mở cổng ra máy host.
- **Dữ liệu** — MySQL lưu tài khoản và hash SHA-256 của refresh token. Redis lưu mã định danh access token đã đăng xuất cho đến khi hết hạn. Redis cũng giữ cache phiên JWT và danh sách sản phẩm. Container sync sao chép sản phẩm MySQL sang MongoDB mỗi ngày lúc 02:00 giờ Việt Nam và ghi lịch sử vào sync_logs.

## Cấu trúc thư mục dự án

```text
auth_api/
├── main.py                     # Khởi tạo FastAPI, CORS và router
├── database.py                 # Kết nối SQLAlchemy và quản lý session
├── dependencies/               # Xác thực JWT và kiểm tra quyền
├── routers/                    # Đăng ký, đăng nhập, refresh, logout, users
├── schemas/                    # Kiểm tra dữ liệu vào và ra bằng Pydantic
├── models/                     # User, RefreshToken, phân quyền và sản phẩm
├── utils/                      # JWT, băm mật khẩu, worker Gunicorn
├── requirements.txt            # Thư viện Python
├── Dockerfile.dev              # Backend dev với Uvicorn reload
├── Dockerfile.prod             # Backend production với Gunicorn
├── frontend/                   # Next.js 16, React và TypeScript
│   ├── app/
│   │   ├── layout.tsx          # Bố cục của trang
│   │   └── page.tsx            # Form, kiểm tra phiên, đăng xuất
│   ├── dockerfile.dev          # Chạy next dev
│   └── dockerfile.prod         # Build out/ rồi phục vụ bằng Nginx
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
├── docker-compose.yml          # Bảy dịch vụ, network và volume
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
docker compose exec backend python -m alembic upgrade head
```

Các lần sau, khi đã có `.env` và image, chỉ cần chạy `docker compose up -d`.

| Thành phần | Địa chỉ | Kết quả mong đợi |
|---|---|---|
| Frontend | [https://localhost/](https://localhost/) | Form đăng nhập và đăng ký |
| Backend | [https://localhost/api/ping](https://localhost/api/ping) | `{"message":"pong from Docker"}` |
| Swagger UI | [https://localhost/api/docs](https://localhost/api/docs) | Danh sách API và form thử request |

Nginx tự tạo chứng chỉ tự ký cho máy dev. Nếu trình duyệt cảnh báo, bạn có thể dùng [http://localhost](http://localhost) để thử giao diện. Cả ba đường dẫn trên đều hỗ trợ HTTP ở môi trường dev.

### Phân quyền và sản phẩm

Sau mỗi lần cập nhật migration, chạy `docker compose exec backend python -m alembic upgrade head`. Với database cũ chưa có Alembic, xem [hướng dẫn tạo baseline](docs/SUPERMARKET.md) trước khi chạy.

Đăng ký tạo tài khoản customer. Đăng nhập qua `POST /login` trong [Swagger](http://localhost/api/docs) rồi dán access token vào **Authorize**. Xem danh sách vai trò tại `GET /users/me` trong trường `roles`. Quyền được đọc từ các bảng liên kết trong MySQL. Cột cũ `users.role` chỉ giữ để tương thích.

| Vai trò mặc định | Quyền |
|---|---|
| customer | GET /products và /products/{id} |
| staff | Như customer, thêm POST /products và PATCH /products/{id} |
| admin | Như staff, thêm DELETE /products/{id} và GET /users/all |

API đọc chỉ hiển thị sản phẩm active và ẩn giá vốn. GET danh sách trả header `X-Cache` với TTL 30 giây. Khi Redis lỗi, API đọc MySQL. Sau khi Redis phục hồi, cache cũ có thể còn tới khi hết TTL nếu lần xóa trước đó thất bại.

Để cấp thêm vai trò admin cho tài khoản đã xác minh, chạy `docker compose exec backend python -m scripts.make_admin EMAIL` và thay EMAIL bằng địa chỉ tài khoản.

Kiểm thử riêng trên database `auth_migration_test` đã nâng cấp lên 0004 bằng `docker compose exec backend python -m scripts.check_rbac`. Script tạo và dọn tài khoản cùng sản phẩm thử, chờ 31 giây để kiểm tra TTL.

### 2. Kiểm tra hệ thống

```powershell
# Kiểm tra 6 container healthy và sync đang running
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

## Kiểm tra phiên đăng nhập

1. Mở [giao diện local](http://localhost/), đăng nhập và nhấn F5. Trình duyệt gọi `GET /api/users/me` để lấy thông tin tài khoản. Hãy đăng nhập lại nếu trước đây dùng cookie của Next.js.
2. Trong DevTools → Application → Cookies, kiểm tra `access_token` có Path `/api`, `refresh_token` có Path `/api/auth`. FastAPI đặt HttpOnly và SameSite=Lax cho cả hai. HTTPS bật Secure. HTTP chỉ được phép ở localhost và 127.0.0.1 trong dev.
3. Khi tab đang hiển thị, giao diện kiểm tra phiên mỗi phút và khi quay lại tab. Nếu API trả 401, React gọi `POST /api/auth/refresh`. FastAPI thu hồi cặp cũ và gửi hai cookie mới. Thử xóa riêng access_token rồi nhấn F5.
4. Nút **Đăng xuất** gọi `POST /api/auth/logout`. FastAPI xóa cookie và thu hồi phiên trong MySQL. Nếu access token còn hợp lệ, Redis lưu mã jti đến khi token hết hạn.

Thời hạn mặc định là 15 phút cho access token và 7 ngày cho mỗi refresh token. Form gọi `POST /api/auth/register` và `POST /api/auth/login`. Các lệnh POST của giao diện cần Origin khớp địa chỉ trang và header `X-Auth-Request: 1`. FastAPI chỉ trả tên và email trong JSON đăng nhập. API Bearer `POST /api/login` vẫn trả JWT cho client dùng Authorization.

Chạy `python deploy/check_session.py` trên máy dev để thử cả HTTP và HTTPS với một tài khoản mới trong MySQL. Script bỏ qua kiểm tra chứng chỉ tự ký trên localhost.

## Development và Production

| Thành phần | Development | Production từ mã hiện tại |
|---|---|---|
| Compose | `docker-compose.yml` | File chính kết hợp `docker-compose.prod.yml` |
| FastAPI | Uvicorn tự reload | Gunicorn với worker ASGI |
| Next.js | `next dev` | `next build` tạo out/, Nginx phục vụ trực tiếp trên cổng 443 |
| Mã nguồn | Mount thư mục local | Đóng gói trong image |
| HTTPS | Chứng chỉ tự ký | Chứng chỉ hợp lệ cho tên miền |
| Cấu hình | `.env` | `.env.prod` và volume riêng |

### Kiến trúc production

```text
Trình duyệt → Nginx :443
                ├── /      → HTML, CSS, JS trong /usr/share/nginx/html
                └── /api/  → backend:8000 → MySQL, MongoDB, Redis
```

[Dockerfile frontend](frontend/dockerfile.prod) dùng Node.js để build, sau đó chép thư mục out/ vào image Nginx. Service `nginx` dùng image này và nạp [cấu hình proxy](nginx/prod.conf.template). Không cần service frontend hay cổng 3000 trong production. Nginx đợi backend sẵn sàng, còn backend đợi ba database.

Để chạy production, phát hành cả image backend và image web mới theo [hướng dẫn triển khai](docs/DEPLOY.md). Tag web-v1.0 cũ chạy Node.js nên không dùng được với cấu hình gộp.

Hai image đã phát hành trong [repository private trên Docker Hub](https://hub.docker.com/r/phun12/auth-api/tags) là `phun12/auth-api:v1.0` và `phun12/auth-api:web-v1.0`. Các tag này có trước lần cập nhật Gunicorn và cấu trúc thư mục. Xem [hướng dẫn phát hành phiên bản mới và triển khai lên EC2](docs/DEPLOY.md). Dự án hiện đã chạy thử trên Docker Desktop và chưa có đường dẫn demo công khai.

## Tài liệu chi tiết

| Tài liệu | Nội dung |
|---|---|
| [Database](docs/DATABASES.md) | Biến môi trường, kết nối và lưu dữ liệu |
| [Backup & restore](docs/DATABASE_BACKUP.md) | Sao lưu và thử khôi phục volume |
| [Nginx](docs/NGINX.md) | Upstream, proxy_pass và HTTPS |
| [Triển khai](docs/DEPLOY.md) | Docker Hub, Render, Railway và EC2 |
| [Vận hành](docs/OPERATIONS.md) | Healthcheck, log, lỗi mạng và CORS |
