"""Schema shared by training, validation and real-time scoring."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/Telco-Customer-Churn.csv"
MODEL = ROOT / "artifacts/churn.joblib"
RESULTS = ROOT / "results"
SEED = 42
NUMERIC = ["tenure", "MonthlyCharges", "TotalCharges"]
ADDONS = ["OnlineSecurity", "OnlineBackup", "DeviceProtection", "TechSupport", "StreamingTV", "StreamingMovies"]
YES_NO = ["No", "Yes"]
CATEGORIES = {
    "Contract": ["Month-to-month", "One year", "Two year"],
    "InternetService": ["DSL", "Fiber optic", "No"],
    "PhoneService": YES_NO,
    "MultipleLines": [*YES_NO, "No phone service"],
    **{name: [*YES_NO, "No internet service"] for name in ADDONS},
    "PaperlessBilling": YES_NO,
    "PaymentMethod": ["Electronic check", "Mailed check", "Bank transfer (automatic)", "Credit card (automatic)"],
}
FEATURES = NUMERIC + list(CATEGORIES)
HASH = "16320c9c1ec72448db59aa0a26a0b95401046bef5d02fd3aeb906448e3055e91"
LABELS = {
    "tenure": "Thời gian sử dụng", "MonthlyCharges": "Cước tháng", "TotalCharges": "Tổng cước",
    "Contract": "Hợp đồng", "InternetService": "Kết nối Internet", "PhoneService": "Điện thoại",
    "MultipleLines": "Nhiều đường dây", "OnlineSecurity": "Bảo mật trực tuyến", "OnlineBackup": "Sao lưu",
    "DeviceProtection": "Bảo vệ thiết bị", "TechSupport": "Hỗ trợ kỹ thuật", "StreamingTV": "Truyền hình",
    "StreamingMovies": "Xem phim", "PaperlessBilling": "Hóa đơn điện tử", "PaymentMethod": "Thanh toán",
}
VI = {"Yes": "Có", "No": "Không", "Month-to-month": "Từng tháng", "One year": "Một năm",
      "Two year": "Hai năm", "Fiber optic": "Cáp quang", "No internet service": "Không dùng Internet",
      "No phone service": "Không dùng điện thoại", "Electronic check": "Séc điện tử",
      "Mailed check": "Séc giấy", "Bank transfer (automatic)": "Chuyển khoản tự động",
      "Credit card (automatic)": "Thẻ tín dụng tự động"}


def clean_features(frame):
    """Stateless transformer. Raise on malformed inputs instead of silently imputing typos."""
    missing = sorted(set(FEATURES) - set(frame))
    if missing:
        raise ValueError("Thiếu cột " + ", ".join(missing))
    x = frame.loc[:, FEATURES].copy()
    if x.empty:
        raise ValueError("Cần ít nhất một hồ sơ.")
    for name in NUMERIC:
        raw = x[name].astype("string").str.strip()
        blank = raw.isna() | raw.eq("").fillna(False)
        nums = pd.to_numeric(raw, errors="coerce").astype(float)
        if name == "TotalCharges":
            nums = nums.mask(blank & x.tenure.eq(0), 0.0)
        if (~np.isfinite(nums) | nums.lt(0)).any():
            raise ValueError(f"{name} phải là số hữu hạn, không âm. Tổng cước chỉ được bỏ trống ở tháng 0.")
        x[name] = nums
    if x.tenure.mod(1).ne(0).any():
        raise ValueError("tenure phải là số tháng nguyên.")
    for name, allowed in CATEGORIES.items():
        x[name] = x[name].astype("string").str.strip()
        if not x[name].isin(allowed).all():
            raise ValueError(f"{name} chỉ nhận các giá trị: {', '.join(allowed)}.")
    for name in ADDONS:
        if (x.InternetService.eq("No") != x[name].eq("No internet service")).any():
            raise ValueError(f"{name} phải khớp với tình trạng dùng Internet.")
    if (x.PhoneService.eq("No") != x.MultipleLines.eq("No phone service")).any():
        raise ValueError("MultipleLines phải khớp với PhoneService.")
    return x

