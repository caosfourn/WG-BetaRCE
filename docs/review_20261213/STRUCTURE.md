# Bước 4 · Cấu trúc và lộ trình

Đã áp dụng hai CLI, work/tests, bộ đối chiếu evaluation/verify_wine.py và lưu trữ 42 file. Các thư mục core, controlled, temporal là hướng tách module sau này. Hiện giữ nguyên các module nghiệp vụ có ràng buộc đường dẫn và hash. Các test gắn với runner lịch sử vẫn ở work/src. Công cụ trình chiếu chỉ lưu cục bộ. Giữ nguyên mọi đường dẫn dữ liệu, vendor, cache, checkpoint, manifest và kết quả. Ưu tiên thu gọn giao diện chạy trước khi tổ chức lại các module.

~~~text
WG_BetaRCE/
├── README.md
├── Makefile
├── requirements.txt
├── docs/                    # hướng dẫn, audit, thiết kế, báo cáo
├── work/
│   ├── cli/                 # điểm vào PowerShell theo nghiệp vụ
│   │   ├── wine.ps1         # progress, verify, regression, smoke, matched, check, run, report
│   │   └── temporal.ps1     # status, audit, prepare, smoke
│   ├── configs/             # giữ nguyên tên và byte của YAML đã khóa
│   ├── src/                 # giữ các module đã khóa tại chỗ
│   │   ├── core/            # API mới bọc model, sampler, GS và certifier
│   │   ├── evaluation/      # chỉ số, kiểm tra vai trò, phân tích ghép cặp
│   │   ├── controlled/      # điều phối Wine, không sao chép thuật toán
│   │   └── temporal/        # đọc dữ liệu, cohort, smoke
│   ├── tests/               # test đơn vị và fixture
│   └── deps/                # thư viện cục bộ, giữ nguyên
├── _archive/
│   ├── phase0/              # nhóm corrected, backfill và Phase 0b
│   └── presentation/        # công cụ tạo slide
├── data/                    # giữ nguyên, kể cả tên file SBA
├── results/                 # giữ nguyên, gồm cả thiết kế được kiểm hash
├── targets/
├── vendor/
├── papers/
└── drafts/
~~~

## Quy tắc chuyển đổi đề xuất

| Hiện tại | Đích dự kiến | Điều kiện trước khi chuyển |
|---|---|---|
| stage3_smoke.ps1, stage3_wine_f1.ps1, các lệnh Python phân tích | work/cli/wine.ps1 | Gọi lại lệnh cũ, mặc định progress, giữ khóa và mã thoát. |
| audit_lending_temporal.ps1, temporal_prepare.ps1 | work/cli/temporal.ps1 | Chọn audit, prepare hoặc smoke rõ ràng. Kiểm tra thư mục khóa và latest.txt. |
| stage1.py, stage1p5.py, samplers_stage2.py, stage2p5.py, phase_*.py, stage3_*.py | Giữ nguyên, bọc bằng module mới khi cần | Không sửa import hoặc di chuyển file dùng parents[2], __file__, with_name hay SHA-256 trước khi kiểm chứng tương thích. |
| test*.py trong work và work/src | work/tests/ | Chỉ chuyển sau khi sửa đường dẫn import, Makefile và xác minh test discovery. |
| 42 ứng viên Archive trong work | _archive/ theo nhóm hoặc giữ tại chỗ nếu còn caller | Đối chiếu review.csv. Chuyển đồng bộ launcher, worker và progress. Mã tái lập vẫn được gọi phải có đường dẫn tương thích. |
| Kết quả lịch sử đánh dấu Archive | Giữ nguyên vị trí | Archive chỉ là nhãn quản lý đối với hiện vật nghiên cứu. |

## Điều kiện nghiệm thu lần tái cấu trúc sau

1. So sánh danh sách và hash các nguồn đã khóa, YAML, thiết kế và manifest trước/sau. Không dùng việc sửa hash để vượt kiểm tra.
2. Chạy test chỉ số và tách vai trò. Kiểm tra progress vẫn chọn đúng khóa có 60/60 world. Không chạy full để thử đường dẫn.
3. Kiểm tra lệnh mới bằng fixture và thư mục đầu ra riêng. Mọi thao tác ghi phải tách khỏi dữ liệu đã khóa.
4. Cập nhật README theo entry point mới chỉ khi chúng tồn tại. Giữ các lệnh cũ trong giai đoạn chuyển tiếp.
