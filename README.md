# Dự đoán khách hàng rời dịch vụ viễn thông

Đề tài 1 · Lập trình cho Trí tuệ nhân tạo và Khoa học dữ liệu (04224). **Telco Care** là ứng dụng Streamlit để nhập thuê bao, tính xác suất rời dịch vụ và xuất danh sách ưu tiên chăm sóc. Mô hình Random Forest đã huấn luyện trên bộ mẫu IBM được đóng gói sẵn. Sau khi cài môi trường, ứng dụng có thể chấm điểm dữ liệu mới ngay trên máy cá nhân, kể cả khi ngoại tuyến.

**[Báo cáo PDF](docs/Bao_cao_Telco_Churn.pdf) · [Slide PowerPoint](docs/Thuyet_trinh_Telco_Churn.pptx) · [Quy trình 10 bước, rubric và vấn đáp](docs/Quy_trinh_va_bao_ve.md)**

![Màn hình dự báo một thuê bao trên Telco Care](docs/Giao_dien_Telco_Care.png)

## Chạy ngay trên Windows

Trên máy đã chuẩn bị, mở `run_app.cmd` trong thư mục này, hoặc chạy trong PowerShell:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Mở [Telco Care cục bộ](http://127.0.0.1:8501). Nếu cổng đang dùng, mở URL Streamlit in trên terminal. Đóng cửa sổ terminal hoặc nhấn Ctrl+C để dừng tiến trình bạn vừa mở.

## Chấm điểm dữ liệu của bạn

- **Một thuê bao.** Mở hồ sơ trống, nhập số tháng sử dụng, cước tháng và tổng cước theo **USD**, chọn hợp đồng, thanh toán và dịch vụ thực tế. Với thuê bao ở tháng 0, có thể để trống tổng cước. Khi đủ đầu vào, ứng dụng tính điểm ngay. Chọn **Xuất kết quả thuê bao** để lưu hồ sơ, xác suất, quyết định, ngưỡng và tên mô hình. **Nhập thuê bao mới** sẽ xóa hồ sơ hiện tại khỏi biểu mẫu.
- **Danh sách thuê bao.** Ở trang **Chấm điểm từ CSV**, tải **biểu mẫu CSV trống**, điền mỗi thuê bao một dòng rồi tải lên. Tệp dùng UTF-8, đơn vị cước là USD, tên và giá trị cột theo bảng hướng dẫn ngay dưới ô tải tệp. Có thể thêm `customerID` để đối soát, đầu vào dự đoán không cần cột `Churn`. Tải kết quả CSV để giữ danh sách đã xếp hạng. `risk_score` là điểm từ 0 đến 1 và `priority` bằng True khi điểm đạt ngưỡng đã chọn.
- **Nguồn hồ sơ.** Ứng dụng đọc dữ liệu bạn nhập hoặc tải lên trong phiên. Tệp ví dụ IBM phục vụ thực hành. Các chỉ số kiểm chứng được đo trên bộ IBM; để dùng cho một chiến dịch thực tế, cần đánh giá trên thuê bao có nhãn của nhà mạng và chọn ngưỡng phù hợp.

### Cài trên máy mới

Dùng **Python 3.12, 64-bit**. Phiên bản huấn luyện là 3.12.14. Giải nén hoặc clone toàn bộ dự án, rồi mở terminal ngay cạnh `app.py`. Nếu lệnh Python 3.12 trên máy là `python`, dùng `python -m venv .venv` cho dòng đầu sau khi kiểm tra `python --version`.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Nếu dùng uv:

```powershell
uv venv --python 3.12 .venv
uv pip install --python .venv/Scripts/python.exe -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Trên Linux/macOS với Python 3.12:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

## Kịch bản demo 2 phút

1. Mở **Dự báo một thuê bao**, bấm **Điền hồ sơ ví dụ** để nạp tình huống trình bày. Điểm là **47,8%**. Tăng ngưỡng liên hệ lên **40%**.
2. Đọc biểu đồ **So sánh kỳ hạn hợp đồng** bên cạnh điểm rủi ro. Cả ba thanh đều được tính trực tiếp từ cùng hồ sơ. Đổi riêng **Hợp đồng** từ **Từng tháng** sang **Hai năm**. Điểm thành **30,9%**, quyết định chuyển từ ưu tiên liên hệ sang theo dõi. Ngưỡng điều khiển quyết định, còn hồ sơ đầu vào quyết định điểm.
3. Mở **Chấm điểm từ CSV**, tải mẫu 3 khách IBM, đưa tệp vừa tải vào ô chọn tệp. Ứng dụng chạy lại pipeline cho từng dòng, xếp hạng theo điểm, cho tải kết quả. Có thể nhập tệp riêng cùng schema. Thêm `customerID` để đối soát. Cột ngoài danh sách 15 đặc trưng bị loại khi dự đoán.
4. Mở **Kiểm chứng mô hình**, đưa ngưỡng về **18%**. Trên validation có **728** lượt cần liên hệ. Di chuyển ngưỡng để xem precision, recall và số báo nhầm thay đổi. Bảng test là lần đánh giá cuối đã khóa.

## Kết quả đã chạy

Dữ liệu có 7.043 thuê bao, 1.869 trường hợp rời dịch vụ. Tách phân tầng theo khách thành 4.225 train, 1.409 validation và 1.409 test, seed 42. Chọn họ mô hình theo Average Precision (AP) trung bình trên 5 fold train. Chọn ngưỡng trên validation theo F₂ cao nhất với precision tối thiểu 45%. Đây là giả định chiến dịch để ưu tiên recall và giới hạn liên hệ nhầm.

| Mô hình | AP CV | Ngưỡng | AP test | Precision test | Recall test | F₁ test |
|---|---:|---:|---:|---:|---:|---:|
| Baseline đoán ở lại | 0,265 | 0,50 | 0,265 | 0 | 0 | 0 |
| Logistic Regression | 0,667 | 0,18 | 0,629 | 0,461 | 0,890 | 0,608 |
| Random Forest | 0,671 | 0,18 | 0,644 | 0,455 | 0,882 | 0,601 |

Baseline đạt 73,5% accuracy nhưng bỏ sót toàn bộ 374 ca rời trên test. Random Forest phát hiện 330 ca, bỏ sót 44 và gọi nhầm 395 người. Với ngưỡng 0,50, cùng mô hình phát hiện 175 ca và gọi nhầm 89 người. Chưa có dữ liệu can thiệp để quy đổi các con số này thành số khách giữ lại được hoặc doanh thu.

## Tái tạo kết quả từ đầu

Chạy các lệnh dưới đây ở thư mục gốc sau khi cài thư viện. Lệnh huấn luyện ghi lại mô hình, kết quả và 6 biểu đồ trong `artifacts/` và `results/`. Lệnh báo cáo dựng lại PDF. Slide PowerPoint có thể chỉnh trực tiếp. Khi nhóm đổi mô hình, cần đối chiếu lại các nhận định và slide trước khi trình bày.

```powershell
.\.venv\Scripts\python.exe -m telco.train
.\.venv\Scripts\python.exe -m telco.report
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

| Đường dẫn | Nội dung |
|---|---|
| `app.py`, `run_app.cmd` | Dự báo một hồ sơ, CSV hàng loạt và thử ngưỡng trên validation |
| `telco/schema.py` | Danh sách 15 đầu vào, kiểm tra miền giá trị, xử lý tổng cước |
| `telco/eda.py`, `results/figures/` | 6 hình, số đếm và nhận định từ tập train |
| `telco/train.py` | Tách tập, tìm tham số, chọn ngưỡng, đánh giá, phân tích lỗi, lưu pipeline |
| `artifacts/churn.joblib` | Pipeline tiền xử lý + mô hình, kèm tên và ngưỡng |
| `results/metrics.json`, `results/cv.csv` | Kết quả, số mẫu từng tập, phiên bản, fold và lưới tham số |
| `results/data_profile.csv`, `results/importance.csv` | Kiểu dữ liệu, tỷ lệ thiếu và mức giảm AP khi hoán vị |
| `results/validation.csv`, `results/holdout.csv` | Bằng chứng để tính lại đánh đổi ngưỡng và xem lỗi theo ID |
| `telco/report.py`, `docs/` | Nguồn tạo báo cáo, PDF, slide và tài liệu bảo vệ |
| `tests/` | Kiểm tra tách khách, bộ chuẩn hóa, quy tắc thiếu, nạp lại mô hình và giao diện |

## Nguồn dữ liệu và nghiên cứu GitHub

IBM cung cấp bộ dữ liệu mẫu Telco Customer Churn và notebook triển khai bằng Spark ML/Watson. Đồ án sử dụng CSV nguyên bản tại commit `d5371f5d83a446ad5673cbcca3b814b926491f8a`, đi kèm bản sao giấy phép Apache-2.0 của repo IBM ở [data/LICENSE-IBM](data/LICENSE-IBM). Tệp lưu cục bộ có SHA-256 `16320c9c1ec72448db59aa0a26a0b95401046bef5d02fd3aeb906448e3055e91`. Có thể kiểm tra bằng `Get-FileHash data/Telco-Customer-Churn.csv`. [CSV nguồn](https://github.com/IBM/telco-customer-churn-on-icp4d/blob/d5371f5d83a446ad5673cbcca3b814b926491f8a/data/Telco-Customer-Churn.csv) · [Notebook tham khảo](https://github.com/IBM/telco-customer-churn-on-icp4d/blob/d5371f5d83a446ad5673cbcca3b814b926491f8a/notebooks/Telco-customer-churn-ICP4D.ipynb)

Demo nhận trực tiếp đầu vào mới. Việc áp dụng cho một nhà mạng cụ thể cần dữ liệu được phép sử dụng, đặc trưng có trước ngày dự báo và đánh giá lại theo kỳ thời gian.

## Trước khi nộp

Theo mục 6 của hướng dẫn cuối kỳ, nhóm ghi rõ cách dùng AI. Bản tham khảo này có mã, phân tích, demo và tài liệu do OpenAI Codex hỗ trợ xây dựng. Nhóm tự thực hiện và ghi nhận phần mã/phân tích của mình, điền tên, lớp, MSSV và vai trò thật, xác nhận đăng ký với giảng viên và luyện giải thích, chỉnh sửa khi vấn đáp. Phần đối chiếu căn cứ bảng 4–4–2 trong PDF được cung cấp. BM06 chi tiết do giảng viên quản lý.

