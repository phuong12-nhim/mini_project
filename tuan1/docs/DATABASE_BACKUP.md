# Sao lưu và kiểm tra bản sao database

[README](../README.md) · [Cách chạy database](DATABASES.md)

**Nếu chỉ muốn chạy web hoặc đăng nhập, bạn có thể bỏ qua trang này.** Dùng hướng dẫn này khi cần lưu dữ liệu hoặc thực hành khôi phục cho bài demo.

| Bạn muốn làm gì? | Lệnh cần chạy |
|---|---|
| Lưu dữ liệu hiện tại thành một bản sao | `python scripts/backup.py backup` |
| Kiểm tra bản sao mới nhất có mở được không | `python scripts/backup.py verify` |

## Bước 1. Mở đúng chỗ để nhập lệnh

Trong VS Code, chọn **Terminal → New Terminal**. Dòng đầu của PowerShell trên máy bạn sẽ trông như sau.

```text
PS D:\project\ThucTap\auth_api>
```

Chỉ sao chép lệnh trong khung bên dưới, dán vào Terminal và nhấn Enter. Không cần sửa file Python hay tạo biến PowerShell.

```powershell
docker compose ps
```

Nếu thấy cả sáu dịch vụ đều `healthy`, chuyển đến bước 2. Nếu chưa bật dự án, chạy `docker compose up -d --build --wait` trước.

## Bước 2. Tạo bản sao

> Lệnh này tạm dừng backend, MySQL, MongoDB và Redis. Hãy chọn lúc không ai đang dùng web. Script sẽ bật lại các dịch vụ sau khi sao chép.

```powershell
python scripts/backup.py backup
```

Chờ đến khi thấy dòng tương tự:

```text
Backup OK: C:\Users\ADMIN\auth-backups\20261221-090000
```

Tên thư mục là ngày và giờ chạy lệnh. Muốn xem các file, nhấn **Windows + R**, nhập `%USERPROFILE%\auth-backups` rồi nhấn Enter.

| File | Dùng để làm gì? |
|---|---|
| `mysql.tgz` | Lưu dữ liệu MySQL, gồm tài khoản và refresh token. |
| `mongo.tgz` | Lưu dữ liệu MongoDB. |
| `redis.tgz` | Lưu dữ liệu Redis đã ghi xuống đĩa. |
| `users.txt` | Ghi số tài khoản để đối chiếu lúc kiểm tra. |
| `images.txt` | Ghi thông tin image để đối chiếu phiên bản. |

**Nếu chỉ cần sao lưu, bạn có thể dừng ở đây.** Giữ bản sao ở nơi riêng tư, tốt nhất có thêm một bản ngoài máy. File `.env` chứa mật khẩu và cần được lưu riêng.

## Bước 3. Thử khôi phục mà vẫn giữ dữ liệu đang dùng

Chạy lệnh này sau khi đã có bản sao ở bước 2. Có thể mở Terminal mới.

```powershell
python scripts/backup.py verify
```

[Script](../scripts/backup.py) tự chọn bản sao mới nhất, tạo ba database tạm, giải nén dữ liệu vào volume mới và chờ cả ba dịch vụ sẵn sàng. Sau đó script so sánh số tài khoản MySQL với `users.txt` và dọn project thử cùng các volume tạm.

Ví dụ nếu lúc sao lưu có 3 tài khoản, dòng cuối sẽ là:

```text
Restore check OK: 3 users
```

**Dữ liệu web hiện tại vẫn giữ nguyên.** Nếu bạn thêm tài khoản sau khi sao lưu, tài khoản đó vẫn còn trên web. Lệnh này kiểm tra khả năng mở bản sao và số tài khoản, chưa đối chiếu từng bản ghi trong ba database.

Muốn kiểm tra một bản cũ do script này tạo, thay tên thư mục ví dụ bằng tên thật:

```powershell
python scripts/backup.py verify "$HOME\auth-backups\20261221-090000"
```

## Nếu gặp lỗi

| Thông báo | Cách xử lý |
|---|---|
| `can't open file` | Kiểm tra Terminal đang ở thư mục chứa `docker-compose.yml`. |
| `No backup found` | Chạy bước 2 trước. |
| `Missing file` | Kiểm tra đường dẫn và năm file trong thư mục. Bản cũ chỉ có ba file .tgz và images.txt thiếu mốc đối chiếu users.txt. |
| Database không khởi động | Kiểm tra mật khẩu trong .env và phiên bản image có khớp lúc sao lưu không. |
| Web chưa lên lại sau bước 2 | Chạy `docker compose up -d --wait` rồi kiểm tra `docker compose ps`. |

Chỉ dùng bản sao do bạn tạo. Nếu cần phục hồi dữ liệu thật sau sự cố, hãy giữ lại bản gốc và bản sao để kiểm tra trước. Không dùng `docker compose down -v` trên dự án chính.
