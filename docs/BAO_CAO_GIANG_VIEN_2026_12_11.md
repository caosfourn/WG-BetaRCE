# BÁO CÁO TIẾN ĐỘ NGHIÊN CỨU WG-BetaRCE

**Ngày báo cáo 11/12/2026**

**Đề tài — Chứng nhận độ bền của giải thích phản thực thông qua không gian mô hình sinh từ dịch chuyển dữ liệu Wasserstein**

## 1. Tóm tắt

Nghiên cứu xây dựng WG-BetaRCE bằng cách kết hợp bộ chứng nhận xác suất của BetaRCE với các mô hình được tạo từ dữ liệu dịch chuyển trong ngân sách Wasserstein. Mục tiêu là tìm giải thích phản thực duy trì lớp dự đoán mong muốn khi mô hình được huấn luyện lại trên dữ liệu tương lai.

Đến thời điểm báo cáo, hệ thống đã có bộ sinh mô hình, tìm kiếm bằng Growing Spheres, chứng nhận Beta và bộ đánh giá độc lập. Thực nghiệm chính trên Wine cho thấy sampler tịnh tiến WassTrans với hệ số ngân sách κ=16 đạt tiêu chí đã đăng ký trên hai hướng dịch chuyển mô phỏng. Đánh giá bổ sung trên 60 world, mỗi world có 100 mô hình retrain, đạt coverage 99,22–100% tại δ=0,9. Kết quả đi kèm khoảng cách phản thực lớn hơn và thời gian tìm kiếm cao hơn. Trên HELOC, grid hiệu chỉnh chưa cung cấp cấu hình đạt đồng thời yêu cầu coverage và tỷ lệ chứng nhận.

Kết luận hiện tại có phạm vi trên Wine và các cơ chế đã thử. Nghiên cứu đang chuẩn bị đánh giá khả năng chuyển giữa các kiểu thay đổi dữ liệu và mô hình.

## 2. Bài toán và câu hỏi nghiên cứu

Giải thích phản thực cho một đầu vào x là điểm z mà mô hình dự đoán lớp mục tiêu. Ví dụ, trong chấm điểm tín dụng, z mô tả cấu hình đặc trưng dẫn đến quyết định mong muốn. Khi mô hình được cập nhật, quyết định tại z có thể thay đổi.

Nghiên cứu tập trung vào ba câu hỏi.

1. Ensemble sinh từ dịch chuyển dữ liệu mô tả được sự thay đổi của mô hình tương lai tại các điểm phản thực đến mức nào?
2. Độ dịch chuyển dữ liệu lịch sử có giúp hiệu chỉnh ngân sách ensemble và duy trì coverage trên đánh giá độc lập hay không?
3. Mức cải thiện độ bền phải đánh đổi bao nhiêu về khoảng cách phản thực, tỷ lệ tìm được phản thực và chi phí tính toán?

## 3. Cơ sở và kiến trúc phương pháp

### 3.1. Công trình nền tảng

