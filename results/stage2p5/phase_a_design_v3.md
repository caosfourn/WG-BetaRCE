# Phase A — bản thiết kế A2 chờ duyệt

Soạn sau Phase 0b, confirmation và timing profile, trước dữ liệu đánh giá Phase A. Đơn vị phân tích là world; suy luận có điều kiện trên Wine, HELOC và ba split đã khảo sát.

## Ma trận chính và đối chứng

| Dataset | F1 boundary_normal, τ₀ | F1 random, τ₀ | Control | World ban đầu |
|---|---|---|---|---:|
| Wine | 0.0226, 0.0335, 0.0502 | 0.1090, 0.1669 | F1(0) | 180 |
| HELOC | 0.1059, 0.1344, 0.1846 | 0.9863 | F1(0) | 150 |

Một control dùng chung cho các hướng/mức trong mỗi (dataset, fold, seed). Thay control một-đổi-một giữ nguyên sáu world Wine và năm world HELOC mỗi block. Ba fold × mười seed 352–361 tạo 330 world, tối đa 30 cặp mỗi tương phản. Hai setting dùng chung world.

Control đi qua generator dịch chuyển F1 với τ₀=τ₁=0 (bỏ qua phép clip vào lưới dương). T1=T0 theo từng ID hàng, mỗi ID xuất hiện một lần; T2=T1, giữ nhãn. Không loại các ID khác nhau chỉ vì có cùng giá trị feature. Vector hướng nhân 0 nên một control đủ cho cả hai hướng. Dùng đúng cùng phép biến đổi fit trên outer-train, recipe M, internal split, bootstrap pool, reference recipe, guard và quy tắc cohort như mọi F1. Bootstrap **bên trong pool** vẫn thực hiện. F0-same cũ cũng retrain trên T1 cố định nhưng đã resample có hoàn lại khi tạo T1 từ T0, làm thay đổi support trước khi train M. Các τ đã chọn bằng floor calibration lịch sử được giữ nguyên; floor đánh giá được tính mới từ F1(0).

Với world dương, τ₁=clip(τ₀ exp(Z), L, U), Z~N(0,0.5²); L,U là hai đầu lưới giữ lại của chính dataset/hướng. Hướng tương lai theo generator F1. HELOC random có L=U nên clip suy biến. Cohort oracle phụ dùng seed 352, τ₁=τ₀, tái dùng T1/candidate và init reference ghép cặp. Tách oracle khỏi kiểm định chính.

## Sinh và chấm CFE

Dùng 30 ID outer-test định trước, giống nhau trong cặp, đưa về frame T1 của từng world trước GS. Guard trên toàn bộ held-out T1: BA>0.6 và tỷ lệ dương trong [0.05,0.95]. M train trên T1; 100 Bootstrap model lấy mẫu độc lập từ internal train, validation cố định. Một hoán vị pool cho k=32 ở δ=0.8, k=64 ở δ=0.9. Một base GS/query và một robust CFE/query/setting; M phải cho lớp đích và Jeffreys lower quantile 0.05 ≥ δ. Kiểm tra ID và tuple độc lập giữa M, cert và 25 reference full retrain trên T2. Giữ T2/reference ngoài search.

Mỗi world ghi số query, base thành công, CFE được chứng nhận, guard, lỗi search, chi phí và số vote. V là trung bình validity trên certified CFEs. Cov là tỷ lệ trong số đó đạt ≥20/25 hoặc ≥23/25 vote tùy δ. CertRate = số query có certified CFE / số query có base CFE. Khi base thành công nhưng không có certificate, CertRate=0 và Cov/V thiếu. Nếu mẫu số bằng 0 thì đại lượng tương ứng thiếu. Báo no-recourse và end-to-end validity với fallback base.

## Hai họ tương phản và cách diễn giải

Trong từng (dataset, direction, τ₀, δ), ghép F1 dương với F1(0) trong cùng (fold,seed). Tính drop = control − shifted trước khi lấy trung bình các cặp hợp lệ với trọng số bằng nhau. Báo số cặp dự kiến, số qua guard và số có mẫu số dương. Với Cov thiếu, bổ sung biên nhạy cảm bằng cách cho từng giá trị thiếu chạy từ 0 đến 1.

