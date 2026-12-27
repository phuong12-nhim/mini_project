# Đưa ứng dụng từ máy cá nhân lên máy chủ

[README](../README.md) · [Nginx](NGINX.md) · [Xem log và xử lý lỗi](OPERATIONS.md)

**Nếu chỉ cần demo trên máy cá nhân**, chạy `docker compose up -d --build --wait` ở thư mục dự án rồi mở [http://localhost](http://localhost). Bạn có thể dừng ở đây.

Muốn người khác truy cập qua Internet, bạn cần nơi chạy ứng dụng. Việc push image lên Docker Hub chỉ lưu bản đóng gói của ứng dụng. Dự án hiện chưa có link demo công khai.

## Chọn dịch vụ nào?

| Dịch vụ | Dùng để làm gì? |
|---|---|
| [Docker Hub](https://docs.docker.com/docker-hub/repos/manage/hub-images/push/) | Lưu image để máy chủ tải về. |
| [Render](https://render.com/docs/docker) | Triển khai từng dịch vụ từ Dockerfile hoặc image. |
| [Railway](https://docs.railway.com/builds/dockerfiles) | Build và chạy từng ứng dụng từ Dockerfile đã chọn. |
| [Amazon EC2](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/concepts.html) | Cung cấp máy ảo để bạn cài Docker và chạy cả sáu container bằng Compose. |

Hướng dẫn này chọn **một máy Linux chạy Docker Compose**, ví dụ EC2, với 6 dịch vụ. Nginx vừa phục vụ giao diện tĩnh vừa chuyển /api/ đến FastAPI. Dev vẫn có thêm container frontend để tự tải lại khi sửa code.

```text
Máy Windows          Docker Hub                Máy chủ Linux
Build FE và BE  →    Lưu hai image       →     Pull và chạy 6 container
                                                      ↑
Trình duyệt  ─────── https://tên-miền ────────────── Nginx
```

## 1. Build trên Windows

Mở PowerShell mới tại thư mục gốc. Cần Docker Desktop, Python 3, file [Compose chính](../docker-compose.yml) và [file production](../docker-compose.prod.yml). File production ghi đè các thiết lập dev, nên phải đặt sau file chính.

Dự án đang dùng [repo private phun12/auth-api](https://hub.docker.com/r/phun12/auth-api/tags). Hai tag cũ là `v1.0` và `web-v1.0`. Ví dụ dưới dùng **v1.1** cho lần phát hành mới. Nếu tag này đã tồn tại, chọn số khác và dùng cùng số ở bước 3.

```powershell
python scripts/init_db_env.py
$env:DOCKERHUB_USER = 'phun12'
$env:BACKEND_REPO = 'auth-api'
$env:FRONTEND_REPO = 'auth-api'
$env:IMAGE_TAG = 'v1.1'
$env:FRONTEND_TAG_PREFIX = 'web-'
$prod = @('-f','docker-compose.yml','-f','docker-compose.prod.yml')
docker compose @prod config --images
```

Kiểm tra danh sách có đúng hai tên sau trước khi build. Ba image còn lại là MySQL, MongoDB và Redis. Không dùng image web-v1.0 cũ vì image đó chạy Node.js.

| Thành phần | Image ví dụ |
|---|---|
| FastAPI | `phun12/auth-api:v1.1` |
| Nginx kèm giao diện Next.js tĩnh | `phun12/auth-api:web-v1.1` |

```powershell
docker compose @prod build backend nginx
```

Khi build thành công, hai image đã nằm trên máy bạn. Các biến PowerShell chỉ dùng trong cửa sổ hiện tại. Nếu mở cửa sổ mới, khai báo lại các biến trước khi tiếp tục.

## 2. Push lên Docker Hub từ Windows

**Bước này tải image lên Docker Hub.** Kiểm tra quyền riêng tư của repo, tài khoản đăng nhập và tag trước khi chạy. Không đưa file .env, khóa TLS hoặc bản sao database vào image.

```powershell
docker login
docker compose @prod push backend nginx
```

Mở trang Tags của repo. Nếu đã thấy đủ hai tag mới, bạn đã hoàn tất phần Docker Hub. Nếu chưa có máy chủ, dừng tại đây.

## 3. Chuẩn bị trên máy chủ Linux

Từ đây dùng **Bash trên máy chủ**. Ví dụ giả định máy x86-64 có Docker Engine, Docker Compose hỗ trợ `!override` và `!reset`, Python 3 và tài khoản có quyền pull repo private.

1. Trỏ tên miền về IP máy chủ. Mở cổng web 80 và 443. Hạn chế SSH cho IP quản trị, giữ cổng database trong mạng Docker.
2. Chép các file sau vào cùng thư mục triển khai, giữ nguyên thư mục con. Không chép .env từ máy dev.

```text
auth_api/
├── docker-compose.yml
├── docker-compose.prod.yml
├── deploy/
│   ├── init_env.py
│   └── mongo-init.js
└── nginx/
    └── prod.conf.template
```

3. Chuẩn bị chứng chỉ hợp lệ cho tên miền. Nginx tìm chuỗi chứng chỉ tại `/etc/auth-api/tls/localhost.crt` và khóa riêng tại `/etc/auth-api/tls/localhost.key`. Đây là tên file cố định. Chứng chỉ bên trong phải khớp tên miền thật. Giới hạn quyền đọc khóa riêng.
4. Mở terminal ở thư mục triển khai. Thay `app.example.com` bằng tên miền thật, dùng đúng phiên bản đã push và chạy lệnh tạo môi trường **một lần**.

```bash
python3 deploy/init_env.py phun12 v1.1 app.example.com --shared-repo
```

Script tạo `.env.prod` với mật khẩu riêng cho server. Giữ file này ở nơi an toàn và sao lưu riêng. Nếu file đã tồn tại, chỉnh cấu hình cần thiết trong file cũ để giữ mật khẩu database.

## 4. Khởi động và kiểm tra trên Linux

Dán khối dưới vào Bash. Hàm `prod` giúp các lệnh dùng đúng file môi trường và đúng project. Khai báo lại hàm khi mở terminal mới.

```bash
prod() {
  docker compose --env-file .env.prod -p auth-prod \
    -f docker-compose.yml -f docker-compose.prod.yml "$@"
}
docker login
prod config -q
prod config --images
```

Nếu cấu hình hợp lệ và đúng phiên bản, tải image về và chạy:

```bash
prod pull && prod up -d --no-build --wait mysql mongo redis &&
  prod run --rm --no-deps backend python -m alembic upgrade head &&
  prod up -d --no-build --wait
prod ps
prod exec -T nginx nginx -t
prod exec -T backend python check_services.py
curl -fsS https://app.example.com/api/ping
```

Đổi tên miền ở lệnh curl trước khi chạy. Bạn cần thấy năm container healthy và sync running, ba kiểm tra database thành công và phản hồi `{"message":"pong from Docker"}`. Mở tên miền trên một thiết bị khác rồi thử đăng ký và đăng nhập.

## 5. Cập nhật hoặc xử lý lỗi

| Tình huống | Cách làm |
|---|---|
| Pull báo denied | Đăng nhập Docker Hub trên server bằng tài khoản có quyền đọc repo private. |
| Không tìm thấy image | So sánh `prod config --images` với hai tag trên Docker Hub. |
| Nginx không chạy | Xem `prod logs --tail 30 nginx` và kiểm tra hai file chứng chỉ. |
| API báo 502 | Xem `prod logs --tail 30 backend nginx` và `prod ps`. |
| Có bản mới | Push tag mới, sửa IMAGE_TAG trong .env.prod rồi chạy lại bước 4. |
| Muốn quay lại bản cũ | Chọn tag cũ còn tương thích với cấu trúc database rồi chạy lại bước 4. |

Nếu nâng cấp từ bản 6 container, kiểm tra tên project trước. Sau khi bản mới chạy tốt, dùng `prod up -d --no-build --remove-orphans` nếu frontend cũ là container dư duy nhất của project. Khi quay về phiên bản cũ, cần khôi phục cả file Compose và cấu hình proxy tương ứng với image.

Nếu máy chủ này dừng, cả năm dịch vụ đều dừng theo. Giữ bản sao dữ liệu ngoài máy chủ. [Ví dụ backup](DATABASE_BACKUP.md) dành cho máy dev Windows, cần điều chỉnh cho đúng môi trường khi dùng trên Linux.
