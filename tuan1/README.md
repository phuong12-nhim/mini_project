# Auth API & quản lý sản phẩm siêu thị — FastAPI, Next.js 16 và Docker

Dự án tuần 1 gồm **cổng tài khoản Next.js** và **API quản lý sản phẩm FastAPI**. Người dùng đăng nhập bằng JWT. Backend kiểm tra quyền theo vai trò, lưu dữ liệu gốc trong MySQL, dùng Redis để tăng tốc truy vấn và đồng bộ sản phẩm sang MongoDB mỗi ngày.

[Chạy nhanh](#chạy-nhanh) · [API sản phẩm](#api-sản-phẩm) · [Kiến trúc](#tổng-quan-kiến-trúc) · [Benchmark](#benchmark) · [Tài liệu thực hành](docs/SUPERMARKET.md)

## Chạy nhanh

Cần Docker Desktop đang chạy và Python 3. Mở PowerShell tại thư mục chứa `docker-compose.yml` (thư mục `tuan1` nếu vừa clone repo).

**Lần đầu với database mới**, chạy lần lượt các lệnh sau. Nếu đã có bảng `users` từ trước khi dự án dùng Alembic, hãy [sao lưu](docs/DATABASE_BACKUP.md) và [kiểm tra phiên bản ban đầu](docs/SUPERMARKET.md) trước khi chạy migration.

```powershell
python scripts/init_db_env.py
docker compose up -d --build --wait
docker compose exec backend python -m alembic upgrade head
docker compose ps
```

Script đầu tiên tạo các khóa và mật khẩu còn thiếu trong `.env`. Giữ file này trên máy và không commit lên Git. Sau khi khởi động, bạn sẽ thấy 6 dịch vụ `healthy` và dịch vụ `sync` ở trạng thái `running`.

| Mở trên máy | Cách kiểm tra |
|---|---|
| [Cổng tài khoản](http://localhost/) | Đăng ký, đăng nhập, tải lại trang và đăng xuất |
| [Swagger UI](http://localhost/api/docs) | Thử các API tài khoản và sản phẩm |
| [API Ping](http://localhost/api/ping) | Nhận `{"message":"pong from Docker"}` |

Có thể dùng [HTTPS trên cổng 443](https://localhost/). Nginx tự tạo chứng chỉ cho môi trường dev nên máy chưa tin cậy chứng chỉ có thể hiện cảnh báo. Xem [hướng dẫn Nginx](docs/NGINX.md).

## Giao diện và phiên đăng nhập

Trên [giao diện Next.js](http://localhost/), chọn **Tạo tài khoản** rồi đăng nhập. Tài khoản mới nhận vai trò `customer`. Phần quản lý sản phẩm được thực hành qua **Swagger UI**.

![Giao diện đăng nhập của Auth API](docs/login.png)

FastAPI đặt hai cookie `HttpOnly`. Trình duyệt gửi `access_token` cho đường dẫn `/api` và `refresh_token` cho `/api/auth`. Khi tải lại trang, giao diện gọi `GET /api/users/me`. Nếu access token hết hạn, giao diện thử làm mới phiên qua `POST /api/auth/refresh`.

## API sản phẩm

1. Mở [Swagger UI](http://localhost/api/docs), chọn `POST /login` → **Try it out**. Nhập email và mật khẩu vừa đăng ký rồi chọn **Execute**.
2. Sao chép giá trị `access_token`, chọn **Authorize** và dán token vào ô Bearer.
3. Thử `GET /users/me` để xem `roles`, sau đó gọi `GET /products`. Nếu chưa có sản phẩm đang bán, kết quả là `[]`.

Bảng dưới dùng đường dẫn trong FastAPI. Qua Nginx, thêm tiền tố `/api`, ví dụ `GET /api/products`.

| Thao tác | Quyền cần có | Vai trò mặc định |
|---|---|---|
| `GET /products`, `GET /products/{id}` | `product:read` | customer, staff, admin |
| `POST /products` | `product:create` | staff, admin |
| `PATCH /products/{id}` | `product:update` | staff, admin |
| `DELETE /products/{id}` | `product:delete` | admin |
| `GET /users/all` | `user:read` | admin |

Các API đọc chỉ hiển thị sản phẩm `active` và ẩn giá vốn. Thiếu phiên đăng nhập hợp lệ sẽ trả `401`. Đăng nhập thành công nhưng thiếu quyền sẽ trả `403`.

### Thử thêm sản phẩm và kiểm tra cache

Trong môi trường dev, muốn thử đầy đủ CRUD, hãy thay email mẫu bằng **tài khoản thử do bạn quản lý** đã đăng ký. Lệnh này cấp thêm quyền admin cho tài khoản đó.

```powershell
docker compose exec backend python -m scripts.make_admin admin@example.com
```

Dùng tài khoản vừa cấp quyền trong Swagger. Gửi `POST /products` với dữ liệu sau và lưu lại `id` trong phản hồi.

```json
{
  "sku": "MILK-001",
  "name": "Sữa tươi 1 lít",
  "slug": "sua-tuoi-1-lit",
  "price": "32000.00",
  "stock": 50,
  "status": "active"
}
```

| Thử trong Swagger | Kết quả mong đợi |
|---|---|
| Gọi `GET /products` sau khi tạo | Header `X-Cache: MISS`, danh sách có sản phẩm mới |
| Gọi lại trong 30 giây | `X-Cache: HIT`, Redis trả danh sách đã lưu |
| Gửi `PATCH /products/{id}` với `{"stock":45}` rồi đọc lại | `MISS`, tồn kho còn 45 |
| Đợi 31 giây rồi đọc lại | `MISS` do cache hết hạn |
| Xóa sản phẩm vừa thử rồi đọc lại | `DELETE` trả `204`, danh sách được cập nhật |

## Tổng quan kiến trúc

```text
                       Trình duyệt / Swagger
                                 │
                         HTTP 80 │ HTTPS 443
                                 ▼
                       Nginx reverse proxy
                       ┌─────────┴──────────┐
                       │ /                  │ /api/
                       ▼                    ▼
                Next.js 16 (dev)       FastAPI :8000
                 frontend:3000         JWT + RBAC
                                      ┌─────┴───────┐
                                      ▼             ▼
                                MySQL :3306     Redis :6379
                                mysql_data      redis_data
                                      │
                                      │ Đọc bảng products
                                      ▼
                              sync lúc 02:00 (UTC+7)
                                      │
                                      ▼
                               MongoDB :27017
                                  mongo_data
                             products + sync_logs
```

- **Nginx** là điểm vào duy nhất từ máy host. Các container gọi nhau bằng tên dịch vụ trong mạng `auth_network`.
- **MySQL 8.4** lưu tài khoản, phiên đăng nhập, vai trò, quyền, danh mục và sản phẩm. Alembic quản lý schema qua các revision `0001` đến `0004`.
- **Redis 7.4** lưu thông tin phiên JWT và danh sách sản phẩm trong các key riêng. Cache danh sách có TTL 30 giây và bị xóa sau khi giao dịch thêm, sửa hoặc xóa thành công.
- **MongoDB 8.0** lưu bản sao sản phẩm mới nhất. Dịch vụ `sync` cập nhật theo ID MySQL và ghi kết quả từng lần chạy vào `sync_logs`.

## Cấu trúc thư mục

```text
tuan1/
├── main.py                   # Khởi tạo FastAPI, CORS và các router
├── database.py               # Kết nối SQLAlchemy và tạo session
├── dependencies/             # Xác thực và kiểm tra quyền
├── models/                   # User, Role, Permission, Category, Product
├── schemas/                  # Kiểm tra dữ liệu với Pydantic
├── routers/                  # Tài khoản, phiên trình duyệt và CRUD sản phẩm
├── utils/                    # JWT, mật khẩu và cache phiên
├── alembic.ini               # Cấu hình Alembic
├── migrations/versions/      # Lịch sử thay đổi schema MySQL
├── frontend/
│   ├── app/                  # Giao diện đăng ký, đăng nhập
│   ├── dockerfile.dev        # Next.js dev server
│   └── dockerfile.prod       # Build trang tĩnh và đóng gói với Nginx
├── nginx/                    # Reverse proxy, HTTPS và chứng chỉ dev
├── scripts/
│   ├── init_db_env.py        # Tạo biến môi trường còn thiếu
│   ├── make_admin.py         # Cấp vai trò admin theo email
│   ├── sync_products.py      # Đồng bộ MySQL sang MongoDB
│   ├── benchmark_products.py # Đo thời gian đọc danh sách
│   ├── check_rbac.py         # Kiểm thử quyền, CRUD, cache và phiên
│   ├── check_sync.py         # Kiểm thử đồng bộ và log lỗi
│   └── backup.py             # Sao lưu và kiểm tra khôi phục
├── deploy/                   # Khởi tạo MongoDB, kiểm tra proxy và cookie
├── Dockerfile.dev            # FastAPI với Uvicorn tự nạp lại code
├── Dockerfile.prod           # FastAPI với Gunicorn và worker ASGI
├── docker-compose.yml        # Môi trường development
├── docker-compose.prod.yml   # Cấu hình bổ sung cho production
├── benchmark.log             # Kết quả đo trên máy phát triển
└── docs/                     # Tài liệu thực hành
```

## Đồng bộ và kiểm thử

Dịch vụ `sync` chạy mỗi ngày lúc **02:00 giờ Việt Nam**. Nếu máy khởi động sau giờ này và hôm đó chưa đồng bộ thành công, dịch vụ sẽ chạy bù. Để kiểm tra ngay, tạo sản phẩm trong Swagger rồi chạy các lệnh sau.

```powershell
# Chạy đồng bộ thủ công và xem log của lịch tự động
docker compose exec -T backend python -m scripts.sync_products
docker compose logs --tail 10 sync

# Kiểm tra kết nối ba dịch vụ dữ liệu và thử đồng bộ trên bảng tạm
docker compose exec -T backend python -m scripts.check_services
docker compose exec -T backend python -m scripts.check_sync
```

Kết quả chạy thủ công hiện ngay trong terminal. Trong MongoDB, kiểm tra `sync_logs` để xem trạng thái, số dòng đã ghi, số dòng đã xóa và thời gian xử lý. Xem [hướng dẫn đồng bộ](docs/SUPERMARKET.md) để truy vấn log.

## Benchmark

Đo thời gian đọc cùng một danh sách **1.000 sản phẩm** trên máy phát triển. Mỗi chế độ chạy 5 lượt làm nóng và 100 lượt đo. Thời gian dưới đây chỉ tính phần đọc dữ liệu, chưa gồm HTTP và xác thực JWT.

| Chế độ | Trung vị | P95 |
|---|---:|---:|
| OFF — đọc MySQL trực tiếp | 77,862 ms | 120,843 ms |
| MISS — đọc MySQL rồi ghi Redis | 90,808 ms | 154,645 ms |
| HIT — đọc Redis | 9,308 ms | 13,183 ms |

Trong [lần đo này](benchmark.log), cache HIT giảm **88,05%** thời gian trung vị so với OFF. Lần MISS chậm hơn OFF vì phải ghi thêm dữ liệu vào Redis.

Để chạy lại, chuẩn bị [database thử `auth_migration_test` ở revision 0004](docs/SUPERMARKET.md). Chạy lần lượt hai script để tránh làm thay đổi dữ liệu trong lúc đo.

```powershell
docker compose exec -T backend python -m scripts.check_rbac
docker compose exec -T backend python -m scripts.benchmark_products
```

## Development và production

| Thành phần | Development | Production |
|---|---|---|
| Docker Compose | 7 dịch vụ | 6 dịch vụ |
| Frontend | Next.js dev server | Nginx phục vụ HTML, CSS và JS từ `out/` |
| Backend | Uvicorn với `--reload` | Gunicorn với worker ASGI |
| HTTPS | Chứng chỉ tự ký | Chứng chỉ hợp lệ cho tên miền |
| Mã nguồn | Mount thư mục trên máy | Đóng gói trong image |

Để dừng môi trường dev, chạy `docker compose down`. Khởi động lại bằng `docker compose up -d`. **Tránh dùng `down -v` nếu cần giữ dữ liệu**, vì tùy chọn này xóa các volume của dự án.

## Tài liệu chi tiết

| Tài liệu | Nội dung |
|---|---|
| [Bài thực hành siêu thị](docs/SUPERMARKET.md) | Migration, phân quyền, CRUD, đồng bộ và benchmark |
| [Database](docs/DATABASES.md) | Kết nối MySQL, MongoDB và Redis |
| [Backup & restore](docs/DATABASE_BACKUP.md) | Sao lưu và thử khôi phục dữ liệu |
| [Nginx](docs/NGINX.md) | Reverse proxy, HTTP và HTTPS |
| [Triển khai](docs/DEPLOY.md) | Build image, Docker Hub và EC2 |
| [Vận hành](docs/OPERATIONS.md) | Healthcheck, log và xử lý lỗi CORS |
