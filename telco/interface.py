"""Presentation components for the Streamlit workspace."""
from base64 import b64encode
from html import escape
from math import cos, pi, sin
from pathlib import Path

import streamlit as st


def install_style():
    st.html(Path(__file__).with_name("workspace.css"))


def glyph(name):
    return f'<span class="tc-icon" aria-hidden="true">{name}</span>'


def percent(value):
    return f"{value:.1%}".replace(".", ",")


def heading(title, subtitle, model):
    st.html(f"""<header class="tc-heading">
      <div><h1>{escape(title)}</h1><p>{escape(subtitle)}</p></div>
      <span class="tc-model" title="Mô hình đã nạp và sẵn sàng dự đoán">
      <i></i>{escape(model)}</span></header>""")


def section(icon, title):
    st.html(f'<h2 class="tc-section"><span>{glyph(icon)}</span>{escape(title)}</h2>')


def gauge(score, cutoff):
    """Semicircle in probability units. The gold tick marks the operating threshold."""
    def point(value, radius):
        angle = pi * (1 - value)
        return 92 + radius*cos(angle), 93 - radius*sin(angle)

    end_x, end_y = point(score, 72)
    start_x, start_y = point(cutoff, 61)
    tip_x, tip_y = point(cutoff, 83)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 184 114">
      <path d="M20 93 A72 72 0 0 1 164 93" fill="none" stroke="#467a73" stroke-width="12" stroke-linecap="round"/>
      <path d="M20 93 A72 72 0 0 1 164 93" fill="none" stroke="#a3f6cc" stroke-width="12"
        stroke-linecap="round" pathLength="100" stroke-dasharray="{score*100:.5f} 101"/>
      <path d="M{start_x:.2f} {start_y:.2f} L{tip_x:.2f} {tip_y:.2f}" stroke="#ffcb74" stroke-width="3"/>
      <circle cx="{end_x:.2f}" cy="{end_y:.2f}" r="4.2" fill="#ecfff6"/>
      <g font-family="Arial,sans-serif" font-size="12" fill="#cde7da"><text x="18" y="113" text-anchor="middle">0</text><text x="164" y="113" text-anchor="middle">100%</text>
      </g></svg>"""
    data = b64encode(svg.encode("utf-8")).decode("ascii")
    return f'<img class="tc-gauge" alt="" src="data:image/svg+xml;base64,{data}">'


def score_panel(score, cutoff):
    priority = score >= cutoff
    action = "Ưu tiên liên hệ" if priority else "Theo dõi định kỳ"
    diff = abs(score - cutoff) * 100
    relation = "cao hơn" if priority else "thấp hơn"
    distance = f"{diff:.1f}".replace(".", ",")
    description = f"{relation.capitalize()} ngưỡng {distance} điểm phần trăm."
    if abs(score - cutoff) < 0.0005:
        description = "Điểm xấp xỉ ngưỡng liên hệ."
    with st.container(key="risk-panel"):
        st.metric("Xác suất rời dịch vụ ước tính", percent(score))
        st.html(f"""<div class="tc-dial">{gauge(score, cutoff)}</div>
          <div class="tc-decision"><span class="tc-action {'priority' if priority else 'routine'}">
          {glyph('call' if priority else 'visibility')}{action}</span>
          <span>{escape(description)}</span></div>
          <div class="tc-threshold"><span><i></i>Ngưỡng liên hệ</span><strong>{cutoff:.0%}</strong></div>""")


def scenario_panel(contracts, scores, selected, labels):
    with st.container(key="scenario-panel"):
        section("compare_arrows", "So sánh kỳ hạn hợp đồng")
        st.html('<p class="tc-help">Điểm dự báo khi chỉ thay đổi kỳ hạn trên cùng hồ sơ.</p>')
        rows = []
        for name, score in zip(contracts, scores):
            active = name == selected
            rows.append(f"""<div class="tc-scenario {'current' if active else ''}">
              <span>{escape(labels[name])}</span>
              <div class="tc-bar" aria-hidden="true"><b style="width:{score*100:.4f}%"></b></div>
              <strong>{percent(score)}</strong></div>""")
        st.html(f"""<div class="tc-comparison">{"".join(rows)}</div>
          <div class="tc-key"><i></i> Hợp đồng đang chọn</div>""")


def validation_matrix(tn, fp, fn, tp):
    st.html(f"""<table class="tc-matrix"><caption>Phân bố quyết định trên tập validation</caption>
      <thead><tr><th scope="col">Thực tế</th><th scope="col">Theo dõi</th><th scope="col">Ưu tiên liên hệ</th></tr></thead>
      <tbody><tr><th scope="row">Ở lại</th><td class="correct"><b>{tn}</b>Đúng</td><td><b>{fp}</b>Liên hệ nhầm</td></tr>
      <tr><th scope="row">Rời mạng</th><td><b>{fn}</b>Bỏ sót</td><td class="correct"><b>{tp}</b>Phát hiện đúng</td></tr></tbody></table>""")

