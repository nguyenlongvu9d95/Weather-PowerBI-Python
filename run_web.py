"""Chạy web - chạy bằng lệnh:  streamlit run run_web.py

Cấu hình trang và khai báo menu điều hướng.
Nội dung của từng trang nằm trong thư mục views/.
"""
import streamlit as st

st.set_page_config(page_title="Phân tích thời tiết các thành phố lớn ở Việt Nam với Power BI", layout="wide")

pages = [
    st.Page("views/0_Trang_chu.py", title="Trang chủ", default=True),
    st.Page("views/1_Thu_thap_du_lieu.py", title="1. Thu thập dữ liệu"),
    st.Page("views/2_Chuan_bi_du_lieu.py", title="2. Chuẩn bị dữ liệu"),
    st.Page("views/3_Mo_hinh_du_lieu.py", title="3. Mô hình dữ liệu"),
    st.Page("views/4_Ket_noi_Power_BI.py", title="4. Kết nối Power BI"),
    st.Page("views/5_Truy_van_DAX.py", title="5. Truy vấn DAX"),
]

st.navigation(pages).run()