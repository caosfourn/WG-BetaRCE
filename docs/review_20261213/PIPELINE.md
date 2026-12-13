# Bước 3 · Pipeline chính của WG-BetaRCE

Chốt ngày 13/12/2026 cho workspace đầy đủ trên main. Đây là mô tả vận hành, không thay đổi giao thức nghiên cứu. Các đường dẫn dưới đây tính từ gốc repo. Tên Python không ghi thư mục nằm trong `work/src/`, launcher nằm trong `work/`, YAML nằm trong `work/configs/`.

## Điểm vào thống nhất

- `work/cli/wine.ps1` tiếp nhận progress (mặc định), verify (đối chiếu chỉ đọc), regression, smoke, matched, check, run và report. Verify chạy work/src/evaluation/verify_wine.py. Các mode còn lại gọi các bước bên dưới.
- `work/cli/temporal.ps1` tiếp nhận status (mặc định), audit, prepare và smoke.
- Đồ thị CSV trong báo cáo kiểm kê là ảnh chụp trước khi tái cấu trúc và chỉ lưu cục bộ.

## Hai luồng có thể chạy độc lập

**Chuẩn đánh giá hiện tại** là Wine F1 trên các CFE đã khóa của Wine B1. Điểm vào chạy hàng loạt là `stage3_wine_f1.ps1`. **Hướng phát triển hiện tại** là kiểm tra dữ liệu theo thời gian qua `temporal_prepare.ps1`. Luồng này dùng lại mã huấn luyện, không cần sinh lại kết quả Wine. Chưa có thực nghiệm chứng nhận đầy đủ trên dữ liệu thời gian.

~~~mermaid
flowchart TD
    B0[Wine B0 và rules.csv] --> B1[Wine B1 · tìm và cố định CFE]
    B1 --> R[Đối chiếu chỉ số trên 25 mô hình]
    R --> S[Smoke · 1 world, 100 mô hình]
    S --> M[Matched · đối chiếu 8 cấu hình]
    M --> W[Wine F1 · 60 world]
    B1 --> W
    W --> T[Bảng ghép cặp, đối chiếu và hình]
    L[Lending Club] --> A[Audit cohort]
    A --> P[Chuẩn bị dữ liệu]
    D[SBA] --> P
    P --> C[Thống kê SBA]
    P --> N[Smoke NN Lending Club 2012 và 2013]
~~~

Mũi tên biểu thị thứ tự hoặc phụ thuộc dữ liệu. Các script độc lập do người dùng hoặc Makefile gọi. Xem đồ thị gọi mã trong dependencies.csv để phân biệt import, gọi hàm và tham chiếu tên file.

## Luồng chuẩn khi có cache Wine B1

| Thứ tự | Điểm vào | Đầu vào, điều kiện và đầu ra |
|---|---|---|
| 0 | Kiểm tra dữ liệu cha | Cần Wine, vendor, mã đúng hash, manifest, checkpoint và CFE trong `results/stage2p5/phase_b_v3_1/Wine_B1/`. Thiếu thì khôi phục bản lưu tương ứng trước. |
| 1 | `work/tests/test_stage3_metrics.py` → `run_stage3.py` | Kiểm tra chỉ số và tách vai trò. Script thứ hai đối chiếu 150 world B1 với 25 mô hình đánh giá, ghi `results/stage3/wine_b1_regression/world_metrics.csv`. Đây chỉ là bước hồi quy. |
| 2 | `stage3_smoke.ps1 -Mode run` → `stage3_smoke.py full` | `stage3_smoke.yaml`. Phát lại 2 truy vấn, kiểm phiếu, dùng 25 mô hình cũ và bổ sung tối đa 75 mô hình đánh giá. Cần `smoke/<hash>/full.json`. |
| 3 | `stage3_matched.py` | Ghép đúng manifest của world smoke, chấm lại các CFE cố định. Ghi summary, queries, calibration và manifest trong `matched_wine_world/`. |
| 4 | `stage3_wine_f1.ps1 -Mode check` | Xác minh 60 đầu vào và so 8 dòng chỉ số với world mẫu. Có ghi spec và dữ liệu trung gian. Chỉ dùng progress để đọc trạng thái. |
| 5 | `stage3_wine_f1.ps1 -Mode run` → `stage3_wine_f1.py` | `stage3_wine_f1.yaml`. Gọi logic matched, bỏ qua world đã hoàn tất sau kiểm tra đầu vào. Ghi `wine_f1/<key>/worlds.csv` và `paired_summary.csv`. |
| 6 | `stage3_wine_contrast.py` → `stage3_wine_figures.py` | Đối chiếu Trans 16 với Trans 1, ghi `trans16_minus_trans1.csv` và `report/` gồm CSV, PNG và manifest. Hai script cùng đọc kết quả bước 5. |

