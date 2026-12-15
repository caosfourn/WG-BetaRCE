# WG-BetaRCE v1.0.0

Tạo counterfactual cho mô hình phân loại nhị phân trên đặc trưng số liên tục. Từ hai cửa sổ dữ liệu quá khứ và hiện tại, WG-BetaRCE ước lượng ngân sách dịch chuyển, tạo tập mô hình chứng nhận và tìm điểm đổi lớp có đủ phiếu đồng thuận.

## Chạy nhanh từ mã nguồn

Dùng Python 3.10 trong môi trường riêng. Ví dụ không tải dữ liệu hay huấn luyện mạng.

~~~shell
python -m pip install -r requirements.txt
python -m pip install .
python examples/demo.py
python -m unittest discover -s tests -v
python examples/verify_tables.py
~~~

Nếu dùng wheel, thay lệnh cài từ thư mục bằng `python -m pip install wg_betarce-1.0.0-py3-none-any.whl`. Các ví dụ, kiểm thử và bảng số liệu đi kèm bản mã nguồn.

## Dùng với mô hình của bạn

~~~python
from wg_betarce import WGBetaRCE

wg = WGBetaRCE(model, sampler="wasstrans", kappa=16, delta=.9,
              alpha=.95, k=64, seed=345)
wg.prepare(X, y, factory, previous=X_previous)
result = wg.generate(x, seed=346)
if result.status == "certified":
    print(result.robust, result.votes, result.lower)
~~~

- X và X_previous phải dùng cùng phép biến đổi và thứ tự cột. x là vector một chiều. model.predict(X) trả nhãn 0 hoặc 1.
- factory(X, y, seed) trả về một mô hình mới đã huấn luyện độc lập. Người dùng kiểm soát kiến trúc, chia validation và ngưỡng phân loại. Tách riêng dữ liệu tương lai và mô hình đánh giá.
- Chọn wasstrans, wassfull hoặc bootstrap. Bootstrap không cần previous. Có thể thay previous bằng epsilon_data đã tính trước cho hai sampler Wasserstein.
- Xem [phương pháp và giới hạn](docs/method.md) và [số liệu Wine](results/published/tables/wine_ablation_paired_summary.csv).

## Phạm vi công bố

Các bảng Wine là kết quả đã lưu từ harness nghiên cứu Stage 3. Gói Python là API tách riêng, chưa kiểm chứng tương đương từng checkpoint với harness. YAML mô tả lần chạy lịch sử. Bản này hỗ trợ kiểm tra lại số liệu tổng hợp. Dữ liệu gốc, checkpoint, cache, pipeline huấn luyện nghiên cứu và thử nghiệm Lending Club/SBA không được phân phối.

![Chênh lệch theo điều kiện](results/published/figures/difference.png)

## Nguồn

Dựa trên [BetaRCE của Stepka và cộng sự](https://github.com/istepka/betarce) và ý tưởng dịch chuyển dữ liệu của [Zhao và cộng sự](https://github.com/zhaoxuan00707/robustness_ce). Hai tệp Python của Growing Spheres được giữ nguyên từ BetaRCE commit f1e1b9892d3d0d055b117b88df7a2e32f296f7f2, có ghi nguồn CARLA. [CC BY 4.0](src/wg_betarce/_vendor/LICENSE.txt) áp dụng cho phần mã BetaRCE đó. Chưa cấp giấy phép riêng cho mã mới.
