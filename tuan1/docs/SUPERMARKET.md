# Bài thực hành quản lý sản phẩm siêu thị

**Dự án đã có revision 0001–0004, RBAC, CRUD sản phẩm và Redis.** Các bước 2–6 giải thích cách xây dựng từ đầu. Không tạo lại revision hay dán đè code mẫu vào dự án hiện tại. Chạy PowerShell từ thư mục chứa `docker-compose.yml`. Xem phần 7 và 8 để chạy đồng bộ và benchmark.

## Kiểm tra phiên bản hiện tại

Trên máy đã có database thử `auth_migration_test` ở 0004, chạy các lệnh sau.

```powershell
docker compose exec backend python -m alembic current
docker compose exec backend python -m scripts.check_rbac
```

Mong đợi `0004 (head)` và `PASS RBAC, products CRUD, cache, rotation and logout`. Bài kiểm tra chờ 31 giây để xác nhận cache hết hạn. Để xem toàn bộ luồng xử lý, đọc `dependencies/auth_dependency.py` rồi đến `routers/products.py`. Cache danh sách dùng key `products:auth:active:v1` và số phiên bản để ngăn ghi lại dữ liệu cũ khi có nhiều yêu cầu đồng thời. Cache phiên dùng `auth:session:{sid}` để tra ID phiên từ thông tin JWT đã xác minh. MySQL vẫn kiểm tra thu hồi và quyền trên từng yêu cầu.

## 1. Kiểm tra hệ thống hiện có

```powershell
docker compose up -d --build --wait
docker compose ps
docker compose exec backend python -c "from database import engine; print(engine.url.drivername, engine.url.host, engine.url.database)"
```

Kết quả cần thấy là `mysql+pymysql mysql auth` nếu dùng cấu hình mặc định. Nếu thấy SQLite, kiểm tra biến `DB_URL` của backend. Chạy Python trực tiếp trong .venv có thể trỏ sang database khác.

```text
Trình duyệt → Nginx /api/products → FastAPI /products
                                     ├─ Xác thực JWT và kiểm tra quyền
                                     ├─ Redis giữ danh sách trong 30 giây
                                     └─ MySQL lưu sản phẩm gốc
                                          ↓ mỗi ngày lúc 02:00
                                        MongoDB.products + sync_logs
```

