# Mini projects thực tập

Mỗi tuần có một repository độc lập. Repo này dùng Git Submodule để lưu đúng phiên bản đã nộp của từng bài.

| Tuần | Bài tập | Mã nguồn |
|---|---|---|
| 01 | Auth API và quản lý sản phẩm siêu thị với FastAPI, Next.js, MySQL, Redis và MongoDB | [Bản đã nộp](week-01) · [Repo tuần 01](https://github.com/phuong12-nhim/mini-project-week-01) |

Thư mục [tuan2_mistake](tuan2_mistake/) lưu bài Dashboard Docker đã đặt nhầm tên trước đây. Bài tuần 02 sẽ được liên kết riêng khi có mã nguồn.

## Tải bài và chạy tuần 01

Mở PowerShell trong thư mục muốn lưu dự án. Cần Git, Docker Desktop và Python 3.

```powershell
git clone --recurse-submodules https://github.com/phuong12-nhim/mini_project.git
cd mini_project
git submodule status
cd week-01
python scripts/init_db_env.py
docker compose up -d --build --wait
docker compose exec backend python -m alembic upgrade head
```

Các lệnh trên dành cho lần chạy mới. Xem [README tuần 01](https://github.com/phuong12-nhim/mini-project-week-01#readme) trước khi sử dụng lại database cũ. Mở [giao diện đăng nhập](http://localhost/) hoặc [Swagger](http://localhost/api/docs).

## Lấy đúng phiên bản đã nộp

Nếu đã clone repo tổng, kiểm tra và lưu thay đổi đang làm trước khi cập nhật. Từ thư mục gốc repo tổng, chạy

```powershell
git switch main
git pull --ff-only origin main
git submodule update --init --recursive
```

## Cập nhật bài tuần 01

Sau khi clone, submodule có thể đang ở trạng thái detached HEAD. Tạo nhánh trong repo con trước khi sửa mã.

```powershell
cd week-01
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
git switch -c chore/seq6-update-week-01
git submodule update --remote --checkout week-01
git diff --submodule
git add week-01
git commit -m "chore: Cập nhật bài tuần 01"
git push -u origin chore/seq6-update-week-01
```

Mở pull request vào main của repo tổng và chọn **Create a merge commit**. Mỗi lần nộp tiếp theo dùng tên nhánh mới. Repo tổng chỉ ghi nhận phiên bản mới khi thay đổi tham chiếu được merge.
