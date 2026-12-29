# Mini projects thực tập

Mỗi tuần có một repository riêng. Các thư mục `week-01`, `week-02` và `week-03` là Git Submodule, mỗi thư mục trỏ đến một phiên bản đã nộp.

| Tuần | Nội dung | Mốc gốc trên repo tổng | Repository |
|---|---|---|---|
| 01 | FastAPI, SQLite, xác thực JWT và quản lý người dùng | [seq1](https://github.com/phuong12-nhim/mini_project/pull/1) | [mini-project-week-01](https://github.com/phuong12-nhim/mini-project-week-01) |
| 02 | Docker hóa Auth API, Next.js, MySQL, MongoDB, Redis và Nginx | [seq2](https://github.com/phuong12-nhim/mini_project/pull/2) | [mini-project-week-02](https://github.com/phuong12-nhim/mini-project-week-02) |
| 03 | Phân quyền RBAC, sản phẩm siêu thị, Alembic, cache, đồng bộ và benchmark | [seq3](https://github.com/phuong12-nhim/mini_project/pull/3) và [seq4](https://github.com/phuong12-nhim/mini_project/pull/4) | [mini-project-week-03](https://github.com/phuong12-nhim/mini-project-week-03) |

Cả ba mốc lấy mã nguồn từ thư mục lịch sử `tuan1`. [tuan2_mistake](tuan2_mistake/) lưu riêng bài Dashboard đã đặt nhầm tên.

## Tải toàn bộ bài tập

```powershell
git clone --recurse-submodules https://github.com/phuong12-nhim/mini_project.git
cd mini_project
git submodule status
```

Mở README trong thư mục tuần cần chạy. Tuần 01 dùng Python và SQLite. Tuần 02 và 03 cần Docker Desktop. Hai stack Docker cùng dùng cổng 80 và 443 nên hãy dừng stack đang chạy bằng `docker compose down` trong thư mục tương ứng trước khi chuyển tuần. Mỗi tuần giữ cấu hình `.env` riêng.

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
git switch -c chore/seq7-update-week-03
git submodule update --remote --checkout week-03
git diff --submodule
git add week-03
git commit -m "chore: Cập nhật bài tuần 03"
git push -u origin chore/seq7-update-week-03
```

Mở pull request vào main của repo tổng và chọn **Create a merge commit**. Mỗi lần nộp tiếp theo dùng tên nhánh mới. Repo tổng chỉ ghi nhận phiên bản mới khi thay đổi tham chiếu được merge.
