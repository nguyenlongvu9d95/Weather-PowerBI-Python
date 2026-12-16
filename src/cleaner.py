"""2. Chuẩn bị dữ liệu: đọc JSON thô -> bảng pandas -> làm sạch -> lưu CSV."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

import config
from src import pipeline_state

# Đổi tên cột tiếng Anh của API sang tên tiếng Việt (không dấu) dễ dùng trong Power BI
RENAME = {
    "time": "Ngay",
    "weather_code": "MaThoiTiet",
    "temperature_2m_max": "NhietDoMax",
    "temperature_2m_min": "NhietDoMin",
    "temperature_2m_mean": "NhietDoTB",
    "precipitation_sum": "LuongMua",
    "precipitation_hours": "SoGioMua",
    "wind_speed_10m_max": "GioMax",
    "relative_humidity_2m_mean": "DoAm",
    "sunshine_duration": "GioNang",
}

# Khoảng giá trị hợp lý của từng cột (dùng để phát hiện dữ liệu bất thường)
VALID_RANGE = {
    "NhietDoMax": (-10, 50),
    "NhietDoMin": (-10, 50),
    "NhietDoTB": (-10, 50),
    "LuongMua": (0, 1000),
    "SoGioMua": (0, 24),
    "GioMax": (0, 300),
    "DoAm": (0, 100),
    "GioNang": (0, 24),
}

def load_raw() -> pd.DataFrame:
    """Đọc tất cả file JSON thô, ghép thành MỘT bảng dài (mỗi dòng = 1 thành phố x 1 ngày)."""
    frames = []
    for path in sorted(config.RAW_DIR.glob("*.json")):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        df = pd.DataFrame(data["daily"])       
        df.insert(0, "MaTP", path.stem)        
        df["DoCao"] = data.get("elevation")    
        frames.append(df)

    if not frames:
        raise FileNotFoundError("Chưa có dữ liệu thô. Hãy thu thập dữ liệu trước (Bước 1).")
    return pd.concat(frames, ignore_index=True)

#Làm sạch dữ liệu
def clean(df: pd.DataFrame) -> tuple:
    """Làm sạch dữ liệu. Trả về (bảng đã sạch, báo cáo chất lượng dạng dict)."""
    report: dict = {"so_dong_ban_dau": len(df)}
    
    # 1. Đổi tên cột
    df = df.rename(columns=RENAME)
    if "MaThoiTiet" not in df:
        df["MaThoiTiet"] = None

    # 2. Ép kiểu dữ liệu: ngày -> datetime, các cột đo -> số
    df["Ngay"] = pd.to_datetime(df["Ngay"])
    numeric_cols = [c for c in VALID_RANGE if c in df.columns]
    for col in numeric_cols + ["MaThoiTiet"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # 3. Đổi đơn vị: thời gian nắng từ giây -> giờ
    if "GioNang" in df.columns:
        df["GioNang"] = df["GioNang"] / 3600

    # 4. Xoá dòng trùng lặp (cùng thành phố, cùng ngày)
    before = len(df)
    df = df.drop_duplicates(subset=["MaTP", "Ngay"])
    report["so_dong_trung_da_xoa"] = before - len(df)

    # 5. Giá trị nằm ngoài khoảng hợp lý -> coi như thiếu (NaN)
    out_of_range = {}
    for col in numeric_cols:
        low, high = VALID_RANGE[col]
        mask = (df[col] < low) | (df[col] > high)
        out_of_range[col] = int(mask.sum())
        df.loc[mask, col] = None
    report["gia_tri_bat_thuong"] = out_of_range

    # 6. Xử lý giá trị thiếu
    report["gia_tri_thieu_truoc"] = {k: int(v) for k, v in df.isna().sum().items() if v > 0} 
    df = df.sort_values(["MaTP", "Ngay"])
    # - Lượng mưa, số giờ mưa thiếu -> coi là 0
    for col in ["LuongMua", "SoGioMua"]:
        if col in df.columns:
            df[col] = df[col].fillna(0)
    # - Các cột còn lại: nội suy tuyến tính theo thời gian, làm riêng từng thành phố
    other_cols = [c for c in numeric_cols if c not in ("LuongMua", "SoGioMua")]
    df[other_cols] = df.groupby("MaTP")[other_cols].transform(
        lambda s: s.interpolate(limit_direction="both")
    )
    # - Mã thời tiết thiếu -> lấy giá trị ngày trước đó
    df["MaThoiTiet"] = df.groupby("MaTP")["MaThoiTiet"].transform(
        lambda codes: codes.ffill().bfill()
    )
    missing = df.loc[df["MaThoiTiet"].isna(), "MaTP"].unique()
    if len(missing):
        cities = ", ".join(f"{config.CITY_BY_ID.get(cid, {}).get('name', 'Thành phố')} ({cid})"
                           for cid in missing)
        raise ValueError(f"Thiếu toàn bộ mã thời tiết của {cities}. Hãy kiểm tra JSON hoặc thu thập lại.")
    report["gia_tri_thieu_sau"] = {k: int(v) for k, v in df.isna().sum().items() if v > 0}

    # 7. Tạo cột mới (feature engineering)
    df["BienDoNhiet"] = (df["NhietDoMax"] - df["NhietDoMin"]).round(1)
    df["NgayMua"] = (df["LuongMua"] >= config.RAINY_DAY_MM).astype(int)  # 1 = ngày mưa
    df["MaThoiTiet"] = df["MaThoiTiet"].astype(int)

    # 8. Làm tròn
    df[numeric_cols] = df[numeric_cols].round(2)

    report["so_dong_sau_lam_sach"] = len(df)
    report["so_thanh_pho"] = int(df["MaTP"].nunique())
    report["tu_ngay"] = df["Ngay"].min().strftime("%d/%m/%Y")
    report["den_ngay"] = df["Ngay"].max().strftime("%d/%m/%Y")
    return df.reset_index(drop=True), report

def run() -> tuple:
    """Chạy bước 2 và lưu kết quả ra file."""
    source = pipeline_state.raw_version()
    raw = load_raw()
    df, report = clean(raw)
    with TemporaryDirectory(dir=config.DATA_DIR, prefix=".clean-") as folder:
        stage = Path(folder)
        df.to_csv(stage / config.CLEAN_FILE.name, index=False, encoding="utf-8-sig")
        with (stage / config.QUALITY_FILE.name).open("w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        pipeline_state.publish_clean(stage, source)
    return df, report

def load_clean() -> pd.DataFrame:
    """Đọc lại dữ liệu sạch đã lưu."""
    return pd.read_csv(config.CLEAN_FILE, parse_dates=["Ngay"])

if __name__ == "__main__":
    data, rep = run()
    print(data.head())
    print(json.dumps(rep, ensure_ascii=False, indent=2))
