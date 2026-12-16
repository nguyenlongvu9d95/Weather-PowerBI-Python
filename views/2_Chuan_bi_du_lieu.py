"""Trang 2  Chuẩn bị (làm sạch) dữ liệu bằng pandas."""
import json
from functools import partial

import pandas as pd
import streamlit as st

import config
from src import cleaner, pipeline_state

st.title(" Bước 2 - Chuẩn bị dữ liệu")

has_raw = any(config.RAW_DIR.glob("*.json"))
if not has_raw:
    st.warning("Chưa có dữ liệu thô. Hãy làm **Bước 1 - Thu thập** trước.")

st.markdown(
    """
Các bước làm sạch được thực hiện:
1. Ghép JSON của các thành phố thành một bảng, đổi tên cột sang tiếng Việt
2. Ép kiểu dữ liệu (ngày, số), đổi thời gian nắng từ **giây → giờ**
3. Xoá dòng trùng lặp, loại giá trị ngoài khoảng hợp lý
4. Điền giá trị thiếu trong từng thành phố (mưa → 0, mã thời tiết → mã gần nhất trước đó hoặc mã kế tiếp nếu thiếu ở đầu chuỗi, các số đo khác → nội suy)
5. Tạo cột mới: **BienDoNhiet**, **NgayMua**
"""
)

if st.button(" Làm sạch dữ liệu", type="primary", disabled=not has_raw):
    try:
        with st.spinner("Đang xử lý..."):
            cleaner.run()
    except (OSError, ValueError, KeyError) as error:
        st.error(f"Không thể làm sạch dữ liệu. {error}")
    else:
        st.success("Đã làm sạch và lưu file " + config.CLEAN_FILE.name)

if not config.CLEAN_FILE.exists() or not config.QUALITY_FILE.exists():
    st.stop()

version = pipeline_state.clean_version()
if not version:
    st.warning(pipeline_state.STALE_CLEAN)
try:
    with open(config.QUALITY_FILE, encoding="utf-8") as f:
        report = json.load(f)
    df = cleaner.load_clean()
except (OSError, ValueError) as error:
    st.error(f"Không đọc được dữ liệu sạch. Hãy chạy lại bước 2. {error}")
    st.stop()

st.subheader("Báo cáo chất lượng dữ liệu")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Số dòng ban đầu", f"{report['so_dong_ban_dau']:,}")
c2.metric("Số dòng sau làm sạch", f"{report['so_dong_sau_lam_sach']:,}")
c3.metric("Dòng trùng đã xoá", report["so_dong_trung_da_xoa"])
c4.metric("Số thành phố", report["so_thanh_pho"])
st.caption(f"Khoảng thời gian: {report['tu_ngay']} – {report['den_ngay']}")

left, right = st.columns(2)
with left:
    st.markdown("**Giá trị thiếu (trước → sau khi xử lý)**")
    missing = pd.DataFrame({
        "Trước": pd.Series(report["gia_tri_thieu_truoc"], dtype="int64"),
        "Sau": pd.Series(report["gia_tri_thieu_sau"], dtype="int64"),
    }).fillna(0).astype(int)
    if missing.empty:
        st.write("Không có giá trị thiếu ")
    else:
        st.dataframe(missing)
with right:
    st.markdown("**Giá trị ngoài khoảng hợp lý (đã loại bỏ)**")
    st.dataframe(pd.Series(report["gia_tri_bat_thuong"], name="Số giá trị"))

# Xem dữ liệu đã xử lý
st.subheader("Dữ liệu sau khi làm sạch")
tab1, tab2, tab3 = st.tabs(["Bảng dữ liệu", "Thống kê mô tả", "Kiểu dữ liệu"])
with tab1:
    city = st.selectbox("Lọc theo thành phố", ["Tất cả"] + sorted(df["MaTP"].unique()))
    view = df if city == "Tất cả" else df[df["MaTP"] == city]
    st.dataframe(view, hide_index=True, height=350)
with tab2:
    st.dataframe(df.select_dtypes("number").describe().round(2))
with tab3:
    st.dataframe(df.dtypes.astype(str).rename("Kiểu dữ liệu"))

st.download_button(
    "Tải file CSV đã làm sạch",
    data=partial(pipeline_state.download_file, config.CLEAN_FILE, version),
    file_name="weather_clean.csv",
    mime="text/csv",
    disabled=not version or version != pipeline_state.clean_version(),
)
