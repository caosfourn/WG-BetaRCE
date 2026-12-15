# Quy trình và giới hạn

1. Ước lượng W₂² với chi phí Euclid bình phương bằng bài toán ghép cặp tối ưu trên hai mẫu đều cùng cỡ, tối đa 2.000 dòng mỗi bên. Khi kích thước khác nhau, lấy theo bên nhỏ hơn. Đây là lựa chọn của API, có thể khác POT trên hai tập đầy đủ.
2. Với B = κ × W₂², WassTrans tịnh tiến mọi dòng theo cùng một hướng ngẫu nhiên với độ dài √B. WassFull chuẩn hóa nhiễu Gaussian để trung bình bình phương độ dịch bằng B. B là cận trên của W₂² theo ghép cặp từng dòng. Giữ nhãn cố định. Bootstrap lấy mẫu có hoàn lại từ X. Mỗi lần gọi factory nhận toàn bộ mẫu đã biến đổi.
3. Growing Spheres tìm điểm cơ sở đổi lớp so với x. Giữ điểm đó nếu đạt chuẩn, nếu thiếu phiếu thì tìm quanh nó. Mỗi lượt tối đa 100 vỏ cầu, 100 điểm mỗi vỏ, bước 0,1 theo L2. Tất cả đặc trưng có thể thay đổi, không có ràng buộc hành động hoặc miền hợp lệ.
4. Tại z, M phải dự đoán lớp đích. Với s phiếu cùng lớp trên k mô hình, yêu cầu phân vị 1−α của Beta(s+½,k−s+½) ≥ δ. Trạng thái base_failed, robust_failed và unattainable đều không có điểm robust. Trường hợp cuối xảy ra khi đủ k phiếu vẫn không đạt ngưỡng.
5. Tập chứng nhận được tái sử dụng trong tìm kiếm. Cận hậu nghiệm phụ thuộc luật lấy mẫu và có thể chịu thiên lệch chọn điểm. Không bảo đảm cho mọi lần huấn luyện tương lai. Chạy tìm kiếm trong tiến trình riêng nếu chương trình khác cùng dùng RNG toàn cục của NumPy.

## Đọc kết quả Wine

F1 gồm hướng ngẫu nhiên và pháp tuyến biên, F2 lấy mẫu thiên lệch, F3 thêm nhiễu Gaussian. Mỗi điều kiện gồm 3 fold × 10 seed, 30 truy vấn mỗi world và 100 mô hình đánh giá. ER là tỷ lệ hợp lệ trung bình. Coverage là tỷ lệ điểm được chứng nhận có tỷ lệ hợp lệ thực nghiệm ≥ δ. Đơn vị ghép cặp là world. Khoảng tin cậy trong CSV lấy từ lần phân tích lịch sử.

Ở κ=16, δ=0,9 và k=64, coverage trung bình theo world như sau.

| Điều kiện | WassFull | WassTrans |
|---|---:|---:|
| F1 ngẫu nhiên | 82,22% | 100,00% |
| F1 pháp tuyến | 76,11% | 99,22% |
| F2 | 81,33% | 99,22% |
| F3 | 88,56% | 99,78% |

WassTrans có khoảng cách L1 tới điểm cơ sở lớn hơn trên F1 và F2. F1 khớp với cơ chế tịnh tiến theo thiết kế. Kết quả trên Wine chưa cho phép kết luận tương tự với dịch chuyển tự nhiên.
