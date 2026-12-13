# WG-BetaRCE

WG-BetaRCE nghiên cứu khả năng một giải thích phản thực (CFE) vẫn đạt lớp đích khi mô hình được huấn luyện lại sau thay đổi dữ liệu. Dự án kết hợp Growing Spheres, chứng nhận Jeffreys–Beta và lấy mẫu mô hình bằng dịch chuyển dữ liệu theo ngân sách Wasserstein.

## Bắt đầu từ gốc repo

Hai launcher mặc định chỉ đọc trạng thái. Để đối chiếu kết quả Wine với dữ liệu đã lưu, dùng thêm chế độ verify. Chế độ này cần đủ cache Wine B1 và Stage 3.

~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\work\cli\wine.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\work\cli\temporal.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\work\cli\wine.ps1 -Mode verify
~~~

- [Pipeline và cấu hình](docs/review_20261213/PIPELINE.md) · [Cấu trúc mã nguồn](docs/review_20261213/STRUCTURE.md) · [Công cụ lưu trữ](_archive/README.md)
- Các launcher cũ vẫn phục vụ hai điểm vào trên. Không chạy hai tác vụ ghi trên cùng cache. Chế độ check có thể ghi file trung gian.
- Nhánh algorithm-only chỉ chứa nguồn và tài liệu kỹ thuật. Cần cung cấp dữ liệu và cache riêng. Với bản clone mới, chạy các bước môi trường trước.

## Chọn tác vụ

| Tôi muốn | Bắt đầu ở đâu |
|---|---|
| Xem kết quả Wine có sẵn | Chạy lệnh progress rồi mở paired_summary.csv của đúng phiên bản |
| Chuẩn bị Lending Club và kiểm tra SBA | Xem phần Dữ liệu thời gian |
| Tái đánh giá CFE đã tạo ở Wine B1 | Xem phần Đánh giá Wine F1 |
| Tra cứu quy trình và các stage cũ | Xem `docs/review_20261213/PIPELINE.md` |

## Môi trường

Các lệnh sau chạy từ gốc repo trong PowerShell với workspace nghiên cứu đầy đủ. Bản chỉ có mã nguồn cần bổ sung dữ liệu và hiện vật nghiên cứu tương ứng. Git submodule cung cấp mã gốc BetaRCE và Zhao. Chỉ khởi tạo submodule trên bản clone mới nếu còn thiếu.

~~~powershell
git submodule update --init --recursive
~~~

Dùng môi trường betarce hiện có. Phiên bản tham chiếu là Python 3.10.22 cùng các gói trong requirements.txt. Launcher hiện tìm Python tại đường dẫn Miniconda bên dưới. Không cần cài lại nếu đã có môi trường.

~~~powershell
conda activate betarce
python --version
Test-Path "$env:USERPROFILE\miniconda3\envs\betarce\python.exe"
python -B -m unittest discover -s work/tests
~~~

Nếu Test-Path trả về False, kiểm tra đường dẫn môi trường trước khi dùng launcher. Giữ nguyên work/deps/stage2 nếu đang dùng POT cục bộ.

## Xem tiến độ Wine F1

~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\work\cli\wine.ps1 -Mode progress
~~~

Khi thấy `60/60 worlds; aggregate=True`, có thể đọc bảng tổng hợp ngay. Để liệt kê các phiên bản đã có bảng tổng hợp, dùng lệnh sau.

~~~powershell
Get-ChildItem .\results\stage3\wine_f1\*\paired_summary.csv
~~~

Không cộng số world qua nhiều thư mục hash. Đối chiếu spec.json của từng phiên bản. Trong thư mục được chọn, worlds.csv lưu chỉ số theo world, paired_summary.csv lưu so sánh với Bootstrap, trans16_minus_trans1.csv đối chiếu hai mức dịch chuyển và report/ chứa bảng hiệu chuẩn cùng hình.

