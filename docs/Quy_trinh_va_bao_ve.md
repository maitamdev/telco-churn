# Quy trình thực hiện và chuẩn bị bảo vệ

## Đăng ký đề tài

Đề tài 1, phân lớp khách hàng rời dịch vụ bằng dữ liệu Telco Customer Churn do IBM công bố. Nộp cho giảng viên tên nhóm, thành viên, nguồn dữ liệu và ba câu hỏi ở trang 2 của báo cáo để xác nhận theo lịch học phần. Hồ sơ cá nhân và phân công do nhóm bổ sung.

## Dấu vết của 10 bước

| Bước trong hướng dẫn | Đã thực hiện | Bằng chứng có thể mở ngay |
|---|---|---|
| 1. Xác định bài toán | Đơn vị là thuê bao. Lớp dương là Churn = Yes. Dự báo hỗ trợ sắp thứ tự liên hệ. Đặt baseline và tiêu chí AP, recall, precision. | Báo cáo tr. 2, [metrics](../results/metrics.json) |
| 2. Thu thập | Kiểm tra nguồn IBM, giấy phép ở repo, commit và hash CSV. Thống kê nhãn, kiểu và tỷ lệ thiếu của đủ 21 cột. | [Hồ sơ dữ liệu](../results/data_profile.csv), báo cáo tr. 3, 12 |
| 3. Làm sạch | Kiểm tra trùng ID, khoảng trắng, kiểu cước, số âm, miền số tháng và nhóm dịch vụ. 11 tổng cước thiếu tại tháng 0 quy về 0. Giữ cực trị hợp lệ. | [Hàm làm sạch](../telco/schema.py), báo cáo tr. 3 |
| 4. EDA | Sáu hình có tiêu đề, trục và nhận định. Phân tích nhãn, hợp đồng, thâm niên, cước, kết nối và hỗ trợ. | [Các hình](../results/figures), báo cáo tr. 4–6 |
| 5. Đặc trưng | Giữ 15 đầu vào. Làm sạch, chuẩn hóa, mã hóa trong pipeline. Bộ biến đổi chỉ học trên train của fold. | [Pipeline](../telco/train.py), báo cáo tr. 7 |
| 6. Huấn luyện | Chia theo khách, phân tầng 60/20/20. Train baseline, Logistic Regression và Random Forest với cùng split. | [Toàn bộ cấu hình và fold](../results/cv.csv) |
| 7. Đánh giá | 5-fold CV chọn AP, validation chọn ngưỡng, test chốt accuracy, P/R, F₁/F₂, AP, ROC-AUC và ma trận. | [Bảng kết quả](../results/metrics.json), báo cáo tr. 7–8 |
| 8. Phân tích lỗi | Rà từng dự đoán, đọc FN/FP cực trị, so thâm niên giữa TP và FN. Hoán vị biến sau khi khóa mô hình. | [Từng hồ sơ test](../results/holdout.csv), [mức giảm AP](../results/importance.csv), báo cáo tr. 9 |
| 9. Demo | Lưu pipeline bằng joblib. Nhập một hồ sơ hoặc CSV để suy luận. Đổi ngưỡng trực tiếp để thấy tác động đến chiến dịch. | [Ứng dụng](../app.py), [mô hình](../artifacts/churn.joblib), báo cáo tr. 10 |
| 10. Trình bày | PDF 12 trang, 10 slide có ghi chú diễn giả, kịch bản demo, câu hỏi vấn đáp và mẫu khai báo đóng góp. | [PDF](Bao_cao_Telco_Churn.pdf), [PowerPoint](Thuyet_trinh_Telco_Churn.pptx), [README](../README.md) |

## Đối chiếu tiêu chí 4–4–2

| Phần | Điểm tối đa theo hướng dẫn | Phần cần chứng minh |
|---|---:|---|
| Câu 1 | 4,0 | Bước 1–5. Mở PDF tr. 3–6 và 12. Chỉ vào 11 dòng tổng cước trống, giải thích mẫu số một biểu đồ, mở ColumnTransformer và chỉ ra chỗ fit. Dùng README để tái lập. |
| Câu 2 | 4,0 | Bước 6–9. So sánh CV của ba phương pháp, lý do dùng AP/F₂, ma trận test ở hai ngưỡng, ví dụ sai và giải thích giới hạn. Chạy unit test để đối soát. |
| Câu 3 | 2,0 | Bước 10 và buổi bảo vệ trực tiếp. Mỗi người tự giải thích, sửa được phần đã đóng góp. Trình diễn đổi hồ sơ và ngưỡng trước hội đồng. |

Thang chi tiết BM06 được hướng dẫn nhắc đến nhưng không có trong thư mục đầu vào. Việc cho điểm và phần trình bày trực tiếp thuộc hội đồng.

## Từ bài giảng tới đồ án

