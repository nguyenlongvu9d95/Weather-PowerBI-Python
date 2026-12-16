"""Trang 4 - Sinh file và mở PowerBI desktop."""
import sys
from functools import partial

import streamlit as st

import config
from src import modeler, pipeline_state, powerbi

st.title(" Bước 4 - Kết nối Power BI Desktop")

if not config.MODEL_XLSX.exists():
    st.warning("Chưa có mô hình dữ liệu. Hãy làm **Bước 3** trước.")
    st.stop()

version = pipeline_state.clean_version()
warning = pipeline_state.model_warning()
if warning:
    st.warning(warning)
else:
    st.info(pipeline_state.REFRESH)

if st.button(" Tạo các file cho Power BI", type="primary", disabled=bool(warning)) and not warning:
    powerbi.create_pbids()
    powerbi.create_theme()
    powerbi.create_dax_script()
    powerbi.create_m_queries(modeler.load_model())
    st.success(f"Đã tạo các file trong thư mục `{config.POWERBI_DIR}`")

if not powerbi.PBIDS_FILE.exists():
    st.stop()

# Mở Power BI
st.subheader(" Mở Power BI Desktop với dữ liệu đã kết nối sẵn")
st.write("Nút dưới đây mở file `.pbids` → Power BI hiện cửa sổ **Bộ điều hướng** với 4 bảng.")
is_windows = sys.platform == "win32"
if st.button(" Mở Power BI Desktop", disabled=not is_windows or bool(warning)) and not warning:
    try:
        powerbi.open_in_powerbi(powerbi.PBIDS_FILE)
        st.success("Đã gửi lệnh mở Power BI Desktop, chờ vài giây...")
    except Exception as e:
        st.error(f"Không mở được: {e}")
if not is_windows:
    st.caption("(Nút chỉ dùng được trên Windows)")

# Hiển thị nội dung các file
def show_file(title, path, language, note):
    """Hiển thị một file đã sinh: tiêu đề, ghi chú, nội dung và nút tải về."""
    with st.expander(title, expanded=False):
        st.markdown(note)
        text = path.read_text(encoding="utf-8")
        st.code(text, language=language)
        st.download_button(f" Tải {path.name}", partial(pipeline_state.download_file, path, version),
                           file_name=path.name, key=path.name, disabled=bool(warning))

st.subheader(" Các file đã tạo")
show_file(" weather_model.pbids - thông tin kết nối", powerbi.PBIDS_FILE, "json",
        "Nhấp đúp file này trong File Explorer cũng mở được Power BI Desktop.")
show_file(" measures.dax - script tạo measure", powerbi.DAX_FILE, "sql",
        "Power BI → chế độ xem **Truy vấn DAX** → dán → **Chạy** → bấm **Cập nhật mô hình**.")
show_file(" theme_thoi_tiet.json - chủ đề màu", powerbi.THEME_FILE, "json",
        "Power BI → thẻ **Xem** → **Chủ đề** → **Duyệt tìm chủ đề** → chọn file này.")
show_file(" power_query.m - cách kết nối thay thế bằng Power Query", powerbi.M_FILE, "text",
        "Dùng khi muốn đọc từng file CSV thay cho file Excel.")
