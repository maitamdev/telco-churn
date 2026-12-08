"""Local Streamlit entry point. Run with python -m streamlit run app.py."""
import json
from io import BytesIO

import joblib
import pandas as pd
import streamlit as st

from telco.interface import (glyph, heading, install_style, percent, scenario_panel, score_panel,
                             section, validation_matrix)
from telco.schema import ADDONS, CATEGORIES, FEATURES, LABELS, MODEL, RESULTS, VI

st.set_page_config(page_title="Telco Care · Chăm sóc thuê bao", page_icon=":material/cell_tower:",
                   layout="wide")

PAGES = ["Dự báo một thuê bao", "Chấm điểm từ CSV", "Kiểm chứng mô hình"]


@st.cache_resource
def load_model(stamp):
    return joblib.load(MODEL)


@st.cache_data
def read_results(stamp):
    return json.loads((RESULTS / "metrics.json").read_text(encoding="utf-8"))


def option(col, name, choices=None, disabled=False):
    allowed = CATEGORIES[name] if choices is None else choices
    return col.selectbox(LABELS[name], allowed, format_func=lambda v: VI.get(v, v),
                         key=name, index=None, placeholder="Chọn giá trị", disabled=disabled)


def start_profile(example=False):
    """Only the explicit example action supplies prefilled customer attributes."""
    values = dict.fromkeys(name for name in FEATURES if name not in ADDONS)
    values["addons"] = []
    if example:
        values.update({
            "tenure": 3, "MonthlyCharges": 79.9, "TotalCharges": 239.7,
            "Contract": "Month-to-month", "InternetService": "DSL", "PhoneService": "No",
            "MultipleLines": "No phone service", "PaymentMethod": "Electronic check",
            "PaperlessBilling": "No", "addons": [],
        })
    st.session_state.update(values)
    st.session_state["profile_inputs"] = values.copy()
    st.session_state["example_profile"] = example


def customer_inputs():
    contract, services = st.columns([1.08, 1], gap="medium")
    row = {}
    with contract.container(key="contract-card"):
        section("receipt_long", "Hợp đồng và cước")
        a, b = st.columns(2)
        row["Contract"] = option(a, "Contract")
        row["tenure"] = b.number_input("Thời gian sử dụng (tháng)", min_value=0, value=None,
                                       step=1, key="tenure", placeholder="Nhập số tháng")
        row["MonthlyCharges"] = a.number_input("Cước tháng (USD)", min_value=0., value=None, placeholder="Nhập cước tháng",
                                               step=1., key="MonthlyCharges")
        row["TotalCharges"] = b.number_input("Tổng cước đã ghi nhận (USD)", min_value=0., value=None, placeholder="Nhập tổng cước",
                                             step=1., key="TotalCharges")
        row["PaymentMethod"] = option(a, "PaymentMethod")
        row["PaperlessBilling"] = option(b, "PaperlessBilling")
    with services.container(key="services-card"):
        section("settings_input_antenna", "Dịch vụ đang dùng")
        a, b = st.columns(2)
        row["InternetService"] = option(a, "InternetService")
        row["PhoneService"] = option(b, "PhoneService")
        phone = row["PhoneService"]
        if phone == "Yes":
            if st.session_state.get("MultipleLines") == "No phone service":
                st.session_state["MultipleLines"] = None
            row["MultipleLines"] = option(b, "MultipleLines", ["No", "Yes"])
        else:
            row["MultipleLines"] = "No phone service" if phone == "No" else None
        online = row["InternetService"] in ("DSL", "Fiber optic")
        selected = []
        if online:
            selected = a.multiselect("Dịch vụ Internet đi kèm", ADDONS, format_func=LABELS.get,
                                     key="addons", placeholder="Chọn dịch vụ")
            row.update({k: "Yes" if k in selected else "No" for k in ADDONS})
        elif row["InternetService"] == "No":
            a.caption("Thuê bao chưa đăng ký Internet.")
            row.update(dict.fromkeys(ADDONS, "No internet service"))
        else:
            row.update(dict.fromkeys(ADDONS, None))
        st.caption("Các dịch vụ đi kèm được tính theo kết nối Internet và điện thoại của thuê bao.")
    st.session_state["profile_inputs"] = {k: row[k] for k in FEATURES if k not in ADDONS}
    st.session_state["profile_inputs"]["addons"] = selected
    return row


