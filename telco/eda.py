"""Training-only descriptive exhibits, also embedded in the report."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .schema import RESULTS, VI, clean_features


def make_figures(frame):
    folder = RESULTS / "figures"
    folder.mkdir(exist_ok=True)
    clean = clean_features(frame)
    clean["churn"] = frame.Churn.eq("Yes").astype(int)
    notes = []
    specs = [
        ("01-label", frame.Churn.map({"Yes": "Rời", "No": "Ở lại"}), "Phân bố nhãn", "Trạng thái"),
        ("02-contract", clean.Contract.map(VI), "Thời hạn hợp đồng", "Loại hợp đồng"),
        ("03-tenure", pd.cut(clean.tenure, [-1, 12, 24, 48, np.inf], labels=["0–12", "13–24", "25–48", "49 trở lên"]), "Thời gian sử dụng", "Số tháng"),
        ("04-monthly", pd.cut(clean.MonthlyCharges, [0, 40, 70, 100, np.inf], right=False,
                              labels=["Dưới 40", "40–<70", "70–<100", "Từ 100"]), "Cước hằng tháng", "USD/tháng"),
        ("05-internet", clean.InternetService.replace({"Fiber optic": "Cáp quang", "No": "Không dùng"}), "Kết nối Internet", "Loại kết nối"),
        ("06-support", clean.TechSupport.replace({"Yes": "Có hỗ trợ", "No": "Thiếu hỗ trợ", "No internet service": "Không Internet"}), "Hỗ trợ kỹ thuật", "Trạng thái hỗ trợ"),
    ]
    for i, (slug, group, title, xlabel) in enumerate(specs):
        counts = clean.groupby(group, observed=True).churn.agg(["size", "sum", "mean"])
        if i == 0:
            rates = counts["size"] / len(clean) * 100
            note = f"{counts.loc['Rời','size']} trong {len(clean)} khách rời dịch vụ ({rates['Rời']:.1f}%). Baseline đoán ở lại sẽ bỏ sót toàn bộ nhóm này."
        else:
            rates = counts["mean"] * 100
            high, low = rates.idxmax(), rates.idxmin()
            note = f"Nhóm “{high}” có {int(counts.loc[high,'sum'])}/{int(counts.loc[high,'size'])} khách rời ({rates[high]:.1f}%), so với {rates[low]:.1f}% ở nhóm “{low}”."
        fig, ax = plt.subplots(figsize=(6, 3.05), layout="constrained")
        bars = ax.bar(rates.index.astype(str), rates, width=.57,
                      color=["#0c7166" if v == rates.max() else "#7da6b3" for v in rates])
        ax.bar_label(bars, labels=[f"{v:.1f}%" for v in rates], padding=3, fontsize=10)
        ax.set(xlabel=xlabel, ylabel="Tỷ trọng khách (%)" if i == 0 else "Tỷ lệ rời trong nhóm (%)",
               ylim=(0, max(rates)*1.25), title=title)
        ax.spines[["top","right"]].set_visible(False)
        ax.set_axisbelow(True)
        ax.yaxis.grid(alpha=.18)
        fig.savefig(folder / f"{slug}.png", dpi=155)
        plt.close(fig)
        notes.append({"figure": f"figures/{slug}.png", "title": title, "note": note,
                      "groups": {str(key): {"n": int(r["size"]), "yes": int(r["sum"])} for key,r in counts.iterrows()}})
    return notes

