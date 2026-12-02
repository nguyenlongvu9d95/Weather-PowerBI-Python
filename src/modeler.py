"""3. Mô hình hóa: tách bảng sạch thành lược đồ sao (1 bảng Fact + 3 bảng Dim)."""
import pandas as pd

import config

MONTH_NAMES = {i: f"Tháng {i}" for i in range(1, 13)}
WEEKDAY_NAMES = {0: "Thứ 2", 1: "Thứ 3", 2: "Thứ 4", 3: "Thứ 5", 4: "Thứ 6", 5: "Thứ 7", 6: "Chủ nhật"}

def season_of(month: int) -> str:
    """Mùa theo khí hậu miền Bắc."""
    if month in (2, 3, 4):
        return "Xuân"
    if month in (5, 6, 7):
        return "Hạ"
    if month in (8, 9, 10):
        return "Thu"
    return "Đông"

def build_dim_date(df: pd.DataFrame) -> pd.DataFrame:
    """Bảng ngày: đủ MỌI ngày liên tục từ ngày nhỏ nhất đến lớn nhất trong dữ liệu."""
    dates = pd.date_range(df["Ngay"].min(), df["Ngay"].max(), freq="D")
    dim = pd.DataFrame({"Ngay": dates})
    dim["NgayKey"] = dim["Ngay"].dt.strftime("%Y%m%d").astype(int)
    dim["Nam"] = dim["Ngay"].dt.year
    dim["Quy"] = "Q" + dim["Ngay"].dt.quarter.astype(str)
    dim["Thang"] = dim["Ngay"].dt.month
    dim["TenThang"] = dim["Thang"].map(MONTH_NAMES)
    dim["NamThang"] = dim["Ngay"].dt.strftime("%Y-%m")
    dim["ThuTrongTuan"] = dim["Ngay"].dt.day_of_week + 1
    dim["TenThu"] = dim["Ngay"].dt.day_of_week.map(WEEKDAY_NAMES)
    dim["Mua"] = dim["Thang"].map(season_of)
    dim["Ngay"] = dim["Ngay"].dt.date
    return dim[["NgayKey", "Ngay", "Nam", "Quy", "Thang", "TenThang", "NamThang",
                "ThuTrongTuan", "TenThu", "Mua"]]

def build_dim_city(df: pd.DataFrame) -> pd.DataFrame:
    """Bảng thành phố: lấy thông tin từ config + độ cao từ dữ liệu API."""
    elevation = df.groupby("MaTP")["DoCao"].first()
    rows = []
    for city_id in sorted(df["MaTP"].unique()):
        c = config.CITY_BY_ID[city_id]
        rows.append({
            "MaTP": city_id,
            "TenTP": c["name"],
            "Vung": c["region"],
            "ViDo": c["lat"],
            "KinhDo": c["lon"],
            "DoCao": elevation.get(city_id),
        })
    return pd.DataFrame(rows)

def build_dim_weather() -> pd.DataFrame:
    """Bảng mã thời tiết WMO -> mô tả tiếng Việt."""
    rows = [{"MaThoiTiet": code, "MoTa": desc, "NhomThoiTiet": group}
            for code, (desc, group) in config.WEATHER_CODES.items()]
    return pd.DataFrame(rows)

def build_fact(df: pd.DataFrame) -> pd.DataFrame:
    """Bảng sự kiện: mỗi dòng = 1 thành phố x 1 ngày, chỉ gồm khoá + số đo."""
    fact = df.copy()
    fact["NgayKey"] = fact["Ngay"].dt.strftime("%Y%m%d").astype(int)
    measures = ["NhietDoMax", "NhietDoMin", "NhietDoTB", "BienDoNhiet", "LuongMua",
                "SoGioMua", "NgayMua", "GioMax", "DoAm", "GioNang"]
    measures = [m for m in measures if m in fact.columns]
    return fact[["NgayKey", "MaTP", "MaThoiTiet"] + measures]

def build_model(df: pd.DataFrame) -> dict:
    """Tạo cả 4 bảng. Trả về dict {tên bảng: DataFrame}."""
    return {
        "Fact_ThoiTiet": build_fact(df),
        "Dim_Ngay": build_dim_date(df),
        "Dim_ThanhPho": build_dim_city(df),
        "Dim_ThoiTiet": build_dim_weather(),
    }

def export(tables: dict) -> list:
    """Xuất mỗi bảng ra 1 file CSV và gộp tất cả vào 1 file Excel (mỗi bảng 1 sheet)."""
    files = []
    for name, table in tables.items():
        path = config.MODEL_DIR / f"{name}.csv"
        table.to_csv(path, index=False, encoding="utf-8-sig")
        files.append(path)

    with pd.ExcelWriter(config.MODEL_XLSX, engine="openpyxl") as writer:
        for name, table in tables.items():
            table.to_excel(writer, sheet_name=name, index=False)
    files.append(config.MODEL_XLSX)
    return files

def check_model(tables: dict) -> list:
    """Kiểm tra tính toàn vẹn: mọi khoá trong Fact phải có trong bảng Dim tương ứng."""
    fact = tables["Fact_ThoiTiet"]
    checks = [
        ("NgayKey", "Dim_Ngay"),
        ("MaTP", "Dim_ThanhPho"),
        ("MaThoiTiet", "Dim_ThoiTiet"),
    ]
    messages = []
    for key, dim_name in checks:
        dim_keys = set(tables[dim_name][key])
        missing = set(fact[key]) - dim_keys
        unique_ok = tables[dim_name][key].is_unique
        if missing:
            messages.append(f"Error {key}: {len(missing)} giá trị trong Fact không có trong {dim_name}: {sorted(missing)[:5]}")
        else:
            messages.append(f"Success! {key}: khớp hoàn toàn với {dim_name}")
        if not unique_ok:
            messages.append(f"Error! {key} trong {dim_name} bị trùng - quan hệ 1-nhiều sẽ lỗi")
    return messages

def load_model() -> dict:
    """Đọc lại các bảng mô hình đã xuất (CSV)."""
    names = ["Fact_ThoiTiet", "Dim_Ngay", "Dim_ThanhPho", "Dim_ThoiTiet"]
    return {n: pd.read_csv(config.MODEL_DIR / f"{n}.csv") for n in names}

if __name__ == "__main__":
    from src import cleaner
    model = build_model(cleaner.load_clean())
    for line in check_model(model):
        print(line)
    for f in export(model):
        print("Đã ghi:", f)