def entry(pipe, threshold, model):
    heading("Dự báo rời mạng", "Nhập hồ sơ thuê bao để tính rủi ro và xác định mức ưu tiên chăm sóc.", model)
    controls = st.container(horizontal=True)
    summary = st.container()
    row = customer_inputs()
    with controls:
        st.button("Nhập thuê bao mới", on_click=start_profile, icon=":material/person_add:")
        if not any(v is not None and v != [] for v in st.session_state.get("profile_inputs", {}).values()):
            st.button("Điền hồ sơ ví dụ", key="load_example", on_click=start_profile, args=(True,),
                      icon=":material/science:")
        if st.session_state.get("example_profile"):
            st.caption("Đang dùng hồ sơ ví dụ để trình bày.")
    missing = [LABELS[name] for name in FEATURES if row[name] is None and name not in ADDONS
               and not (name == "TotalCharges" and row["tenure"] == 0)]
    if missing:
        with summary:
            st.info("Điểm dự báo sẽ xuất hiện khi bạn nhập đủ thông tin hợp đồng, cước và dịch vụ.")
        return
    contracts = CATEGORIES["Contract"]
    scenarios = pd.DataFrame([{**row, "Contract": name} for name in contracts])
    scores = pipe.predict_proba(scenarios)[:, 1]
    score = float(scores[contracts.index(row["Contract"])])
    with summary:
        risk, comparison = st.columns([1.08, 1], gap="medium")
        with risk:
            score_panel(score, threshold)
        with comparison:
            scenario_panel(contracts, scores, row["Contract"], VI)
    if row["tenure"] > 72 or not 18.25 <= row["MonthlyCharges"] <= 118.75 or (row["TotalCharges"] or 0) > 8684.8:
        st.info("Hồ sơ có giá trị ngoài khoảng quan sát của bộ mẫu IBM. Hãy đối chiếu lại trước khi sử dụng điểm.")
    with st.expander("Cách đọc dự báo", icon=":material/info:"):
        st.write("Mô hình tính xác suất từ 15 đặc trưng. Khi điểm bằng hoặc vượt ngưỡng liên hệ, thuê bao được ưu tiên chăm sóc. Ba kịch bản giữ nguyên cước và các dịch vụ còn lại. Tác động thực tế của việc đổi hợp đồng cần đo bằng một thử nghiệm giữ chân.")
    record = pd.DataFrame([{**row, "risk_score": score, "priority": score >= threshold,
                            "threshold": threshold, "model": model}])
    st.download_button("Xuất kết quả thuê bao", record.to_csv(index=False).encode("utf-8-sig"),
                       "du_bao_thue_bao.csv", "text/csv", icon=":material/download:")


