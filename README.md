# Player Scout — phần Team System

Ứng dụng tìm và gợi ý cầu thủ có lối chơi tương đồng, triển khai theo tài liệu
`system_design_pipeline.md` của nhóm. Backend Python thuần + giao diện Streamlit tiếng Việt.
Team Model phát triển pipeline K-Means riêng; system chỉ tiêu thụ artifact của model.

Đã có tìm kiếm tên/ID/CLB không phân biệt dấu, lọc động đa điều kiện, xếp hạng Top N,
hồ sơ cầu thủ, so sánh đủ 29 chỉ số bằng bar chart, radar và bảng chi tiết, xuất CSV.
Đổi filter hay bấm đặt lại không thay cầu thủ mục tiêu. Dữ liệu được cache giữa các truy vấn.
Nhập tên/ID/CLB rồi nhấn Enter để chọn kết quả tìm kiếm đầu tiên; nếu có nhiều kết quả,
bạn có thể đổi sang cầu thủ khác trong danh sách bên dưới. Tìm không thấy hoặc xóa từ khóa
thì giữ nguyên mục tiêu hiện tại.

## Tải về và chạy

Nhóm model có thể clone repo và chạy giao diện demo ngay, không cần có model đã train:

```powershell
git clone https://github.com/iamtiennnn/Player-Scout-System.git
cd Player-Scout-System
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

Mở <http://localhost:8501>. Nếu chưa có artifact, app dùng 180 hồ sơ giả lập và ghi rõ
chế độ Demo. Có thể tải dữ liệu thật và tạo demo theo hướng dẫn bên dưới.
Hợp đồng dữ liệu để ghép model nằm ở [docs/model_handover.md](docs/model_handover.md).

Trên macOS/Linux, thay `.\.venv\Scripts\python.exe` bằng `.venv/bin/python`.

## Chạy những lần tiếp theo trên Windows

Trong PowerShell, tại thư mục dự án:

```powershell
.\run.ps1
```

Mở <http://localhost:8501> sau khi hoàn thành bước cài đặt phía trên.
Nếu PowerShell chặn chạy script, dùng trực tiếp:

```powershell
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py --server.address 127.0.0.1
```

Ứng dụng mặc định chọn **Demo** khi chưa có artifact mô hình.
Demo từ **15.859 hồ sơ thật** trong CSV của nhóm có thể tạo ở `.demo/` bằng các lệnh bên dưới.
Nhãn cụm demo được gán tạm theo vị trí chính, **không phải kết quả K-Means**.
Nếu chưa tạo `.demo/`, ứng dụng dùng 180 hồ sơ giả lập có ghi nhãn, chạy được offline.

## Cài trên máy khác

Python 3.11 trở lên; nên dùng Python 3.12 hoặc phiên bản có wheel cho các thư viện.
Đã kiểm thử trực tiếp trên Python 3.14.3. Không cần GPU, scikit-learn hoặc joblib để chạy system.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

Nếu chỉ chạy app, cài `requirements.txt`. Để dùng đúng các phiên bản lõi đã kiểm thử,
thêm `-c constraints-tested.txt` khi cài thư viện (các bản này yêu cầu Python tương thích).

Tùy chọn chuẩn bị demo từ dữ liệu GitHub của nhóm:

```powershell
.\.venv\Scripts\python.exe scripts/download_data.py
.\.venv\Scripts\python.exe -m system_app.demo --source data/players_29_attributes.csv
```

Script download dùng commit cố định và xác minh SHA-256. Không ghi đè CSV khác nội dung.
Lệnh tạo demo mặc định ghi vào `.demo/` và từ chối ghi đè bundle đã có; dùng
`--output-dir <thư-mục-mới>` nếu cần tạo bản khác. Nó không sửa CSV gốc hay thư mục `model_pipeline/`.

## Ghép với Team Model

Team Model bàn giao bundle theo cấu trúc:

```text
<bundle-root>/
  data/players_clustered.parquet
  data/style_matrix.npy
  artifacts/cluster_profiles.json
  artifacts/style_config.json       # khuyến nghị; schema trong docs/model_handover.md
  artifacts/kmeans_model.joblib      # lưu cho Team Model; system không cần đọc
