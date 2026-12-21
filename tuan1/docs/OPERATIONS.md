# Kiểm tra container và tìm nguyên nhân lỗi

[README](../README.md) · [Database](DATABASES.md) · [Nginx](NGINX.md)

Dùng PowerShell tại thư mục chứa `docker-compose.yml`. Các lệnh bên dưới dành cho sáu container dev. Nếu trang web không mở được, bắt đầu ở bước 1.

## 1. Dịch vụ nào đang gặp lỗi?

```powershell
docker ps
docker compose ps -a
```

`docker ps` liệt kê container đang chạy trên máy. Lệnh thứ hai chỉ xem dự án hiện tại và hiện cả container đã dừng.

| Trạng thái | Bạn nên làm gì? |
|---|---|
| Không có dòng nào | Chạy `docker compose up -d --build --wait`. |
| `starting` | Đợi ứng dụng khởi động rồi xem lại. |
| `healthy` | Bài kiểm tra của dịch vụ đã đạt. Nếu trang vẫn lỗi, làm bước 3. |
| `unhealthy` hoặc `Exited` | Ghi lại tên service và đọc log ở bước 2. |

Nginx thử cả trang chủ và API. Nếu Nginx báo unhealthy, nguyên nhân cũng có thể nằm ở frontend hoặc backend. Backend chỉ kiểm tra /ping, nên kiểm tra database riêng khi đăng nhập gặp lỗi.

## 2. Xem lỗi vừa xảy ra

```powershell
docker compose logs --tail 30 nginx backend
```

Muốn xem log chạy theo từng thao tác, dùng lệnh dưới rồi mở [API ping](http://localhost/api/ping) trong trình duyệt. Nhấn Ctrl+C để dừng xem log. Các container vẫn chạy.

```powershell
docker logs -f --tail 10 (docker compose ps -q nginx)
```

Ví dụ một dòng access log rút gọn:

```text
GET /api/ping  status=200  upstream=172.22.0.6:8000  upstream_status=200
```

- `status` là mã trả về trình duyệt. `upstream_status` là mã dịch vụ phía sau gửi cho Nginx.
- `upstream` là địa chỉ Nginx đã gọi. IP có thể đổi khi tạo lại container.
- Access log ghi các request. Error log ghi sự cố như kết nối bị từ chối hoặc worker không khởi động được. Docker hiển thị cả hai qua `logs`.

Dev chạy Uvicorn. Bản production build từ mã hiện tại dùng Gunicorn. Nếu đã triển khai theo [DEPLOY.md](DEPLOY.md), chạy `prod logs --tail 30 nginx backend` trong terminal Linux đã khai báo hàm `prod`.

## 3. Xác định đoạn kết nối bị lỗi

Chạy từng dòng từ trên xuống. Nếu một lệnh lỗi, kiểm tra đúng đoạn đó trước.

```powershell
# Máy của bạn → Nginx → FastAPI
curl.exe http://localhost/api/ping

# Nginx → FastAPI
docker exec (docker compose ps -q nginx) wget -qO- http://backend:8000/ping

# Nginx → Next.js
docker compose exec nginx wget -S -O /dev/null http://frontend:3000/

# FastAPI → MySQL, MongoDB, Redis
docker compose exec backend python -m scripts.check_services
```

Hai lệnh đầu cần trả về `pong from Docker`. Lệnh thứ ba cần hiện HTTP 200. Lệnh cuối cần có kết quả của cả ba database.

Nếu lệnh đầu lỗi nhưng lệnh thứ hai chạy được, hãy kiểm tra [quy tắc /api/](NGINX.md). Nếu lệnh thứ hai lỗi, xem `docker compose logs --tail 30 backend`. Trong container Nginx, `localhost` chỉ đến Nginx. Gọi FastAPI bằng `backend:8000`.

## 4. Trình duyệt báo CORS thì làm gì?

Khi giao diện và API dùng chung giao thức, tên máy và cổng, hãy gọi đường dẫn tương đối như `/api/ping`. Nếu frontend chạy riêng ở cổng khác, trình duyệt có thể gửi request `OPTIONS` để hỏi API có cho phép gọi chéo nguồn hay không.

```powershell
python deploy/check_proxy.py --dev
```

Với cấu hình mặc định, kết quả cuối là `Proxy and CORS OK`. Script cố tình thử đường dẫn không có thật và nguồn bị chặn, nên bạn sẽ thấy cả 404 và 400.

| Dấu hiệu trong trình duyệt | Việc cần kiểm tra |
|---|---|
| 502 hoặc 504 | Kiểm tra kết nối nội bộ ở bước 3 trước khi sửa CORS. |
| 404 trên API thật | Kiểm tra URL, tiền tố /api/ và đường dẫn FastAPI trong [Swagger](http://localhost/api/docs). |
| OPTIONS trả 400 | Mở DevTools → Network → request OPTIONS. So sánh Origin với CORS_ORIGINS. |
| GET trả 200 nhưng JavaScript không đọc được | Kiểm tra header Access-Control-Allow-Origin có đúng một giá trị khớp Origin. |

**Ví dụ** nếu cần cho phép thêm frontend tại `http://localhost:5173`, đặt dòng sau trong `.env`. Danh sách này thay thế danh sách mặc định. Chỉ thêm địa chỉ bạn tin cậy.

```dotenv
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000,http://localhost,https://localhost,http://localhost:5173
```

Áp dụng thay đổi rồi thử lại trên trình duyệt.

```powershell
docker compose up -d --no-deps --wait backend
```

FastAPI đã xử lý CORS. Tránh thêm header trùng trong Nginx. Các API yêu cầu đăng nhập vẫn cần token hợp lệ.
