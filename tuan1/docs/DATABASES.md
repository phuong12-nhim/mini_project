# Kết nối FastAPI với MySQL, MongoDB và Redis

[README](../README.md) · [Sao lưu dữ liệu](DATABASE_BACKUP.md) · [Xử lý lỗi](OPERATIONS.md)

**Nếu đã mở được trang đăng nhập**, chuyển thẳng đến bước 2. Mở PowerShell ở thư mục chứa `docker-compose.yml`.

## 1. Chạy lần đầu

Bật Docker Desktop. Chạy từng dòng, chờ dòng trước hoàn tất.

```powershell
python scripts/init_db_env.py
docker compose up -d --build --wait
```

Lệnh đầu tạo `.env` và bổ sung các khóa còn thiếu. Nếu thấy `Added 0 passwords` thì bạn đã có đủ khóa. Lệnh sau bật cả sáu dịch vụ, gồm giao diện và Nginx.

## 2. Kiểm tra backend có truy cập được dữ liệu không

```powershell
docker compose exec backend python -m scripts.check_services
```

Lệnh chạy Python **bên trong container backend**. So sánh kết quả với bảng sau.

| Kết quả mong đợi | Ý nghĩa |
|---|---|
| `MySQL SELECT 1 = 1` | FastAPI đăng nhập MySQL và chạy được câu SQL. |
| `MongoDB ping = 1.0` | MongoDB phản hồi. Script còn thử đọc danh sách collection. |
| `Redis SET/GET/TTL OK` | Redis ghi và đọc được một giá trị tạm có thời hạn, sau đó script xóa khóa thử. |

Nếu thiếu một dòng, xem dòng lỗi đầu tiên và đối chiếu với mục 4.

## 3. Hiểu dữ liệu đi đâu

Khi bạn đăng ký tài khoản, FastAPI ghi thông tin vào MySQL. Khi đăng nhập, bảng refresh_tokens lưu hash của refresh token. Khi đăng xuất, Redis lưu mã jti của access token vào danh sách thu hồi có thời hạn. FastAPI vẫn kiểm tra cột revoked trong MySQL nếu Redis gặp lỗi. MongoDB hiện dùng để thực hành kết nối.

| Dịch vụ | Backend gọi đến | Nơi giữ dữ liệu |
|---|---|---|
| MySQL | `mysql:3306` | `mysql_data` |
| MongoDB | `mongo:27017` | `mongo_data` |
| Redis | `redis:6379` | `redis_data` |

Docker phân giải tên dịch vụ thành địa chỉ IP. Nếu đặt `localhost` trong backend, chương trình sẽ tìm database bên trong chính container backend.

[File Compose](../docker-compose.yml) lấy mật khẩu từ `.env` để tạo `DB_URL`, `MONGO_URL` và `REDIS_URL`. Khi chạy bằng Compose, `DB_URL` được ưu tiên hơn `DB_URI`. Tài khoản từng tạo trong SQLite không tự chuyển sang MySQL.

### Thử xem volume giữ dữ liệu thế nào

Tạo một tài khoản thử trên [giao diện local](http://localhost/). Sau đó chạy hai lệnh dưới đây. Trang web sẽ tạm dừng trong lúc tạo lại container.

```powershell
docker compose down
docker compose up -d --wait
```

Đăng nhập bằng tài khoản vừa tạo. Nếu đăng nhập thành công, MySQL đã đọc lại dữ liệu từ volume cũ.

> **Không thêm `-v` vào lệnh `down`** khi cần giữ dữ liệu. Volume vẫn có thể mất nếu ổ đĩa hỏng. Xem [cách tạo bản sao](DATABASE_BACKUP.md).

## 4. Nếu có lỗi

```powershell
docker compose ps -a
docker compose logs --tail 30 backend mysql mongo redis
```

| Dấu hiệu | Cách xử lý |
|---|---|
| `required` khi chạy Compose | Kiểm tra đang ở thư mục gốc. Chạy lại bước 1. |
| `starting` | Đợi database khởi động rồi chạy lại bước 2. |
| `Access denied` hoặc `Authentication failed` | Kiểm tra mật khẩu đã dùng khi tạo volume. Đổi .env không tự đổi mật khẩu bên trong MySQL và MongoDB. |
| `Connection refused` | Xem dịch vụ nào dừng và đọc log của dịch vụ đó. |

Giữ kín `.env`. Không gửi nội dung file hoặc kết quả `docker compose config` có chứa mật khẩu.
