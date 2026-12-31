# Auth API Demo — FastAPI + Next.js 16 + Docker

Dự án thực tập bắt đầu với **xác thực JWT và quản lý người dùng**, sau đó triển khai ứng dụng bằng **Docker Compose** và mở rộng thành **API quản lý sản phẩm siêu thị**. Bản tuần 03 dùng FastAPI, Next.js 16, MySQL, MongoDB, Redis và Nginx trên cổng HTTP 80 và HTTPS 443.

[Tuần 01 · Xác thực JWT](https://github.com/phuong12-nhim/mini-project-week-01#readme) · [Tuần 02 · Docker và Nginx](https://github.com/phuong12-nhim/mini-project-week-02#readme) · [Tuần 03 · Quản lý sản phẩm](https://github.com/phuong12-nhim/mini-project-week-03#readme) · [Tuần 04 · Dashboard](https://github.com/phuong12-nhim/mini-project-week-04#readme)

## Giao diện và tài khoản

Sau khi [khởi động tuần 03](#chạy-nhanh-tuần-03), mở [cổng tài khoản](http://localhost/) để đăng ký, đăng nhập và kiểm tra phiên. FastAPI đặt access token và refresh token trong cookie `HttpOnly`. Tài khoản mới nhận vai trò `customer`.

Giao diện Next.js phụ trách tài khoản. Để xem tồn kho, thêm sản phẩm hoặc cập nhật giá, dùng [Swagger UI](http://localhost/api/docs) với tài khoản có quyền tương ứng.

## API sản phẩm siêu thị

Trong Swagger, gọi `POST /login` bằng email và mật khẩu đã đăng ký. Sao chép `access_token` vào **Authorize** rồi gọi `GET /users/me` để kiểm tra vai trò. Bảng dưới dùng đường dẫn FastAPI. Qua Nginx, thêm tiền tố `/api`, ví dụ `GET /api/products`.

| Thao tác | Vai trò được phép |
|---|---|
| `GET /products`, `GET /products/{id}` | customer, staff, admin |
| `POST /products`, `PATCH /products/{id}` | staff, admin |
| `DELETE /products/{id}` | admin |
| `GET /users/all` | admin |

**MySQL** lưu dữ liệu gốc. **Redis** giữ danh sách sản phẩm trong 30 giây. Khi thêm, sửa hoặc xóa thành công, API xóa cache để lần đọc tiếp theo lấy dữ liệu mới. Dịch vụ `sync` đồng bộ sản phẩm sang **MongoDB** lúc 02:00 giờ Việt Nam mỗi ngày và ghi lịch sử vào `sync_logs`.

Trong [bài đo với 1.000 sản phẩm](https://github.com/phuong12-nhim/mini-project-week-03/blob/main/benchmark.log), thời gian trung vị để đọc danh sách giảm từ **77,862 ms** khi đọc trực tiếp MySQL xuống **9,308 ms** khi Redis có sẵn dữ liệu. Phép đo chỉ tính tầng đọc dữ liệu. Xem [cách kiểm thử CRUD, cache và đồng bộ](https://github.com/phuong12-nhim/mini-project-week-03/blob/main/docs/SUPERMARKET.md).

## Tổng quan kiến trúc hệ thống

```text
                         Trình duyệt / Swagger
                                    │
                         HTTP :80 / HTTPS :443
                                    ▼
                          Nginx reverse proxy
                     ┌──────────────┴─────────────┐
                     │ /                          │ /api/
                     ▼                            ▼
             Next.js 16 (dev)               FastAPI :8000
              frontend:3000                  JWT + RBAC
                                         ┌────────┴─────────┐
                                         ▼                  ▼
                                   MySQL :3306         Redis :6379
                                   mysql_data          redis_data
                                         │
                                  sync lúc 02:00
                                         ▼
                                  MongoDB :27017
                                    mongo_data
                                products + sync_logs
```

Sơ đồ mô tả tuần 03 khi phát triển. Khi chạy production, Nginx phục vụ trực tiếp các file tĩnh do Next.js build và chuyển tiếp `/api/` đến FastAPI chạy bằng Gunicorn.

## Cấu trúc repository

```text
mini_project/
├── .gitmodules       # URL và nhánh theo dõi của từng repo con
├── README.md         # Tổng quan và hướng dẫn chạy
├── week-01/          # FastAPI, SQLite và JWT
├── week-02/          # Next.js, Docker Compose và Nginx
├── week-03/          # Sản phẩm, phân quyền, cache và đồng bộ
└── tuan2_mistake/    # Bài Dashboard lưu riêng ngoài ba tuần
```

Mỗi thư mục `week-XX` là một **Git Submodule**. Repo tổng lưu commit đã nộp của từng tuần. Bạn có thể xem lại các mốc phát triển trong bảng dưới đây.

| Tuần | Nội dung thực hành | Pull request gốc |
|---|---|---|
| [01](https://github.com/phuong12-nhim/mini-project-week-01) | Đăng ký, đăng nhập, làm mới token và đăng xuất | [seq1](https://github.com/phuong12-nhim/mini_project/pull/1) |
| [02](https://github.com/phuong12-nhim/mini-project-week-02) | Đóng gói frontend, backend, ba dịch vụ dữ liệu và reverse proxy | [seq2](https://github.com/phuong12-nhim/mini_project/pull/2) |
| [03](https://github.com/phuong12-nhim/mini-project-week-03) | Alembic, RBAC, CRUD sản phẩm, Redis, MongoDB và benchmark | [seq3](https://github.com/phuong12-nhim/mini_project/pull/3) và [seq4](https://github.com/phuong12-nhim/mini_project/pull/4) |
| [04](https://github.com/phuong12-nhim/mini-project-week-04) | Dashboard Next.js, JWT, Recharts, Tailwind CSS và chế độ tối | seq8 |

## Chạy nhanh tuần 03

Cần Git, Python 3 và Docker Desktop. Nếu đang chạy tuần 02, hãy dừng bằng `docker compose down` trong thư mục `week-02` để giải phóng cổng 80 và 443.

Mở PowerShell và chạy các lệnh sau cho lần cài đặt mới.

```powershell
git clone --recurse-submodules https://github.com/phuong12-nhim/mini_project.git
cd mini_project
git submodule status
cd week-03
python scripts/init_db_env.py
docker compose up -d --build --wait
docker compose exec backend python -m alembic upgrade head
docker compose ps
```

Mở [API Ping](http://localhost/api/ping) để kiểm tra kết nối qua Nginx. Nếu nhận được `{"message":"pong from Docker"}`, bạn có thể [đăng ký tài khoản](http://localhost/) và [thử API](http://localhost/api/docs). Nếu dùng lại database cũ, đọc [hướng dẫn migration](https://github.com/phuong12-nhim/mini-project-week-03/blob/main/docs/SUPERMARKET.md) trước khi nâng cấp.

## Lấy đúng phiên bản đã nộp

Nếu đã clone repo tổng, kiểm tra và lưu thay đổi đang làm trước khi cập nhật. Từ thư mục gốc repo tổng, chạy

```powershell
git switch main
git pull --ff-only origin main
git submodule update --init --recursive
```

## Cập nhật bài tuần 03

Sau khi clone, submodule có thể đang ở trạng thái detached HEAD. Tạo nhánh trong repo con trước khi sửa mã.

```powershell
cd week-03
git switch main
git pull --ff-only origin main
git switch -c feature/seq2-product-search
```

Ví dụ trên dùng nhánh cho tính năng tìm kiếm. Đổi tên theo công việc thực tế. Commit và push thay đổi trong repo con, sau đó mở pull request vào main của repo con.

Khi pull request đã merge, kiểm tra thư mục con sạch bằng `git status`. Quay về repo tổng để cập nhật commit tham chiếu.

```powershell
cd ..
git switch main
git pull --ff-only origin main
git switch -c chore/seq8-update-week-03
git submodule update --remote --checkout week-03
git diff --submodule
git add week-03
git commit -m "chore: Cập nhật bài tuần 03"
git push -u origin chore/seq8-update-week-03
```

Mở pull request vào main của repo tổng và chọn **Create a merge commit**. Mỗi lần nộp tiếp theo dùng tên nhánh mới. Repo tổng chỉ ghi nhận phiên bản mới khi thay đổi tham chiếu được merge.