| Bài giảng | Áp dụng |
|---|---|
| Tuần 1 · Python, NumPy, pandas | Kiểm tra shape, dtype, tỷ lệ thiếu, groupby đọc số liệu dưới biểu đồ. |
| Tuần 2 · Làm sạch và trực quan hóa | Nhận diện thiếu ngụy trang bằng khoảng trắng. Mỗi hình có nhãn, đơn vị, mẫu số và nhận định. |
| Tuần 3 · Workflow ML | Nêu bài toán, chia train/validation/test và tạo baseline trước so sánh. |
| Tuần 4 · Chuẩn bị và đánh giá | Phân tầng, tránh leakage, fit biến đổi trong fold, phân biệt FP/FN và threshold. |
| Tuần 5 · Logistic Regression | Mô hình tuyến tính có điều chuẩn, dùng predict_proba và tách quyết định chọn ngưỡng khỏi huấn luyện. |
| Tuần 6 · Cây và rừng | Dùng Random Forest, giới hạn kích thước lá, so với logistic, kiểm chứng tầm quan trọng qua hoán vị. |
| Tuần 7 · K-means/PCA | Phân cụm giúp mô tả phân khúc; đề tài đã có nhãn nên đánh giá trực tiếp phân lớp. |
| Tuần 8 · Mạng nơ-ron | Vận dụng nguyên tắc tách validation và so với mô hình đơn giản. Bộ dữ liệu dạng bảng và rubric cho phép chọn hai họ mô hình truyền thống. |
| Tuần 9 · Tuning | StratifiedKFold và GridSearchCV trên pipeline, công bố điểm từng fold, trung bình và độ lệch chuẩn. |
| Tuần 10 · Triển khai | Đóng gói cả pipeline, kiểm tra nạp lại, cố định phiên bản, Streamlit và đề xuất theo dõi drift. |

## Năm câu hỏi riêng của đề tài 1

1. **Mất cân bằng ảnh hưởng gì?** 1.869/7.043 khách rời. Baseline luôn đoán ở lại đúng 1.035/1.409 khách test nhưng recall = 0. F₁ yêu cầu đồng thời có precision và recall. AP đo thứ tự rủi ro trên nhiều ngưỡng.
2. **Vì sao ưu tiên recall?** Mất cơ hội liên hệ khách thực sự rời là một chi phí. Dùng F₂ để ưu tiên recall, thêm sàn precision 45% trên validation để giới hạn gọi nhầm. Sàn này cần điều chỉnh theo chi phí thực.
3. **Yếu tố nào quan trọng và kiểm chứng ra sao?** Bên train, hợp đồng tháng có 43,1% khách rời, hợp đồng hai năm 2,5%. Bên test, hoán vị hợp đồng làm AP giảm 0,0521; hoán vị chung Internet và sáu dịch vụ làm giảm 0,1286. So cước tháng riêng lẻ với cả gói dịch vụ để giải thích vì sao EDA và mức quan trọng có thể khác.
4. **Dùng kết quả và chọn ngưỡng thế nào?** Sắp thứ tự liên hệ. Validation chọn 0,18. Trên test mô hình đề nghị gọi 725 người, 330 người trong đó thực tế đã rời. Đưa ngưỡng về 0,50 chỉ còn 264 lượt gọi với 175 ca rời được phát hiện. Thử nghiệm đối chứng mới đo được tác động giữ chân.
5. **Rò rỉ có thể xảy ra ở đâu?** Tổng cước sau ngày hủy, lý do hủy, churn score có sẵn hoặc biến sau ngày chốt có thể tiết lộ tương lai. CSV chỉ cung cấp ảnh chụp ngang. Dùng danh sách cột cho phép, tách tập theo khách và chỉ fit trong train. Ở nhà mạng cần khóa ngày dự báo trước kỳ nhãn.

## Tự thực hiện trước buổi vấn đáp

Để kiểm tra hiểu bài, mỗi thành viên chọn một thay đổi có ý nghĩa trong phạm vi được phân công, tự viết phần mã hoặc phân tích, lưu minh chứng và giải thích bằng lời của mình. Ví dụ, một người có thể tự xây quy tắc ngân sách 300 cuộc gọi trên validation, người khác tính precision và số khách bỏ sót theo nhóm hợp đồng. Xác lập tiêu chí trước khi xem kết quả. Giữ test cuối cho lần đánh giá đã chốt. Ghi rõ phần nào dùng AI và phần nào nhóm thực hiện.

Khi tập trình bày, mở lần lượt một trường hợp thiếu cước, một biểu đồ theo hợp đồng, một hàng trong bảng CV và một khách FN. Sau đó chạy phần demo hai phút ở README. Chuẩn bị giải thích tại sao logistic có recall test nhỉnh hơn nhưng việc chọn mô hình vẫn dựa trên AP CV.

