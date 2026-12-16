"""Trang 3 - Mô hình hóa dữ liệu theo lược đồ sao và xem nhanh ."""
from functools import partial

import plotly.express as px
import streamlit as st

import config
from src import modeler, pipeline_state

st.title(" Bước 3 - Mô hình dữ liệu (lược đồ sao)")

current = pipeline_state.clean_version()
if not config.CLEAN_FILE.exists():
    st.warning("Chưa có dữ liệu sạch. Hãy làm **Bước 2** trước.")
elif not current:
    st.warning(pipeline_state.STALE_CLEAN)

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

if st.button(" Xây dựng mô hình & xuất file", type="primary", disabled=not current):
    try:
        messages, files = modeler.run()
    except (OSError, ValueError, KeyError) as error:
        st.error(f"Không thể xuất mô hình. {error}")
    else:
        for message in messages:
            st.write(message)
        st.success("Đã xuất: " + ", ".join(f.name for f in files))
        st.info(pipeline_state.REFRESH)

if not config.MODEL_XLSX.exists():
    st.stop()

warning = pipeline_state.model_warning()
if warning:
    st.warning("Đang xem mô hình cũ. " + warning)
try:
    tables = modeler.load_model()
except (OSError, ValueError) as error:
    st.error(f"Không đọc được mô hình. Hãy tạo lại ở bước 3. {error}")
    st.stop()

# Xem từng bảng
st.subheader("Các bảng trong mô hình")
tabs = st.tabs([f"{name} ({len(df):,} dòng)" for name, df in tables.items()])
for tab, (name, df) in zip(tabs, tables.items()):
    with tab:
        st.dataframe(df.head(200), hide_index=True, height=300)

if not warning:
    st.download_button(
        " Tải file Excel mô hình",
        partial(pipeline_state.download_file, config.MODEL_XLSX, current),
        file_name=config.MODEL_XLSX.name,
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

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
