"""Trang 5 - Gửi truy vấn DAX tới PowerBI Desktop đang mở."""
import plotly.express as px
import streamlit as st

from src import pbi_query, powerbi

st.title(" Bước 5 - Truy vấn dữ liệu từ Power BI Desktop")
st.write(
    "Mở file báo cáo (.pbix) trong Power BI Desktop, sau đó ứng dụng sẽ tìm phiên đang chạy "
    "và gửi truy vấn **DAX** tới mô hình dữ liệu của Power BI."
)

# Tìm phiên Power BI đang chạy
instances = powerbi.find_local_instances()
running = [i for i in instances if i["running"]]

if running:
    port = st.selectbox(
        "Phiên Power BI Desktop đang mở",
        [i["port"] for i in running],
        format_func=lambda p: next(f"Cổng {p} - mở lúc {i['modified']}" for i in running if i["port"] == p),
    ) or 0   # selectbox có thể trả về None -> đổi thành 0
else:
    st.warning("Không tìm thấy Power BI Desktop đang mở. Bạn có thể nhập cổng thủ công (xem bằng DAX Studio).")
    port = st.number_input("Cổng (port)", min_value=0, max_value=65535, value=0, step=1)

# Soạn truy vấn
sample = st.selectbox("Truy vấn mẫu", list(pbi_query.SAMPLE_QUERIES))
query = st.text_area("Truy vấn DAX", value=pbi_query.SAMPLE_QUERIES[sample], height=220)

if st.button(" Chạy truy vấn", type="primary", disabled=not port):
    try:
        with st.spinner("Đang truy vấn Power BI..."):
            # Lưu kết quả vào session_state để không bị mất khi trang chạy lại
            st.session_state["dax_result"] = pbi_query.run_dax(int(port), query)
    except Exception as e:
        st.session_state.pop("dax_result", None)
        st.error(f"Lỗi: {e}")

result = st.session_state.get("dax_result")
if result is not None:
    st.success(f"Nhận được {len(result)} dòng, {len(result.columns)} cột")
    st.dataframe(result, hide_index=True)

    # Vẽ biểu đồ tự động nếu có ít nhất 1 cột chữ và 1 cột số
    text_cols = result.select_dtypes(exclude="number").columns
    num_cols = result.select_dtypes(include="number").columns
    if len(text_cols) and len(num_cols):
        y = st.selectbox("Cột giá trị để vẽ biểu đồ", list(num_cols))
        st.plotly_chart(px.bar(result, x=text_cols[0], y=y), width="stretch")