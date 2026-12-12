# Bàn giao giữa Team Model và Team System

System đã triển khai phần 2 của bản thiết kế. Không sửa pipeline thu thập, notebook tiền xử lý
hay thuật toán K-Means. Hãy thống nhất quy chuẩn dưới đây trước khi xuất artifact cuối cùng.

## Bundle cần nhận

Ba file bắt buộc: `data/players_clustered.parquet`, `data/style_matrix.npy`,
`artifacts/cluster_profiles.json`. Nên giao thêm `artifacts/style_config.json` theo schema dưới.
`kmeans_model.joblib` là artifact của Team Model, system không deserialize hay phụ thuộc file này.

Không cố định N=15.859 hoặc K=6: system nhận mọi N dương và K hợp lệ. Demo có 6 nhóm vị trí tạm;
số nhóm đó không phải khuyến nghị chọn K cho mô hình thật.

## Parquet và căn chỉnh

Schema đầy đủ nằm ở `system_app/schema.py`:

- `row_idx`: int64, duy nhất, đủ `0..N-1`. Parquet có thể lưu theo thứ tự khác;
  repository sắp lại theo `row_idx` trước khi dùng matrix. Không được tự sắp matrix theo Parquet.
- `player_id`: chuỗi duy nhất. Không ép sang số khi đọc CSV để tránh mất định danh.
- `name`, `positions`, `primary_position`, `gender`, `nationality`, `league`,
  `style_label`: chuỗi không rỗng, không null.
- `team`, `photo_url`: chuỗi; để hỗ trợ dữ liệu EA thực tế, system chấp nhận null/rỗng ở
  hai cột này và thay trong bộ nhớ bằng `Không rõ CLB` / chuỗi rỗng. Không sửa file gốc.
- `positions`: token phân cách bằng dấu cách, không có `GK`; `primary_position` phải là một token.
- `gender`: chính xác `Men's Football` hoặc `Women's Football`.
- `age`, `overall`, 29 feature, `style_cluster`: số nguyên, không NaN.
  Repository chấp nhận integer dtype khác int32 rồi chuẩn hóa về int32; không nhận float `80.0`.
- `age` trong `[1,100]`; OVR và các kỹ năng trong `[0,100]`.
- `style_cluster`: đầy đủ các ID `0..K-1`, mỗi cụm có ít nhất một cầu thủ.
- `style_label` trùng `name` của profile cùng cụm.
- `cluster_distance`: số hữu hạn không âm; chuẩn hóa về float32 khi nạp.

CSV nguồn có 40 cột. Parquet cần 44 cột khi thêm `row_idx`, `style_cluster`,
`style_label`, `cluster_distance`. Cột bổ sung được giữ lại, không dùng để tính khoảng cách.

**Metadata thực tế:** snapshot GitHub đang có 1.455/15.859 cầu thủ thiếu CLB. Team Model nên làm:

```python
players["team"] = players["team"].fillna("Không rõ CLB")
players["photo_url"] = players["photo_url"].fillna("")
```

Bundle 14.412 cầu thủ nam bàn giao sau đó còn 1.346 dòng thiếu CLB; loader đã xử lý trường
hợp này trong bộ nhớ và báo số lượng qua `metadata_fills` khi chạy validator.
Giữ nguyên các dòng thiếu CLB, không drop vì sẽ gây lệch matrix. Nếu lọc dòng nào, hãy tạo lại
`row_idx`, matrix và profiles từ chính bảng đã lọc. Tuổi lấy từ CSV snapshot; muốn cập nhật tuổi
thì làm ở preprocessing, xuất lại toàn bộ bundle.

## Matrix và thứ tự kỹ năng

`float32`, shape `(N,29)`, không NaN/Infinity. Thứ tự cột chính xác:

```text
crossing, finishing, heading_accuracy, short_passing, volleys,
dribbling, curve, fk_accuracy, long_passing, ball_control,
acceleration, sprint_speed, agility, reactions, balance,
shot_power, jumping, stamina, strength, long_shots,
aggression, interceptions, positioning, vision, penalties, composure,
defensive_awareness, standing_tackle, sliding_tackle
```

Hàng matrix[i] là cầu thủ có `row_idx==i`. Row-wise Z-score sử dụng `ddof=0`:

```python
x = players.sort_values("row_idx")[feature_columns].to_numpy(dtype="float64")
z = ((x - x.mean(axis=1, keepdims=True)) / (x.std(axis=1, keepdims=True, ddof=0) + 1e-8)).astype(
    "float32"
)
```

System kiểm tra lại Z-score bằng 29 chỉ số Parquet lúc nạp (`atol=rtol=2e-4`) để phát hiện
lệch hàng/cột, khác cách chuẩn hóa hoặc bundle bị trộn. Đây là kiểm tra dữ liệu lúc khởi động,
không phải huấn luyện. Hàng có 29 chỉ số bằng nhau tạo vector zero hợp lệ.

## style_config.json

File thiết kế ban đầu chưa chốt schema chi tiết; phần system đề xuất schema cụ thể sau.
Thay `<29 feature đúng thứ tự bên trên>` bằng JSON array thực tế; có thể import
`FEATURE_COLUMNS` để xuất tự động:

```python
import json
from pathlib import Path
from system_app.schema import FEATURE_COLUMNS

config = {
    "contract_version": "1.0",
    "feature_columns": list(FEATURE_COLUMNS),
    "normalization": {"method": "row_zscore", "ddof": 0, "epsilon": 1e-8},
}
Path("artifacts/style_config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
```

File không có thì dùng thứ tự chuẩn và epsilon=1e-8. Nếu có thì kiểm tra schema, thứ tự,
`method`, `ddof`, epsilon dương hữu hạn. Dùng epsilon khác thì khai báo đúng trong file.
Model dùng chuẩn hóa khác tài liệu cần thống nhất lại hợp đồng trước khi ghép.

## cluster_profiles.json

Giữ schema tài liệu: key chuỗi ID; mỗi profile có `name`, `description`, `player_count`,
`top_attributes`. `player_count` phải khớp số dòng của cụm; `top_attributes` là danh sách
không rỗng các tên trong 29 feature, không lặp. System hiển thị lời giải thích của Team Model,
không tự đặt nhãn chuyên môn cho mô hình thật.
Các field bổ sung `parent_cluster`, `top_positions`, `sample_players` được giữ nguyên.
`parent_cluster`, nếu có, phải là số nguyên không âm; UI hiển thị ID cụm và nhóm cha.
Lọc “cùng cụm” dùng `style_cluster` cuối cùng, không tự gộp theo `parent_cluster`.

## Kiểm tra trước khi tích hợp

```powershell
python -m system_app.validate --root <bundle-root>
python scripts/benchmark.py --root <bundle-root> --iterations 100
```

Nếu nhận file rời, có thể cài bằng `python -m system_app.import_bundle` với các tham số
`--players`, `--matrix`, `--profiles`, `--root`, và `--config` nếu được bàn giao config.
Lệnh xác thực toàn bộ bundle trước khi ghi, giữ nguyên byte của ba file và tạo
`bundle_info.json` chứa checksum. Dùng `--overwrite` khi chủ động cập nhật bundle đã có.
Nếu đích còn config cũ mà lần bàn giao mới không có config, chọn root mới để tránh trộn cấu hình.

Nạp cả bundle từ cùng một lần train, đặt vào thư mục tạm, kiểm tra rồi chuyển cấu hình app
`SCOUT_ARTIFACT_ROOT` sang thư mục mới khi app dừng. Không ghi đè từng file giữa lúc app đang chạy.
Cache dựa trên đường dẫn và mtime_ns/size của các file, không yêu cầu bấm clear thủ công.
Nếu có `files_sha256` trong manifest, loader kiểm tra đủ ba checksum. Khi đổi artifact,
cập nhật manifest bằng lệnh import; không chỉ chép đè dữ liệu rồi giữ checksum cũ.

Khi nghiệm thu, dùng chế độ **Dữ liệu mô hình**, xác nhận không còn cảnh báo DEMO.
Demo có `bundle_info.json` với `kind: demo` và nhãn bắt đầu `DEMO ·` để phân biệt;
system cũng nhận biết demo qua tiền tố nhãn nếu chỉ chép data/artifacts mà thiếu manifest.
Không dùng demo làm artifact kết quả ML trong báo cáo.