def batch(pipe, threshold, model):
    heading("Chấm điểm từ CSV", "Xếp hạng danh sách thuê bao theo xác suất rời dịch vụ.", model)
    with st.container(key="upload-card"):
        section("upload_file", "Nhập danh sách thuê bao")
        st.caption("Mỗi dòng tương ứng một thuê bao. Dùng 15 cột như tệp mẫu và thêm customerID nếu cần đối soát.")
        upload = st.file_uploader("Chọn tệp CSV UTF-8", type="csv")
        fields = ["customerID", *FEATURES]
        with st.container(horizontal=True):
            st.download_button("Tải biểu mẫu CSV trống", pd.DataFrame(columns=fields).to_csv(index=False).encode("utf-8-sig"),
                               "bieu_mau_thue_bao.csv", "text/csv", icon=":material/download:")
            if (RESULTS / "holdout.csv").is_file():
                sample = pd.read_csv(RESULTS / "holdout.csv", nrows=3)[fields]
                st.download_button("Tải mẫu 3 hồ sơ IBM", sample.to_csv(index=False).encode("utf-8-sig"),
                                   "mau_thue_bao.csv", "text/csv", icon=":material/download:")
        with st.expander("Tên cột và giá trị hợp lệ"):
            st.caption("Dùng số tháng nguyên cho tenure, USD cho MonthlyCharges và TotalCharges. Tổng cước có thể để trống khi tenure bằng 0. customerID là cột tùy chọn.")
            st.table(pd.DataFrame([{"Cột": name, "Ý nghĩa": LABELS[name], "Giá trị": ", ".join(allowed)}
                                   for name, allowed in CATEGORIES.items()]))
    if upload is None:
        return
    try:
        frame = pd.read_csv(BytesIO(upload.getvalue()), dtype={"customerID": str}, encoding="utf-8-sig")
        scores = pipe.predict_proba(frame)[:, 1]
    except (ValueError, UnicodeError, pd.errors.ParserError) as exc:
        st.error(f"Chưa thể chấm điểm. {exc}")
        return
    result = frame.loc[:, [c for c in ["customerID", *FEATURES] if c in frame]].copy()
    result["risk_score"] = scores
    result["priority"] = scores >= threshold
    result["threshold"] = threshold
    result["model"] = model
    result = result.sort_values("risk_score", ascending=False, kind="stable")
    with st.container(key="queue"):
        section("contact_phone", "Danh sách chăm sóc")
        a, b, c = st.columns(3)
        priority_count = int(result.priority.sum())
        a.metric("Tổng thuê bao", len(result))
        b.metric("Ưu tiên liên hệ", priority_count)
        c.metric("Theo dõi định kỳ", len(result) - priority_count)
        st.caption(f"Sắp theo rủi ro giảm dần. Ngưỡng liên hệ hiện tại là {threshold:.0%}.")
        view = pd.DataFrame({
            "Dòng dữ liệu": result.index + 1,
            "Quyết định": result.priority.map({True: "Ưu tiên liên hệ", False: "Theo dõi định kỳ"}),
            "Rủi ro (%)": result.risk_score * 100,
            "Hợp đồng": result.Contract.astype(str).str.strip().map(VI),
            "Số tháng sử dụng": result.tenure,
        }, index=result.index)
        if "customerID" in result:
            view.insert(0, "Mã thuê bao", result.customerID)
        st.dataframe(view, hide_index=True, width="stretch", column_config={
            "Rủi ro (%)": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.1f%%")})
        st.download_button("Tải kết quả CSV", result.to_csv(index=False).encode("utf-8-sig"),
                           "ket_qua.csv", "text/csv", icon=":material/download:", type="primary")


def evaluation(m, threshold, model):
    heading("Kiểm chứng mô hình", "Đo tác động của ngưỡng liên hệ và đối chiếu kết quả kiểm thử.", model)
    pred = pd.read_csv(RESULTS / "validation.csv")
    flag, actual = pred.score >= threshold, pred.y.eq(1)
    tp, fp = int((actual & flag).sum()), int((~actual & flag).sum())
    fn, tn = int((actual & ~flag).sum()), int((~actual & ~flag).sum())
    with st.container(key="validation-card"):
        section("tune", "Hiệu quả của ngưỡng liên hệ")
        st.caption(f"Ngưỡng {threshold:.0%} trên {len(pred):,} hồ sơ validation. Chỉnh ngưỡng ở thanh điều hướng để so sánh.".replace(",", "."))
        a, b, c = st.columns(3)
        a.metric("Số lượt liên hệ", tp + fp)
        b.metric("Liên hệ đúng · Precision", percent(tp/(tp+fp)) if tp+fp else "—",
                 help="Trong số người được ưu tiên liên hệ, bao nhiêu người thực tế rời?")
        c.metric("Phát hiện khách rời · Recall", percent(tp/(tp+fn)),
                 help="Trong số khách thực tế rời, mô hình đã phát hiện bao nhiêu người?")
        validation_matrix(tn, fp, fn, tp)
    with st.container(key="test-card"):
        section("fact_check", "Kết quả trên tập kiểm thử")
        st.caption(f"{m['split']['test']['n']:,} thuê bao test. Mỗi mô hình dùng ngưỡng đã khóa trước khi kiểm thử. AP đo chất lượng xếp hạng.".replace(",", "."))
        table = pd.DataFrame(m["test"]).T[["threshold", "ap", "precision", "recall", "f1", "accuracy"]]
        table.columns = ["Ngưỡng", "AP", "Precision", "Recall", "F₁", "Accuracy"]
        st.dataframe(table.style.format("{:.3f}"), width="stretch")
    with st.expander("Xem 6 hình EDA trên tập train", icon=":material/bar_chart:"):
        columns = st.columns(2)
        for i, item in enumerate(m["eda"]):
            columns[i % 2].image(str(RESULTS / item["figure"]), caption=item["note"])


def main():
    install_style()
    if not MODEL.is_file():
        st.error("Hãy chạy python -m telco.train trong thư mục dự án để tạo mô hình.")
        st.stop()
    bundle = load_model(MODEL.stat().st_mtime_ns)
    with st.sidebar:
        st.html(f'<div class="tc-brand"><span class="tc-brand-mark">{glyph("cell_tower")}</span>'
                '<div><strong>Telco Care</strong><small>Chăm sóc thuê bao</small></div></div>')
        st.html('<p class="tc-nav-label">Không gian làm việc</p>')
        page = st.radio("Chức năng", PAGES, key="nav", label_visibility="collapsed", width="stretch")
        with st.container(key="policy-box"):
            st.html(f'<div class="tc-policy-title">{glyph("tune")}Chính sách liên hệ</div>')
            threshold = st.slider("Ngưỡng ưu tiên liên hệ", 1, 99, round(bundle["threshold"] * 100),
                                  format="%d%%", key="policy") / 100
            st.html(f'<p class="tc-side-note">Ngưỡng chọn trên tập validation là <strong>{bundle["threshold"]:.0%}</strong>.</p>')
        st.html(f'<div class="tc-source">{glyph("database")}<div><small>Dữ liệu huấn luyện</small>'
                '<strong>IBM Telco Customer Churn</strong></div></div>')
    # Widgets are removed on other pages. Restore the whole profile once on return,
    # including dependent services whose old widget keys may still exist.
    if page == PAGES[0] and st.session_state.get("last_page") != page:
        st.session_state.update(st.session_state.get("profile_inputs", {}))
    st.session_state["last_page"] = page
    if page == PAGES[0]:
        entry(bundle["pipeline"], threshold, bundle["name"])
    elif page == PAGES[1]:
        batch(bundle["pipeline"], threshold, bundle["name"])
    else:
        if not all((RESULTS / name).is_file() for name in ("metrics.json", "validation.csv")):
            st.info("Chạy python -m telco.train để tạo số liệu kiểm chứng.")
            return
        evaluation(read_results((RESULTS / "metrics.json").stat().st_mtime_ns), threshold, bundle["name"])


if __name__ == "__main__":
    main()

