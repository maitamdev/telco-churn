"""Rebuild the Vietnamese report using only the local data and measured results."""
import json
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .schema import LABELS, RESULTS, ROOT, VI

INK = "#193645"
TEAL = "#08685E"
IBM = "https://github.com/IBM/telco-customer-churn-on-icp4d/tree/d5371f5d83a446ad5673cbcca3b814b926491f8a"


def main():
    fonts = Path(matplotlib.get_data_path()) / "fonts/ttf"
    for name, file in [("DV", "DejaVuSans.ttf"), ("DVB", "DejaVuSans-Bold.ttf")]:
        pdfmetrics.registerFont(TTFont(name, str(fonts / file)))
    pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB")
    styles = {}
    for name, font, size, leading, color in [
        ("title", "DVB", 27, 35, INK), ("h1", "DVB", 20, 27, INK),
        ("h2", "DVB", 12, 17, TEAL), ("p", "DV", 10.4, 16, INK),
        ("small", "DV", 8.5, 13, INK), ("eyebrow", "DVB", 9, 14, TEAL)]:
        styles[name] = ParagraphStyle(name, fontName=font, fontSize=size, leading=leading,
                                      textColor=colors.HexColor(color), spaceAfter=6)
    flow = []
    def p(txt, style="p"):
        flow.append(Paragraph(txt, styles[style]))
    def section(number, title):
        flow.extend([PageBreak(), Paragraph(number, styles["eyebrow"]), Paragraph(title, styles["h1"]), Spacer(1,6)])
    def table(rows, widths):
        small = ParagraphStyle("cell", parent=styles["small"], spaceAfter=0)
        head = ParagraphStyle("head", parent=small, textColor=colors.white, fontName="DVB")
        cells = [[Paragraph(escape(str(v)), head if i == 0 else small) for v in row] for i,row in enumerate(rows)]
        t = Table(cells, colWidths=widths, hAlign="LEFT", repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor(TEAL)),
                               ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.HexColor("#EEF4F3"),colors.white]),
                               ("VALIGN",(0,0),(-1,-1),"MIDDLE"), ("TOPPADDING",(0,0),(-1,-1),5),
                               ("BOTTOMPADDING",(0,0),(-1,-1),5)]))
        flow.extend([t, Spacer(1,9)])
    m = json.loads((RESULTS / "metrics.json").read_text(encoding="utf-8"))
    model, threshold = m["winner"], m["threshold"]
    best, baseline = m["test"][model], m["test"]["Baseline"]
    val, default = m["validation"][model], m["default_test"]
    hold = pd.read_csv(RESULTS / "holdout.csv")
    importance = pd.read_csv(RESULTS / "importance.csv")
    ntest = len(hold)
    p("TRƯỜNG ĐẠI HỌC HÙNG VƯƠNG TP. HỒ CHÍ MINH", "eyebrow")
    p("Khoa Kỹ thuật Công nghệ · Học kỳ I, năm học 2026–2027", "small")
    flow.append(Spacer(1,62))
    p("ĐỒ ÁN CUỐI KỲ  /  ĐỀ TÀI 1", "eyebrow")
    p("Dự đoán khách hàng rời dịch vụ viễn thông", "title")
    p("Telco Customer Churn", "h2")
    p("Học phần Lập trình cho Trí tuệ nhân tạo và Khoa học dữ liệu · 04224")
    flow.append(Spacer(1,28))
    p("Câu hỏi nghiệp vụ", "h2")
    p("Nếu đội chăm sóc có thể liên hệ trước khi thuê bao rời mạng, nên ưu tiên ai và chấp nhận bao nhiêu cuộc gọi nhầm?")
    p(f"Trên {ntest:,} khách kiểm thử, {model} đưa {best['alerts']} người vào danh sách ưu tiên, trong đó {best['tp']} người thực tế rời dịch vụ. Kết quả đo năng lực sàng lọc. Tác động của cuộc gọi giữ chân cần một thử nghiệm riêng.")
    flow.append(Spacer(1,25))
    p("Lớp ____________________       Nhóm ____________________", "small")
    p("Thành viên và MSSV ______________________________________________", "small")
    p("Bản tham khảo kỹ thuật có sử dụng OpenAI Codex. Nhóm bổ sung tác giả, đóng góp thực tế và kết quả tự kiểm chứng trước khi nộp.", "small")
    section("01  /  BÀI TOÁN", "Từ nhãn rời mạng đến quyết định liên hệ")
    p("Đơn vị quan sát là một thuê bao. Nhãn Churn = Yes đánh dấu khách đã rời trong kỳ quan sát của bộ mẫu IBM, No là ở lại. Bài toán phân lớp nhị phân dùng thông tin hợp đồng và dịch vụ để ước lượng khả năng thuộc lớp Yes. CSV thiếu ngày chốt hồ sơ, do đó chưa xác thực được dự báo cho một tháng tương lai.")
    p("Ba câu hỏi nghiên cứu", "h2")
    p("1. Tỷ lệ rời thay đổi ra sao theo hợp đồng, số tháng sử dụng, mức cước và dịch vụ đi kèm?")
    p("2. Với cùng tập khách, mô hình tuyến tính hay rừng cây xếp người thực sự rời lên đầu danh sách tốt hơn baseline?")
    p("3. Khi ưu tiên phát hiện khách sắp rời, hạ ngưỡng giúp tìm thêm bao nhiêu người và làm tăng bao nhiêu lượt liên hệ nhầm?")
    p("Tiêu chí thành công và giả định nghiệp vụ", "h2")
    p("Baseline cho mọi hồ sơ cùng điểm bằng tỷ lệ rời của train, nên ngưỡng 0,50 luôn dự đoán ở lại. Mô hình cần có Average Precision (AP) vượt baseline và phát hiện được khách rời. AP là tổng precision có trọng số theo mức tăng recall trên đường precision–recall.")
    p("Đội chăm sóc ưu tiên recall vì bỏ sót một khách có thể mất cơ hội giữ chân. Quy ước minh họa yêu cầu ít nhất 45% số khách được liên hệ ở validation thực sự rời. Trong các ngưỡng đạt điều kiện, chọn F₂ lớn nhất. F₂ = 5PR/(4P+R), nhấn mạnh recall. Mức 45% là giả định để ra quyết định khi chưa có ngân sách chiến dịch và chi phí thực.")
    p("Nguồn và đối chiếu repo", "h2")
    p(f'Notebook IBM bỏ customerID, kiểm tra TotalCharges, khảo sát phân bố churn, fit Random Forest bằng Spark ML và lưu trên Watson. Đồ án dùng CSV cùng phiên bản, bổ sung chia ba tập, baseline, hai họ mô hình, kiểm định chéo và chọn ngưỡng. Bộ mẫu công khai phục vụ minh họa. <link href="{IBM}" color="{TEAL}">Mở phiên bản repo đã dùng.</link>')
    section("02  /  DỮ LIỆU", "Từ 21 cột gốc đến 15 đầu vào")
    p("CSV có 7.043 dòng và 21 cột, gồm 1 mã khách, 19 thuộc tính và 1 nhãn. Có 1.869 khách rời (26,54%) và 5.174 khách ở lại. Tỷ lệ lớp lệch về ở lại khiến accuracy có thể cao ngay cả khi recall bằng 0. Phụ lục liệt kê kiểu đọc ban đầu và tỷ lệ thiếu của từng cột.")
    table([["Kiểm tra", "Kết quả và quyết định"],
           ["Khoảng trắng và sai kiểu", "TotalCharges đọc thành chuỗi. Có 11 ô trống sau khi loại khoảng trắng (0,156%), cả 11 có tenure = 0. Quy ước tổng cước tích lũy ở tháng 0 bằng 0 và giữ các hàng. Các ô số còn lại phải hữu hạn, không âm."],
           ["Trùng lặp", "0 hàng trùng toàn bộ, 0 ID lặp. Có 22 dòng lặp theo toàn bộ giá trị ngoài ID. Hai thuê bao có thể có cùng hồ sơ, nên giữ các ID riêng. Kiểm tra giao ID sau chia."],
           ["Miền giá trị", "Thời gian 0–72 tháng, cước tháng 18,25–118,75 USD, tổng cước sau xử lý 0–8.684,80 USD. Cước tích lũy cao phù hợp khách lâu năm, nên giữ cực trị hợp lệ. Không cắt đuôi theo phần trăm."],
           ["Dịch vụ phụ thuộc", "No internet service và No phone service biểu thị không áp dụng. Giữ chúng thành hạng riêng. Rà giá trị hợp lệ của từng cột và đối chiếu trạng thái dịch vụ mẹ."],
           ["Thời điểm và quyền riêng tư", "Chỉ lấy 15 đặc trưng hợp đồng, thời gian, thanh toán và dịch vụ. ID phục vụ đối soát. Loại gender, SeniorCitizen, Partner, Dependents để giảm thu thập trực tiếp dữ liệu cá nhân. Biến đại diện có thể vẫn tồn tại."]], [121,370])
    p("Điều kiện áp dụng tại nhà mạng", "h2")
    p("Chốt đặc trưng trước kỳ theo dõi, dùng tổng cước chỉ đến ngày chốt và gán nhãn trong kỳ tiếp theo. Hóa đơn tất toán, lý do hủy, trạng thái đóng hợp đồng và Churn phải bị loại khỏi X. Cần rà nguồn tạo từng trường khi kết nối CRM để bảo đảm điều kiện thời điểm.")
    for page_index in range(3):
        section("03  /  KHÁM PHÁ DỮ LIỆU", ["Nhãn rời mạng và kỳ hạn hợp đồng", "Thâm niên và mức cước", "Kết nối và hỗ trợ kỹ thuật"][page_index])
        p("Tập train gồm 4.225 thuê bao. Tỷ lệ theo nhóm dùng số khách của chính nhóm làm mẫu số.", "small")
        for item in m["eda"][2*page_index:2*page_index+2]:
            flow.append(Image(str(RESULTS / item["figure"]), width=359, height=182.5))
            p(item["note"])
        if page_index == 1:
            p("Tỷ lệ ở nhóm từ 100 USD là 28,1%, thấp hơn nhóm 70–dưới 100 USD. Một đường tăng đều theo giá cước sẽ mô tả sai mẫu.", "small")
        if page_index == 2:
            p("Trong các thuê bao có Internet, nhóm dùng hỗ trợ có 185/1.235 khách rời (15,0%). Các so sánh chịu ảnh hưởng của hợp đồng, thâm niên và lựa chọn dịch vụ.", "small")
    section("04  /  THỰC NGHIỆM", "Mô hình, kiểm định chéo và ngưỡng")
    table([["Tập", "Khách", "Rời", "Vai trò"]]+[[k,v["n"],v["yes"],r] for (k,v),r in zip(m["split"].items(),["EDA và GridSearchCV","Chọn ngưỡng quyết định","Đánh giá cuối"])],[110,75,65,241])
    p("Chia phân tầng theo Churn với seed 42, xấp xỉ 60/20/20. Mỗi khách xuất hiện đúng một lần, các tập tách theo ID. Không có thời gian quan sát để dựng chia theo lịch. Kết quả ở đây đo khả năng tổng quát giữa các thuê bao trong cùng nguồn dữ liệu.")
    p("Bên trong pipeline", "h2")
    p("FunctionTransformer gọi cùng hàm kiểm tra và làm sạch khi fit hoặc predict. ColumnTransformer dùng StandardScaler cho 3 biến số và OneHotEncoder cho 12 biến phân loại. Trung bình, độ lệch chuẩn và danh mục mã hóa được học lại trong phần train của từng fold. Nhãn, ID và 4 cột nhân khẩu nằm ngoài danh sách cho phép.")
    p("Logistic Regression ước lượng log-odds tuyến tính với điều chuẩn L2. Random Forest trung bình hóa nhiều cây ngẫu nhiên để học tương tác giữa dịch vụ và kỳ hạn. Cả hai dùng cùng thông tin đầu vào và 5 fold phân tầng xáo trộn.")
    p("Lưới tham số và lựa chọn", "h2")
    p("Logistic thử C thuộc {0,01; 0,1; 1; 10}. Forest giữ 140 cây, thử độ sâu 6, 12 hoặc không giới hạn và lá tối thiểu 2 hoặc 8 khách. Chọn cấu hình và họ mô hình theo AP trung bình, sau đó refit trên toàn bộ train.")
    table([["Mô hình","AP CV ± SD","Cấu hình chọn"]]+[[n, f"{v['ap']:.3f} ± {v['sd']:.3f}", {"Baseline":"Xác suất hằng","Logistic Regression":"C = 10","Random Forest":"140 cây, độ sâu tự do, lá ≥ 8"}[n]] for n,v in m["cv"].items()],[146,108,237])
    p(f"Thử ngưỡng 0,01–0,99, bước 0,01 trên validation. {model} đạt ngưỡng {threshold:.2f}, precision {val['precision']:.1%}, recall {val['recall']:.1%}, F₂ {val['f2']:.3f}. Khóa mô hình và ngưỡng trước đánh giá test. Chênh lệch AP CV giữa hai họ nhỏ so với độ phân tán qua fold.")
    section("05  /  KIỂM THỬ", "Kết quả trên các thuê bao giữ riêng")
    p("Điểm AP và ROC-AUC đánh giá thứ tự xếp hạng trên nhiều ngưỡng. Precision, recall, F₁ và accuracy dưới đây dùng ngưỡng đã chọn trên validation, riêng baseline giữ ngưỡng 0,50.")
    cols = ["threshold","ap","roc_auc","accuracy","precision","recall","f1"]
    table([["Mô hình","Ngưỡng","AP","ROC-AUC","Acc.","Prec.","Recall","F₁"]]+[[n]+[f"{v[c]:.3f}" for c in cols] for n,v in m["test"].items()],[116,54,48,66,51,50,54,52])
    p(f"Baseline đạt accuracy {baseline['accuracy']:.1%} do tỷ lệ ở lại cao, nhưng bỏ sót cả 374 ca rời. {model} tăng AP từ {baseline['ap']:.3f} lên {best['ap']:.3f}. Logistic có F₁ nhỉnh hơn ở ngưỡng riêng. Quy tắc chọn mô hình đã cố định theo AP trên train CV.")
    p("Ma trận nhầm lẫn tại ngưỡng vận hành", "h2")
    table([["Thực tế / dự đoán", "Theo dõi", "Ưu tiên liên hệ"],
           ["Ở lại",f"TN = {best['tn']}",f"FP = {best['fp']}"],["Rời", f"FN = {best['fn']}", f"TP = {best['tp']}"]],[190,145,156])
    p(f"Trong {best['alerts']} khách được gắn cờ, {best['tp']} khách thực tế rời. Trong 374 khách rời, bỏ sót {best['fn']}. Precision = TP/(TP+FP), recall = TP/(TP+FN). Mỗi FP làm tốn một lượt liên hệ và có thể gây phiền.")
    p("Đánh đổi khi đổi ngưỡng", "h2")
    table([["Ngưỡng", "Liên hệ", "Bắt đúng", "Báo nhầm", "Bỏ sót", "Precision", "Recall"]]+[[f"{r['threshold']:.2f}",r["alerts"],r["tp"],r["fp"],r["fn"],f"{r['precision']:.1%}",f"{r['recall']:.1%}"] for r in (default,best)],[67,66,72,74,62,76,74])
    p(f"Hạ ngưỡng từ 0,50 xuống {threshold:.2f} cần thêm {best['alerts']-default['alerts']} lượt gọi để phát hiện thêm {best['tp']-default['tp']} ca rời trong test. Nếu chỉ xử lý được một số lượng cố định, đội chăm sóc có thể xếp giảm dần theo điểm và đo precision tại đúng số lượt cho phép.")
    section("06  /  DIỄN GIẢI", "Yếu tố dự báo và hai hồ sơ sai")
    p("Hoán vị từng biến hoặc cụm biến liên quan trên test sau khi khóa mô hình, đo AP giảm bao nhiêu so với điểm gốc. Lặp 8 lần, seed 42. Hoán vị đồng thời gói Internet và sáu dịch vụ đi kèm để giữ cấu hình hợp lệ. Một cụm có nhiều biến mang nhiều thông tin hơn một biến đơn.")
    table([["Biến hoặc cụm biến", "AP giảm TB", "Độ lệch chuẩn"]]+[[LABELS.get(v.feature,v.feature),f"{v.ap_drop:.4f}",f"{v.sd:.4f}"] for v in importance.itertuples()],[251,120,120])
    p("Gói Internet và dịch vụ đi kèm, thâm niên, kỳ hạn và tổng cước có đóng góp rõ trong mô hình này. Riêng cước tháng có AP giảm nhỏ dù EDA cho thấy chênh lệch theo nhóm cước. Biến tương quan có thể thay thế nhau. Các lần hoán vị có thể tạo tổ hợp hiếm, và độ lệch chuẩn trên chỉ mô tả 8 lần xáo.")
    p("Đọc lỗi trên hai hồ sơ cực trị", "h2")
    for outcome, ascending, detail in [("FN",True,"Các dấu hiệu thường gắn với khách ở lại đã che khuất trường hợp rời ngoài xu hướng."),("FP",False,"Hồ sơ giống nhóm có tỷ lệ rời cao. Một khách mang các dấu hiệu đó vẫn có thể tiếp tục dùng dịch vụ.")]:
        row = hold[hold.outcome.eq(outcome)].sort_values("score",ascending=ascending).iloc[0]
        p(f"{outcome} · {row.customerID} · {VI[row.Contract]}, {row.tenure} tháng, {row.MonthlyCharges:.2f} USD/tháng. Điểm {row.score:.2%}, thực tế {'rời' if outcome == 'FN' else 'ở lại'}. {detail}")
    p("Trong test, trung vị thâm niên của nhóm FN là 36,5 tháng, của TP là 6 tháng. Trong lần thu thập tiếp theo, có thể kiểm tra biến thay đổi mức sử dụng hoặc lịch sử khiếu nại có sẵn trước ngày chốt để tìm tín hiệu ở khách lâu năm.")
    section("07  /  TRIỂN KHAI VÀ KẾT LUẬN", "Dùng điểm dự báo trong chiến dịch giữ chân")
    p("Streamlit nạp artifacts/churn.joblib gồm pipeline, tên mô hình và ngưỡng. Trang hồ sơ gọi predict_proba trên các giá trị nhập, trang CSV chấm điểm nhiều dòng và xuất danh sách xếp hạng. Trang kiểm chứng cho thử ngưỡng trên validation và đối chiếu kết quả test đã khóa. Chạy cục bộ bằng python -m streamlit run app.py sau khi cài requirements.txt.")
    p("Từ danh sách đến hành động", "h2")
    p("Nhân viên ưu tiên kiểm tra nhu cầu và sự cố dịch vụ của người có điểm cao, giới hạn tần suất liên hệ và tôn trọng lựa chọn của khách. Một thuê bao có điểm cao chưa chắc sẽ phản ứng với ưu đãi. Để đo tác động, phân nhóm ngẫu nhiên các khách đủ điều kiện vào chăm sóc và đối chứng, so sánh tỷ lệ giữ chân và chi phí.")
    p("Giới hạn ngoại suy", "h2")
    p("Bộ mẫu IBM là ảnh chụp ngang, thiếu ngày chốt, lịch sử tiếp xúc, giá ưu đãi và kết quả can thiệp. Chưa có bằng chứng cho nhà mạng Việt Nam hoặc thời kỳ khác. Đầu ra predict_proba là ước lượng của rừng cây. Cần kiểm tra hiệu chuẩn xác suất, độ ổn định và sai lệch theo nhóm khách trước khi áp dụng.")
    p("Theo dõi sau triển khai", "h2")
    p("Theo dõi phân bố cước, hợp đồng, điểm rủi ro và tỷ lệ gắn cờ theo tháng. Khi có nhãn trễ, đo lại AP, precision và recall ở ngưỡng đang dùng. Nếu chi phí hoặc năng lực gọi thay đổi, chọn lại ngưỡng trên validation mới và đánh giá trên kỳ tương lai giữ riêng.")
    p("Kết luận", "h2")
    p(f"Với nguồn IBM và cách chia đã công bố, {model} đạt AP {best['ap']:.3f}. Chính sách ngưỡng {threshold:.2f} nhận diện {best['tp']} khách rời trong số {best['alerts']} hồ sơ ưu tiên. Đánh giá hiệu quả thương mại cần dữ liệu chiến dịch và nhóm đối chứng.")
    section("08  /  TÁC GIẢ VÀ NGUỒN", "Phân công và tài liệu đối chiếu")
    p("Nhóm tự ghi tên, MSSV, thay đổi thực hiện và bằng chứng cụ thể (commit, hình tự phân tích hoặc bài kiểm thử). Xóa dòng thừa để khớp nhóm 3–5 người.")
    table([["Thành viên / MSSV","Phần đã tự thực hiện","Bằng chứng / ngày"]]+[["________________","________________________","________________"] for _ in range(5)], [140,211,140])
    p("Khai báo hỗ trợ AI", "h2")
    p("OpenAI Codex đã đọc học liệu, tra cứu repo IBM, xây dựng và chạy mã tham khảo, huấn luyện, tổng hợp số liệu, tạo giao diện, báo cáo và slide. Phần do nhóm tự thực hiện cần được bổ sung trung thực. Hướng dẫn mục 6 yêu cầu đóng góp thực chất vào mã và phân tích, cùng khả năng tự sửa và giải thích khi vấn đáp.")
    p("Tài liệu tham khảo", "h2")
    refs = [("IBM · Code Pattern, notebook và CSV cố định theo commit",IBM),
            ("IBM · Tệp CSV nguyên bản",IBM.replace("/tree/","/blob/")+"/data/Telco-Customer-Churn.csv"),
            ("scikit-learn · Tránh rò rỉ khi tiền xử lý","https://scikit-learn.org/1.7/common_pitfalls.html"),
            ("scikit-learn · Đánh giá mô hình phân loại","https://scikit-learn.org/1.7/modules/model_evaluation.html"),
            ("Streamlit · Tài liệu phát triển ứng dụng","https://docs.streamlit.io/develop")]
    for title,url in refs:
        p(f'<link color="{TEAL}" href="{url}">{title}</link>',"small")
    p("Học liệu nội bộ: Hướng dẫn thực hiện đồ án cuối kỳ, mục 3–8 và Phần B, đề tài 1. Slide tuần 1–2 về pandas/EDA, 3–4 về workflow và leakage, 5–6 về logistic/rừng cây, 9 về CV, 10 về lưu pipeline và demo. Tuần 7–8 là các phương pháp mở rộng.", "small")
    section("PHỤ LỤC", "Kiểu dữ liệu và tỷ lệ thiếu theo cột")
    profile = pd.read_csv(RESULTS / "data_profile.csv")
    table([["Cột nguồn", "Kiểu khi đọc CSV", "Số thiếu", "Tỷ lệ thiếu"]]+
          [[v.column, v.loaded_type, v.missing, f"{v.missing_pct:.3f}%"] for v in profile.itertuples()],
          [179,142,80,90])
    p("Đo sau khi bỏ khoảng trắng ở đầu/cuối, trước quy tắc xử lý tổng cước. Toàn bộ kết quả theo fold, dự đoán từng khách test và bảng mức giảm AP nằm trong thư mục results/.", "small")
    dest = ROOT / "docs/Bao_cao_Telco_Churn.pdf"
    doc = SimpleDocTemplate(str(dest), pagesize=A4, leftMargin=49, rightMargin=49, topMargin=51,
                            bottomMargin=43, title="Dự đoán khách hàng rời dịch vụ viễn thông")
    def footer(canvas, _doc):
        canvas.setFillColor(colors.HexColor(TEAL))
        canvas.setFont("DV", 8)
        canvas.drawString(49,25,"04224   /   TELCO CUSTOMER CHURN")
        canvas.drawRightString(A4[0]-49,25,str(canvas.getPageNumber()))
    doc.build(flow, onFirstPage=footer, onLaterPages=footer)
    print(dest)


if __name__ == "__main__":
    main()

