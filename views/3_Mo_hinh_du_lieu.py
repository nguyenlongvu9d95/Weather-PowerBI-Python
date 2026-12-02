"""Trang 3 - Mô hình hóa dữ liệu theo lược đồ sao và xem nhanh ."""
import plotly.express as px
import streamlit as st

import config
from src import cleaner, modeler

st.title(" Bước 3 - Mô hình dữ liệu (lược đồ sao)")

if not config.CLEAN_FILE.exists():
    st.warning("Chưa có dữ liệu sạch. Hãy làm **Bước 2** trước.")
    st.stop()

# Sơ đồ lược đồ sao
st.graphviz_chart(
    """
digraph {
    rankdir=LR; node [shape=box, style="rounded,filled", fontname="Arial"];
    Fact [label="Fact_ThoiTiet\\n(NgayKey, MaTP, MaThoiTiet,\\nNhietDo..., LuongMua...)", fillcolor="#FFE0B2"];
    Ngay [label="Dim_Ngay\\n(NgayKey)", fillcolor="#BBDEFB"];
    TP [label="Dim_ThanhPho\\n(MaTP)", fillcolor="#BBDEFB"];
    TT [label="Dim_ThoiTiet\\n(MaThoiTiet)", fillcolor="#BBDEFB"];
    Ngay -> Fact [label="1 : *"];
    TP -> Fact [label="1 : *"];
    TT -> Fact [label="1 : *"];
}
"""
)

if st.button(" Xây dựng mô hình & xuất file", type="primary"):
    tables = modeler.build_model(cleaner.load_clean())
    for message in modeler.check_model(tables):
        st.write(message)
    files = modeler.export(tables)
    st.success("Đã xuất: " + ", ".join(f.name for f in files))

if not config.MODEL_XLSX.exists():
    st.stop()

tables = modeler.load_model()

# Xem từng bảng
st.subheader("Các bảng trong mô hình")
tabs = st.tabs([f"{name} ({len(df):,} dòng)" for name, df in tables.items()])
for tab, (name, df) in zip(tabs, tables.items()):
    with tab:
        st.dataframe(df.head(200), hide_index=True, height=300)

with open(config.MODEL_XLSX, "rb") as f:
    st.download_button(" Tải file Excel mô hình", f, file_name=config.MODEL_XLSX.name)

# Xem nhanh bằng biểu đồ
st.subheader("Xem nhanh dữ liệu bằng các biểu đồ")
fact = tables["Fact_ThoiTiet"]
data = (
    fact.merge(tables["Dim_Ngay"], on="NgayKey")
        .merge(tables["Dim_ThanhPho"], on="MaTP")
)

monthly = data.groupby(["NamThang", "TenTP"], as_index=False)["NhietDoTB"].mean()
fig1 = px.line(monthly, x="NamThang", y="NhietDoTB", color="TenTP",
               title="Nhiệt độ trung bình theo tháng", labels={"NhietDoTB": "°C", "NamThang": "Tháng"})
st.plotly_chart(fig1, width="stretch")

left, right = st.columns(2)
rain = data.groupby("TenTP", as_index=False)["LuongMua"].sum().sort_values("LuongMua", ascending=False)
fig2 = px.bar(rain, x="TenTP", y="LuongMua", title="Tổng lượng mưa theo thành phố",
              labels={"LuongMua": "mm", "TenTP": ""})
left.plotly_chart(fig2, width="stretch")