- **Chính:** 18 tương phản Cov, H0: mean drop ≤0.03. Cần **ít nhất 15 cặp** có Cov xác định cho từng tương phản, kể cả khi mở rộng. Thiếu cặp: giữ vị trí trong Holm với p=1 và ghi “thiếu cặp”.
- **Phụ:** cùng 18 tương phản, cùng block, chiều trừ và bootstrap, đổi outcome sang CertRate. H0: mean drop ≤0. Dùng Holm riêng và tối thiểu 15 cặp có CertRate xác định; báo mọi ước lượng mô tả còn tính được. Họ phụ không quyết định G1′. Cách này phát hiện giảm khả năng tìm được CFE dù coverage trên số ít CFE còn lại vẫn cao.
- Bootstrap 50.000 lần, seed 20261205. Trong từng fold, resample các seed/block, mang theo mọi mức, delta và control chung; giữ nguyên missingness, tính trên complete pairs. Báo số bootstrap hợp lệ. Dùng bootstrap một phía định tâm tại biên H0, +1 cho tử và mẫu p-value, Holm trong từng họ. Báo giới hạn dưới bằng đảo kiểm định tương ứng. Nếu phân phối bootstrap suy biến hoặc không xác định, chỉ báo mô tả và đánh dấu suy luận không đủ.
- **Mọi bảng kết quả tương phản**, kể cả bảng phụ, oracle và bảng tổng hợp, tách dòng theo hướng và đặt cạnh G1′ các cột Cov, V, giới hạn trên 95% của chúng và cờ vi phạm tuyệt đối theo A1: upper95(Cov)<0.95 **hoặc** upper95(V)<δ. Tính các giới hạn này từ bootstrap world của điều kiện shifted. Cờ tuyệt đối là chỉ báo phụ, báo cả “không xác định” nếu thiếu dữ liệu. Chỉ ghi **“degradation relative to control”** khi tương phản chính đạt và chưa có bằng chứng vi phạm tuyệt đối; khi cả hai xảy ra ghi “degradation relative to control + absolute undercoverage”. Nếu chỉ boundary_normal đạt, diễn giải là **worst-case-direction vulnerability** theo hướng stress đã khảo sát; kết luận về random dùng riêng các tương phản random.

## Nhãn world và hình

Đo W_h = mean trên 25 references và toàn bộ held-out T1 của chỉ báo nhãn khác M. Lưu W_h, probability-MAE, control ID và excess_h_pp = 100 × [W_h(world) − W_h(control cùng block)] cho từng world, kể cả control (0). Guard fail vẫn giữ nhãn hoặc lý do thiếu. Vẽ mỗi cặp một điểm (excess_h_pp, 100 × Cov drop), panel dataset × direction × δ, màu theo τ₀, đường ngang 3 pp và dọc 0. Báo số điểm thiếu do guard/Cov. Hình mô tả, không tái chọn magnitude hoặc dùng reference để chứng nhận.

Lưu τ₁ trước/sau clip và cờ chạm dưới/trên. Trong từng dataset × hướng × τ₀, báo số và tỷ lệ chạm mỗi biên và ít nhất một biên trên **mọi draw primary**, gồm cả world fail guard. Với L=U, báo bucket “trùng hai biên” và tỷ lệ chạm bất kỳ 100%; không đếm hai lần. Control/oracle ghi N/A.

## INCONCLUSIVE, extension và độ nhạy thống kê

Hai lần xem tối đa. Chia ngân sách FWER một phía 0.05 thành 0.025 cho mỗi lần xem, Holm trên 18 p-value tại mỗi lần (tương tự cho họ phụ). Quy tắc này tính đến việc mở rộng sau khi xem dữ liệu. Cờ tuyệt đối tiếp tục dùng giới hạn 95% như đã nêu.

1. **G1′ đạt** nếu mỗi dataset có ít nhất một tương phản chính đủ cặp và vượt biên 0.03 sau điều chỉnh. Hai dataset có thể đạt ở hai hướng khác nhau; ghi rõ hướng làm bằng chứng.
2. **PIVOT-NEG** nếu có ít nhất một dataset mà *tất cả* tương phản chính đều đủ cặp, ước lượng được, và các giới hạn **trên** đồng thời của drop đều ≤0.03. Dùng giới hạn bootstrap một phía Bonferroni ở mức 1−0.025/18 cho mỗi tương phản tại mỗi lần xem. Điều này loại được hiệu ứng cần thiết để đạt ở cả hai dataset.
3. **INCONCLUSIVE** trong các trường hợp còn lại. Sau lần đầu, dùng extension **357–366**: 357–361 đã thuộc mẫu đầu và chỉ đọc lại đúng một lần; chỉ **362–366** là seed mới. Bổ sung trọn ma trận 165 world, rồi phân tích gộp 352–366, tối đa 45 cặp/điều kiện. Nếu lần cuối vẫn inconclusive, dừng với chính nhãn đó. Phase B chỉ được xét sau G1′ và phê duyệt riêng.

