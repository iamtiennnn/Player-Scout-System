# Kết quả ghép bundle Team Model — 12/12/2026

Ba file người dùng bàn giao đã được đặt đúng vị trí và giữ nguyên toàn bộ byte:

| File trong dự án | Vai trò |
| --- | --- |
| `data/players_clustered.parquet` | 14.412 cầu thủ nam, 44 cột, nhãn cụm và chỉ số gốc |
| `data/style_matrix.npy` | Matrix float32 `(14412, 29)` để tính tương đồng lối chơi |
| `artifacts/cluster_profiles.json` | Tên, mô tả, đặc trưng và ví dụ của 12 cụm |
| `bundle_info.json` | Nguồn bàn giao, số lượng và SHA-256 của ba file trên |

## Các đối chiếu đã đạt

- Đủ 29 feature đúng thứ tự quy định, không NaN/Infinity trong matrix.
- `row_idx` duy nhất và liên tục `0..14411`; số hàng Parquet trùng số hàng matrix.
- Matrix khớp row-wise Z-score của chỉ số gốc (`ddof=0`), sai số tuyệt đối lớn nhất
  khoảng `1.87e-6`. Kiểm tra theo tolerance `atol=rtol=2e-4` của contract.
- Không có GK. Toàn bộ dữ liệu là `Men's Football`; không có cầu thủ nữ trong lần bàn giao này.
- Nhãn `style_label`, ID và số lượng cầu thủ của 12 cụm khớp hoàn toàn JSON gửi sau.
- Các cầu thủ trong `sample_players` của JSON đều thực sự thuộc cụm tương ứng.
- JSON khai báo 6 `parent_cluster`. System giữ nguyên cấu trúc này, không tự gộp cụm.

Chưa được bàn giao `style_config.json`; mặc định epsilon=1e-8 và thứ tự feature chuẩn đã
vượt qua kiểm tra số học. Điều này không xác định chính xác mọi tham số huấn luyện đã dùng.
Không cần file `kmeans_model.joblib` để tra cứu các cầu thủ đã được gán cụm trong Parquet.

## Xử lý dữ liệu thiếu

Parquet gốc có 1.346 dòng thiếu `team`. Loader dùng `Không rõ CLB` khi hiển thị và lọc,
chỉ thay trong bộ nhớ; không drop dòng, không đổi ID, feature, nhãn hoặc thứ tự matrix.
Số lượng này xuất hiện trong kết quả validator và thanh bên của UI.
Các trường định danh, kỹ năng, nhãn và số lượng cụm vẫn được kiểm tra nghiêm ngặt.

## Sử dụng trên UI

App mặc định chọn **Dữ liệu mô hình** khi khởi động với bộ file này. Nếu trình duyệt vẫn
đang giữ phiên Demo cũ, chọn lại nguồn hoặc tải lại trang. Khi ở nguồn model thật, không
còn cảnh báo DEMO. Chọn “Chỉ trong cùng cụm” giới hạn theo một trong 12 ID `style_cluster`.

Ví dụ đối chiếu: Mohamed Salah (`209331`) thuộc cụm #3,
`CAM/RM - Playmaker / Ball-Playing`, nhóm cha #1, tổng 1.102 cầu thủ.
Trừ chính Salah còn 1.101 ứng viên trước khi áp dụng các filter khác.

## Điểm cần Team Model xác nhận

`cluster_distance` là số hữu hạn, không âm, được giữ nguyên từ file bàn giao. Tuy nhiên,
nó không khớp khoảng cách Euclidean từ `style_matrix` tới trung bình vector của cụm hiện tại
(sai số tuyệt đối lớn nhất khoảng `7.995`), cũng không khớp trung bình của nhóm cha.
Chưa có mã huấn luyện/centroid nên chưa thể xác định trường này được tính ở không gian nào.

Team Model cần xác nhận trường này có dùng một phép biến đổi khác, một tầng phân cụm khác,
hoặc một bộ centroid khác với 12 cụm cuối hay không. System không tự sửa giá trị, không dùng
nó để chọn Top N hoặc giải thích độ gần tâm cụm. Xếp hạng tính khoảng cách trực tiếp giữa
vector ứng viên và vector mục tiêu trong `style_matrix`, theo công thức đã thống nhất.

## Kiểm tra lại và cập nhật

```powershell
python -m system_app.validate --root .
python -m pytest -q
python scripts/benchmark.py --root . --iterations 100 --output reports/model-benchmark.json
```

Khi nhận bản mới, dừng app và dùng `python -m system_app.import_bundle` để xác thực và cài
đủ ba file, đồng thời cập nhật checksum. Lệnh giữ nguyên byte nguồn. `.gitattributes`
ngăn Git thay newline của JSON profile để clone trên Windows vẫn kiểm tra SHA-256 đúng.
