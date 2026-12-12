# Ma trận đề xuất sau xác nhận Phase 0b

Ngày 05/12/2026. Quyết định thiết kế sau khi xem kết quả calibration, trước dữ liệu Phase A. Hồ sơ này chờ bước đo thời gian và phê duyệt amendment.

| Dataset | F1 boundary-normal theo mục tiêu 3/6/10 pp | F1 random đạt chuẩn | Control |
|---|---|---|---|
| Wine | 0.0226 / 0.0335 / 0.0502 | 0.1090 (3), 0.1669 (6) | F0-same |
| HELOC | 0.1059 / 0.1344 / 0.1846 | 0.9863 (10) | F0-same |

Giữ mọi mức đạt quy tắc xác nhận. So sánh giữa dataset tại cùng mục tiêu dùng boundary-normal. Random chỉ so sánh với control tương ứng trên chính dataset. Wine F3 ε=0.16 dùng cho mô tả riêng. F2 là đối chứng covariate theo draft A2.

G1′ xét toàn bộ điều kiện F1 đã giữ ở cả hai delta, Holm chung; cần ít nhất hai điều kiện đạt ở hai cell (dataset,F1) khác nhau. Trừ coverage theo cặp fold/seed với control F0-same có reference retrain trên T1 của chính control. Dùng tập world đánh giá tách khỏi calibration theo rotation. Một seed từng dùng để hiệu chỉnh ở cùng fold phải được thay bằng seed đánh giá mới hoặc chứng minh rotation chỉ dùng các fold calibration khác. Vì lưới hiện chọn từ cả ba fold, đề xuất tách cohort ngoài mẫu mới cho kiểm định xác nhận; dùng lại ba fold chỉ cho backtest có điều kiện trên các split đã hiệu chỉnh.

G2 yêu cầu cả hai hướng F1 đạt trên cả hai dataset. Với mỗi hướng, lấy trung bình đều các mức được giữ trên từng dataset, rồi áp điều kiện V và distance-to-base của G2 ở từng delta đã công bố. Đây là kiểm định theo hướng. Kết quả cùng cường độ giữa dataset được trình bày riêng cho boundary-normal. F3 trên Wine không thay cho điều kiện hai dataset. G3 và WassFull-const theo draft V3.

Chế độ chính dùng tau1=tau0*exp(N(0,0.5²)), clip theo khoảng tau đã đạt của từng hướng/dataset. **HELOC random chỉ có một tau**, nên clip suy biến thành tau1=tau0. Phải ghi trường hợp này khi diễn giải history và báo riêng khi so với constant-epsilon. Oracle một seed dùng lại M, search và pool khi T1 trùng, chỉ cần reference T2 mới nếu T2 khác.

Primary có 90 world Wine và 75 HELOC (3 fold × 5 replicate). Với 126 model/world, 4.7 và 1.1 giây/model, phần model quy đổi 6 worker là 2.95 giờ. Cần đo riêng base GS và robust GS theo k=32/64 trên hai dataset. Launcher profile dùng fold calibration, hai query và các checkpoint riêng. Dự toán tổng là ngoại suy; cộng overhead, oracle và thời gian direction model trước khi quyết định gate 18 giờ. Nếu vượt, giảm 30 xuống 15 query, PC1 đã bỏ, sau đó mới giảm số replicate. Chỉ sau G1′ mới xét Phase B.
