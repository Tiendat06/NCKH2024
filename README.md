# X-Ray Clinic

Ứng dụng web hỗ trợ phát hiện bất thường trên ảnh X-quang ngực, kèm các chức năng quản lý phòng khám.

Luồng AI gồm hai bước:
1. **Sàng lọc** bằng EfficientNet-B2: ảnh có bất thường (Finding) hay không (No finding).
2. **Khoanh vùng** bằng YOLO26-S, chỉ chạy với ảnh qua được bước sàng lọc: phát hiện 14 loại bất thường của bộ VinBigData.

Ngoài ra còn phân đoạn cơ quan bằng torchxrayvision (tỉ lệ tim – lồng ngực, góc sườn hoành).

Các chức năng còn lại:
- Tài khoản nhân viên và phân quyền.
- Bệnh nhân và hồ sơ khám.
- Chat thời gian thực giữa bác sĩ và bệnh nhân.

## Công nghệ

| Phần | Dùng gì |
|---|---|
| Backend | Python 3.8, Flask 2.2 + Flask-SocketIO, PyMongo |
| Mô hình | PyTorch 2.4 (chạy CPU), Ultralytics 8.4 (YOLO26), torchxrayvision 1.5 |
| Dữ liệu | MongoDB (dữ liệu chính), Redis (chỉ dùng cho chat), Cloudinary (lưu ảnh kết quả) |
| Giao diện | Jinja2, Bootstrap 4.6, jQuery |

Luồng xử lý một request: `routes/` → `app/middlewares/` → `app/controllers/` (HTTP, session) → `app/services/` (nghiệp vụ) → `app/models/` (truy vấn MongoDB).

## Yêu cầu

- Python **3.8**
- Docker (để chạy MongoDB và Redis)
- Khoảng 3 GB dung lượng trống cho PyTorch bản CPU và các thư viện khác

Trọng số mô hình đã có sẵn trong repo, ở `app/controllers/weights/`:
- `efficientnet_b2.pt`
- `yolo26s_best.pt`
- `best_ckpt.pt` (YOLOv6, bản dự phòng)

## Chạy lần đầu

Mọi lệnh dưới đây chạy từ thư mục `xray-webapp/`.

### 1. Cài thư viện