Mở [Swagger](http://localhost/api/docs) để thử API. Khi viết router chỉ khai báo `/products` vì Nginx đã xử lý tiền tố `/api`.

## 2. Đưa database cũ vào Alembic

**Sao lưu trước khi đổi schema.** Làm theo [hướng dẫn backup](DATABASE_BACKUP.md). Tập migration và rollback trên database thử riêng. Giữ nguyên volume hiện tại.

1. Thêm dòng `alembic` vào `requirements.txt`. Build lại rồi khởi tạo một lần.

```powershell
docker compose up -d --build backend
docker compose exec backend python -m alembic init migrations
```

2. Trong `migrations/env.py`, thay `target_metadata = None` bằng đoạn sau. Import model giúp Alembic nhìn thấy bảng. Tránh import `main` vì hiện tại file này tự tạo bảng.

```python
from database import Base, engine
from models import user_model

target_metadata = Base.metadata
config.set_main_option("sqlalchemy.url", engine.url.render_as_string(
    hide_password=False
).replace("%", "%%"))
```

3. Tạo database thử trống, ví dụ `auth_migration_test`, cấp quyền cho tài khoản ứng dụng. Đặt biến PowerShell `$env:TEST_DB_URL` thành URL MySQL của database thử với host `mysql`. Dùng thông tin đăng nhập local, không ghi mật khẩu vào Git. Kiểm tra đúng tên database trước khi chạy.

```powershell
if (!$env:TEST_DB_URL) { throw "Chưa đặt TEST_DB_URL" }
function Invoke-TestMigration {
    docker compose exec -e "DB_URL=$env:TEST_DB_URL" backend python -m alembic @args
    if ($LASTEXITCODE) { throw "Migration thất bại" }
}
Invoke-TestMigration revision --autogenerate --rev-id 0001 -m baseline_auth
```

4. Mở file mới trong `migrations/versions`. Bản 0001 phải tạo đủ các bảng auth cũ. Nếu `upgrade()` rỗng, kiểm tra lại DB thử và import model. Chạy `Invoke-TestMigration upgrade head`. Đối chiếu schema 0001 với DB đang dùng. **Chỉ khi đã khớp**, chạy `docker compose exec backend python -m alembic stamp 0001` trên DB cũ. [Stamp](https://alembic.sqlalchemy.org/en/latest/api/commands.html#alembic.command.stamp) chỉ đánh dấu phiên bản. DB mới trống phải chạy upgrade.
5. Bỏ `Base.metadata.create_all(...)` trong `main.py` khi chuyển sang migration. Từ đây mỗi lần thêm model nhớ import trong `migrations/env.py`. Với production, copy cả `alembic.ini` và `migrations/` vào image backend và chạy upgrade một lần trước khi khởi động các worker.

## 3. Viết model và hai revision tiếp theo

Trong `models/product_model.py` tạo hai class kế thừa `Base` từ `database.py`. Dùng `BIGINT(unsigned=True)` từ dialect MySQL cho ID sản phẩm và danh mục. Cả hai bảng có ID tự tăng, created_at và updated_at. Đặt mặc định thời gian tạo và cập nhật updated_at khi sửa.

| Bảng | Cột bắt buộc | Cột cho phép NULL |
|---|---|---|
| categories | name VARCHAR(150), slug VARCHAR(150) UNIQUE | description TEXT, parent_id FK categories.id |
| products | sku VARCHAR(100) UNIQUE, name VARCHAR(255), slug VARCHAR(255) UNIQUE, price DECIMAL(12,2), stock INT, status ENUM(active,inactive,archived) | description TEXT, cost_price DECIMAL(12,2), category_id FK categories.id, attributes JSON, image_url VARCHAR(1024) |

Để có một lần ALTER thực tế, **chưa thêm image_url** vào model khi tạo 0002. Import `product_model` ở env.py rồi chạy từng lệnh, đọc lại file sinh ra trước khi upgrade.

```powershell
Invoke-TestMigration revision --autogenerate --rev-id 0002 -m create_catalog
Invoke-TestMigration upgrade head
# Bây giờ thêm image_url = Column(String(1024), nullable=True) vào Product rồi lưu
Invoke-TestMigration revision --autogenerate --rev-id 0003 -m add_product_image
Invoke-TestMigration upgrade head
Invoke-TestMigration downgrade -1
Invoke-TestMigration current
Invoke-TestMigration upgrade head
Invoke-TestMigration check
```

Sau downgrade cần thấy 0002 và cột image_url biến mất. Sau upgrade cần thấy lại cột. Không rollback trên dữ liệu thật vì thao tác bỏ cột làm mất giá trị đã lưu. Khi đã kiểm tra và đánh dấu đúng DB cũ, chạy `docker compose exec backend python -m alembic upgrade head` để áp dụng các revision đã duyệt.

## 4. Phân quyền và cache JWT

Thêm `models/rbac_model.py`. Ảnh có hai bảng cùng mô tả vai trò. Đề xuất giữ một bảng roles và dùng user_roles làm bảng liên kết.

```text
users ──< user_roles >── roles ──< role_permissions >── permissions
  └────< refresh_tokens
```

- roles có id, name duy nhất, description và hai mốc thời gian. permissions có thêm code duy nhất. Dùng khóa chính kép (user_id, role_id) và (role_id, permission_id) cho hai bảng nối. Kiểu và dấu của khóa ngoại phải trùng khóa cha. User.id hiện là Integer, giữ kiểu này cho user_id khi chuyển đổi ban đầu.
- Tạo revision 0004 tương tự bước 3. Trong upgrade, tạo bảng trước, thêm vai trò và quyền rồi chuyển user.role cũ sang bảng nối. Gán admin cho admin và customer cho user. Kiểm tra các giá trị khác trước khi chuyển. Cập nhật đăng ký, `scripts/make_admin.py` và require_admin trước khi bỏ cột cũ.
- Nếu cần khớp toàn bộ ảnh, tách revision đổi users riêng. Thêm username nullable, điền tên duy nhất cho từng tài khoản rồi mới đặt NOT NULL và UNIQUE. Kiểm tra độ dài email trước khi thu ngắn. Đổi tên hashed_password bằng alter_column để giữ hash. Nếu đổi sang BIGINT UNSIGNED, gỡ và tạo lại các FK liên quan đồng bộ.
- Với refresh_tokens, giữ token_hash vì sid đang dùng nó. Thêm jti UNIQUE cho refresh mới, ip_address và user_agent. Cho phép jti cũ NULL đến khi phiên cũ hết hạn. Đồng bộ tên expires_at với code nếu đổi thành expired_at.

| Vai trò đề xuất | Quyền |
|---|---|
| customer | product:read |
| staff | product:read, product:create, product:update |
| admin | cả ba quyền trên và product:delete |

Trong `dependencies/auth_dependency.py` viết `require_permission(code)` trả về một dependency gọi get_current_user, truy vấn các quyền qua hai bảng nối và trả 403 nếu thiếu quyền. Ví dụ gắn `Depends(require_permission("product:create"))` vào POST. Đăng ký công khai chỉ cấp customer.

**JWT và danh sách sản phẩm dùng hai thời hạn khác nhau.** Hiện `utils/sessions.py` đã có `auth:revoked:{jti}`. Để cache thêm dữ liệu JWT, sau khi [xác minh chữ ký và thời hạn](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html#jwt), kiểm tra type, sub, sid và jti. Kiểm tra thu hồi trước khi dùng cache. Lưu thông tin phiên đã xác thực gồm sub, sid, exp tại `auth:session:{jti}` tối đa đến exp. Đối chiếu với token mỗi lần đọc. Không lưu JWT thô.

Ban đầu giữ kiểm tra phiên, tài khoản và quyền ở MySQL để khóa tài khoản có hiệu lực ngay. Cache này chỉ lưu thông tin phiên, chưa giúp bỏ truy vấn MySQL. Khi logout hoặc xoay refresh, xóa cache phiên liên quan và giữ cơ chế thu hồi. Thử lại access token cũ sau logout, phải nhận 401.

## 5. CRUD trước khi thêm cache

Trong `schemas/product_schema.py` viết ProductCreate, ProductUpdate và ProductRead. Dùng Decimal cho tiền, ràng buộc giá và tồn kho không âm. ProductRead bật `from_attributes=True` và loại cost_price khỏi phản hồi khách hàng. Trong `routers/products.py` dùng APIRouter với prefix `/products`, inject `Depends(get_db)`. Đăng ký router bằng `app.include_router(products.router)` trong main.py sau khi import.

| API trong Swagger | Xử lý SQLAlchemy | Mong đợi |
|---|---|---|
| POST /products | add, commit, refresh | 201 và id mới |
| GET /products | select theo id tăng dần | 200 và danh sách |
| GET /products/{id} | db.get(Product, id) | 200 hoặc 404 |
| PATCH /products/{id} | chỉ sửa trường có trong model_dump(exclude_unset=True), commit | 200 |
| DELETE /products/{id} | delete, commit | 204 |

Đăng nhập qua `/login`, dùng access token trong **Authorize** của Swagger. Hiện cookie chỉ được get_current_user đọc cho GET/HEAD. Dùng Bearer cho các thao tác ghi. Nếu sau này dùng cookie cho thao tác ghi, áp dụng kiểm tra CSRF như trong `routers/browser.py`.

Thử POST bằng dữ liệu sau, chưa cần tạo danh mục vì category_id cho phép NULL.

```json
{"sku":"MILK-001","name":"Sữa tươi 1L","slug":"sua-tuoi-1l","price":"32000.00","stock":50,"status":"active"}
```

Gửi lại cùng SKU phải trả 409 và rollback transaction. Thử PATCH với `{"stock":45}`, đọc lại rồi xóa. Thử stock âm phải trả 422. Dùng customer để thử DELETE phải trả 403. Khởi động lại backend và đọc lại một sản phẩm chưa xóa để chứng minh dữ liệu còn trong MySQL.

## 6. Cache GET /products trong Redis

Ở phiên bản đầu, dùng một danh sách chung, chưa phân trang. Chỉ trả sản phẩm active và các trường công khai cho mọi vai trò. Trong `routers/products.py`, sau khi kiểm tra quyền, áp dụng mẫu sau. Biến r là client tạo bằng `redis.Redis.from_url(os.environ["REDIS_URL"], decode_responses=True)`.

```python
KEY = "products:list:v1"

def list_products(db, r, response):
    cached = r.get(KEY)
    if cached is not None:
        response.headers["X-Cache"] = "HIT"
        return json.loads(cached)
    rows = db.scalars(select(Product).where(
        Product.status == "active"
    ).order_by(Product.id)).all()
    data = [ProductRead.model_validate(row).model_dump(mode="json") for row in rows]
    r.set(KEY, json.dumps(data), ex=30)
    response.headers["X-Cache"] = "MISS"
    return data
```

Import json, select, Product và ProductRead. Gọi hàm này trong GET với Response của FastAPI. Thêm `r.delete(KEY)` **ngay sau commit thành công** trong POST, PATCH và DELETE. Bắt RedisError ở phần cache sản phẩm, ghi cảnh báo và đọc MySQL nếu Redis lỗi. Nếu xóa cache lỗi, dữ liệu cũ có thể còn đến hết TTL. Khi thêm phân trang hoặc lọc, đưa tham số và phiên bản danh sách vào key, tăng phiên bản sau mỗi lần ghi để vô hiệu hóa mọi trang.

Kiểm tra trong **Response headers** của Swagger.

1. PATCH một sản phẩm rồi GET ngay, cần thấy MISS và giá trị mới.
2. GET lần nữa trong 30 giây, cần thấy HIT.
3. Đợi 31 giây rồi GET, cần thấy MISS. HIT không được gia hạn TTL.
4. Lặp lại với POST và DELETE. Kiểm tra cả nội dung danh sách.

## 7. Đồng bộ MySQL sang MongoDB hằng ngày

Container `sync` chạy `scripts/sync_products.py --daily` lúc **02:00 giờ Việt Nam**. Nếu khởi động sau 02:00 mà hôm đó chưa chạy thành công, chương trình sẽ chạy bù. Lỗi được thử lại sau 5 phút. Không cần cài thêm Task Scheduler. Khi sửa script, dùng `docker compose restart sync` để nạp lại.

Chạy các lệnh sau tại thư mục dự án với Docker Compose dev.

```powershell
docker compose logs --tail 10 sync
docker compose exec -T backend python -m scripts.sync_products
docker compose exec -T backend python -c "import os,pymongo; db=pymongo.MongoClient(os.environ['MONGO_URL']).get_default_database(); print(db.products.count_documents({})); print(list(db.sync_logs.find().sort('started_at',-1).limit(3)))"
```

Mỗi lần chạy thủ công tạo một log riêng với day bằng null. Lần chạy tự động có day theo ngày Việt Nam. Kiểm tra status, rows, written, deleted và duration_ms. Khi MySQL trống, 0 dòng là kết quả hợp lệ.

- Khóa MySQL GET_LOCK ngăn hai tiến trình cùng đồng bộ. Sản phẩm được đọc bằng một SELECT và ghi theo lô tối đa 500 dòng. Giá được chuyển sang Decimal128.
- MongoDB dùng ID sản phẩm làm _id. Chạy nhiều lần cập nhật cùng document. Sau khi ghi thành công hết, chương trình xóa các bản sao nguồn mysql.products không còn trong lần đọc mới, kể cả khi MySQL đã xóa hết sản phẩm.
- Đây là bản sao hiện tại. Lịch sử trong sync_logs ghi lại từng lần chạy. Nếu một lô lỗi, các lô đã ghi có thể xuất hiện trước khi chạy lại. Nếu chính MongoDB mất kết nối, xem docker compose logs sync.

Để thử thêm, sửa, xóa và lỗi ghi bằng bảng tạm cùng collection riêng, chạy `docker compose exec -T backend python -m scripts.check_sync`.

## 8. Benchmark và bằng chứng nộp bài

Cần database thử auth_migration_test đã chạy migration. Tại thư mục dự án, chạy bằng PowerShell.

```powershell
docker compose exec -T backend python -m scripts.benchmark_products | Out-File benchmark.log -Encoding utf8
Select-String -Path benchmark.log -Pattern ' n=100|median_reduction'
```

Script thêm 1.000 dòng vào DB thử, đọc cùng danh sách qua read_list, đối chiếu kết quả rồi dọn các dòng vừa tạo. Tránh chạy đồng thời với check_rbac. Mỗi chế độ chạy 5 lần làm nóng rồi đo 100 lần. Kết quả chỉ tính thời gian đọc danh sách, chưa gồm HTTP, JWT hay truyền dữ liệu tới trình duyệt.

| Chế độ | Cách đo |
|---|---|
| OFF | Đọc MySQL và chuyển sang dữ liệu trả về |
| MISS | Xóa key trước khi tính giờ, đọc MySQL và ghi Redis |
| HIT | Đọc và giải mã JSON từ Redis |

sql_ms gồm thời gian lấy kết nối và truy vấn ORM sản phẩm. duration_ms đo cả tầng đọc. Median là trung vị, p95 là mẫu thứ 95 khi xếp 100 lần đo tăng dần. Tỷ lệ giảm thời gian trung vị = (OFF − HIT) / OFF × 100%. Tải máy có thể làm kết quả thay đổi.

Kết quả đo local với 1.000 sản phẩm trong [benchmark.log](../benchmark.log).

| Chế độ | Median (ms) | p95 (ms) |
|---|---:|---:|
| OFF | 77,862 | 120,843 |
| MISS | 90,808 | 154,645 |
| HIT | 9,308 | 13,183 |

Ở lần đo này, HIT giảm 88,05% thời gian trung vị so với OFF. MISS mất thêm thời gian vì phải ghi lại cache.

| Điểm | Bằng chứng khi bảo vệ |
|---|---|
| 15 CRUD | Swagger thêm, đọc, sửa, xóa và kiểm tra dữ liệu MySQL |
| 10 ORM và Alembic | history, downgrade 0003 về 0002 rồi upgrade lại trên DB thử |
| 15 MongoDB | Một document sản phẩm và log chạy thành công hoặc thất bại |
| 20 Redis | MISS → HIT → hết hạn, sửa xong MISS và dữ liệu mới |
| 20 Sync | Lịch chạy hằng ngày, hai lần chạy không trùng dữ liệu, xử lý bản ghi đã xóa |
| 10 Hiệu năng | benchmark.log và bảng median, p95 của ba chế độ |
| 10 Trình bày | Vẽ lại đường đi của GET, PATCH và tác vụ đồng bộ lúc 02:00 |