Các đường dẫn kết quả từ bước 2 tính từ `results/stage3/`. Makefile target `stage3` gọi các bước Python 1–3, 5–6, bỏ qua check riêng và khóa PowerShell. Không chạy đồng thời hai cách. Không dùng target đó để tạo B1 từ repo trống.

### Mô hình, chứng nhận và đánh giá

Wine B1 dùng `phase_b_w1.py`, `phase_b_w1.yaml`, `phase_a_v3.py` và `stage2p5.py`. Thiết kế, hash quy tắc Wine B0 và một số tham số nằm trực tiếp trong Python. Các tệp PREREG và rules.csv trong results là đầu vào có kiểm hash. Các script review B0 cần giữ cùng mã tạo world.

Tại B1, với mô hình hiện tại M, Growing Spheres tạo CFE cơ sở. Tập chứng nhận bỏ phiếu cho lớp đích. Với s phiếu thuận trong k, chấp nhận khi phân vị 0,05 của Beta(s+0,5, k−s+0,5) ≥ δ. Các cặp (k,δ) là (32,0,8) và (64,0,9). So sánh Bootstrap, WassFull κ=1, WassTrans κ=1 và 16. WassFull nhiễu riêng từng hàng, WassTrans dịch chung một vector. Không có guide trong phép đánh giá này.

Stage 3 giữ nguyên CFE B1 khi mở rộng đánh giá. Ba fold × mười seed 410–419 × hai hướng random và boundary_normal tạo 60 world. Mỗi world có 100 mô hình đánh giá. ER và coverage tính trên CFE đã chứng nhận. End-to-end dùng CFE cơ sở khi tìm robust thất bại, loại và đếm riêng truy vấn thiếu base. So sánh ghép cặp theo world trong từng hướng và δ. Không coi các cặp CFE–mô hình là mẫu độc lập.

## Luồng thời gian

| Thứ tự | Điểm vào | Phạm vi |
|---|---|---|
| 1 | `audit_lending_temporal.ps1` → `audit_lending_temporal.py` | Quét accepted CSV, tạo thư mục audit, lending_cohorts.csv và lending_manifest.json. Không cần quét lại khi đầu vào không đổi. |
| 2 | `temporal_prepare.ps1 -Mode prepare` → `prepare_temporal.py` | Khoản vay 36 tháng, 2011–2014, 11 biến số. Dừng nếu có trạng thái ngoài Fully Paid và Charged Off. Đọc thêm SBA để kiểm tra năm tài khóa và xuất sba_cohorts.csv. |
| 3 | `temporal_prepare.ps1 -Mode smoke` → `temporal_smoke.py` | Đọc prepared_v1/latest.txt, done.json và lending_compact.csv. Tối đa 2.000 dòng mỗi năm. M dùng 2012, ba mô hình tham chiếu dùng 2013. Fit imputer và scaler trên phần train 2012. Ghi smoke/<hash>/result.json. |

Tham số temporal nằm trong hai script Python. Kiểm tra latest.txt trỏ đúng thư mục vừa chuẩn bị, nhất là khi prepare báo Already complete vì nhánh đó trả về trước khi cập nhật con trỏ. Khóa cache prepare phụ thuộc commit, mã và metadata Lending Club, chưa bao gồm dấu vân tay SBA. Nếu đổi SBA, không coi thống kê cũ là kết quả mới. Smoke chỉ đo thời gian, balanced accuracy, tỷ lệ dương và bất đồng trên tập giữ lại 2012. Chưa kiểm chứng thời điểm nhãn sẵn có cho triển khai thực tế.

## Các điểm vào phục vụ tái lập riêng

| Make target | Script | Cấu hình chính |
|---|---|---|
| stage1 | run_stage1.py | stage1.yaml, smoke.yaml, targets/stage1.json cho so sánh |
| stage1p5 | run_stage1p5.py | Kế thừa Stage 1 và quy tắc D trong mã |
| stage2 | run_stage2.py | stage2.yaml |
| stage2p5 | run_stage2p5.py | stage2p5.yaml, không thay thế chuỗi launcher Phase A/B |

Các target này phục vụ nghiên cứu lịch sử. Không cần chạy tuần tự mỗi lần mở dự án. Không chuyển tệp chỉ vì tên có hậu tố cũ. Ví dụ Stage 3 đọc trực tiếp phase_b_w1.py và tham chiếu khóa cũ để dùng lại một số world đã xác minh.
