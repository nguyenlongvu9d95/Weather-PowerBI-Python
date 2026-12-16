"""Trang 1 - Thu thập dữ liệu từ open-meteo API."""
import json
from datetime import date, timedelta

import pandas as pd
import streamlit as st

import config
from src import collector

st.title(" Bước 1 - Thu thập dữ liệu")
st.write(f"Nguồn: Open-Meteo Historical Weather API - `{config.API_URL}`")

city_ids = st.multiselect(
    "Chọn thành phố",
    options=[c["id"] for c in config.CITIES],
    default=[c["id"] for c in config.CITIES],
    format_func=lambda cid: config.CITY_BY_ID[cid]["name"],
)

latest = date.today() - timedelta(days=6)
col1, col2 = st.columns(2)
start = col1.date_input("Từ ngày", value=date(2023, 1, 1), max_value=latest, format="DD/MM/YYYY")
end = col2.date_input("Đến ngày", value=min(date(2025, 12, 31), latest), max_value=latest, format="DD/MM/YYYY")

st.caption("Biến lấy về: " + ", ".join(f"`{v}`" for v in config.DAILY_VARIABLES))

if st.button(" Thu thập dữ liệu", type="primary", disabled=not city_ids):
    if start > end:
        st.error("'Từ ngày' phải nhỏ hơn 'Đến ngày'.")
        st.stop()

    progress = st.progress(0.0, text="Đang gọi API...")
    log = st.empty()
    messages = []

    def update(done, message):
        messages.append(message)
        progress.progress(done / len(city_ids), text=f"Đã xong {done}/{len(city_ids)} thành phố")
        log.code("\n".join(messages))

    try:
        results = collector.collect(city_ids, start, end, on_progress=update)
    except OSError as error:
        st.error(f"Không thể lưu đợt mới. Hãy kiểm tra quyền ghi và thử lại. {error}")
        st.stop()
    ok = sum(r["ok"] for r in results)
    if ok == len(results):
        st.success(f"Thu thập xong {ok} thành phố. Sang **Bước 2** để làm sạch dữ liệu.")
    elif ok:
        st.warning(f"Thành công {ok}/{len(results)} thành phố. Bước 2 chỉ dùng các thành phố vừa tải thành công.")
    else:
        st.error(f"Thành công 0/{len(results)} thành phố. Dữ liệu hiện có được giữ nguyên.")
    st.dataframe(pd.DataFrame(results), hide_index=True)

st.divider()
st.subheader("Dữ liệu thô đã lưu")
files = collector.list_raw_files()
if not files:
    st.info("Chưa có dữ liệu thô.")
else:
    chosen = st.selectbox("Chọn file", files, format_func=lambda p: f"{p.name} - {config.CITY_BY_ID[p.stem]['name']}")
    if chosen is None:
        st.stop()
    with open(chosen, encoding="utf-8") as f:
        raw = json.load(f)
    left, right = st.columns([1, 2])
    with left:
        st.markdown("**Thông tin chung (JSON)**")
        st.json({k: v for k, v in raw.items() if k != "daily"})
    with right:
        st.markdown("**Phần `daily` hiển thị dạng bảng (10 dòng đầu)**")
        st.dataframe(pd.DataFrame(raw["daily"]).head(10), hide_index=True)