Profile hiện có chỉ lưu thời gian và thành công search cho hai query/dataset ở một fold; thiếu reference votes, Cov và nhiều world độc lập để ước lượng SD giữa world. **SD thực nghiệm và power thực nghiệm từ profile: không ước lượng được.** Tính MDE minh họa có điều kiện: giả sử SD(Cov) mỗi nhánh = 0.10, tương quan control–shifted cùng block = 0.5, suy ra SD(drop)=0.10. Với 80% power, xấp xỉ chuẩn bảo thủ theo bước Holm đầu tiên, khoảng vượt biên cần thiết = [z(1−0.025/18)+z(0.8)] × SD(drop)/√n ≈ 3.83 × SD(drop)/√n. Mean drop tối thiểu xấp xỉ **12.9, 10.0, 8.7 pp** tại n=15,30,45, gồm cả biên 3 pp. Nếu SD(drop) gấp đôi, phần vượt biên gấp đôi. Đây là power từng tương phản với cặp độc lập có điều kiện theo fold; power G1′ trên hai dataset còn phụ thuộc tương quan, guard và mẫu số. Báo SD thực tế của từng nhánh và drop tại các lần xem định trước.

## Dự toán và danh mục thay đổi cho A2

Profile đo 2.0083 s/model Wine, 0.1605 s/model HELOC; (base, k32, k64) s/query tương ứng (0.0031, 0.0252, 0.0564) và (0.0046, 0.0399, 0.1072). 126 model/world, 30 query, sáu worker cho **~2.30 giờ** phần chính, **~3.45 giờ** cộng dồn nếu mở rộng. Với timing model cũ 4.7/1.1 s, tương ứng ~5.94/~8.91 giờ. Giữ 10 seed theo gate 18 giờ; I/O, direction model, oracle, chấm reference, suy luận và cost của search fail là overhead chưa đo đầy đủ. Kiểm tra gate cả overhead trước thực thi. Thứ tự giảm của A1: query 30→15, PC1 đã bỏ, rồi mới giảm seed bằng quyết định có ghi nhận.

| Nguồn | Thay đổi cần ghi khi duyệt A2 |
|---|---|
| A1, control/mapping | Chained F0 của A1 và F0-same resampled T1 trong draft trước chuyển sang F1(0) giữ nguyên ID T0. Guard/query sang T1-frame. Floor family-specific và target excess 3/6/10 pp chọn sau calibration; 6/6 guard và ±2 pp dùng cho xác nhận F1. Diabetes→Wine là thực thi fallback của A1. |
| A1, family/regime | Phase A chính chỉ dùng F1 random/boundary_normal đã xác nhận, bỏ PC1; F2 là control mô tả ngoài verdict. F3 mở rộng trong calibration; Wine-only mô tả. Persistent F1 chính σ=0.5 thay regime iid chính/persistent tùy chọn σ=0.25 của A1; cùng độ lớn là oracle phụ một seed. |
| A1.2, G1′ | Thay hai cell bất kỳ trong F1/F2 bằng ít nhất một tương phản F1 đạt ở **mỗi dataset**. Ghép theo fold/seed, ≥15 cặp, 18 kiểm định, hai lần xem với alpha spending, quy tắc futility và INCONCLUSIVE thay “không đạt → PIVOT-NEG”. Giữ biên 3 pp và tổng FWER 0.05. Thêm certification-rate, diễn giải tuyệt đối song song và chẩn đoán theo hướng/clip. |
| A1.6, seeds và folds | Mapping gốc seed 345, Phase 0b bổ sung 346 và confirmation 350–351. Thay eval 345–349 bằng 352–361, có điều kiện mở đến 366. Dùng lưới cố định chọn từ cả ba fold thay leave-evaluation-fold-out. Cùng fold nhưng seed đánh giá mới; phạm vi suy luận có điều kiện theo split. |
| Liên hệ Phase B trong draft A2 | G2 hai hướng F1 trên cả hai dataset ở các mức đã giữ; F3 Wine mô tả riêng. Draft thêm WassBoot bên cạnh WassFull, constant-epsilon và inflate-delta. G3 dùng κ nội suy như A1. Điều kiện B xác định trước kết quả A. |

Baseline PREREG đang có SHA-256 `3ed2a0e9c6d1abf28d04f583919caf52f20c15b4f4a471e300f7e34e9e8e584e`. Sau khi duyệt, ghi hash bản thiết kế được duyệt trong A2 có ngày, tính SHA-256 toàn bộ PREREG sau append và ghi hash đó vào mọi manifest mới trước khi chạy. Bản này đang chờ duyệt.