## Dữ liệu thời gian

Chuẩn bị hai tệp cục bộ theo đúng tên hiện tại.

- `data/lending_club/accepted_2007_to_2018Q4.csv` từ Lending Club.
- `data/sba/breast_cancer.csv` là tệp khoản vay SBA có ApprovalDate, ApprovalFY và Default. Không thay bằng bộ dữ liệu ung thư vú.

Chạy audit lần đầu hoặc khi thay dữ liệu Lending Club. Nếu đã có lending_manifest.json và lending_cohorts.csv cho cùng đầu vào, bắt đầu từ prepare.

~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\work\cli\temporal.ps1 -Mode audit
~~~

Tạo dữ liệu gọn và thống kê SBA. Kiểm tra đường dẫn trả về khớp với latest.txt và có done.json trước khi chạy smoke.

~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\work\cli\temporal.ps1 -Mode prepare
Get-Content .\results\temporal_audit\prepared_v1\latest.txt
~~~

~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\work\cli\temporal.ps1 -Mode smoke
~~~

Smoke huấn luyện một mô hình Lending Club trên năm 2012 và ba mô hình tham chiếu trên năm 2013. Đọc smoke/<hash>/result.json dưới thư mục mà latest.txt chỉ tới. Các chỉ số phản ánh thời gian và thay đổi dự đoán trong mẫu thử. SBA mới được thống kê theo năm. Chưa có kết quả chứng nhận CFE trên hai bộ dữ liệu thời gian.

## Đánh giá Wine F1

Chỉ thực hiện khi cần tái đánh giá và đã có đầy đủ cache Wine B1. Các lệnh sau có thể huấn luyện thêm mô hình hoặc ghi lại bảng kết quả. Chạy từng dòng, dừng khi có lỗi. Không chạy chung với make stage3.

~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\work\cli\wine.ps1 -Mode regression
powershell -NoProfile -ExecutionPolicy Bypass -File .\work\cli\wine.ps1 -Mode smoke
powershell -NoProfile -ExecutionPolicy Bypass -File .\work\cli\wine.ps1 -Mode matched
powershell -NoProfile -ExecutionPolicy Bypass -File .\work\cli\wine.ps1 -Mode check
~~~

Sau khi check xác nhận 60 đầu vào và 8 dòng đối chiếu, chạy đánh giá hàng loạt. Có thể chạy lại lệnh run để tiếp tục cùng cấu hình sau gián đoạn.

~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\work\cli\wine.ps1 -Mode run
~~~

Khi đã đủ 60 world và có bảng tổng hợp, tạo bảng đối chiếu và hình nếu cần.

~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\work\cli\wine.ps1 -Mode report
~~~

Các YAML chính là work/configs/stage3_smoke.yaml và work/configs/stage3_wine_f1.yaml. Phép đánh giá giữ nguyên CFE của Wine B1 và sử dụng 100 mô hình đánh giá mỗi world. Coverage đo tỷ lệ CFE được chứng nhận có độ hợp lệ thực nghiệm đạt δ. Đọc cùng tỷ lệ chứng nhận, tỷ lệ thất bại, độ hợp lệ khi quay về CFE cơ sở và khoảng cách L1. Kết quả dịch chuyển có kiểm soát trên Wine không đủ để kết luận hiệu quả trên dữ liệu thời gian thực.


## Upstream References

- Stepka et al., *BetaRCE: Probabilistic Certification of Counterfactual Explanations* ([arXiv:2408.04842](https://arxiv.org/pdf/2408.04842), pinned at `istepka/betarce@f1e1b98`)
- Zhao et al., *Probabilistic Framework for Robustness of Counterfactual Explanations Under Data Shifts* ([OpenReview](https://openreview.net/pdf/ab334fc10d53d72e1da40aa17b4ed7924d08a28f.pdf), pinned at `zhaoxuan00707/robustness_ce@2e0516e`)