BetaRCE của Stepka và cộng sự dùng ensemble để ước lượng độ bền của CFE trong một không gian mô hình. Công trình Zhao đề xuất mô hình hóa thay đổi thông qua nhiễu dữ liệu trong ngân sách Wasserstein và cập nhật tham số. Dự án tái sử dụng Growing Spheres và công thức chứng nhận của BetaRCE, đồng thời triển khai các sampler dựa trên dịch chuyển dữ liệu. Hai tài liệu được tham chiếu từ [BetaRCE (arXiv)](https://arxiv.org/pdf/2408.04842) và [Zhao et al. (OpenReview)](https://openreview.net/pdf/ab334fc10d53d72e1da40aa17b4ed7924d08a28f.pdf).

### 3.2. Ngân sách dịch chuyển

Trong không gian đặc trưng đã biến đổi của vendor, nhiễu Δ trên n dòng được chuẩn hóa sao cho

**(1/n) Σⱼ ‖Δⱼ‖₂² = b, với b = κ × ε_data.**

Ghép mỗi dòng gốc với dòng dịch chuyển tạo một kế hoạch vận chuyển có chi phí b. Vì vậy W₂² giữa hai phân phối thực nghiệm không vượt b. Với tịnh tiến toàn bộ dữ liệu bằng cùng một vector, W₂² chính xác bằng bình phương độ dài vector. Nhãn được giữ cố định trong các sampler chính.

| Sampler | Cách tạo mô hình |
|---|---|
| Bootstrap | Lấy mẫu lại dữ liệu huấn luyện rồi retrain |
| Seed | Giữ dữ liệu và kiến trúc, thay seed |
| Architecture | Giữ dữ liệu và seed, thay kiến trúc |
| WassFT | Dịch chuyển dữ liệu, fine-tune từ mô hình gốc |
| WassFull | Nhiễu Gaussian đúng ngân sách, retrain từ đầu |
| WassTrans | Tịnh tiến toàn bộ dữ liệu theo một hướng ngẫu nhiên, retrain từ đầu |

WassTrans là biến thể phát triển trong dự án. Cơ chế tịnh tiến của nó khớp với họ F1 được dùng trong đánh giá.

### 3.3. Chứng nhận

Với s trong k mô hình dự đoán lớp mục tiêu tại z, cận dưới được tính bằng

**L(z) = BetaPPF(1 − α, s + 0,5, k − s + 0,5).**

Ứng viên đạt khi mô hình gốc dự đoán lớp mục tiêu và L(z) ≥ δ. Thực nghiệm chính dùng α=0,95, k=32 với δ=0,8 và k=64 với δ=0,9.

### 3.4. Luồng xử lý

1. Chuẩn bị dữ liệu hiện tại T₁ và huấn luyện mô hình gốc M.
2. Ước lượng dịch chuyển lịch sử ε_data từ T₀ và T₁.
3. Dùng κ đã hiệu chỉnh để tạo ensemble chứng nhận.
4. Growing Spheres tìm CFE cơ sở cho từng query.
5. Kiểm tra cận Beta. Nếu chưa đạt, tìm thêm ứng viên quanh CFE cơ sở trong ngân sách tìm kiếm.
6. Chốt CFE và đánh giá trên các model retrain độc lập từ dữ liệu tương lai T₂.
7. Tổng hợp độ bền, tỷ lệ thất bại, chất lượng CFE và chi phí theo world.

Ensemble chứng nhận tham gia tìm kiếm. Ensemble đánh giá chỉ chấm điểm sau khi CFE đã cố định. Nếu tìm kiếm robust thất bại, chỉ số đầu cuối dùng lại CFE cơ sở nếu có, đồng thời đếm riêng các query không có CFE cơ sở.

## 4. Thiết kế thực nghiệm

### 4.1. Mô hình và dữ liệu

Các giai đoạn đầu dùng Diabetes và HELOC. Thực nghiệm controlled drift chính sử dụng Wine và HELOC sau kiểm tra chất lượng mô hình. Wine tương ứng dữ liệu wine_quality trong vendor.

Mạng neural chính gồm ba lớp ẩn, mỗi lớp 128 nút, ReLU, Adam learning rate 0,001, BCE và dropout. Recipe D giới hạn 100 epoch, early stopping patience 5, validation lấy nội bộ từ tập huấn luyện với seed 42. Outer CV gồm ba fold với seed 345.

### 4.2. World và dịch chuyển

Một world xác định dataset, fold, seed, họ dịch chuyển, hướng và độ lớn. T₀ là dữ liệu trước đó, T₁ là dữ liệu hiện tại để huấn luyện M, T₂ là dữ liệu tương lai để retrain model đánh giá.

| Họ | Nội dung |
|---|---|
| F1 | Tịnh tiến theo hướng random hoặc boundary-normal |
| F2 | Lấy mẫu lại có trọng số theo phép nghiêng phân phối |
| F3 | Nhiễu Gaussian có ngân sách bình phương xác định |
| Control Phase B | F1 tại τ=0, T₀=T₁=T₂, giữ nguyên dòng |

Trong F1, độ lớn tương lai được lấy theo quá trình persistent-magnitude với nhiễu log-normal và giới hạn trong khoảng đã hiệu chỉnh. Wine dùng τ=0,0335 cho boundary-normal và τ=0,1669 cho random. Hai hướng có độ lớn khác nhau nên không thể quy toàn bộ chênh lệch kết quả cho hướng.

Guard yêu cầu M có balanced accuracy >0,6 và tỷ lệ dự đoán dương trong [0,05; 0,95] trên held-out trong hệ tọa độ T₁. Các world không qua guard được ghi nhận.

### 4.3. Hiệu chỉnh và đánh giá độc lập

B0 dùng seed 400–401 trên ba fold để chọn κ. B1 dùng seed 410–419, tạo 30 cặp fold/seed mỗi điều kiện. Seed được tách giữa B0 và B1, còn fold dữ liệu được dùng lại.

Rule A chọn κ nhỏ nhất có cận trên một phía 90% của mức giảm coverage so với control ≤3 điểm phần trăm và mức giảm tỷ lệ chứng nhận ≤5 điểm. B1 dùng kiểm định ghép cặp và hiệu chỉnh đa kiểm định theo thiết kế đã chốt. G3 yêu cầu κ nội suy qua các lượt bỏ một fold hiệu chỉnh có tỷ số lớn nhất/nhỏ nhất ≤4.

## 5. Định nghĩa chỉ số

| Chỉ số | Định nghĩa |
|---|---|
| Validity của CFE | Tỷ lệ model đánh giá giữ lớp mục tiêu |
| ER | Trung bình validity trên các CFE thành công |
| Coverage tại δ | Tỷ lệ CFE được chứng nhận có validity thực nghiệm ≥δ |
| Tỷ lệ chứng nhận | Số CFE robust chia số query có CFE cơ sở |
| Validity đầu cuối | Dùng CFE robust nếu có, nếu thiếu dùng CFE cơ sở |
| No-recourse | Query không tìm được CFE cơ sở |
| Proximity L1/L2 | Khoảng cách từ query đến CFE |
| Distance-to-base | L1 từ CFE cơ sở đến CFE robust |
| Plausibility | Khoảng cách trung bình đến 15 điểm huấn luyện gần nhất |
| Sparsity | Số đặc trưng thay đổi |
| ECE-style gap | Chênh lệch tuyệt đối giữa cận chứng nhận và validity, gom theo số phiếu |

ER và coverage là hai đại lượng khác nhau. Coverage 100% tại δ=0,9 yêu cầu mọi CFE đạt ít nhất 90% model đánh giá. ER 100% yêu cầu toàn bộ phiếu đánh giá giữ lớp mục tiêu. Khoảng cách được tính trong không gian đặc trưng đã biến đổi.

## 6. Kết quả nghiên cứu

### 6.1. Tiến độ các giai đoạn

| Giai đoạn | Kết quả cuối |
|---|---|
| Stage 0 | Audit paper và mã nguồn, xác định giao thức và phụ thuộc |
| Stage 1–1.5 | Tái lập được phần lớn thứ tự phương pháp, chưa đạt tái lập số Table 1. Xây dựng harness D với kịch bản tách biệt và kiểm soát rò rỉ model |
| Stage 2 | Triển khai sampler Wasserstein và kiểm tra tính chất. Fine-tuning ở cấu hình đã thử tạo model gần M, full retrain nhạy với ngân sách hơn |
| Stage 2.5 | Wine đạt Tier 2 với WassTrans κ=16. HELOC chưa có điểm Rule A đạt chuẩn |
| Stage 3 | So sánh 60 world Wine F1 với 100 model đánh giá/world, bốn cấu hình, hai δ và 14.400 dòng query × cấu hình |

### 6.2. Wine B1 theo giao thức đã đăng ký

Hoàn tất 150 world gồm control, hai hướng F1, F2 và F3. Tất cả qua guard, base search thành công trên 4.500 lượt query. B1 dùng 25 model tham chiếu/world.

WassTrans κ=16 đạt hai tiêu chí trên bốn điều kiện Wine F1. P-value sau Holm là 0,000160, dưới mức 0,00625 cho phạm vi Wine tại lần đánh giá đầu. Tỷ số G3 là 1,15 và 1,19 cho δ=0,8 và 0,9. Kết luận đạt Tier 2 riêng cho Wine.

| Điều kiện | δ | Coverage (%) | Validity đầu cuối (%) | L1 đến base |
|---|---:|---:|---:|---:|
| F1 boundary-normal | 0,8 | 97,11 | 98,12 | 0,303 |
| F1 boundary-normal | 0,9 | 98,67 | 99,56 | 0,371 |
| F1 random | 0,8 | 99,22 | 99,45 | 1,170 |
| F1 random | 0,9 | 100,00 | 100,00 | 1,431 |
| F2 | 0,9 | 99,00 | 99,72 | 1,242 |
| F3 | 0,9 | 99,78 | 99,92 | 2,383 |

F3 đạt tiêu chí phụ đã đăng ký. F2 được báo cáo mô tả. Hai phép chuyển họ không đóng góp vào kết luận chính.

### 6.3. Đánh giá ghép cặp với 100 model

Stage 3 giữ cố định CFE của B1, mở rộng ensemble đánh giá từ 25 lên 100. Mỗi phương pháp dùng cùng query và cùng model tương lai. Mỗi ô dưới đây có 30 world và 900 CFE. Tất cả các cấu hình chứng nhận đủ query.

| Hướng | Phương pháp tại δ=0,9 | Coverage (%) | ER (%) | L1 đến base |
|---|---|---:|---:|---:|
| Boundary-normal | Bootstrap | 79,33 | 88,93 | 0,238 |
| Boundary-normal | WassFull κ=1 | 69,00 | 80,50 | 0,164 |
| Boundary-normal | WassTrans κ=1 | 69,78 | 83,52 | 0,169 |
| Boundary-normal | WassTrans κ=16 | 99,22 | 99,55 | 0,371 |
| Random | Bootstrap | 70,44 | 82,01 | 0,244 |
| Random | WassFull κ=1 | 80,56 | 86,89 | 0,392 |
| Random | WassTrans κ=1 | 93,89 | 97,47 | 0,450 |
| Random | WassTrans κ=16 | 100,00 | 100,00 | 1,431 |

Tăng κ từ 1 lên 16 giúp coverage tăng 29,44 điểm phần trăm trên boundary-normal, với khoảng tin cậy ghép cặp 95% [26,44; 32,33]. Trên random, mức tăng là 6,11 điểm [2,56; 10,33]. Khoảng cách L1 tăng tương ứng 0,202 và 0,981. Khoảng tin cậy dùng 5.000 lần resample seed trong từng fold. Đây là phân tích bổ sung trên cùng tập CFE. Kết luận B1 vẫn theo giao thức 25 model đã đăng ký.

### 6.4. Calibration và chi phí

Trên random tại δ=0,9, Bootstrap có cận chứng nhận trung bình 93,61% và validity tương lai 82,01%. WassTrans κ=16 có cận trung bình 93,06% và validity 100%. Việc chuyển cận của ensemble sang mô hình tương lai cần bằng chứng về sự phù hợp giữa hai không gian mô hình.

Thời gian tìm CFE robust trung bình trên random là 0,089 giây/query với Bootstrap và 0,229 giây với WassTrans κ=16. Thời gian tạo model lịch sử được ước lượng từ mốc ghi checkpoint, bao gồm ảnh hưởng đọc ghi và lập lịch. Bộ đếm chính xác số lượt đánh giá model đã được kiểm tra ở smoke test.

## 7. Đối chiếu với hai paper

Bảng 6 của BetaRCE trên Wine, neural network, Growing Spheres và δ=0,9 công bố ER 95,9%, 92,6% và 95,4% lần lượt ở Architecture, Bootstrap và Seed. ER 99,55–100% của WassTrans cao hơn về số học, nhưng F1 là giao thức dịch chuyển khác. Chưa thể dùng phép đối chiếu này để kết luận ưu thế trong giao thức của paper.

Bảng 1 của Zhao công bố Proto-Ours đạt validity sau retrain 96% trên Diabetes, 100% trên Adult, 88% trên SBA và 90% trên Credit. Paper không có ô Wine tương ứng. Dự án chưa tái lập các bảng đó do phạm vi mã công bố và dữ liệu hiện có. Proximity L1 trong Zhao đo từ query đến CFE, còn distance-to-base trong các bảng trên đo từ CFE cơ sở đến CFE robust.

## 8. Đóng góp và giới hạn

Đóng góp hiện tại gồm bộ sinh model Wasserstein tích hợp chứng nhận BetaRCE, quy trình hiệu chỉnh trước rồi đánh giá độc lập, và bộ đánh giá ghép cặp 100 retrain/world. Thực nghiệm định lượng được đánh đổi coverage–khoảng cách, đồng thời ghi nhận HELOC chưa đạt chuẩn hiệu chỉnh.

Các giới hạn cần giữ trong kết luận luận văn gồm

* WassTrans khớp cơ chế tịnh tiến F1. Khả năng chuyển sang drift tự nhiên còn cần kiểm tra.
* Kết luận tích cực hiện thuộc Wine. Các world dùng lại dữ liệu và fold nên suy luận gắn với các split và cơ chế mô phỏng này.
* B0 có sáu cặp fold/seed. B1 tách seed nhưng chia sẻ fold dữ liệu.
* Ensemble chứng nhận được tái sử dụng trong tìm kiếm. Sai lệch do lựa chọn ứng viên còn cần đánh giá có hệ thống.
* Validity được đo bằng tập model hữu hạn. ER 100% quan sát được chưa xác lập bảo đảm cho mọi model tương lai.
* Ngân sách Wasserstein áp dụng trong không gian biến đổi. Tính khả thi và quan hệ nhân quả giữa các đặc trưng cần nghiên cứu riêng.
* Sparsity đếm thay đổi khác zero, nên nhiễu liên tục thường làm nhiều đặc trưng cùng thay đổi.
* Thời gian xây ensemble và số lượt gọi model chưa được ghi chi tiết đồng đều ở toàn bộ giai đoạn.

## 9. Tái lập và các sản phẩm

Code vendor được giữ riêng, các thay đổi nằm trong wrapper. Repo có cấu hình, seed, manifest và checkpoint để tiếp tục các tác vụ gián đoạn. Số tham chiếu paper được tách khỏi thuật toán. Các kiểm tra bao gồm công thức Beta, ngân sách dịch chuyển, cohort, mẫu số thất bại và tách biệt model theo vai trò.

| Sản phẩm | Đường dẫn |
|---|---|
| Nhật ký nghiên cứu | [REPORT.md](../REPORT.md) |
| Thiết kế Phase B đã chốt | [Thiết kế v3.1](../results/stage2p5/phase_b_A3_draft_v3_1.md) |
| Báo cáo HELOC B0 | [Kết quả HELOC](../results/stage2p5/phase_b_v3_1/HELOC_B0_review/REPORT.md) |
| Kiểm định Wine B1 | [wine_b1_decision.py](../work/src/wine_b1_decision.py) |
| Bộ chỉ số chung | [stage3_metrics.py](../work/src/stage3_metrics.py) |
| So sánh 60 world | [stage3_wine_f1.py](../work/src/stage3_wine_f1.py) |
| Audit và đối chiếu κ | [stage3_wine_contrast.py](../work/src/stage3_wine_contrast.py) |
| Hình và bảng calibration | [stage3_wine_figures.py](../work/src/stage3_wine_figures.py) |

Trong môi trường conda betarce, từ thư mục repo, ba lệnh sau đọc cache để tái tạo kết quả chính.

    python -B work/src/wine_b1_decision.py
    python -B work/src/stage3_wine_contrast.py
    python -B work/src/stage3_wine_figures.py

Makefile cung cấp entry point theo stage. Tái tạo toàn bộ từ đầu bao gồm các tác vụ huấn luyện dài.

## 10. Kế hoạch tiếp theo

Stage 4 ưu tiên kiểm tra calibration khi chứng nhận và đánh giá dùng cùng sampler nhưng hai tập model độc lập. Sau đó xây ma trận chuyển giữa Bootstrap, Seed, Architecture và các sampler Wasserstein, cùng phép kiểm tra sai lệch do dùng ensemble trong vòng tìm kiếm.

Khi có dữ liệu timestamp phù hợp, thí nghiệm theo cửa sổ thời gian sẽ kiểm tra hiệu chỉnh từ lịch sử trên dữ liệu tương lai thực. Guided optimizer V2/V3 là phần mở rộng có điều kiện sau đánh giá V1.

Kết luận hiện tại là WG-BetaRCE với WassTrans được hiệu chỉnh đạt độ bền thực nghiệm cao trên Wine dưới dịch chuyển tịnh tiến có kiểm soát, với chi phí khoảng cách phản thực tăng. Kết quả HELOC và giới hạn chuyển cơ chế cho thấy sự phù hợp của model space cần được kiểm chứng cho từng bối cảnh.
