# Kiến trúc phần System và hướng dẫn trình diễn

## Luồng xử lý

```mermaid
flowchart LR
    A[Artifact từ Team Model] --> B[Repository: kiểm tra hợp đồng]
    B --> C[Cache trong bộ nhớ]
    D[Chọn cầu thủ mục tiêu] --> E[Matcher]
    C --> E
    F[Bộ lọc và trọng số] --> E
    E --> G[Lọc ứng viên và loại mục tiêu]
    G --> H[Khoảng cách 29 chiều và OVR]
    H --> I[Xếp hạng Top N]
    I --> J[Bảng, hồ sơ và biểu đồ]
    F -. thay đổi nhiều lần .-> E
```

`repository.py` chịu trách nhiệm đọc Parquet/NPY/JSON, kiểm tra dữ liệu, sắp theo `row_idx`,
index ID, chuẩn bị mask vị trí và mã hóa metadata. Tìm kiếm theo tên/ID/CLB dùng so khớp literal,
không phân biệt hoa thường và dấu; từ khóa nhiều từ kết hợp AND. Trả tối đa 50 lựa chọn đầu
theo OVR giảm dần, tên, ID; nếu tìm chính xác ID sẽ không bị giới hạn bởi 50 cầu thủ hàng đầu.

`matcher.py` không giữ trạng thái truy vấn. Tính boolean mask vector hóa, lọc trước khi tính
khoảng cách, chỉ tạo dict kết quả cho Top N. Toàn bộ điểm đúng công thức trong bản thiết kế;
không tự thay metric bằng cosine hay chuẩn hóa thêm khoảng cách. Độ lệch OVR có thể lớn hơn
1 sau khi chia 20, đúng đặc tả. Trọng số 1 có thể làm nhiều cầu thủ cùng OVR đạt 100% dù khác
lối chơi; UI giải thích rõ ý nghĩa hai đầu slider.

`app.py` cache `PlayerMatcher` với `st.cache_resource`, dùng tuple metadata file để nhận biết
bundle đổi. Matcher dùng matrix read-only và không sửa DataFrame. Các session dùng chung
repository nhưng có state UI độc lập. Getter trả bản sao để tránh việc sửa dữ liệu dùng chung.

## Trạng thái UI

- `target_player_id` là định danh riêng, không suy ra lại từ filter hoặc vị trí của kết quả.
- Nhập từ khóa mới rồi nhấn Enter chọn kết quả tìm kiếm đầu tiên. Nếu có nhiều kết quả,
  có thể chọn cầu thủ khác trong dropdown. Tìm không thấy hoặc xóa từ khóa thì giữ mục tiêu cũ.
  Callback chỉ chạy khi gửi từ khóa mới; đổi filter không tự chọn lại kết quả tìm kiếm đầu tiên.
- Mỗi filter có key `filter_*`. Thay filter gọi lại matcher trên cache, không ghi đè mục tiêu.
- Đặt lại xóa các key filter, khôi phục toàn bộ miền tuổi/OVR, không giới hạn metadata,
  cùng cụm=True, Top N=10, trọng số=0.2.
- Đổi nguồn dữ liệu hoặc bundle đổi thì làm mới state phụ thuộc dữ liệu để không giữ ID cũ.
- Bảng kết quả có fingerprint theo mục tiêu, ID và điểm số; khi danh sách đổi, lựa chọn
  so sánh cũ không trỏ nhầm sang cầu thủ khác. Chọn một hàng hoặc dùng dropdown để so sánh.

Radar dùng trung bình 7 nhóm để nhìn tổng quan, không tham gia xếp hạng. Bar chart và bảng
hiển thị đủ 29 chỉ số gốc. Score hiển thị theo %, nội bộ giữ `[0,1]`. Dữ liệu xuất CSV gồm
toàn bộ thông tin ứng viên và khoảng cách. Ảnh dùng HTTPS từ dữ liệu nguồn; nếu URL rỗng,
hiển thị chữ cái tên. Hiển thị ảnh ngoài phụ thuộc mạng/CDN.

## Kịch bản trình diễn khi báo cáo

1. Mở Demo và nói rõ cụm tạm chưa phải K-Means; bản chạy cuối cần chuyển sang model thật.
2. Tìm “Salah”, chọn ID `209331` và giới thiệu hồ sơ, tên cụm, mô tả.
3. Chọn RW/RM, giới hạn tuổi/OVR, thay Top N; chỉ ra mục tiêu giữ nguyên.
4. Tắt “Chỉ trong cùng cụm lối chơi” để mở rộng ứng viên.
5. Điều chỉnh trọng số, giải thích cân bằng cấu trúc kỹ năng và độ gần OVR.
6. Chọn ứng viên, xem radar, bar chart 29 chỉ số, bảng chênh lệch và tải CSV.
7. Chọn điều kiện không khớp để trình diễn thông báo kết quả rỗng, rồi đặt lại.
8. Khi có model thật, chạy validator, chuyển nguồn, lặp lại thao tác tương tự.

## Phạm vi đã kiểm chứng và giới hạn

Kiểm thử bao gồm hợp đồng dữ liệu, công thức xếp hạng độc lập, tổ hợp bộ lọc, vị trí phụ,
kết quả rỗng, đầu vào sai, tie-break, tính bất biến và truy vấn nhiều luồng; AppTest kiểm tra
state và cache qua nhiều lần đổi filter. Benchmark đo matcher, không đo thời gian render UI.

Không có bước đánh giá chất lượng phân cụm ở system. Silhouette, Elbow, chọn K, chất lượng
nhãn và giải thích chuyên môn thuộc Team Model. Bundle thật đã được tích hợp gồm
14.412 cầu thủ nam, 29 feature và 12 cụm. Chi tiết kiểm tra và điểm cần xác nhận về
`cluster_distance` nằm ở `docs/model_integration.md`. Thời gian chạy phụ thuộc máy triển khai
và số lượng dữ liệu.

Mục tiêu dưới 100 ms cho toàn bộ phản hồi hiển thị cần đo thêm trên trình duyệt và môi trường
chạy thật. Streamlit dựng lại bảng/biểu đồ mỗi lần đổi filter, nên số đo matcher không đại diện
cho độ trễ từ lúc tương tác đến lúc biểu đồ hoàn tất.
