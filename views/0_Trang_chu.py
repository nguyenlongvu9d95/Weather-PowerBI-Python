"""Trang chủ"""
import streamlit as st

import config

st.title(" Phân tích dữ liệu thời tiết Việt Nam với Python & Power BI")
st.write(
    "Ứng dụng thu thập dữ liệu thời tiết lịch sử của các thành phố Việt Nam từ "
    "**Open-Meteo API**, làm sạch và mô hình hoá dữ liệu bằng **pandas**, sau đó "
    "kết nối với **Power BI Desktop** để xử lý, trực quan hoá và xây dựng dashboard."
)

st.subheader("Quy trình")
steps = [
    ("1. Thu thập", "Gọi API, lưu JSON thô", "views/1_Thu_thap_du_lieu.py"),
    ("2. Chuẩn bị", "Làm sạch bằng pandas", "views/2_Chuan_bi_du_lieu.py"),
    ("3. Mô hình", "Mô hình, lược đồ, xuất Excel", "views/3_Mo_hinh_du_lieu.py"),
    ("4. Power BI", "Mở Power BI và kết nối dữ liệu đã xử lý", "views/4_Ket_noi_Power_BI.py"),
    ("5. Truy vấn DAX", "Truy vấn dữ liệu từ PowerBI ", "views/5_Truy_van_DAX.py"),
]
columns = st.columns(len(steps))
for col, (title, desc, page) in zip(columns, steps):
    with col:
        with st.container(border=True):
            st.markdown(f"**{title}**")
            st.caption(desc)
            st.page_link(page, label="Mở trang")