```

Chép `data/` và `artifacts/` vào root dự án, hoặc chỉ tới thư mục riêng:

```powershell
$env:SCOUT_ARTIFACT_ROOT = 'F:\duong-dan\model-output'
.\.venv\Scripts\python.exe -m system_app.validate --root $env:SCOUT_ARTIFACT_ROOT
.\run.ps1
```

Chọn **Dữ liệu mô hình** ở thanh bên nếu app đang ở Demo. Khi file artifact đổi,
cache sẽ nạp lại và kiểm tra bundle; mỗi lần kéo filter không đọc lại file, không train lại.
Hãy thay trọn bundle lúc dừng app để tránh trộn các file thuộc hai lần train khác nhau.

**Điểm cần báo Team Model:** CSV hiện có **1.455 dòng thiếu `team`**. Điền chuỗi
`Không rõ CLB` trước khi xuất Parquet để thỏa Data Contract; giữ nguyên các cầu thủ này.
Tuổi là tuổi ở thời điểm xuất CSV, system giữ nguyên giá trị này.

## Gọi backend độc lập với UI

```python
from system_app.repository import PlayerRepository
from system_app.matcher import PlayerMatcher

repo = PlayerRepository.load("path/to/bundle")
matcher = PlayerMatcher(repo)
print(repo.search("Salah"))
payload = matcher.match(
    target_player_id="209331",
    top_n=10,
    filters={
        "positions": ["RM", "RW"],
        "min_age": 18,
        "max_age": 28,
        "max_overall": 85,
        "genders": ["Men's Football"],
        "same_cluster_only": True,
    },
    overall_weight=0.2,
)
# payload: target_player, total_matched, results
```

Mỗi result có metadata, nhãn cụm, 29 chỉ số, `similarity_score` trong `[0,1]`,
`overall_diff = OVR_ứng_viên - OVR_mục_tiêu`, và các khoảng cách để giải thích điểm.
`total_matched` đếm trước khi cắt Top N. Danh sách filter rỗng / `None` nghĩa là không giới hạn.

Công thức giữ đúng tài liệu:

```text
D_style = ||z_candidate - z_target||₂
D_ovr   = |OVR_candidate - OVR_target| / 20
D_total = (1 - w) × D_style + w × D_ovr
similarity_score = 1 / (1 + D_total)
```

Vị trí được so theo từng token và tính cả vị trí phụ. Các điều kiện khác nhau kết hợp AND;
nhiều giá trị cùng một điều kiện kết hợp OR. Điểm bằng nhau được sắp tiếp theo
`abs(overall_diff)`, rồi `player_id` để kết quả ổn định. Đây là điểm xếp hạng, không phải xác suất.

## Kiểm thử và tốc độ

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe scripts/benchmark.py --root .demo --iterations 100
```

Benchmark chạy 4 kịch bản, mỗi kịch bản 100 lần trên 15.859 hồ sơ.
Lần đo ngày 12/12/2026: p95 của matcher khoảng **9–29 ms**, thấp hơn ngưỡng 100 ms.
Đây là thời gian lọc và xếp hạng, **chưa bao gồm** render Streamlit, biểu đồ, mạng hoặc trình duyệt.
Không dùng số này để khẳng định toàn bộ UI phản hồi dưới 100 ms. Báo cáo đầy đủ được tạo ở
`reports/benchmark.json`. Kiểm thử UI dùng Streamlit AppTest để xác nhận giữ mục tiêu,
đổi filter liên tục, reset, kết quả rỗng, thông báo thiếu artifact và tái sử dụng cache.

## Các file chính

| File | Trách nhiệm |
| --- | --- |
| `system_app/repository.py` | Kiểm tra hợp đồng, căn chỉnh hàng, tìm kiếm và cache metadata |
| `system_app/matcher.py` | Bộ lọc không trạng thái, khoảng cách và xếp hạng |
| `system_app/app.py` | Giao diện, trạng thái mục tiêu, bộ lọc và so sánh |
| `system_app/charts.py` | Bar chart 29 chỉ số, radar 7 nhóm để hiển thị |
| `system_app/schema.py` | Thứ tự feature và các hằng số hợp đồng |
| `system_app/demo.py` | Fixture/demo độc lập, không huấn luyện K-Means |
| `system_app/validate.py` | Lệnh kiểm tra bundle bàn giao |
| `docs/model_handover.md` | Quy chuẩn tích hợp gửi Team Model |
| `docs/system_notes.md` | Kiến trúc, luồng trạng thái và kịch bản demo |

Nguồn dữ liệu: [Player-Scout-Cluster](https://github.com/ngnt496/Player-Scout-Cluster),
commit [`8164aa7`](https://github.com/ngnt496/Player-Scout-Cluster/commit/8164aa7f2a1536d3435051cb2dca5921892bbe61).
Các CSV, artifact, môi trường và báo cáo chạy thử được bỏ qua bởi Git.