**Linux** (chỉ dùng CPU; khuyên dùng [uv](https://docs.astral.sh/uv/)). Torch bản CPU cài trước để không phải tải các gói CUDA, khoảng 2,5 GB:

```bash
uv venv --python 3.8 .venv
uv pip install --python .venv/bin/python "torch==2.4.1+cpu" "torchvision==0.19.1+cpu" \
    --index-url https://download.pytorch.org/whl/cpu
uv pip install --python .venv/bin/python -r requirements.txt
```

**Windows:**

```powershell
py -3.8 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

Muốn có đúng từng phiên bản đã kiểm thì dùng file lock thay cho `requirements.txt`:
- `uv pip sync requirements-lock-windows.txt` trên Windows;
- `uv pip sync requirements-lock-linux.txt` trên Linux. File này ghim torch bản CUDA.

### 2. Tạo file `.env`

Sao chép file mẫu rồi điền giá trị. File `.env` đã nằm trong `.gitignore`:

```bash
cp .env.example .env          # Linux / macOS
copy .env.example .env        # Windows
```

- **Bắt buộc:** `SECRET_KEY`. Tạo bằng `python -c "import secrets; print(secrets.token_hex(32))"`. Nếu MongoDB chạy bằng Docker như bước 3 thì giữ nguyên `MONGO_URI` và `DATABASE_NAME`.
- **Tuỳ chọn:** `MAIL_*` chỉ cần khi muốn thử chức năng đăng ký. Các biến `XRAY_*` (bộ khoanh vùng, bật/tắt bước sàng lọc, các ngưỡng) đã có giá trị mặc định; ý nghĩa từng biến ghi ngay trong `.env.example`.

### 3. Bật MongoDB và Redis

```bash
docker compose up -d mongodb redis
```

**Chỉ trên Linux:** phần chat kết nối Redis qua tên máy `host.docker.internal` (xem `events/chat.py`). Docker Desktop trên Windows và macOS đã có sẵn tên này. Trên Linux thì cần thêm một dòng vào `/etc/hosts`:

```bash
echo "127.0.0.1 host.docker.internal" | sudo tee -a /etc/hosts
```

### 4. Nạp dữ liệu mẫu

Dữ liệu mẫu nằm trong `database/data/test.<collection>.json`. Lệnh dưới đây **xoá rồi nạp lại** từng collection trong database `test`:

**Linux / macOS (bash):**

```bash
for f in database/data/test.*.json; do
  c=$(basename "$f" .json); c=${c#test.}
  docker exec -i mongodb mongoimport --db test --collection "$c" --jsonArray --drop < "$f"
done
```

**Windows (PowerShell):**

```powershell
Get-ChildItem database/data/test.*.json | ForEach-Object {
  $c = $_.BaseName -replace '^test\.', ''
  Get-Content $_.FullName -Raw | docker exec -i mongodb mongoimport --db test --collection $c --jsonArray --drop
}
```

Nạp xong sẽ có các collection: `account` (16), `user` (16), `role` (3), `patient` (4), `medical_record` (6), `disease` (14), `body_target` (14).

### 5. Chạy app

```bash
.venv/bin/python __init__.py          # Linux / macOS
.venv\Scripts\python __init__.py      # Windows
```

Mở trình duyệt tại **http://127.0.0.1:5000**. Dùng đúng `127.0.0.1`, không dùng `localhost`, vì đăng nhập Google chuyển hướng về địa chỉ này.

Một số lưu ý khi chạy:
- Không chạy bằng `flask run`. Chat cần `socketio.run(...)`, và hàm này có trong `__init__.py`.
- App chỉ chạy ở chế độ debug. Lệnh trên đã bật sẵn debug, nên bạn không cần làm gì thêm.
- Mô hình được nạp ở lần upload X-quang đầu tiên, nên lần đó chậm vài giây. Các lần sau dùng lại mô hình đã nạp.

## Đăng nhập

- **Email + mật khẩu:** dùng một tài khoản có sẵn trong dữ liệu mẫu. Email nằm ở `database/data/test.user.json`, mật khẩu ở `database/data/test.account.json` (nối hai file qua `acc_id`). Tài khoản có `role_id` là `ROL0000001` (Quản lý) thấy được trang Tài khoản và Nhân viên. Tài khoản `ROL0000003` bị khoá.
- **Google:** cần file `routes/apis/client_secret.json`, lấy từ Google Cloud Console (OAuth client, redirect URI `http://127.0.0.1:5000/callback`). File này không có trong repo.
- **Bệnh nhân:** không có tài khoản. Bệnh nhân tra hồ sơ và chat ở trang công khai `/home`, chỉ cần nhập PID.

## Dùng thử luồng X-quang

1. Đăng nhập, chọn **Phân tích X-quang** trên thanh bên.
2. Bấm **Tải ảnh lên**, chọn một ảnh X-quang ngực, rồi bấm **Phân tích**.
3. Kết quả có ba trường hợp:
   - B2 kết luận *Không phát hiện bất thường* (ảnh dừng ở bước sàng lọc);
   - danh sách bất thường kèm phần trăm và khung trên ảnh;
   - B2 nghi có bất thường nhưng không có vùng nào vượt ngưỡng.
4. Kéo **Ngưỡng tin cậy** để chạy lại bước khoanh vùng với ngưỡng khác.
5. Bấm **Thêm hồ sơ** để lưu kết quả vào hồ sơ khám của bệnh nhân.

Ảnh kết quả có khung sẽ được upload lên Cloudinary, nên cần có mạng.

## Cấu trúc thư mục

```
__init__.py              điểm chạy app (Flask + SocketIO)
routes/                  khai báo URL (Blueprint)
app/middlewares/         lớp chuyển tiếp route -> controller
app/controllers/         lớp HTTP: request, session, render template / JSON
app/services/            nghiệp vụ (XrayService: sàng lọc, khoanh vùng, phân đoạn)
app/models/              truy vấn MongoDB
app/controllers/weights/ trọng số mô hình
events/chat.py           sự kiện Socket.IO cho chat
my_screener.py           EfficientNet-B2 (bước sàng lọc)
my_yolo26.py             YOLO26 (bước khoanh vùng, mặc định)
my_yolov6.py, yolov6/    YOLOv6 (bản dự phòng, code vendored)
templates/               giao diện Jinja2 (index.html chọn trang theo biến content / page)
static/js/               shared/utils.js, layout.js, pages/<trang>.js
static/css/              CSS cũ (main, base, responsive) + dashboard/ (giao diện nhân viên)
database/data/           dữ liệu mẫu để nạp vào MongoDB
```

Tài liệu chi tiết về kiến trúc, route, nợ kỹ thuật và quy ước: [`CLAUDE.md`](CLAUDE.md) và knowledge base ở thư mục `../swt-xray-knowledge-base/`, nằm cạnh repo này.

## Lỗi thường gặp

| Hiện tượng | Nguyên nhân / cách xử lý |
|---|---|
| App không khởi động, lỗi kết nối MongoDB | MongoDB chưa chạy: `docker compose up -d mongodb redis`. App không tự thử kết nối lại. |
| Trang chat lỗi kết nối Redis (Linux) | Thiếu dòng `127.0.0.1 host.docker.internal` trong `/etc/hosts` |
| Trình duyệt bị chuyển hướng liên tục | App không chạy ở chế độ debug, hoặc đang mở bằng `https://`. Chạy bằng `python __init__.py` và mở `http://127.0.0.1:5000`. |
| Đăng nhập Google báo lỗi | Thiếu `routes/apis/client_secret.json`, hoặc mở bằng `localhost` thay vì `127.0.0.1` |
| Upload X-quang báo "Không xử lý được ảnh" | Xem log trên terminal: thường do file không phải ảnh, thiếu trọng số, hoặc không gọi được Cloudinary (không có mạng) |
| `ModuleNotFoundError` | Chưa kích hoạt đúng `.venv`, hoặc cài thư viện bằng Python khác 3.8 |

## Kiểm thử

Repo chưa có bộ test tự động. Khi sửa code, hãy chạy thử luồng bị ảnh hưởng trên app thật. Với code mô hình hoặc phân đoạn, so kết quả trước và sau khi sửa.
